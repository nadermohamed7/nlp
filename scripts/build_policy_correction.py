"""Package a continuation of the verified HF-trained adapter; never download corpus data."""
import argparse
import ast
import base64
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import zlib

ROOT = Path(__file__).resolve().parents[1]


def build(stage='pilot'):
    if stage not in ('pilot', 'full'):
        raise ValueError('Use pilot or full.')
    sys.path.insert(0, str(ROOT))
    from backend.rag.ingestion import load_corpus
    from backend.rag.facts import load_catalog
    from backend.rag.presentation import render_fact
    path = ROOT / 'data/sft/policies_frozen.json'
    policies = json.loads(path.read_text(encoding='utf-8'))
    # Use exactly the reviewed localized renderings the application can display.
    kb = ROOT / 'backend/data/releases/expanded_v1/talabat_kb.json'
    catalog = load_catalog(kb, load_corpus(kb))
    facts = [{'id': fact.id, 'policy_id': fact.policy_id,
              'renderings': {lang: render_fact(fact, lang) for lang in ('ar-EG', 'ar-MSA', 'en')}} for fact in catalog.facts]
    inputs = {split: [json.loads(line) for line in (ROOT / 'data/sft' / (split + '.jsonl')).read_text(encoding='utf-8').splitlines() if line.strip()]
              for split in ('train', 'val', 'test', 'test_oos')}
    parent_report = json.loads((ROOT / 'reports/bulk_full_policy_review_v2/full_policy_review.json').read_text(encoding='utf-8'))
    expected_adapter = parent_report['adapter']['sha256']
    if expected_adapter != '7f50c9f3f7d4cacc4e198a024d717d91a29e61efedf0bf4b7909cb7f0269d370':
        raise ValueError('Unexpected parent adapter; verify the completed full run first.')
    payload = {'inputs': inputs, 'facts': facts, 'policies': policies}
    compressed = base64.b64encode(zlib.compress(json.dumps(payload, ensure_ascii=False).encode())).decode()
    original = json.loads((ROOT / 'kaggle/bulk_train/bulk_sft_full.ipynb').read_text(encoding='utf-8'))
    notebook = {**original, 'cells': original['cells'][:4]}
    continuation = (ROOT / 'kaggle/policy_correction.py').read_text(encoding='utf-8')
    execute = ('import base64,zlib\nPAYLOAD=json.loads(zlib.decompress(base64.b64decode(' + repr(compressed) + ')))\n' +
               "POLICIES_JSON=json.dumps(PAYLOAD['policies'],ensure_ascii=False)\n" +
               'RESULT=run_correction(' + repr(expected_adapter) + ",PAYLOAD['inputs'],PAYLOAD['facts'],stage=" + repr(stage) + ')\n' +
               "print({key:RESULT.get(key) for key in ('status','training_counts','training_metrics','before_policy','after_policy','deployment_approved')})\n")
    for code in (continuation, execute):
        ast.parse(code)
        notebook['cells'].append({'cell_type': 'code', 'execution_count': None, 'metadata': {}, 'outputs': [], 'source': code.splitlines(keepends=True)})
    folder = ROOT / 'kaggle' / ('policy_correction_pilot' if stage == 'pilot' else 'policy_correction_full')
    folder.mkdir(exist_ok=True)
    filename = 'policy_correction.ipynb'
    (folder / filename).write_text(json.dumps(notebook, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    title = 'HF bucket policy correction pilot' if stage == 'pilot' else 'HF bucket policy correction'
    metadata = {'id': 'nadermohamed11/' + title.lower().replace(' ', '-'), 'title': title,
                'code_file': filename, 'language': 'python', 'kernel_type': 'notebook', 'is_private': True,
                'enable_gpu': True, 'enable_internet': True, 'machine_shape': 'NvidiaTeslaT4',
                'dataset_sources': [], 'competition_sources': [],
                'kernel_sources': ['nadermohamed11/hf-bucket-grounded-sft/1'], 'model_sources': []}
    (folder / 'kernel-metadata.json').write_text(json.dumps(metadata, indent=2) + '\n')
    return folder


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', choices=['pilot', 'full'], default='pilot')
    print(build(parser.parse_args().stage))
