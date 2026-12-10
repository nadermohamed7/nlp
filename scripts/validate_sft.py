"""Offline structural, leakage, numeric and script-language checks (stdlib only).

Numeric membership cannot prove that a number is attached to the right condition.
Script checks cannot reliably distinguish Egyptian Arabic from MSA; review that by hand.
"""
import argparse
from collections import Counter, defaultdict
from difflib import SequenceMatcher
import hashlib
import json
from pathlib import Path
import re
import sys
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
NUM = re.compile(r'\d{1,2}:\d{2}|\d+(?:[.,]\d+)?')
AR = re.compile(r'[\u0621-\u064a]')
LATIN = re.compile(r'[A-Za-z]')
REFUSALS = {'refusal_oos','refusal_uncovered','no_live_access'}
TYPES = REFUSALS | {'direct','paraphrase','multihop','false_premise','multiturn','style'}
# Assistant answers must not expose source-status or illustrative framing.
FORBIDDEN_ANSWER = re.compile(
    r'\b(?:examples?|illustrative|illustration|demo|explanations?|fictional|sample|placeholder|mock)\b'
    r'|الأمثلة|الأمثله|أمثلة|مثال|في\s+(?:الشرح|شرح)|وهمي|وهمية|تجريبي|تجريبية|ديمو|خيالي|خيالية', re.I)
ENGLISH_TEMPLATE = re.compile(r'^\s*(?:explain|describe|distinguish|list|compare|outline|summari[sz]e)\b', re.I)
WORD_VALUES = dict(zip(
    'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety hundred thousand million'.split(),
    map(str, list(range(21))+[30,40,50,60,70,80,90,100,1000,1000000])))
WORD_VALUES.update({'صفر':'0','واحد':'1','واحدة':'1','واحده':'1','اثنان':'2','اثنين':'2','اتنين':'2',
                    'اثنتان':'2','اثنتين':'2','قسيمتين':'2','قسيمتي':'2','ثلاثة':'3','ثلاثه':'3',
                    'أربعة':'4','أربعه':'4','خمسة':'5','خمسه':'5','ستة':'6','سته':'6','سبعة':'7',
                    'سبعه':'7','ثمانية':'8','ثمانيه':'8','تسعة':'9','تسعه':'9','عشرة':'10','عشره':'10',
                    'عشرون':'20','عشرين':'20','ثلاثون':'30','ثلاثين':'30','أربعون':'40','أربعين':'40',
                    'خمسون':'50','خمسين':'50','ستون':'60','ستين':'60','مائة':'100','مئة':'100','ألف':'1000'})

def normalize(t):
    t=unicodedata.normalize('NFKC',t).casefold()
    t=t.translate(str.maketrans('٠١٢٣٤٥٦٧٨٩أإآى','0123456789اااي'))
    t=re.sub(r'[\u064b-\u065f\u0670\u0640]', '', t)
    return ' '.join(re.findall(r'\w+',t))

def numbers(t):
    t=unicodedata.normalize('NFKC',t).translate(str.maketrans('٠١٢٣٤٥٦٧٨٩','0123456789')).casefold()
    result=set(NUM.findall(t))
    for word in re.findall(r'\w+',t):
        if word in WORD_VALUES: result.add(WORD_VALUES[word])
    return result

def check(folder):
    folder=Path(folder)
    system=(folder/'system_prompt.txt').read_text(encoding='utf-8')
    raw=(folder/'policies_frozen.json').read_bytes().replace(b'\r\n', b'\n')
    kb=json.loads(raw)
    manifest=json.loads((folder/'build_manifest.json').read_text(encoding='utf-8'))
    errors=[]
    warnings=[]
    if hashlib.sha256(raw).hexdigest()!=manifest['sha256']: errors.append('Frozen source hash mismatch')
    source=ROOT/manifest['source']
    if source.exists() and source.read_bytes().replace(b'\r\n', b'\n')!=raw: warnings.append('Upstream release changed; frozen copy was retained.')
    ids={p['id'] for p in kb['entries']}
    if len(ids)!=60: errors.append('Expected exactly 60 source policies')
    if not manifest['complete']: errors.append('Authoring is incomplete')
    if system.splitlines()[0] != f"أنت مساعد دعم متعاون لشركة {kb['company_name']}.":
        errors.append('System prompt company name differs from frozen source casing')
    evidence={p['id']:p['text'] for p in kb['entries']}
    for f in kb['facts']:
        evidence[f['policy_id']]+=' '+json.dumps(f['renderings'],ensure_ascii=False)
    counts=Counter(); langs=Counter(); splits=Counter(); coverage=defaultdict(Counter)
    by_type_lang_split=Counter(); live_answers=defaultdict(set)
    seen={}; questions=[]; sentence_outliers=[]
    for split in ('train','val','test','test_oos'):
        path=folder/f'{split}.jsonl'
        for line_no,line in enumerate(path.read_text(encoding='utf-8').splitlines(),1):
            loc=f'{split}:{line_no}'
            try:
                r=json.loads(line)
                assert set(r)=={'messages','meta'}, 'top-level keys'
                m=r['messages']; meta=r['meta']
                expected_meta={'policy_ids','lang','type','split'} | ({'key_facts'} if split=='test' else set())
                assert set(meta)==expected_meta, 'meta keys'
                assert m[0]=={'role':'system','content':system}, 'SYSTEM differs'
                assert len(m)>=3 and len(m)%2==1, 'message length'
                assert [x['role'] for x in m]==['system']+['user','assistant']*((len(m)-1)//2), 'role order'
                assert all(set(x)=={'role','content'} and isinstance(x['content'],str) and x['content'].strip() for x in m), 'message content'
                assert meta['split']==split, 'split label'
                assert meta['type'] in TYPES, 'type label'
                assert meta['lang'] in {'ar-EG','ar-MSA','en','mixed'}, 'language label'
                assert isinstance(meta['policy_ids'],list) and set(meta['policy_ids'])<=ids, 'unknown policy ids'
                if meta['type'] not in REFUSALS|{'style'}: assert meta['policy_ids'], 'missing source ids'
                if meta['type']=='multihop': assert len(set(meta['policy_ids']))>=2, 'multihop needs two policies'
                if meta['type']=='multiturn': assert len(m)>=5, 'multiturn needs two exchanges'
                if split=='test_oos': assert meta['type'] in REFUSALS, 'test_oos must contain refusals'
                if split=='test':
                    facts=meta['key_facts']
                    assert isinstance(facts,list) and 1<=len(facts)<=3, 'test needs 1–3 key facts'
                    for fact in facts:
                        assert isinstance(fact,str) and 0<len(fact.strip())<=120, 'invalid key fact'
                        assert normalize(fact) in normalize(m[-1]['content']), 'key fact missing from final reference answer'
                if meta['type']=='no_live_access': live_answers[meta['lang']].add(m[2]['content'])
                for msg in m[1:]:
                    t=msg['content']
                    if msg['role']=='assistant':
                        match=FORBIDDEN_ANSWER.search(t)
                        assert not match, f'forbidden assistant wording: {match.group() if match else ""}'
                    elif meta['lang']=='en':
                        assert not ENGLISH_TEMPLATE.search(t), 'formulaic English question'
                    if meta['lang']=='en': assert LATIN.search(t) and not AR.search(t), 'English script mismatch'
                    elif meta['lang'].startswith('ar-'): assert AR.search(t), 'Arabic script mismatch'
                    else: assert AR.search(t) and LATIN.search(t), 'mixed needs both scripts'
                    if msg['role']=='user':
                        norm=normalize(t)
                        if norm in seen: errors.append(f'{loc}: duplicate question with {seen[norm]}: {t}')
                        else: seen[norm]=loc
                        questions.append((split,loc,norm))
                    elif meta['type'] != 'style':
                        # Refusals can include useful known-policy facts, but must not
                        # invent numbers even when the requested detail is unknown.
                        allowed=numbers(' '.join(evidence[p] for p in meta['policy_ids']))
                        extra=numbers(t)-allowed
                        if extra: errors.append(f'{loc}: unsupported assistant numbers {sorted(extra)}')
                    if msg['role']=='assistant':
                        sentence_count=len([s for s in re.split(r'(?<=[.!؟])\s+',t) if s])
                        if sentence_count>(2 if meta['lang']=='ar-EG' else 4): sentence_outliers.append(loc)
                counts[(split,meta['type'])]+=1; langs[(split,meta['lang'])]+=1; splits[split]+=1
                by_type_lang_split[(meta['type'],meta['lang'],split)]+=1
                if meta['type'] in {'direct','paraphrase','false_premise'}:
                    for pid in meta['policy_ids']: coverage[pid][split]+=1
            except (ValueError,AssertionError,KeyError,TypeError,IndexError) as exc:
                errors.append(f'{loc}: {exc}')
    for pid in sorted(ids):
        if coverage[pid]['val']<2 or coverage[pid]['test']<3: errors.append(f'{pid}: missing held-out policy questions')
    for lang in ('ar-EG','ar-MSA','en'):
        if len(live_answers[lang])<6: errors.append(f'{lang}: fewer than six varied no-live-access answers')
    # Compare normalized content rather than shared system prompts or answers.
    # Conservative wording threshold: semantic overlap is expected for known-policy tests.
    near=[]
    for i,(s,loc,q) in enumerate(questions):
        qset=set(q.split())
        for s2,loc2,q2 in questions[i+1:]:
            if s==s2 or min(len(q),len(q2))/max(len(q),len(q2))<.88: continue
            j=len(qset & set(q2.split()))/max(1,len(qset | set(q2.split())))
            if j>=.8 or SequenceMatcher(None,q,q2,autojunk=False).ratio()>=.9:
                near.append((loc,loc2,q,q2))
    for a,b,q,q2 in near: errors.append(f'near-duplicate {a} / {b}: {q} <> {q2}')
    if sentence_outliers: errors.append(f'Answers exceed the sentence limit (2 for ar-EG, 4 otherwise): {sentence_outliers}')
    warnings.extend([
        'Language validation is script-based; Egyptian Arabic versus MSA and naturalness require human review.',
        'Numeric checks validate source membership, not number-to-condition correctness or numerical reasoning.',
        'Near-duplicate checks are lexical; semantic paraphrases require human review.',
        'Question-wording split measures known-policy phrasing generalization, not unseen-policy knowledge.',
        'No cached style samples were used.'
    ])
    print('| Split | Total | ar-EG | ar-MSA | en | mixed |')
    print('|---|---:|---:|---:|---:|---:|')
    for s in splits: print('| '+s+' | '+' | '.join(str(n) for n in [splits[s]]+[langs[(s,l)] for l in ('ar-EG','ar-MSA','en','mixed')])+' |')
    print('\n| Type | train | val | test | test_oos |')
    print('|---|---:|---:|---:|---:|')
    for typ in sorted(TYPES):
        if any(counts[(s,typ)] for s in splits): print('| '+typ+' | '+' | '.join(str(counts[(s,typ)]) for s in ('train','val','test','test_oos'))+' |')
    print('\n| Type | Language | train | val | test | test_oos |')
    print('|---|---|---:|---:|---:|---:|')
    for typ,lang in sorted({(t,l) for t,l,_ in by_type_lang_split}):
        print('| '+typ+' | '+lang+' | '+' | '.join(str(by_type_lang_split[(typ,lang,s)]) for s in ('train','val','test','test_oos'))+' |')
    for w in warnings: print('WARNING:',w)
    for e in errors: print('ERROR:',e)
    print(f'Validation: {len(errors)} errors, {len(warnings)} warnings')
    file_sha256={name:hashlib.sha256((folder/name).read_bytes().replace(b'\r\n', b'\n')).hexdigest()
                 for name in ('train.jsonl','val.jsonl','test.jsonl','test_oos.jsonl','system_prompt.txt')}
    report=dict(total=sum(splits.values()),splits=dict(splits),by_type={t:{s:counts[(s,t)] for s in splits} for t in sorted(TYPES)},
                by_type_language={t:{l:{s:by_type_lang_split[(t,l,s)] for s in ('train','val','test','test_oos')}
                                      for l in ('ar-EG','ar-MSA','en','mixed') if any(by_type_lang_split[(t,l,s)] for s in splits)}
                                  for t in sorted(TYPES) if any(counts[(s,t)] for s in splits)},
                file_sha256=file_sha256,errors=errors,warnings=warnings)
    (folder/'validation_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    return not errors

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--data-dir',default=ROOT/'data/sft')
    sys.exit(0 if check(parser.parse_args().data_dir) else 1)
