"""Draw five random records per split after successful validation."""
import argparse
import hashlib
import json
from pathlib import Path
import random
import secrets

DATA = Path(__file__).resolve().parents[1]
SPLITS = ('train', 'val', 'test', 'test_oos')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, default=None, help='Optional seed for reproducing a previous draw')
    args = parser.parse_args()
    report = json.loads((DATA / 'validation_report.json').read_text(encoding='utf-8'))
    if report['errors']:
        raise ValueError('Validation must pass before drawing review samples.')
    seed = args.seed if args.seed is not None else secrets.randbits(64)
    rng = random.Random(seed)
    samples, index = [], []
    for split in SPLITS:
        path = DATA / f'{split}.jsonl'
        if hashlib.sha256(path.read_bytes().replace(b'\r\n', b'\n')).hexdigest() != report.get('file_sha256', {}).get(path.name):
            raise ValueError(f'{path.name} changed since validation; validate before drawing a sample.')
        rows = path.read_text(encoding='utf-8').splitlines()
        if len(rows) < 5:
            raise ValueError(f'{split} has fewer than five records')
        for i in sorted(rng.sample(range(len(rows)), 5)):
            row = json.loads(rows[i])
            samples.append(row)
            index.append({'review_line': len(samples), 'source_file': f'{split}.jsonl',
                          'source_line': i + 1, 'type': row['meta']['type'], 'seed': seed})
    (DATA / 'review_20.jsonl').write_text(
        ''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in samples), encoding='utf-8')
    (DATA / 'review_20_index.json').write_text(
        json.dumps(index, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('Saved 20 random records, five per split; seed:', seed)


if __name__ == '__main__':
    main()
