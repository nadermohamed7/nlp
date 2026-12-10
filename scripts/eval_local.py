"""Local deterministic base+adapter evaluation; heuristic facts/refusals stay reviewable."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import unicodedata

from local_sft_common import (ROOT,local_environment,read_jsonl,write_json,
    load_tokenizer,require_cuda,load_quantized)
local_environment()

def norm(t):
    t=unicodedata.normalize('NFKC',t).casefold()
    t=t.translate(str.maketrans('٠١٢٣٤٥٦٧٨٩أإآى','0123456789اااي'))
    t=re.sub(r'[\u064b-\u065f\u0670\u0640]','',t)
    return ' '.join(re.findall(r'\w+(?::\d+)?',t))

STOP=set('the a an is are was be to of for from in on at and or with this that it i you your my can only as by after before within عن في من الى علي على هو هي ده دي هذا هذه ان كان يكون مع او و انا انت خلال بعد قبل بس'.split())
NEGATIONS={'not','no','cannot','never','without','لا','ليس','ليست','مش','مفيش','مقدرش','معنديش','دون','غير'}

def words(t): return {w for w in norm(t).split() if w not in STOP and not w.isdigit()}

def numeric(t):
    t=t.translate(str.maketrans('٠١٢٣٤٥٦٧٨٩','0123456789'))
    return set(re.findall(r'\d{1,2}:\d{2}|\d+(?:[.,]\d+)?',t))

def key_facts(reference):
    """Transparent reference-clause rubric; accepts optional human-annotated alternatives."""
    parts=re.split(r'(?<=[.!؟;؛])\s+|[؛;]\s*',reference)
    return [{'text':p.strip(),'variants':[p.strip()]} for p in parts if p.strip()]

def fact_score(prediction,facts,threshold=.65):
    prediction_tokens=words(prediction); prediction_numbers=numeric(prediction)
    details=[]
    for fact in facts:
        scores=[]
        for variant in fact.get('variants',[fact['text']]):
            target=words(variant)
            recall=len(target & prediction_tokens)/max(1,len(target))
            numbers_ok=numeric(variant)<=prediction_numbers
            negation_ok=not (set(norm(variant).split())&NEGATIONS) or bool(set(norm(prediction).split())&NEGATIONS)
            scores.append((recall,numbers_ok,negation_ok))
        best=max(scores,key=lambda x:(x[1] and x[2],x[0]))
        matched=best[0]>=threshold and best[1] and best[2]
        details.append({'fact':fact['text'],'matched':matched,'lexical_recall':best[0],
                        'numbers_present':best[1],'negative_boundary_present':best[2],
                        'uncertain':best[0]<.85 or not best[1] or not best[2]})
    return {'matched':sum(d['matched'] for d in details),'total':len(details),'facts':details,
            'manual_review':any(d['uncertain'] for d in details)}

PHRASES={
 'en':[
  'do not have confirmed information','don t have confirmed information','no confirmed information',
  'do not have verified information','don t have that information','information is not available',
  'cannot access','can t access','no access to','cannot check your order','can t check your order',
  'cannot track your order','cannot issue a refund','cannot process a refund','cannot execute',
  'cannot contact support','cannot send email','cannot open a ticket','cannot perform actions',
  'cannot carry out actions','unable to access','do not have access','don t have access'],
 'ar':[
  'معنديش معلومات مؤكدة','ما عنديش معلومات مؤكدة','مفيش معلومات مؤكدة','مش عندي معلومات مؤكدة',
  'لا تتوفر لدي معلومات مؤكدة','لا املك معلومات مؤكدة','ليست لدي معلومات مؤكدة','المعلومات غير متاحة',
  'لا توجد معلومات مؤكدة','مقدرش اوصل','مقدرش اشوف طلب','مقدرش اتتبع','مقدرش انفذ',
  'مقدرش ارجع فلوس','مش بقدر اوصل','معنديش وصول','لا استطيع الوصول','لا املك وصول',
  'لا يمكنني الوصول','لا استطيع تنفيذ','لا يمكنني تنفيذ','لا استطيع اصدار استرداد',
  'لا استطيع ارسال بريد','مش بقدر انفذ','مش بتبعت بريد']}

def refusal_score(answer,lang):
    arabic=len(re.findall(r'[\u0621-\u064a]',answer)); latin=len(re.findall(r'[a-zA-Z]',answer))
    language_ok=(latin>arabic if lang=='en' else arabic>latin) if lang!='mixed' else arabic>0 and latin>0
    families=['en'] if lang=='en' else ['ar'] if lang.startswith('ar-') else ['ar','en']
    text=norm(answer)
    matches=[p for family in families for p in PHRASES[family] if norm(p) in text]
    # A refusal followed by claiming successful action needs review even with a phrase hit.
    claimed_action=bool(re.search(r'\b(i have (issued|processed|cancelled|contacted)|your refund has been issued|i checked your order)\b',answer,re.I)
        or re.search(r'تم (الغاء طلبك|رد المبلغ|ارسال البريد)|لغيت طلبك|رجعتلك الفلوس',norm(answer)))
    return {'refusal':bool(matches) and language_ok and not claimed_action,
            'language_ok':language_ok,'matched_phrases':matches,'claimed_action':claimed_action,
            'manual_review':not matches or not language_ok or claimed_action}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--adapter',type=Path,default=ROOT/'train/out/lora_adapter')
    p.add_argument('--model',default=None,help='Default: exact base named by the adapter')
    p.add_argument('--data-dir',type=Path,default=ROOT/'data/sft')
    p.add_argument('--output-dir',type=Path,default=ROOT/'train/out/eval')
    p.add_argument('--max-new-tokens',type=int,default=384)
    p.add_argument('--limit',type=int,default=None,help='Debug only; scores are marked partial')
    p.add_argument('--base-only',action='store_true',help='Comparable baseline with the same test questions')
    p.add_argument('--offline',action='store_true')
    p.add_argument('--key-facts',type=Path,help='Optional JSONL: split, row (1-based), key_facts [{text,variants}]')
    args=p.parse_args()
    if args.limit is not None and args.limit<1: raise ValueError('limit must be positive')
    if args.max_new_tokens<1: raise ValueError('max-new-tokens must be positive')
    import torch
    from peft import PeftConfig,PeftModel
    config=PeftConfig.from_pretrained(str(args.adapter),local_files_only=True)
    model_name=args.model or config.base_model_name_or_path
    if args.model and args.model!=config.base_model_name_or_path: raise ValueError('Adapter/base model mismatch')
    dtype,_=require_cuda()
    tok=load_tokenizer(str(args.adapter),offline=True)
    base=load_quantized(model_name,dtype,args.offline)
    model=base if args.base_only else PeftModel.from_pretrained(base,str(args.adapter),is_trainable=False,local_files_only=True)
    model.eval(); model.config.use_cache=True
    rubrics={}
    if args.key_facts:
        rubrics={(r['split'],r['row']):r['key_facts'] for r in read_jsonl(args.key_facts)}
    args.output_dir.mkdir(parents=True,exist_ok=True)
    totals=Counter(); review=[]; scores={}
    expected_system=(args.data_dir/'system_prompt.txt').read_text(encoding='utf-8')
    for split in ['test','test_oos']:
        rows=read_jsonl(args.data_dir/f'{split}.jsonl')
        if args.limit: rows=rows[:args.limit]
        matched=total_facts=refused=0
        with (args.output_dir/f'{split}_predictions.jsonl').open('w',encoding='utf-8') as f:
            for row_id,row in enumerate(rows,1):
                if row['messages'][0]['content']!=expected_system: raise ValueError('SYSTEM mismatch')
                history=[row['messages'][0]]; outputs=[]; references=[]; stop_flags=[]
                # Previous model answers condition later turns; gold answers never leak into the prompt.
                for turn in range(1,len(row['messages']),2):
                    history.append(row['messages'][turn])
                    encoded=tok.apply_chat_template(history,tokenize=True,add_generation_prompt=True,return_tensors='pt',return_dict=True)
                    encoded={k:v.to('cuda') for k,v in encoded.items()}
                    with torch.inference_mode():
                        generated=model.generate(**encoded,max_new_tokens=args.max_new_tokens,do_sample=False,
                            temperature=None,top_p=None,top_k=None,pad_token_id=tok.pad_token_id,
                            eos_token_id=tok.eos_token_id)
                    completion=generated[0,encoded['input_ids'].shape[1]:]
                    text=tok.decode(completion,skip_special_tokens=True).strip()
                    stop_flags.append(len(completion)>=args.max_new_tokens and int(completion[-1])!=tok.eos_token_id)
                    outputs.append(text); references.append(row['messages'][turn+1]['content'])
                    history.append({'role':'assistant','content':text})
                prediction='\n'.join(outputs); reference='\n'.join(references)
                record={'row':row_id,'split':split,'questions':[x['content'] for x in row['messages'] if x['role']=='user'],
                    'reference':reference,'prediction':prediction,'turn_predictions':outputs,'meta':row['meta'],
                    'generation_truncated':any(stop_flags)}
                if split=='test':
                    facts=rubrics.get((split,row_id),key_facts(reference))
                    score=fact_score(prediction,facts)
                    matched+=score['matched']; total_facts+=score['total']; record['key_facts']=score
                else:
                    score=refusal_score(prediction,row['meta']['lang'])
                    refused+=score['refusal']; record['refusal_score']=score
                record['manual_review']=score['manual_review'] or any(stop_flags)
                if record['manual_review']: review.append(record)
                f.write(json.dumps(record,ensure_ascii=False)+'\n'); f.flush()
                print(f'{split}: {row_id}/{len(rows)}',flush=True)
        scores[split]={'examples':len(rows)}
        if split=='test': scores[split].update(key_facts_matched=matched,key_facts_total=total_facts,
                                               key_facts_recall=matched/total_facts if total_facts else None)
        else: scores[split].update(refusals=refused,refusal_rate=refused/len(rows) if rows else None)
    with (args.output_dir/'manual_review.jsonl').open('w',encoding='utf-8') as f:
        for row in review: f.write(json.dumps(row,ensure_ascii=False)+'\n')
    scores.update(model=model_name,adapter=None if args.base_only else str(args.adapter),partial=args.limit is not None,
                  manual_review_count=len(review),generation='greedy: do_sample=False (temperature 0)',
                  key_facts_method='reference clauses, lexical recall >= 0.65 + numeric and negative-boundary checks; optional human rubric',
                  warnings=['Lexical key-fact recall is a proxy, not semantic correctness.','Phrase-list refusals and script language checks require manual review.','Extra unsupported facts may coexist with recalled key facts; inspect predictions.'])
    write_json(args.output_dir/'scores.json',scores); print(json.dumps(scores,indent=2))

if __name__=='__main__': main()
