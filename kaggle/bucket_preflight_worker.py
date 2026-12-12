"""Run ONLY inside Kaggle. Download corpus there, report schema/provenance, never train."""
import collections
import csv
import hashlib
import json
from pathlib import Path


def describe_file(path):
    if path.suffix == '.parquet':
        import pyarrow.parquet as pq
        parquet = pq.ParquetFile(path)
        counters = {name: collections.Counter() for name in ('speaker', 'direction')}
        for row in parquet.read(columns=['dialectal_conversation']).to_pylist():
            for turn in row['dialectal_conversation'] or []:
                for name in counters:
                    counters[name][str(turn.get(name))] += 1
        return {'rows': parquet.metadata.num_rows, 'columns': parquet.schema_arrow.names,
                'turn_labels': {key: dict(value) for key, value in counters.items()},
                'schema': str(parquet.schema_arrow)}
    if path.suffix == '.csv':
        with path.open(encoding='utf-8-sig', newline='') as handle:
            reader = csv.DictReader(handle)
            return {'columns': reader.fieldnames, 'rows': sum(1 for _ in reader)}
    keys = collections.Counter()
    message_roles = collections.Counter()
    rows = 0
    structure = None
    answerable = collections.Counter()
    with path.open(encoding='utf-8-sig') as handle:
        for line in handle:
            if not line.strip():
                continue
            row = json.loads(line)
            if not isinstance(row, dict):
                raise ValueError('JSONL records must be objects.')
            keys.update(row.keys())
            if structure is None:
                structure = {key: type(value).__name__ for key, value in row.items()}
                chunks = row.get('chunks')
                if isinstance(chunks, list) and chunks and isinstance(chunks[0], dict):
                    structure['chunk_fields'] = {key: type(value).__name__ for key, value in chunks[0].items()}
            if 'answerable' in row:
                answerable[str(row['answerable'])] += 1
            rows += 1
            messages = row.get('messages', [])
            if isinstance(messages, list):
                message_roles.update(str(m.get('role')) for m in messages if isinstance(m, dict))
    return {'rows': rows, 'field_counts': dict(keys), 'message_role_counts': dict(message_roles),
            'structure': structure, 'answerable': dict(answerable)}


def run(expected, output_root='/kaggle/working'):
    if not Path('/kaggle').is_dir():
        raise RuntimeError('This worker may download corpus files only inside Kaggle.')
    from huggingface_hub import HfApi
    source_id = expected['source'].removeprefix('hf://buckets/')
    api = HfApi()

    def listing():
        return [item for item in api.list_bucket_tree(source_id, recursive=True) if getattr(item, 'size', None) is not None]

    def identity(items):
        return sorted((item.path, item.size, item.xet_hash) for item in items)

    wanted = sorted((item['path'], item['size'], item['xetHash']) for item in expected['files'])
    remote = listing()
    if identity(remote) != wanted:
        raise ValueError('Bucket changed since inventory; inspect the new listing before downloading.')
    root = Path(output_root)
    raw = root / 'bucket_raw'
    selected = []
    excluded = []
    for item in remote:
        relative = Path(item.path)
        if relative.is_absolute() or '..' in relative.parts or '\\' in item.path:
            raise ValueError('Unsafe remote path.')
        if relative.suffix.lower() not in ('.csv', '.parquet', '.jsonl'):
            excluded.append({'path': item.path, 'reason': 'not_a_training_record_file'})
            continue
        local = raw / relative
        local.parent.mkdir(parents=True, exist_ok=True)
        selected.append((item, local))
    api.download_bucket_files(source_id, selected, raise_on_missing_files=True)
    files = []
    for item, local in selected:
        if local.stat().st_size != item.size:
            raise ValueError('Downloaded size mismatch.')
        digest = hashlib.sha256()
        with local.open('rb') as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b''):
                digest.update(chunk)
        files.append({'path': item.path, 'bytes': item.size, 'xet_hash': item.xet_hash,
                      'sha256': digest.hexdigest(), **describe_file(local)})
    if identity(listing()) != wanted:
        raise ValueError('Bucket changed during inspection; results cannot authorize training.')
    report = {'source': expected['source'], 'download_location': 'Kaggle only',
              'files': files, 'excluded': excluded, 'training_started': False,
              'training_ready': False,
              'next_step': 'Review schema/objective, duplicates, official splits and domain mismatch before preparing examples.'}
    (root / 'bucket_preflight_report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'files_inspected': len(files), 'total_bytes': sum(f['bytes'] for f in files),
                      'record_counts_by_file': {f['path']: f['rows'] for f in files}, 'training_started': False}))
    return report
