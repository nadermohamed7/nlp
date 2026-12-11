"""Recover trained version-3 adapter and prepare/submit an export-only Kaggle job."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile

from run_kaggle import ROOT, OUT, authenticated, atomic_json, kaggle, publish_dataset, redact

SOURCE_SLUG = 'policy-sft-qlora'
SOURCE_VERSION = '3'
EXPECTED_ADAPTER_BYTES = 239536272
EXPECTED_ADAPTER_SHA256 = '6be4522739d09521ca8b7fd7b2f5b4d63574139ad9d6431616510222bcb33f41'
PREFIX = 'kareem_out/lora_adapter/'
ADAPTER_FILES = frozenset({
    'adapter_config.json', 'adapter_model.safetensors', 'tokenizer.json', 'tokenizer_config.json',
    'special_tokens_map.json', 'added_tokens.json', 'chat_template.jinja', 'chat_template.json',
    'tokenizer.model', 'vocab.json', 'merges.txt', 'config.json', 'generation_config.json',
})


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


def valid_trained_adapter(path):
    """Require the exact adapter recorded for the completed training run."""
    try:
        return (valid_adapter(path) and Path(path).stat().st_size == EXPECTED_ADAPTER_BYTES
                and digest(path) == EXPECTED_ADAPTER_SHA256)
    except OSError:
        return False


ACTIVE_STATES = {'QUEUED', 'PENDING', 'SUBMITTED', 'CREATING', 'STARTING', 'RUNNING'}
COMPLETE_STATES = {'COMPLETE', 'COMPLETED'}
FAILED_STATES = {'ERROR', 'FAILED', 'CANCELLED', 'CANCELED'}


def parse_export_status(code, output):
    """Parse a Kaggle CLI status response without guessing from failure text."""
    if code:
        # Even 404 can hide a private kernel or wrong account. Version 1 is
        # already known to have been submitted, so it never proves absence.
        raise RuntimeError('Cannot verify the existing export status; inspect account access and redacted logs.')
    pattern = (r'^\s*(?:KernelWorkerStatus\.([A-Z_]+)|'
               r'\S+\s+has\s+status\s+["\']?(?:KernelWorkerStatus\.)?([A-Z_]+)["\']?)\s*$')
    matches = list(re.finditer(pattern, output, re.I | re.M))
    if len(matches) != 1:
        raise RuntimeError('Unrecognized export status; no new export was submitted.')
    match = matches[0]
    if re.search(r'\b(?:401|403|404)\b|unauthori[sz]ed|forbidden|permission.+denied', output[:match.start()], re.I):
        raise RuntimeError('Cannot verify the existing export status; inspect account access and redacted logs.')
    state = (match.group(1) or match.group(2)).upper()
    if state not in ACTIVE_STATES | COMPLETE_STATES | FAILED_STATES:
        raise RuntimeError('Unrecognized export status; no new export was submitted.')
    return state


def should_submit_export(code, status, *, retry_failed=False):
    """Only a deliberately retried, known failed job can be resubmitted."""
    state = parse_export_status(code, status)
    if state in FAILED_STATES:
        if retry_failed:
            return True
        raise RuntimeError('The previous export failed; inspect its logs before using --retry-failed.')
    return False


def verify_training_system_prompt(path, metadata_path=None):
    """Use the exact system prompt whose digest was recorded during training."""
    metadata_path = metadata_path or ROOT / 'reports/sft/run_metadata.json'
    metadata = json.loads(Path(metadata_path).read_text(encoding='utf-8'))
    hashes = metadata.get('dataset_sha256')
    expected = hashes.get('system_prompt.txt') if isinstance(hashes, dict) else None
    if (metadata.get('hash_scheme') != 'sha256-crlf-to-lf'
            or not isinstance(expected, str) or not re.fullmatch(r'[0-9a-f]{64}', expected)):
        raise ValueError('The completed training run does not contain a usable system-prompt hash.')
    actual = hashlib.sha256(Path(path).read_bytes().replace(b'\r\n', b'\n')).hexdigest()
    if actual != expected:
        raise ValueError('System prompt differs from the completed training run.')


def prepare_export_package(user, source, temporary_root):
    """Put account-specific Kaggle metadata outside the repository."""
    temporary_root = Path(temporary_root).resolve()
    if temporary_root == ROOT or ROOT in temporary_root.parents:
        raise ValueError('Account-specific metadata must stay outside the repository.')
    source = Path(source)
    if not valid_trained_adapter(source / 'adapter_model.safetensors'):
        raise ValueError('The adapter does not match the recorded training-run SHA-256 and size.')
    prompt = ROOT / 'data/sft/system_prompt.txt'
    verify_training_system_prompt(prompt)
    folder, package = temporary_root / 'dataset', temporary_root / 'kernel'
    folder.mkdir(parents=True, exist_ok=True)
    package.mkdir(parents=True, exist_ok=True)
    for name in ADAPTER_FILES:
        path = source / name
        if path.is_symlink():
            raise ValueError('Adapter files must not be symbolic links.')
        if path.is_file():
            shutil.copyfile(path, folder / name)
    if not (folder / 'adapter_config.json').is_file() or not (folder / 'tokenizer_config.json').is_file():
        raise ValueError('The trained adapter configuration or tokenizer configuration is missing.')
    shutil.copyfile(prompt, folder / 'system_prompt.txt')
    atomic_json(folder / 'dataset-metadata.json', {
        'id': user + '/kareem-trained-adapter', 'title': 'Policy trained adapter recovery',
        'isPrivate': True, 'licenses': [{'name': 'other'}],
        'description': 'Private trained adapter. Original authors retain copyright; all rights reserved.'})
    notebook = json.loads((ROOT / 'kaggle/export_adapter_kaggle.ipynb').read_text(encoding='utf-8'))
    config_cells = [cell for cell in notebook['cells'] if ''.join(cell['source']).startswith('# RECOVERY_CONFIG')]
    if len(config_cells) != 1:
        raise ValueError('Export notebook must have exactly one recovery configuration cell.')
    config_cells[0]['source'] = ('# RECOVERY_CONFIG: no secrets\n'
                                 + f'EXPECTED_ADAPTER_SHA256 = {EXPECTED_ADAPTER_SHA256!r}\n').splitlines(keepends=True)
    atomic_json(package / 'export_adapter_kaggle.ipynb', notebook)
    atomic_json(package / 'kernel-metadata.json', {
        'id': user + '/policy-sft-export-recovery', 'title': 'Policy SFT export recovery',
        'code_file': 'export_adapter_kaggle.ipynb', 'language': 'python', 'kernel_type': 'notebook',
        'is_private': True, 'enable_gpu': True, 'enable_internet': True,
        'machine_shape': 'NvidiaTeslaT4', 'dataset_sources': [user + '/kareem-trained-adapter'],
        'kernel_sources': [], 'competition_sources': []})
    return folder, package


def fetch_adapter(destination, username):
    import kaggle as client
    import requests
    from kaggle.api.kaggle_api_extended import ApiListKernelSessionOutputRequest
    destination.mkdir(parents=True, exist_ok=True)
    token = None
    found_weights = False
    while True:
        request = ApiListKernelSessionOutputRequest()
        request.user_name, request.kernel_slug = username, SOURCE_SLUG
        request.version_label = client.api._kernel_version_label(SOURCE_VERSION)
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
            if name not in ADAPTER_FILES:
                continue
            path = destination / name
            if path.is_symlink():
                raise ValueError('Adapter files must not be symbolic links.')
            if name == 'adapter_model.safetensors':
                found_weights = True
                if valid_trained_adapter(path):
                    continue
            # Always fetch configuration/tokenizer files from the same run;
            # an ignored local copy could belong to a different adapter.
            # The CLI can omit a binary artifact even when the API exposes it.
            # Stream the explicit artifact URL, never print its signed URL.
            partial = path.with_name(path.name + '.part')
            if partial.is_symlink():
                raise ValueError('Partial adapter files must not be symbolic links.')
            with requests.get(item.url, stream=True, timeout=300) as response_file:
                response_file.raise_for_status()
                expected = int(response_file.headers['Content-Length'])
                with partial.open('wb') as output:
                    for chunk in response_file.iter_content(1024 * 1024):
                        output.write(chunk)
            if partial.stat().st_size != expected:
                raise ValueError('Artifact download is incomplete: ' + name)
            if name == 'adapter_model.safetensors' and not valid_trained_adapter(partial):
                raise ValueError('Recovered adapter does not match the recorded training-run SHA-256 and size.')
            os.replace(partial, path)
            print('Recovered artifact:', name, path.stat().st_size, 'bytes', flush=True)
        token = response.next_page_token
        if not token:
            break
    if not found_weights or not valid_trained_adapter(destination / 'adapter_model.safetensors'):
        raise ValueError('The verified trained adapter could not be recovered; do not retrain automatically.')


def sanitize_report(value):
    """Remove credential values and the account identifier before saving reports."""
    if isinstance(value, str):
        return redact(value)
    if isinstance(value, list):
        return [sanitize_report(item) for item in value]
    if isinstance(value, dict):
        return {redact(key): sanitize_report(item) for key, item in value.items()}
    return value


def validate_export_report(path):
    """Reject a report for an unverified adapter or an incomplete export."""
    report = json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(report, dict):
        raise ValueError('Export report must contain a JSON object.')
    checksum, size = report.get('gguf_sha256'), report.get('gguf_bytes')
    if (report.get('adapter_sha256') != EXPECTED_ADAPTER_SHA256
            or report.get('status') != 'export_complete'
            or report.get('training_rerun') is not False
            or str(report.get('quantization', '')).lower() != 'q4_k_m'
            or not isinstance(checksum, str) or not re.fullmatch(r'[0-9a-f]{64}', checksum)
            or isinstance(size, bool) or not isinstance(size, int) or size <= 4):
        raise ValueError('Export report does not verify the trained adapter and completed Q4_K_M model.')
    return checksum, size


def valid_export_gguf(path, expected_hash, expected_size):
    try:
        path = Path(path)
        if path.is_symlink() or not path.is_file() or path.stat().st_size != expected_size:
            return False
        with path.open('rb') as handle:
            if handle.read(4) != b'GGUF':
                return False
        return digest(path) == expected_hash
    except OSError:
        return False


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
        if path.is_symlink():
            raise ValueError('Export output files must not be symbolic links.')
        expected_hash, reported_size = (None, None)
        if name.endswith('.gguf'):
            expected_hash, reported_size = validate_export_report(folder / 'export_report.json')
            if valid_export_gguf(path, expected_hash, reported_size):
                continue
        partial = path.with_name(path.name + '.part')
        if partial.is_symlink():
            raise ValueError('Partial export files must not be symbolic links.')
        with requests.get(item.url, stream=True, timeout=300) as remote:
            remote.raise_for_status()
            expected_size = int(remote.headers['Content-Length'])
            if name == 'export_report.json':
                # The old v1 report can contain an account identifier. Keep the
                # raw bytes in memory and only write a sanitized report to disk.
                if expected_size > 1_000_000:
                    raise ValueError('Export report exceeds the size limit.')
                raw = bytearray()
                for chunk in remote.iter_content(64 * 1024):
                    raw.extend(chunk)
                    if len(raw) > 1_000_000:
                        raise ValueError('Export report exceeds the size limit.')
                if len(raw) != expected_size:
                    raise ValueError('Downloaded artifact failed integrity check: ' + name)
                report = sanitize_report(json.loads(raw))
                partial.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
            else:
                with partial.open('wb') as output:
                    for chunk in remote.iter_content(1024 * 1024):
                        output.write(chunk)
        if name != 'export_report.json' and partial.stat().st_size != expected_size:
            raise ValueError('Downloaded artifact failed integrity check: ' + name)
        if name == 'export_report.json':
            validate_export_report(partial)
        elif name == 'system_prompt.txt':
            verify_training_system_prompt(partial)
        elif not valid_export_gguf(partial, expected_hash, reported_size):
            raise ValueError('Downloaded artifact failed integrity check: ' + name)
        os.replace(partial, path)
        print('Downloaded and verified:', path, path.stat().st_size, 'bytes', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--status-only', action='store_true', help='Read the status of an existing export version only.')
    action.add_argument('--submit', action='store_true', help='Launch export only after a known failure was reviewed.')
    action.add_argument('--download-export', action='store_true', help='Download a finished export and verify its SHA-256.')
    parser.add_argument('--export-version', type=int, default=1)
    parser.add_argument('--retry-failed', action='store_true',
                        help='Allow resubmission of a known failed export after its logs have been reviewed.')
    args = parser.parse_args()
    if args.export_version < 1:
        parser.error('--export-version must be positive')
    if args.retry_failed and not args.submit:
        parser.error('--retry-failed requires --submit')
    authenticated()
    user = os.environ['KAGGLE_USERNAME']
    ref = user + '/policy-sft-export-recovery'
    if args.status_only:
        code, status = kaggle('kernels', 'status', ref + '/' + str(args.export_version), check=False)
        state = parse_export_status(code, status)
        print(f'Export version {args.export_version} status: {state}')
        if state in FAILED_STATES:
            print('Inspect the redacted status diagnostics and logs; do not retry blindly.')
        return
    if args.download_export:
        fetch_export(user, args.export_version)
        return
    # Check the known submitted v1 and the latest version before doing any
    # downloads or dataset updates. A 404 cannot prove a private job is absent.
    for existing in (ref + '/1', ref):
        code, status = kaggle('kernels', 'status', existing, check=False)
        if not should_submit_export(code, status, retry_failed=args.retry_failed):
            print('Export is active or complete; monitor/download it instead of submitting again.')
            return
    source = OUT / 'kareem_out/lora_adapter'
    fetch_adapter(source, user)
    with tempfile.TemporaryDirectory(prefix='policy-export-') as temporary:
        folder, package = prepare_export_package(user, source, temporary)
        print('Prepared export only. Adapter SHA-256:', EXPECTED_ADAPTER_SHA256, flush=True)
        publish_dataset(user, 'kareem-trained-adapter', folder)
        _, output = kaggle('kernels', 'push', '-p', str(package))
        print(output, flush=True)


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print(redact(f'{type(exc).__name__}: {exc}'), file=sys.stderr)
        sys.exit(1)
