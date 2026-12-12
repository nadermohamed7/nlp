"""Publish private SFT inputs, run Kaggle, collect outputs and score them. No local training."""
import argparse
import csv
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'kaggle'))
from prepare_kaggle import DATA_FILES, atomic_json, prepare  # noqa: E402
from notebook_support import find_q4_ggufs  # noqa: E402

OUT = ROOT / 'kaggle/out'
SMALL_OUTPUT_PATTERN = r'(?:^|/)(?:test(?:_oos)?_predictions\.jsonl|run_metadata\.json|system_prompt\.txt)$'
MODEL_OUTPUT_PATTERN = r'(?i)(?:.*q4_k_m[^/]*\.gguf$|(?:^|/)lora_adapter/)'


def redact(text):
    for key in ('KAGGLE_KEY', 'KAGGLE_API_TOKEN', 'HF_TOKEN'):
        value = os.environ.get(key)
        if value:
            text = text.replace(value, '[REDACTED]')
    username = os.environ.get('KAGGLE_USERNAME')
    if username:
        # Avoid corrupting status words when a short username occurs inside one.
        pattern = r'(?<![A-Za-z0-9_-])' + re.escape(username) + r'(?![A-Za-z0-9_-])'
        text = re.sub(pattern, '[REDACTED]', text, flags=re.I)
    token_path = Path.home() / '.kaggle/access_token'
    if token_path.is_file():
        value = token_path.read_text(encoding='utf-8').strip()
        if value:
            text = text.replace(value, '[REDACTED]')
    text = re.sub(r'hf_[A-Za-z0-9]+|KGAT_[A-Za-z0-9_-]+', '[REDACTED]', text)
    # Artifact download failures can include temporary signed storage URLs.
    text = re.sub(r"(https?://[^\s?'\"<>]+)\?[^\s'\"<>]+", r'\1?[REDACTED]', text)
    return text


def command(args, *, check=True, timeout=600):
    environment = os.environ.copy()
    environment['PYTHONIOENCODING'] = 'utf-8'
    result = subprocess.run(args, cwd=ROOT, capture_output=True, text=True,
                            encoding='utf-8', errors='replace', timeout=timeout, env=environment)
    output = redact(result.stdout + result.stderr)
    if check and result.returncode:
        raise RuntimeError(f'{args[0]} {args[1]} failed ({result.returncode}): {output[-6000:]}')
    return result.returncode, output


def kaggle(*args, **kwargs):
    # Kaggle has no __main__. Use the CLI entry point from this interpreter,
    # avoiding an older executable elsewhere on PATH.
    code, output = command([sys.executable, '-c', 'from kaggle.cli import main; main()', *args], **kwargs)
    # Sanitize both subprocess output and command arguments: refs can contain
    # the Kaggle username even when the CLI itself prints nothing sensitive.
    output = redact(output)
    safe_command = redact('kaggle ' + ' '.join(args))
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / 'orchestration.log').open('a', encoding='utf-8') as handle:
        handle.write(safe_command + '\n' + output + '\n')
    # Some CLI mutations report API failures while returning exit status zero.
    if kwargs.get('check', True) and re.search(
            r'(?im)^.*(?:dataset (?:creation|version creation) error|kernel push error|'
            r'kernel push failed|invalid dataset sources|error:)', output):
        raise RuntimeError('Kaggle rejected the operation: ' + output[-4000:])
    return code, output


def authenticated():
    variables = ('KAGGLE_USERNAME', 'KAGGLE_KEY', 'KAGGLE_API_TOKEN', 'HF_TOKEN')
    for name in variables:
        print(f'{name}: {"set" if os.environ.get(name) else "not set"}')
    token_file = Path.home() / '.kaggle/access_token'
    print('Kaggle access_token file: ' + ('set' if token_file.is_file() else 'not set'))
    if not (os.environ.get('KAGGLE_API_TOKEN') or os.environ.get('KAGGLE_KEY') or token_file.is_file()):
        raise ValueError('Set KAGGLE_API_TOKEN or legacy KAGGLE_KEY in runner secrets. No training was submitted.')
    if not os.environ.get('KAGGLE_USERNAME'):
        import kaggle as client
        username = client.api.get_config_value('username')
        if not username:
            raise ValueError('Set KAGGLE_USERNAME for dataset/kernel ownership.')
        os.environ['KAGGLE_USERNAME'] = username
    # Both credential formats are read by the CLI from the environment. No
    # kaggle.json is necessary, so credentials are never written to disk.


def publish_hf():
    token = os.environ.get('HF_TOKEN')
    if not token:
        print('HF upload skipped: HF_TOKEN unavailable; attached Kaggle data remains usable.')
        return {}
    from huggingface_hub import HfApi
    api = HfApi(token=token)
    user = api.whoami()['name']
    repo = os.environ.get('HF_DATASET_REPO') or f'{user}/kareem-sft'
    api.create_repo(repo, repo_type='dataset', private=True, exist_ok=True)
    if not api.repo_info(repo, repo_type='dataset').private:
        raise ValueError('Existing HF dataset is public; refusing to upload policy data.')
    commit = api.upload_folder(repo_id=repo, repo_type='dataset',
                               folder_path=str(ROOT / 'kaggle/dataset'),
                               allow_patterns=[*DATA_FILES, 'manifest.json'],
                               commit_message='Validated policy SFT inputs')
    model_repo = os.environ.get('HF_MODEL_REPO') or f'{user}/kareem-ft-qwen3b'
    # Only identifiers and a pinned revision, never credentials.
    return {'hf_dataset_repo': repo, 'hf_dataset_revision': commit.oid,
            'hf_model_repo': model_repo}


def publish_dataset(username, slug='kareem-data', folder=None):
    ref = f'{username}/{slug}'
    folder = Path(folder) if folder else ROOT / 'kaggle/dataset'
    with tempfile.TemporaryDirectory() as directory:
        code, output = kaggle('datasets', 'metadata', ref, '-p', directory, check=False)
        if code == 0:
            meta = json.loads((Path(directory) / 'dataset-metadata.json').read_text(encoding='utf-8'))
            meta = meta.get('info') or meta
            if meta.get('isPrivate') is not True:
                raise ValueError('Existing Kaggle dataset is not confirmed private; refusing to upload.')
            kaggle('datasets', 'version', '-p', str(folder), '-m', 'Validated model inputs', '--keep-tabular')
        elif re.search(r'\b404\b|not found', output, re.I):
            kaggle('datasets', 'create', '-p', str(folder), '--keep-tabular')
        elif re.search(r'\b403\b', output):
            # Kaggle can return 403 for a nonexistent private slug. Confirm
            # absence through the authenticated owner's listing before create.
            _, owned = kaggle('datasets', 'list', '--mine', '--search', slug, '--csv')
            rows = [] if owned.strip() == 'No datasets found' else list(csv.DictReader(io.StringIO(owned)))
            # CLI output is redacted before it is returned or logged.
            if any(row.get('ref') == redact(ref) for row in rows):
                raise RuntimeError('Existing dataset metadata is inaccessible; refusing an unverified update.')
            if owned.strip() != 'No datasets found' and (not rows or 'ref' not in rows[0]):
                raise RuntimeError('Could not establish dataset absence from the owner listing: ' + owned[-1000:])
            kaggle('datasets', 'create', '-p', str(folder), '--keep-tabular')
        else:
            raise RuntimeError('Cannot inspect Kaggle dataset (auth/network error): ' + output[-4000:])
    deadline = time.monotonic() + 600
    while time.monotonic() < deadline:
        code, output = kaggle('datasets', 'status', ref, check=False)
        if code and re.search(r'\b(?:403|404)\b', output):
            # A just-created private dataset can become visible before its
            # processing-status endpoint is ready. Never create it a second time.
            time.sleep(15)
            continue
        if code:
            raise RuntimeError('Cannot inspect dataset processing status: ' + output[-2000:])
        status = output.casefold()
        if re.search(r'\bready\b', status):
            return
        if re.search(r'\berror\b|\bfailed\b', status):
            raise RuntimeError('Kaggle dataset processing failed: ' + output)
        time.sleep(30)
    raise TimeoutError('Kaggle dataset was not ready after ten minutes; no kernel submitted.')


def wait_kernel(ref, minutes):
    deadline = time.monotonic() + minutes * 60
    previous = None
    while time.monotonic() < deadline:
        _, output = kaggle('kernels', 'status', ref)
        if output != previous:
            print(output.strip(), flush=True)
            previous = output
        if re.search(r'\bcomplete(?:d)?\b', output, re.I):
            return
        if re.search(r'\berror\b|\bfailed\b|\bcancelled\b|\bcanceled\b', output, re.I):
            raise RuntimeError('Kaggle run failed; inspect downloaded logs. Do not blindly resubmit.')
        time.sleep(30)
    raise TimeoutError('Polling limit reached. The Kaggle run may still be running; use --collect-only later.')


def collect(ref):
    OUT.mkdir(parents=True, exist_ok=True)
    # Score small outputs first; never download redundant merged FP16 weights
    # or the intermediate F16 GGUF (roughly 12 GB for this 3B model).
    kaggle('kernels', 'output', ref, '-p', str(OUT), '--file-pattern', SMALL_OUTPUT_PATTERN, timeout=600)
    hits = list(OUT.rglob('test_predictions.jsonl'))
    if len(hits) != 1:
        raise ValueError('Expected exactly one test_predictions.jsonl in this run output; inspect logs.')
    pred = hits[0].parent
    if not (pred / 'test_oos_predictions.jsonl').is_file():
        raise FileNotFoundError('Missing test_oos_predictions.jsonl; the run is incomplete.')
    command([sys.executable, 'scripts/evaluate_sft.py', '--pred-dir', str(pred),
             '--run-metadata', str(pred / 'run_metadata.json'),
             '--kernel-url', redact('https://www.kaggle.com/code/' + '/'.join(ref.split('/')[:2]))])
    import shutil
    for name in ('test_predictions.jsonl', 'test_oos_predictions.jsonl'):
        shutil.copyfile(pred / name, ROOT / 'reports/sft' / name)
    kaggle('kernels', 'output', ref, '-p', str(OUT), '--file-pattern', MODEL_OUTPUT_PATTERN, timeout=1800)
    ggufs = find_q4_ggufs(OUT)
    if not ggufs:
        raise RuntimeError('Predictions scored, but q4_k_m GGUF is missing. Check export logs; adapter may be recoverable.')
    for gguf in ggufs:
        with gguf.open('rb') as handle:
            if handle.read(4) != b'GGUF':
                raise ValueError('Downloaded model has an invalid GGUF header.')
    print('Outputs downloaded and scored. See reports/sft/eval.md.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--collect-only', action='store_true', help='Collect latest run without launching training.')
    parser.add_argument('--kernel-ref', help='Explicit owner/slug/version for collecting one completed run.')
    parser.add_argument('--wait-minutes', type=int, default=90)
    parser.add_argument('--legacy-policy-training', action='store_true',
                        help='Explicitly run the historical 1070-example policy experiment; NOT the bulk HF corpus.')
    args = parser.parse_args()
    if not args.collect_only and not args.legacy_policy_training:
        raise ValueError('Bulk Hugging Face training is not configured. Inventory the actual source with scripts/inspect_hf_source.py, then prepare and validate its schema before submitting. No training was submitted.')
    authenticated()
    ref = args.kernel_ref or os.environ['KAGGLE_USERNAME'] + '/policy-sft-qlora'
    if args.kernel_ref and (not args.collect_only or not re.fullmatch(r'[A-Za-z0-9_-]+/[A-Za-z0-9_-]+/\d+', ref)):
        raise ValueError('--kernel-ref requires --collect-only and an owner/slug/version reference.')
    print(redact('Kernel URL: https://www.kaggle.com/code/' + ref))
    if args.collect_only:
        collect(ref)
        return
    # Discard stale account configuration; never reuse another user's HF repo.
    atomic_json(ROOT / 'kaggle/run_config.json', {})
    prepare()
    hf_config = publish_hf()
    hf_config['allow_legacy_kaggle_fallback'] = not bool(hf_config.get('hf_dataset_repo'))
    atomic_json(ROOT / 'kaggle/run_config.json', hf_config)
    prepare()
    publish_dataset(os.environ['KAGGLE_USERNAME'])
    kaggle('kernels', 'push', '-p', str(ROOT / 'kaggle/kernel'))
    try:
        wait_kernel(ref, args.wait_minutes)
    except Exception:
        # Preserve partial output/logs for diagnosis without masking the cause.
        try:
            kaggle('kernels', 'output', ref, '-p', str(OUT), timeout=600)
        except Exception as exc:
            print('Partial output download unavailable: ' + redact(str(exc))[:1500])
        raise
    collect(ref)


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print(redact(f'{type(exc).__name__}: {exc}'), file=sys.stderr)
        sys.exit(1)
