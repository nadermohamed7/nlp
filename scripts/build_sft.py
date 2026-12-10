"""Assemble the authored policy conversations without network or model dependencies."""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'data/sft'
SOURCE = ROOT / 'backend/data/releases/expanded_v1/talabat_kb.json'
FROZEN = OUT / 'policies_frozen.json'


def build():
    # This input is immutable: never create, edit or overwrite it here.
    raw = FROZEN.read_bytes().replace(b'\r\n', b'\n')
    if SOURCE.exists() and SOURCE.read_bytes().replace(b'\r\n', b'\n') != raw:
        raise ValueError('Frozen source differs from the expanded release; do not overwrite either.')
    kb = json.loads(raw)
    company = kb['company_name']  # Preserve the source spelling and casing verbatim.
    pro = re.sub(r'\s*\(demo\)', '', kb['localization']['pro_display']['en'], flags=re.I)
    pro = re.sub('[\u2066-\u2069]', '', pro).strip()
    system = (f'أنت مساعد دعم متعاون لشركة {company}.\n'
              'أجب فقط عن سياسات الشركة وبنفس لغة المستخدم، وقل إن المعلومات غير متاحة إذا لم تكن متأكداً.\n'
              'لا تخترع أرقاماً أو شروطاً، ولا تدّعِ الوصول للطلبات أو تنفيذ إجراءات.')
    (OUT / 'system_prompt.txt').write_text(system, encoding='utf-8')
    source_ids = {int(p['id'].rsplit('-', 1)[1]): p['id'] for p in kb['entries']}
    if set(source_ids) != set(range(1, 61)):
        raise ValueError('The frozen source must contain 60 uniquely numbered policies.')

    def clean(text):
        return text.replace('{pro}', pro)

    def row(q, answer, ids, lang, typ, split, facts=None):
        meta = {'policy_ids': ids, 'lang': lang, 'type': typ, 'split': split}
        if split == 'test':
            if not isinstance(facts, list) or not 1 <= len(facts) <= 3:
                raise ValueError(f'Missing 1–3 authored test key facts: {lang} / {typ} / {q}')
            meta['key_facts'] = [clean(fact) for fact in facts]
        return {'messages': [{'role': 'system', 'content': system},
                             {'role': 'user', 'content': clean(q)},
                             {'role': 'assistant', 'content': clean(answer)}],
                'meta': meta}

    rows = []
    policies = []
    for batch in sorted((OUT / 'authored').glob('batch_*.json')):
        policies.extend(json.loads(batch.read_text(encoding='utf-8')))
    lookup = {p['n']: p for p in policies}
    if len(policies) != 60 or set(lookup) != set(source_ids):
        raise ValueError('Authored batches must cover each of the 60 policies exactly once.')
    for p in policies:
        pid = source_ids[p['n']]
        for lang, key in [('ar-EG', 'eg'), ('ar-MSA', 'msa'), ('en', 'en')]:
            for i, q in enumerate(p[key]):
                # Held-out wording occupies authored slots; policy knowledge is shared.
                split = 'test' if i == len(p[key]) - 1 else 'val' if key in ('eg', 'en') and i == len(p[key]) - 2 else 'train'
                facts = p['test_key_facts'][key] if split == 'test' else None
                rows.append(row(q, p['a'][key], [pid], lang, 'direct' if i == 0 else 'paraphrase', split, facts))
        for key, q in zip(('eg', 'en'), p['false']):
            prefix = 'لأ، ' if key == 'eg' else p['false_en_intro'] + ' '
            split = ('test' if p['n'] % 6 == 2 else 'val' if p['n'] % 6 == 3 else 'train') if key == 'en' else 'train'
            facts = p.get('false_test_key_facts') if split == 'test' else None
            rows.append(row(q, prefix + p['a'][key], [pid], 'ar-EG' if key == 'eg' else 'en', 'false_premise', split, facts))
    for p in policies:
        if p.get('hop') not in lookup:
            continue
        other = lookup[p['hop']]
        for key, q in zip(('eg', 'en'), p['multi']):
            split = ('test' if p['n'] % 6 == 1 else 'val' if p['n'] % 6 == 0 else 'train') if key == 'en' else 'train'
            facts = p.get('multi_test_key_facts') if split == 'test' else None
            answer = p['multi_eg_answer'] if key == 'eg' else p['multi_en_answer']
            rows.append(row(q, answer,
                            [source_ids[p['n']], source_ids[other['n']]],
                            'ar-EG' if key == 'eg' else 'en', 'multihop', split, facts))
    extra = OUT / 'authored/extras.json'
    if extra.exists():
        refusal_slots = {}
        for e in json.loads(extra.read_text(encoding='utf-8')):
            split = e['split']
            if e['type'] in {'refusal_oos', 'refusal_uncovered', 'no_live_access'} and split == 'train':
                slot = refusal_slots.get(e['type'], 0)
                refusal_slots[e['type']] = slot + 1
                if slot in {32, 33, 34, 35, 56, 57, 92, 93, 94, 95}:
                    split = 'val'
                elif slot in {36, 37, 38, 39, 58, 59, 96, 97, 98, 99}:
                    split = 'test'
            r = row(e['q'], e['a'], e.get('ids', []), e['lang'], e['type'], split, e.get('key_facts'))
            for q, answer in e.get('turns', []):
                r['messages'].extend([{'role': 'user', 'content': clean(q)},
                                      {'role': 'assistant', 'content': clean(answer)}])
            rows.append(r)
    for split in ('train', 'val', 'test', 'test_oos'):
        with (OUT / f'{split}.jsonl').open('w', encoding='utf-8', newline='\n') as f:
            for r in rows:
                if r['meta']['split'] == split:
                    f.write(json.dumps(r, ensure_ascii=False) + '\n')
    manifest = {
        'source': SOURCE.relative_to(ROOT).as_posix(),
        'sha256': hashlib.sha256(raw).hexdigest(),
        'policies_authored': sorted(lookup),
        'complete': True,
        'split_method': 'authored wording slots; policy knowledge shared across splits; fixed false-premise and multihop slots; explicit refusal topic slots; concrete-value questions held out in test_oos',
        'style_samples': 0,
    }
    (OUT / 'build_manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    print(f'Saved {len(policies)}/60 policies; {len(rows)} examples')


if __name__ == '__main__':
    build()
