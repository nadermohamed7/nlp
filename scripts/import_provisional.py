"""Verify/import the user's authorized provisional GGUF. No dataset download or training."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_ADAPTER = '7f50c9f3f7d4cacc4e198a024d717d91a29e61efedf0bf4b7909cb7f0269d370'


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def local_api(endpoint, payload):
    request = urllib.request.Request('http://127.0.0.1:11434' + endpoint,
                                     data=json.dumps(payload).encode(), headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.load(response)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--export-dir', type=Path, required=True)
    parser.add_argument('--activate', action='store_true', help='Enable the user-authorized provisional mode after import.')
    parser.add_argument('--cpu', action='store_true', help='Use CPU inference when the local GPU runner stalls.')
    args = parser.parse_args()
    folder = args.export_dir.resolve()
    report = json.loads((folder / 'export_report.json').read_text(encoding='utf-8'))
    if (report.get('status') != 'export_complete' or report.get('adapter_sha256') != EXPECTED_ADAPTER
            or report.get('release_tier') != 'provisional' or not report.get('user_authorized_provisional')):
        raise ValueError('Export does not match the authorized provisional checkpoint.')
    model_file = folder / 'kareem-hf-provisional.Q4_K_M.gguf'
    if model_file.stat().st_size != report['gguf_bytes'] or sha256(model_file) != report['gguf_sha256']:
        raise ValueError('Downloaded GGUF is incomplete or changed.')
    with model_file.open('rb') as handle:
        if handle.read(4) != b'GGUF':
            raise ValueError('Wrong model format.')
    base_info = local_api('/api/show', {'model': 'qwen2.5:1.5b'})
    template = base_info['template']
    if '<|im_start|>' not in template:
        raise ValueError('Expected Qwen ChatML template.')
    system = (folder / 'system_prompt.txt').read_text(encoding='utf-8')
    modelfile = folder / 'Modelfile'
    content = ('FROM "' + model_file.as_posix() + '"\nTEMPLATE """' + template + '"""\nSYSTEM """' + system +
               '"""\nPARAMETER temperature 0\nPARAMETER num_ctx 4096\nPARAMETER num_predict 256\n'
               'PARAMETER stop "<|im_start|>"\nPARAMETER stop "<|im_end|>"\n')
    if args.cpu:
        content += 'PARAMETER num_gpu 0\n'
    modelfile.write_text(content, encoding='utf-8')
    executable = shutil.which('ollama')
    if not executable:
        raise RuntimeError('Local Ollama executable unavailable.')
    name = 'kareem-hf-provisional:latest'
    subprocess.run([executable, 'create', name, '-f', str(modelfile)], check=True)
    imported = local_api('/api/show', {'model': name})
    if '<|im_start|>' not in imported['template']:
        raise ValueError('Imported model lost its chat template.')
    runtime = {'schema_version': '1.0', 'enabled': bool(args.activate), 'provider': 'ollama',
               'chat_model': name, 'chat_generation': 'provisional', 'release_tier': 'provisional',
               'quality_approved': False, 'user_authorized_provisional': True,
               'adapter_sha256': EXPECTED_ADAPTER, 'gguf_sha256': report['gguf_sha256'],
               'source_kernel': report['source_kernel'], 'merge_base': report['merge_base']}
    runtime['inference_device'] = 'cpu' if args.cpu else 'auto'
    if args.activate:
        (ROOT / 'backend/data/model_runtime.json').write_text(json.dumps(runtime, indent=2) + '\n', encoding='utf-8')
    (ROOT / 'reports/provisional_import.json').write_text(json.dumps(runtime, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'imported_model': name, 'enabled': args.activate, 'quality_approved': False}))


if __name__ == '__main__':
    main()
