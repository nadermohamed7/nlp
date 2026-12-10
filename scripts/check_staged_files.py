"""Reject staged weights, generated account metadata, credentials and files over 20 MB."""
from pathlib import PurePosixPath
import subprocess
import sys

LIMIT = 20_000_000


def problem(path, size):
    p = PurePosixPath(path)
    name = p.name.lower()
    if size > LIMIT:
        return 'larger than 20 MB'
    if name.endswith(('.gguf', '.safetensors', '.ckpt', '.pt', '.pth', '.bin')):
        return 'model/checkpoint file'
    if any(part.lower() in {'adapter', 'adapters', 'lora_adapter'} or part.lower().startswith('checkpoint-') for part in p.parts):
        return 'adapter/checkpoint directory'
    if name.startswith('adapter_model.') or name == 'adapter_config.json':
        return 'adapter file'
    if path.startswith('kaggle/out/'):
        return 'downloaded Kaggle output'
    if (name == 'kaggle.json' or name == '.env' or name.startswith('.env.')
            or any(part.lower() == '.kaggle' for part in p.parts)):
        return 'credential/config file'
    if path in {'kaggle/dataset/dataset-metadata.json', 'kaggle/kernel/kernel-metadata.json'}:
        return 'generated account-specific metadata'
    return None


def main():
    names = subprocess.check_output(['git', 'diff', '--cached', '--name-only', '--diff-filter=ACMR', '-z']).decode('utf-8').split('\0')
    failures = []
    for name in filter(None, names):
        size = int(subprocess.check_output(['git', 'cat-file', '-s', ':' + name], text=True).strip())
        issue = problem(name, size)
        if issue:
            failures.append((name, issue))
    for name, issue in failures:
        print(f'Refuse staged file {name}: {issue}')
    if failures:
        return 1
    print('Staged-file size and artifact checks passed.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
