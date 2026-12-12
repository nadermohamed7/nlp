"""Submit/inspect the HF bucket pipeline; collect metadata only, never corpus files."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
OWNER = 'nadermohamed11'
SLUGS = {'smoke': 'hf-bucket-sft-smoke', 'full': 'hf-bucket-grounded-sft'}


def check_smoke(report):
    if report.get('stage') != 'smoke' or report.get('status') != 'predictions_saved':
        raise ValueError('Full training requires a completed smoke report, including adapted predictions.')
    loss = report.get('training_metrics', {}).get('train_loss')
    if not isinstance(loss, (int, float)) or not math.isfinite(loss):
        raise ValueError('Smoke training did not record a finite loss.')
    if report.get('actual_train_examples', 0) < 32 or not report.get('adapted_scores'):
        raise ValueError('Smoke training/evaluation did not exercise the intended pipeline.')
    expected = json.loads((ROOT / 'reports/hf_bucket_inventory_20261211.json').read_text(encoding='utf-8'))
    actual = sorted((f['path'], f['bytes'], f['xet_hash']) for f in report.get('source_files', []))
    wanted = sorted((f['path'], f['size'], f['xetHash']) for f in expected['files'] if Path(f['path']).suffix in ('.csv', '.jsonl', '.parquet'))
    if report.get('source') != expected['source'] or actual != wanted:
        raise ValueError('Smoke source provenance differs from the inventoried HF corpus.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation', choices=['status', 'submit', 'collect'])
    parser.add_argument('--stage', choices=['smoke', 'full'], default='smoke')
    parser.add_argument('--version', type=int, default=1)
    parser.add_argument('--smoke-report', type=Path)
    args = parser.parse_args()
    if args.version < 1:
        raise ValueError('A positive explicit version is required.')
    if args.operation == 'submit' and args.stage == 'full':
        if not args.smoke_report:
            raise ValueError('Supply --smoke-report before full training.')
        check_smoke(json.loads(args.smoke_report.read_text(encoding='utf-8')))
    token_file = Path.home() / '.kaggle/access_token'
    if not os.environ.get('KAGGLE_API_TOKEN') and token_file.is_file():
        os.environ['KAGGLE_API_TOKEN'] = token_file.read_text(encoding='utf-8').strip()
    os.environ.setdefault('KAGGLE_USERNAME', OWNER)
    import kaggle
    api = kaggle.api
    ref = OWNER + '/' + SLUGS[args.stage]
    versioned = ref + '/' + str(args.version)
    if args.operation == 'status':
        print(api.kernels_status(versioned))
    elif args.operation == 'collect':
        state = api.kernels_status(versioned)
        if str(state.status).split('.')[-1].upper() != 'COMPLETE':
            raise ValueError('Only collect a completed version. Inspect failure logs separately if it failed.')
        destination = ROOT / 'reports' / ('bulk_' + args.stage + '_v' + str(args.version))
        # The regex excludes all raw records, predictions, weights and checkpoints.
        pattern = '^bulk_' + ('smoke' if args.stage == 'smoke' else 'model') + '/run_metadata.json$'
        api.kernels_output(versioned, path=str(destination), file_pattern=pattern)
        print(destination)
    else:
        # A known existing kernel is never blindly resubmitted; status/log review is required.
        existing = api.kernels_list(mine=True, page_size=100)
        if any(getattr(item, 'ref', '') == ref for item in existing):
            raise ValueError('Kernel already exists; inspect its versions and logs before an explicit reviewed retry.')
        from build_bulk_notebook import build
        folder = build(args.stage, OWNER)
        result = api.kernels_push(str(folder))
        if result.error:
            raise RuntimeError('Kaggle rejected the submission.')
        print(json.dumps({'url': result.url, 'version': result.versionNumber}))


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        # Raw HTTP exceptions may contain temporary signed URLs. Emit fixed diagnostics.
        print(type(exc).__name__ + ': bulk operation failed; inspect configuration/status without publishing another run.')
        raise SystemExit(1) from None
