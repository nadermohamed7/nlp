"""Package validated splits and resolve private Kaggle metadata without printing credentials."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/sft'
KAGGLE = ROOT / 'kaggle'
DATA_FILES = ('train.jsonl', 'val.jsonl', 'test.jsonl', 'test_oos.jsonl', 'system_prompt.txt')
PLACEHOLDER = '${KAGGLE_USERNAME}'
MAX_BYTES = 20_000_000


def atomic_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix='.metadata-', dir=path.parent, text=True)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)
            handle.write('\n')
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def prepare(template_only=False):
    report = json.loads((DATA / 'validation_report.json').read_text(encoding='utf-8'))
    if report.get('errors'):
        raise ValueError('SFT validation must pass before packaging.')
    frozen = (DATA / 'policies_frozen.json').read_bytes()
    manifest = json.loads((DATA / 'build_manifest.json').read_text(encoding='utf-8'))
    if hashlib.sha256(frozen).hexdigest() != manifest['sha256']:
        raise ValueError('Frozen-policy hash does not match the build manifest.')
    username = PLACEHOLDER if template_only else os.environ.get('KAGGLE_USERNAME', '')
    if not template_only and not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,49}', username):
        raise ValueError('Set a valid KAGGLE_USERNAME in the environment; do not put credentials in files or chat.')
    dataset_dir, kernel_dir = KAGGLE / 'dataset', KAGGLE / 'kernel'
    for name in DATA_FILES:
        source = DATA / name
        if not source.is_file() or source.stat().st_size > MAX_BYTES:
            raise ValueError(f'Missing or oversized required SFT input: {name}')
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        if digest != report.get('file_sha256', {}).get(name):
            raise ValueError(f'{name} changed since validation; rebuild/validate before packaging.')
    notebook = KAGGLE / 'train_kareem_kaggle.ipynb'
    if not notebook.is_file() or notebook.stat().st_size > MAX_BYTES:
        raise ValueError('Notebook is missing or exceeds the allowed size.')
    dataset_dir.mkdir(parents=True, exist_ok=True)
    kernel_dir.mkdir(parents=True, exist_ok=True)
    for name in DATA_FILES:
        shutil.copyfile(DATA / name, dataset_dir / name)
    shutil.copyfile(notebook, kernel_dir / notebook.name)
    for kind, dest in (('dataset', dataset_dir), ('kernel', kernel_dir)):
        text = (KAGGLE / 'templates' / f'{kind}-metadata.json').read_text(encoding='utf-8')
        metadata = json.loads(text.replace(PLACEHOLDER, username))
        atomic_json(dest / f'{kind}-metadata.json', metadata)
    if template_only:
        print('Packaged files with non-runnable username placeholders; account credentials are still required.')
    else:
        print('Packaged validated files and private account-specific metadata without displaying account details.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--template-only', action='store_true',
                        help='Prepare local files with explicit placeholders; do not push them.')
    prepare(parser.parse_args().template_only)


if __name__ == '__main__':
    main()
