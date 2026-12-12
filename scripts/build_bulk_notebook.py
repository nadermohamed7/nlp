"""Build a Kaggle-only bulk-corpus notebook. Does not submit jobs or download corpus data."""
import argparse
import ast
import base64
import json
from pathlib import Path
import zlib

ROOT = Path(__file__).resolve().parents[1]


def compress(value):
    return base64.b64encode(zlib.compress(json.dumps(value, ensure_ascii=False).encode())).decode()


def build(stage, username='nadermohamed11'):
    if stage not in ('smoke', 'full'):
        raise ValueError('Use smoke or full.')
    folder = ROOT / 'kaggle' / ('bulk_smoke' if stage == 'smoke' else 'bulk_train')
    folder.mkdir(exist_ok=True)
    policy_inputs = {name: [json.loads(line) for line in (ROOT / 'data/sft' / (name + '.jsonl')).read_text(encoding='utf-8').splitlines() if line.strip()]
                     for name in ('train', 'val', 'test', 'test_oos')}
    policies = json.loads((ROOT / 'data/sft/policies_frozen.json').read_text(encoding='utf-8'))
    expected = json.loads((ROOT / 'reports/hf_bucket_inventory_20261211.json').read_text(encoding='utf-8'))
    startup = """import os,sys,subprocess
os.environ['CUDA_VISIBLE_DEVICES']='0'
os.environ['WANDB_DISABLED']='true'
os.environ['TOKENIZERS_PARALLELISM']='false'
import torch
if not torch.cuda.is_available():
    raise RuntimeError('Kaggle did not allocate a CUDA GPU. No training started.')
subprocess.run([sys.executable,'-m','pip','install','-q','--upgrade','unsloth','huggingface_hub==2.7.0','pyarrow'],check=True)
"""
    worker = (ROOT / 'kaggle/bucket_preflight_worker.py').read_text(encoding='utf-8') + '\nbucket_preflight_run=run\n'
    scoring = "scoring_namespace={'__name__':'bucket_scoring','__file__':'/kaggle/working/evaluate_sft.py'}\nexec(" + repr((ROOT / 'scripts/evaluate_sft.py').read_text(encoding='utf-8')) + ",scoring_namespace)\nscore_phrase=scoring_namespace['contains_phrase']\nscore_refusal=scoring_namespace['score_refusal']\n"
    bulk = (ROOT / 'kaggle/bulk_sft.py').read_text(encoding='utf-8')
    execute = ('import base64,zlib\nEXPECTED=' + repr(expected) +
               '\nPOLICY_INPUTS=json.loads(zlib.decompress(base64.b64decode(' + repr(compress(policy_inputs)) + ')))' +
               '\nPOLICIES=json.loads(zlib.decompress(base64.b64decode(' + repr(compress(policies)) + ')))' +
               '\nRESULT=run(EXPECTED,POLICY_INPUTS,POLICIES,stage=' + repr(stage) + ')\n' +
               "print({key: RESULT[key] for key in ('status','usable_examples','actual_train_examples','base_scores','adapted_scores','deployment_approved')})\n")
    notebook = {'nbformat': 4, 'nbformat_minor': 5, 'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'}}, 'cells': []}
    for code in (startup, worker, scoring, bulk, execute):
        ast.parse(code)
        notebook['cells'].append({'cell_type': 'code', 'execution_count': None, 'metadata': {}, 'outputs': [], 'source': code.splitlines(keepends=True)})
    title = 'HF bucket SFT smoke' if stage == 'smoke' else 'HF bucket grounded SFT'
    slug = title.lower().replace(' ', '-')
    filename = 'bulk_sft_' + stage + '.ipynb'
    (folder / filename).write_text(json.dumps(notebook, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    metadata = {'id': username + '/' + slug, 'title': title, 'code_file': filename, 'language': 'python', 'kernel_type': 'notebook',
                'is_private': True, 'enable_gpu': True, 'enable_internet': True, 'machine_shape': 'NvidiaTeslaT4',
                'dataset_sources': [], 'competition_sources': [], 'kernel_sources': [], 'model_sources': []}
    (folder / 'kernel-metadata.json').write_text(json.dumps(metadata, indent=2) + '\n', encoding='utf-8')
    return folder


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', choices=['smoke', 'full'], default='smoke')
    parser.add_argument('--username', default='nadermohamed11')
    args = parser.parse_args()
    print(build(args.stage, args.username))
