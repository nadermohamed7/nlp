"""Assemble manually authored five-policy batches; no model/network dependencies."""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'data/sft'
SOURCE = ROOT / 'backend/data/releases/expanded_v1/talabat_kb.json'
OUT.mkdir(parents=True, exist_ok=True)
frozen = OUT / 'policies_frozen.json'
if not frozen.exists():
    with frozen.open('xb') as f:
        f.write(SOURCE.read_bytes())
assert frozen.read_bytes() == SOURCE.read_bytes(), 'Frozen source differs; never overwrite it.'
kb = json.loads(frozen.read_text(encoding='utf-8'))
company = kb['company_name']
pro = re.sub(r'\s*\(demo\)', '', kb['localization']['pro_display']['en'], flags=re.I)
pro = re.sub('[\u2066-\u2069]', '', pro).strip()
SYSTEM = (f'أنت مساعد دعم متعاون لشركة {company}.\n'
          'أجب فقط عن سياسات الشركة وبنفس لغة المستخدم، وقل إن المعلومات غير متاحة إذا لم تكن متأكداً.\n'
          'لا تخترع أرقاماً أو شروطاً، ولا تدّعِ الوصول للطلبات أو تنفيذ إجراءات.')
(OUT / 'system_prompt.txt').write_text(SYSTEM, encoding='utf-8')

def row(q, a, ids, lang, typ, split):
    q, a = q.replace('{pro}',pro), a.replace('{pro}',pro)
    return {'messages': [{'role': 'system', 'content': SYSTEM},
                         {'role': 'user', 'content': q},
                         {'role': 'assistant', 'content': a}],
            'meta': {'policy_ids': ids, 'lang': lang, 'type': typ, 'split': split}}

def build():
    rows = []
    policies = []
    for batch in sorted((OUT / 'authored').glob('batch_*.json')):
        policies.extend(json.loads(batch.read_text(encoding='utf-8')))
    for p in policies:
        pid = f"demo-kb-{p['n']:03d}"
        for lang, key in [('ar-EG', 'eg'), ('ar-MSA', 'msa'), ('en', 'en')]:
            for i, q in enumerate(p[key]):
                # Held-out wording is deliberately authored in fixed slots, never shuffled.
                split = 'test' if i == len(p[key])-1 else 'val' if key in ('eg','en') and i == len(p[key])-2 else 'train'
                rows.append(row(q, p['a'][key], [pid], lang, 'direct' if i == 0 else 'paraphrase', split))
        for key, q in zip(('eg', 'en'), p['false']):
            prefix = 'لأ، للتوضيح: ' if key == 'eg' else 'To clarify, that premise is incorrect. '
            split = ('test' if p['n']%6==2 else 'val' if p['n']%6==3 else 'train') if key=='en' else 'train'
            rows.append(row(q, prefix+p['a'][key], [pid], 'ar-EG' if key == 'eg' else 'en', 'false_premise', split))
    lookup = {p['n']: p for p in policies}
    for p in policies:
        if 'hop' not in p or p['hop'] not in lookup:
            continue
        other = lookup[p['hop']]
        for key,q in zip(('eg','en'),p['multi']):
            split = ('test' if p['n']%6==1 else 'val' if p['n']%6==0 else 'train') if key=='en' else 'train'
            rows.append(row(q, p['a'][key]+' '+other['a'][key],
                            [f"demo-kb-{p['n']:03d}", f"demo-kb-{other['n']:03d}"],
                            'ar-EG' if key=='eg' else 'en','multihop',split))
    extra = OUT / 'authored/extras.json'
    if extra.exists():
        refusal_slots = {}
        for e in json.loads(extra.read_text(encoding='utf-8')):
            if e['type'] in {'refusal_oos','refusal_uncovered','no_live_access'} and e['split']=='train':
                slot = refusal_slots.get(e['type'],0)
                refusal_slots[e['type']] = slot+1
                # Explicit reserved topic/wording slots in each manually authored language list.
                if slot in {32,33,34,35,56,57,92,93,94,95}: e['split']='val'
                elif slot in {36,37,38,39,58,59,96,97,98,99}: e['split']='test'
            r = row(e['q'],e['a'],e.get('ids',[]),e['lang'],e['type'],e['split'])
            for q,a in e.get('turns',[]):
                r['messages'].extend([{'role':'user','content':q},{'role':'assistant','content':a}])
            rows.append(r)
    for split in ('train','val','test','test_oos'):
        with (OUT / f'{split}.jsonl').open('w',encoding='utf-8',newline='\n') as f:
            for r in rows:
                if r['meta']['split']==split:
                    f.write(json.dumps(r,ensure_ascii=False)+'\n')
    manifest={'source':str(SOURCE.relative_to(ROOT)), 'sha256':hashlib.sha256(frozen.read_bytes()).hexdigest(),
              'policies_authored':[p['n'] for p in policies], 'complete':len(policies)==60,
              'split_method':'authored wording slots; policy knowledge shared across splits; fixed interleaved false-premise and multihop slots; explicit refusal topic slots',
              'style_samples':0}
    (OUT / 'build_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print(f'Saved {len(policies)}/60 policies; {len(rows)} examples')

if __name__ == '__main__':
    build()
