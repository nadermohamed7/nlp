"""Standalone helpers embedded in the notebook; safe to import for CPU-only tests."""
import hashlib
import json
from pathlib import Path

INPUT_FILES = ('train.jsonl', 'val.jsonl', 'test.jsonl', 'test_oos.jsonl', 'system_prompt.txt')


def find_q4_ggufs(output_dir):
    """Find quantized exports even when Unsloth changes its output subfolder."""
    return sorted(p for p in Path(output_dir).rglob('*.gguf') if 'q4_k_m' in p.name.casefold())


def input_hash(path):
    # Only normalize checkout line endings. All other byte changes are detected.
    return hashlib.sha256(Path(path).read_bytes().replace(b'\r\n', b'\n')).hexdigest()


def verify_inputs(folder, expected):
    if set(expected) != set(INPUT_FILES):
        raise ValueError('Repackage the notebook: trusted expected input hashes are missing.')
    hashes = {name: input_hash(Path(folder) / name) for name in INPUT_FILES}
    if hashes != expected:
        raise ValueError('Input hashes differ from the validated Git revision. Refusing training.')
    manifest = Path(folder) / 'manifest.json'
    if manifest.is_file():
        recorded = json.loads(manifest.read_text(encoding='utf-8'))
        if recorded.get('file_sha256') != expected:
            raise ValueError('Input manifest differs from the packaged notebook.')
    return hashes


def notebook_hf_token():
    try:
        from kaggle_secrets import UserSecretsClient
        return UserSecretsClient().get_secret('HF_TOKEN')
    except Exception:
        print('HF_TOKEN unavailable to this notebook; attached Kaggle inputs will be used.')
        return None


def resolve_inputs(config, token, input_root='/kaggle/input', cache_root='/kaggle/working/hf_data'):
    expected = config.get('expected_sha256', {})
    hf_repo = config.get('hf_dataset_repo')
    legacy = config.get('allow_legacy_kaggle_fallback', False)
    if not hf_repo and not legacy:
        raise ValueError('Configure the Hugging Face source before training; legacy Kaggle fallback is disabled.')
    if hf_repo:
        revision = config.get('hf_dataset_revision', '')
        if not isinstance(revision, str) or len(revision) != 40 or any(c not in '0123456789abcdef' for c in revision):
            raise ValueError('Pin hf_dataset_revision to an immutable 40-character commit SHA.')
        if not token:
            raise RuntimeError('HF_TOKEN unavailable; refusing to substitute Kaggle inputs.')
        try:
            from huggingface_hub import snapshot_download
            folder = Path(snapshot_download(
                repo_id=config['hf_dataset_repo'], repo_type='dataset',
                revision=config['hf_dataset_revision'], token=token,
                local_dir=cache_root, allow_patterns=[*INPUT_FILES, 'manifest.json'],
            ))
            hashes = verify_inputs(folder, expected)
            print('Loaded verified Hugging Face inputs at the pinned revision.')
            return folder, hashes, 'huggingface'
        except Exception as exc:
            # Suppress chained HTTP errors: they may contain credentials.
            raise RuntimeError('Hugging Face inputs unavailable or invalid (' + type(exc).__name__ + '); training stopped without fallback.') from None
    candidates = [p.parent for p in Path(input_root).rglob('train.jsonl')
                  if 'kareem-data' in p.parts]
    if len(candidates) != 1:
        raise RuntimeError('Attach exactly one private kareem-data dataset with the five SFT inputs.')
    folder = candidates[0]
    hashes = verify_inputs(folder, expected)
    print('Loaded verified attached Kaggle inputs.')
    return folder, hashes, 'kaggle'


def upload_results(config, token, output_dir):
    repo = config.get('hf_model_repo')
    if not repo or not token:
        print('HF model upload skipped; keep the Kaggle output files.')
        return False
    try:
        from huggingface_hub import HfApi
        api = HfApi(token=token)
        api.create_repo(repo, repo_type='model', private=True, exist_ok=True)
        if not api.repo_info(repo, repo_type='model').private:
            raise ValueError('Existing model repo is public; refusing upload.')
        api.upload_folder(repo_id=repo, repo_type='model', folder_path=str(output_dir),
                          allow_patterns=['lora_adapter/*', 'gguf*/*[qQ]4_[kK]_[mM]*.gguf', '*_predictions.jsonl',
                                          'run_metadata.json', 'system_prompt.txt'],
                          commit_message='Policy QLoRA run artifacts')
        print('Results uploaded to the configured private HF model repository.')
        return True
    except Exception as exc:
        print('Optional HF model upload failed (' + type(exc).__name__ + '); Kaggle outputs remain saved.')
        return False
