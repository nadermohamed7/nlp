"""Control the existing correction stages; never collect HF raw data/predictions."""
import argparse
import json
import math
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_PARENT = '7f50c9f3f7d4cacc4e198a024d717d91a29e61efedf0bf4b7909cb7f0269d370'


def validate_pilot(report):
    if report.get('stage') != 'policy_correction_pilot' or report.get('status') != 'predictions_saved':
        raise ValueError('A completed correction pilot is required before full correction.')
    if report.get('parent_adapter_sha256') != EXPECTED_PARENT:
        raise ValueError('Pilot used a different parent adapter.')
    loss = report.get('training_metrics', {}).get('train_loss')
    if not isinstance(loss, (int, float)) or not math.isfinite(loss):
        raise ValueError('Pilot training loss is missing/non-finite.')
    if report.get('trainable_parameters', 0) <= 0 or not report.get('after_policy'):
        raise ValueError('Pilot did not verify trainable adapter and post-training generation.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation', choices=['status', 'collect', 'submit'])
    parser.add_argument('--stage', choices=['pilot', 'full'], default='pilot')
    parser.add_argument('--version', type=int, default=1)
    parser.add_argument('--pilot-report', type=Path)
    args = parser.parse_args()
    if args.version < 1:
        raise ValueError('Specify a positive version.')
    if args.operation == 'submit' and args.stage == 'full':
        if not args.pilot_report:
            raise ValueError('Supply the completed --pilot-report before full correction.')
        validate_pilot(json.loads(args.pilot_report.read_text(encoding='utf-8')))
    token = Path.home() / '.kaggle/access_token'
    if not os.environ.get('KAGGLE_API_TOKEN') and token.is_file():
        os.environ['KAGGLE_API_TOKEN'] = token.read_text(encoding='utf-8').strip()
    os.environ.setdefault('KAGGLE_USERNAME', 'nadermohamed11')
    import kaggle
    ref = 'nadermohamed11/hf-bucket-policy-correction' + ('-pilot' if args.stage == 'pilot' else '')
    versioned = ref + '/' + str(args.version)
    if args.operation == 'status':
        print(kaggle.api.kernels_status(versioned))
    elif args.operation == 'collect':
        state = kaggle.api.kernels_status(versioned)
        if str(state.status).split('.')[-1] != 'COMPLETE':
            raise ValueError('Collect only a completed explicit version.')
        folder = 'correction_pilot' if args.stage == 'pilot' else 'policy_corrected_model'
        # Policy-only records were already local before training. HF replay and
        # held-out corpus predictions/records/weights are deliberately excluded.
        pattern = '^' + folder + '/(?:run_metadata.json|before_policy_predictions.jsonl|after_policy_predictions.jsonl)$'
        destination = ROOT / 'reports' / ('policy_correction_' + args.stage + '_v' + str(args.version))
        print(kaggle.api.kernels_output(versioned, path=str(destination), file_pattern=pattern))
    else:
        if any(item.ref == ref for item in kaggle.api.kernels_list(mine=True, page_size=100)):
            raise ValueError('Existing correction kernel: inspect versions/logs instead of duplicating it.')
        from build_policy_correction import build
        result = kaggle.api.kernels_push(str(build(args.stage)))
        if result.error:
            raise RuntimeError('Kaggle rejected the submission.')
        print(json.dumps({'url': result.url, 'version': result.versionNumber}))


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        from run_kaggle import redact
        print(redact(type(exc).__name__ + ': ' + str(exc))[:1500])
        raise SystemExit(1) from None
