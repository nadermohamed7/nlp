"""Read-only HF bucket/dataset inventory. Never downloads data or submits training."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
from urllib.parse import urlsplit


def parse_source(value):
    if value.startswith('https://huggingface.co/'):
        url = urlsplit(value)
        if url.query or url.fragment:
            raise ValueError('Use a source URL without query parameters or fragments.')
        parts = url.path.strip('/').split('/')
    elif value.startswith('hf://'):
        parts = value[5:].strip('/').split('/')
    else:
        raise ValueError('Use https://huggingface.co/{buckets|datasets}/owner/name or hf://{buckets|datasets}/owner/name.')
    if len(parts) != 3 or parts[0] not in ('buckets', 'datasets'):
        raise ValueError('Point to the bucket or dataset root, including buckets/ or datasets/.')
    if any(not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*', p) for p in parts[1:]):
        raise ValueError('Invalid source identifier.')
    return parts[0], '/'.join(parts[1:])


def inventory(source, api, revision=None):
    kind, identifier = parse_source(source)
    if kind == 'datasets':
        info = api.dataset_info(identifier, revision=revision or 'main')
        resolved_revision = info.sha
        if not isinstance(resolved_revision, str) or not re.fullmatch('[0-9a-f]{40}', resolved_revision):
            raise ValueError('HF did not return an immutable dataset revision.')
        entries = api.list_repo_tree(identifier, repo_type='dataset', revision=resolved_revision, recursive=True)
    else:
        if revision:
            raise ValueError('Buckets are mutable; do not claim a dataset commit pins a bucket.')
        resolved_revision = None
        entries = api.list_bucket_tree(identifier, recursive=True)
    files = []
    for entry in entries:
        size = getattr(entry, 'size', None)
        if size is None:
            continue  # folders
        path = entry.path
        if path.startswith('/') or '\\' in path or '..' in PurePosixPath(path).parts:
            raise ValueError('Unsafe remote file path.')
        if not isinstance(size, int) or size < 0:
            raise ValueError('Invalid remote file size.')
        files.append({'path': path, 'bytes': size})
    if not files or len({f['path'] for f in files}) != len(files):
        raise ValueError('Source is empty or contains duplicate paths.')
    files.sort(key=lambda row: row['path'])
    encoded = json.dumps(files, sort_keys=True, separators=(',', ':')).encode()
    return {'schema_version': 1, 'source_kind': kind, 'source_id': identifier,
            'revision': resolved_revision, 'file_count': len(files),
            'total_bytes': sum(f['bytes'] for f in files), 'files': files,
            'listing_sha256': hashlib.sha256(encoded).hexdigest(),
            'content_verified': False, 'training_ready': False,
            'next_step': 'Download and SHA-256 every selected file, inspect schema, record exclusions and split by source before training.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source')
    parser.add_argument('--revision')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    parse_source(args.source)
    from huggingface_hub import HfApi
    try:
        report = inventory(args.source, HfApi(), args.revision)
    except Exception as exc:
        raise SystemExit('Source inventory failed (' + type(exc).__name__ + '). Check source and local HF access; no training was submitted.') from None
    args.output.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive creation preserves earlier source evidence.
    with args.output.open('x', encoding='utf-8') as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
        handle.write('\n')
    print(json.dumps({k: report[k] for k in ('source_kind', 'file_count', 'total_bytes', 'training_ready')}))


if __name__ == '__main__':
    main()
