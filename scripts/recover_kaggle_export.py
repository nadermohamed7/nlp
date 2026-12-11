"""Recover trained version-3 adapter and prepare/submit an export-only Kaggle job."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys

from run_kaggle import ROOT, OUT, authenticated, atomic_json, kaggle, publish_dataset, redact

SOURCE_REF = 'nadermohamed11/policy-sft-qlora/3'
PREFIX = 'kareem_out/lora_adapter/'


def digest(path):
    result = hashlib.sha256()
    with Path(path).open('rb') as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b''):
            result.update(chunk)
    return result.hexdigest()


def valid_adapter(path):
    """Check safetensors offsets against file size, including incomplete downloads."""
    try:
        with Path(path).open('rb') as handle:
            length = int.from_bytes(handle.read(8), 'little')
            if not 2 < length < 16 * 1024 * 1024:
                return False
            header = json.loads(handle.read(length))
        offsets = [item['data_offsets'][1] for key, item in header.items() if key != '__metadata__']
        return bool(offsets) and 8 + length + max(offsets) == Path(path).stat().st_size
    except (OSError, ValueError, KeyError, TypeError):
        return False


def fetch_adapter(destination):
    import kaggle as client
    import requests
    from kaggle.api.kaggle_api_extended import ApiListKernelSessionOutputRequest
    destination.mkdir(parents=True, exist_ok=True)
    token = None
    found_weights = False
    while True:
        request = ApiListKernelSessionOutputRequest()
        request.user_name, request.kernel_slug = SOURCE_REF.split('/')[:2]
        request.version_label = client.api._kernel_version_label('3')
        request.page_size = 200
        if token:
            request.page_token = token
        with client.api.build_kaggle_client() as sdk:
            response = sdk.kernels.kernels_api_client.list_kernel_session_output(request)
        for item in response.files or []:
            if not item.file_name.startswith(PREFIX):
                continue
            name = item.file_name[len(PREFIX):]
            if '/' in name or '\\' in name or name in ('', '.', '..'):
                raise ValueError('Unexpected adapter output path.')
            path = destination / name
            if name == 'adapter_model.safetensors':
                found_weights = True
                if valid_adapter(path):
                    continue
            elif path.is_file():
                continue
            # The CLI can omit a binary artifact even when the API exposes it.
            # Stream the explicit artifact URL, never print its signed URL.
            partial = path.with_name(path.name + '.part')
            with requests.get(item.url, stream=True, timeout=300) as response_file:
                response_file.raise_for_status()
                expected = int(response_file.headers['Content-Length'])
                with partial.open('wb') as output:
                    for chunk in response_file.iter_content(1024 * 1024):
                        output.write(chunk)
            if partial.stat().st_size != expected:
                raise ValueError('Artifact download is incomplete: ' + name)
            os.replace(partial, path)
            print('Recovered artifact:', name, path.stat().st_size, 'bytes', flush=True)
        token = response.next_page_token
        if not token:
            break
    if not found_weights or not valid_adapter(destination / 'adapter_model.safetensors'):
        raise ValueError('A complete trained adapter could not be recovered; do not retrain automatically.')


def fetch_export(user, version):
    """Download the explicit successful export artifacts, including large GGUF files."""
    import kaggle as client
    import requests
    from kaggle.api.kaggle_api_extended import ApiListKernelSessionOutputRequest
    items, token = [], None
    while True:
        request = ApiListKernelSessionOutputRequest()
        request.user_name, request.kernel_slug = user, 'policy-sft-export-recovery'
        request.version_label = client.api._kernel_version_label(str(version))
        request.page_size = 200
        if token:
            request.page_token = token
        with client.api.build_kaggle_client() as sdk:
            response = sdk.kernels.kernels_api_client.list_kernel_session_output(request)
        items.extend(response.files or [])
        token = response.next_page_token
        if not token:
            break
    folder = OUT / 'final'
    folder.mkdir(parents=True, exist_ok=True)
    for name in ('export_report.json', 'system_prompt.txt', 'kareem-ft.Q4_K_M.gguf'):
        item = next((f for f in items if f.file_name == 'final/' + name), None)
        if item is None:
            raise FileNotFoundError('Successful export artifact missing: ' + name)
        path = folder / name
        expected_hash = None
        if name.endswith('.gguf'):
            report = json.loads((folder / 'export_report.json').read_text(encoding='utf-8'))
            expected_hash = report['gguf_sha256']
            if path.is_file() and digest(path) == expected_hash:
                continue
        partial = path.with_name(path.name + '.part')
        with requests.get(item.url, stream=True, timeout=300) as remote:
            remote.raise_for_status()
            expected_size = int(remote.headers['Content-Length'])
            with partial.open('wb') as output:
                for chunk in remote.iter_content(1024 * 1024):
                    output.write(chunk)
        if partial.stat().st_size != expected_size or (expected_hash and digest(partial) != expected_hash):
            raise ValueError('Downloaded artifact failed integrity check: ' + name)
        os.replace(partial, path)
        print('Downloaded and verified:', path, path.stat().st_size, 'bytes', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--submit', action='store_true', help='Upload the private adapter dataset and launch export only.')
    parser.add_argument('--download-export', action='store_true', help='Download a finished export and verify its SHA-256.')
    parser.add_argument('--export-version', type=int, default=1)
    args = parser.parse_args()
    authenticated()
    user = os.environ['KAGGLE_USERNAME']
    if user != 'nadermohamed11':
        raise ValueError('Use the account owning the private source run: nadermohamed11.')
    if args.download_export:
        if args.submit:
            raise ValueError('Choose submission or download, not both.')
        fetch_export(user, args.export_version)
        return
    if args.submit:
        # Check before fetching 240 MB of weights: never duplicate active or
        # already successful exports during a handoff or a workflow restart.
        code, status = kaggle('kernels', 'status', user + '/policy-sft-export-recovery', check=False)
        if code == 0 and any(word in status.upper() for word in ('RUNNING', 'QUEUED', 'COMPLETE')):
            print('Export is active or complete; monitor/download it instead of submitting again.')
            return
    folder = OUT / 'recovery_adapter'
    source = OUT / 'kareem_out/lora_adapter'
    fetch_adapter(source)
    folder.mkdir(parents=True, exist_ok=True)
    for path in source.iterdir():
        if path.is_file() and not path.name.endswith('.part'):
            shutil.copyfile(path, folder / path.name)
    shutil.copyfile(ROOT / 'data/sft/system_prompt.txt', folder / 'system_prompt.txt')
    adapter_hash = digest(folder / 'adapter_model.safetensors')
    atomic_json(folder / 'dataset-metadata.json', {
        'id': user + '/kareem-trained-adapter', 'title': 'Policy trained adapter recovery',
        'isPrivate': True, 'licenses': [{'name': 'other'}],
        'description': 'Private trained adapter. Original authors retain copyright; all rights reserved.'})
    package = OUT / 'export_kernel'
    package.mkdir(parents=True, exist_ok=True)
    notebook = json.loads((ROOT / 'kaggle/export_adapter_kaggle.ipynb').read_text(encoding='utf-8'))
    for cell in notebook['cells']:
        if ''.join(cell['source']).startswith('# RECOVERY_CONFIG'):
            cell['source'] = ('# RECOVERY_CONFIG: no secrets\n'
                              + f'EXPECTED_ADAPTER_SHA256 = {adapter_hash!r}\n').splitlines(keepends=True)
    atomic_json(package / 'export_adapter_kaggle.ipynb', notebook)
    atomic_json(package / 'kernel-metadata.json', {
        'id': user + '/policy-sft-export-recovery', 'title': 'Policy SFT export recovery',
        'code_file': 'export_adapter_kaggle.ipynb', 'language': 'python', 'kernel_type': 'notebook',
        'is_private': True, 'enable_gpu': True, 'enable_internet': True,
        'machine_shape': 'NvidiaTeslaT4', 'dataset_sources': [user + '/kareem-trained-adapter'],
        'kernel_sources': [], 'competition_sources': []})
    print('Prepared export only. Adapter SHA-256:', adapter_hash, flush=True)
    if args.submit:
        publish_dataset(user, 'kareem-trained-adapter', folder)
        _, output = kaggle('kernels', 'push', '-p', str(package))
        print(output, flush=True)


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print(redact(f'{type(exc).__name__}: {exc}'), file=sys.stderr)
        sys.exit(1)
