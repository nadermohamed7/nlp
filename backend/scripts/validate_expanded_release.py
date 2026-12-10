"""Mechanical corpus, provenance, split, coverage and artifact preservation checks."""
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from backend.rag.ingestion import load_corpus
from backend.rag.facts import load_catalog, ensure_complete
from backend.rag.normalization import normalize


def validate(evaluation_dir=None):
    d=ROOT/'backend/data/releases/expanded_v1'
    evaluation_dir = Path(evaluation_dir) if evaluation_dir else d/'acceptance_v3'
    spec=json.loads((d/'demo_company.json').read_bytes())
    corpus=load_corpus(d/'talabat_kb.json'); catalog=load_catalog(d/'talabat_kb.json',corpus); ensure_complete(catalog,corpus)
    original=json.loads((ROOT/'backend/data/demo_company.json').read_bytes())
    assert len(corpus.passages)==60 and not corpus.excluded
    assert {f['id'] for f in original['facts']} <= {f.id for f in catalog.facts}
    assert spec['rules']==original['rules']
    inventory=json.loads((d/'inventory.json').read_bytes())
    assert len(inventory['categories'])==12 and set(inventory['categories'].values())=={5}
    assert {p.id for p in corpus.passages}=={f'demo-kb-{n:03}' for n in range(1,61)}
    for f in catalog.facts:
        assert all(f.render(l) for l in ('ar-EG','ar-MSA','en'))
    duplicate_facts={}
    for language in ('ar-EG','ar-MSA','en'):
        texts={}
        for f in catalog.facts:
            key=normalize(f.render(language))
            assert key not in texts, (language,f.id,texts.get(key))
            texts[key]=f.id
        duplicate_facts[language]=0
    # Exact literal fragments cover every authored new policy clause.
    for p in corpus.passages[10:]:
        fragments=' '.join(fragment for f in catalog.by_policy(p.id) for fragment in f.evidence_fragments)
        assert fragments==p.text
    sets={s:json.loads((evaluation_dir/(s+'.json')).read_bytes()) for s in ('development','holdout')}
    assert len(sets['development']['items'])==458 and len(sets['holdout']['items'])==196
    groups=[{r['group_id'] for r in sets[s]['items']} for s in ('development','holdout')]
    assert not groups[0]&groups[1]
    questions=set(); covered=set(); allfacts={f.id for f in catalog.facts}
    ids=set()
    for data in sets.values():
        assert data['corpus_fingerprint']==corpus.fingerprint
        for row in data['items']:
            assert row['id'] not in ids; ids.add(row['id'])
            key=normalize(row['question'])
            # Elliptical questions may repeat only with different validated antecedents.
            key=(key,json.dumps(row.get('context'),sort_keys=True))
            assert key not in questions, row['id']; questions.add(key)
            for field in ('required_fact_ids','allowed_fact_ids','forbidden_fact_ids'):
                assert set(row[field])<=allfacts
            assert set(row['required_fact_ids'])<=set(row['allowed_fact_ids'])
            assert not set(row['allowed_fact_ids'])&set(row['forbidden_fact_ids'])
            covered.update(row['required_fact_ids'])
    assert covered==allfacts, allfacts-covered
    manifest=json.loads((evaluation_dir/'split_manifest.json').read_bytes())
    for split in sets:
        assert manifest['files'][split]['sha256']==hashlib.sha256((evaluation_dir/(split+'.json')).read_bytes()).hexdigest()
    dialogues=[]
    for split in sets:
        for line in (evaluation_dir/f'dialogues_{split}.jsonl').read_text(encoding='utf-8').splitlines():
            row=json.loads(line); dialogues.append(row)
            assert row['group_id'] in manifest['files'][split]['groups']
            assert set(row['fact_ids'])<=allfacts
            roles=[m['role'] for m in row['messages']]
            assert roles[0]=='system' and 2<=roles.count('user')<=4
            assert roles[1:]==['user','assistant']*roles.count('user')
    assert len(dialogues)==60
    baseline=json.loads((ROOT/'backend/reports/expanded_v1/baseline.json').read_bytes())
    original_hashes={p:h for p,h in baseline['hashes'].items() if p.startswith('backend\\data\\')}
    for path,digest in original_hashes.items():
        assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==digest, path
    return {'policies':60,'facts':len(catalog.facts),'renderings':len(catalog.facts)*3,'policy_counts_by_category':inventory['categories'],
        'development':458,'holdout':196,'covered_facts':len(covered),'orphan_facts':0,'orphan_evaluation_references':0,
        'duplicate_fact_text':duplicate_facts,'duplicate_question_with_same_context':0,'cross_split_scenario_groups':0,
        'original_data_hashes_preserved':len(original_hashes),'new_policy_literal_clause_coverage':'100/100',
        'numeric_check':'Existing token checks plus ledger review; token equality alone is not semantic proof.',
        'linguistic_review':'Implementing agent reviewed 50 EG/MSA/en rule pairs. Natural Egyptian forms checked; no independent human review.',
        'semantic_review':'Original constants unchanged. Voucher discount basis and nonstacking rule are invented. All safety claims are limitations, never guarantees. Conditions reviewed against original 32 facts.',
        'known_limitations':'Synthetic authored questions include systematic scaffolding. This is not external or real-world accuracy; elliptical strings repeat across distinct contexts.'}


if __name__=='__main__':
    result=validate()
    path=Path(sys.argv[1]) if len(sys.argv)>1 else None
    if path:
        with path.open('x',encoding='utf-8') as f: json.dump(result,f,ensure_ascii=False,indent=2)
    print(json.dumps(result,ensure_ascii=False))
