"""Pre-evaluation editorial corrections; no runtime results used for labels."""
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from backend.scripts.prepare_demo_data import render
from backend.rag.ingestion import load_corpus
from backend.rag.facts import load_catalog

# Eight independently authored questions per original policy. Fact suffixes bind
# the intended facet explicitly; broad original policy titles are not questions.
ORIGINAL = [
 [('اكلم دعم الديمو منين؟','support-channel'),('ساعات الدعم إيه؟','support-hours'),('أول رد من الدعم بياخد قد إيه؟','support-hours'),('ما ساعات الدعم اليومية؟','support-hours'),('Where can I contact demo support?','support-channel'),('What are support hours?','support-hours'),('قناة support في الديمو إيه؟','support-channel'),('طب وساعات العمل؟','support-hours')],
 [('أقل قيمة أكل في الأوردر كام؟','order-minimum'),('ازاي اعمل أوردر في الديمو؟','order-steps'),('الديمو بيخدم القاهرة في أنهي ساعات؟','order-scope'),('ما الحد الأدنى لقيمة الطعام في الطلب؟','order-minimum'),('What is the minimum food order value?','order-minimum'),('How do I place an order?','order-steps'),('حد minimum للأكل كام؟','order-minimum'),('طب وخطوات الطلب؟','order-steps')],
 [('اتابع حالة الطلب منين؟','tracking-path'),('سياسة التتبع فيها موقع مندوب لحظي؟','tracking-no-live'),('حالات تتبع الطلب بتترتب ازاي؟','tracking-path'),('ما حدود التتبع اللحظي في السياسة؟','tracking-no-live'),('What statuses appear in the tracking policy?','tracking-path'),('Does the tracking policy include live courier location?','tracking-no-live'),('حالات tracking المكتوبة إيه؟','tracking-path'),('طب وحدود المتابعة اللحظية؟','tracking-no-live')],
 [('التوصيل بكام؟','delivery-fee'),('التوصيل بياخد وقت قد إيه؟','delivery-time'),('لو التوصيل اتأخر إيه السياسة؟','delivery-late'),('ما شروط التوصيل المجاني في الاشتراك؟','delivery-pro-free'),('What is the delivery fee?','delivery-fee'),('How long does delivery take?','delivery-time'),('تكلفة delivery كام؟','delivery-fee'),('طب وبياخد وقت قد إيه؟','delivery-time')],
 [('ممكن ألغي الطلب قبل قبول المطعم؟','cancel-before'),('هل أقدر ألغي بعد قبول المطعم؟','cancel-after'),('فلوس الطلب بترجع لو حصل إلغاء مؤهل؟','cancel-refund'),('ما سياسة إلغاء الطلب النقدي غير المدفوع؟','cancel-cash'),('Can I cancel an order before acceptance?','cancel-before'),('Can a customer cancel after restaurant acceptance?','cancel-after'),('refund في حالة إلغاء الطلب بيرجع إيه؟','cancel-refund'),('طب وبعد قبول المطعم؟','cancel-after')],
 [('إيه طرق الدفع المقبولة في الديمو؟','payment-methods'),('رصيد المحفظة ينفع اسحبه؟','payment-wallet'),('اشتراك Plus ينفع من رصيد المحفظة ولا كارت بس؟','payment-pro-card'),('هل توجد بوابة دفع حقيقية في الديمو؟','payment-demo'),('Which payment methods are accepted?','payment-methods'),('Can the payment wallet credit be withdrawn?','payment-wallet'),('طرق payment فيها Visa؟','payment-methods'),('طب ورصيد المحفظة؟','payment-wallet')],
 [('لو صنف ناقص بيترد كام وإمتى أبلغ؟','refund-missing'),('الطلب كله ماوصلش إيه شروط الاسترداد؟','refund-not-delivered'),('إلغاء المطعم يدي استرداد؟','refund-cancel'),('هل عدم الإعجاب بالطعم سبب للاسترداد؟','refund-exclusions'),('What refund applies to a missing item?','refund-missing'),('What if the whole order was not delivered?','refund-not-delivered'),('refund للصنف التالف بيشمل التوصيل؟','refund-missing'),('طب واستثناءات الاسترداد؟','refund-exclusions')],
 [('ازاي أقدم طلب استرداد؟','refund-steps'),('قرار الاسترداد بياخد وقت قد إيه؟','refund-decision'),('الاسترداد على الكارت بياخد كام يوم؟','refund-timing'),('هل يُحول الاسترداد إلى بنك مختلف؟','refund-limits'),('How do I request a refund?','refund-steps'),('How long does the refund take after approval?','refund-timing'),('refund كاش بيرجع فين وإمتى؟','refund-timing'),('طب ومدة قرار الاسترداد؟','refund-decision')],
 [('اشتراك devX Plus بكام؟','pro-price'),('اشتراك Plus إيه مميزاته؟','pro-benefits'),('الاشتراك بيدي خصم على الأكل؟','pro-limits'),('ما سعر اشتراك devX Plus وفترة الفوترة؟','pro-price'),('What is the devX Plus subscription price?','pro-price'),('What benefits does devX Plus offer?','pro-benefits'),('Plus price كام؟','pro-price'),('طب وبكام؟','pro-price')],
 [('ازاي ألغي تجديد الاشتراك؟','pro-cancel'),('فلوس الاشتراك بترجع لو لغيت؟','pro-cancel-refund'),('لو لغيت اشتراك Plus المزايا بتكمل؟','pro-cancel'),('هل توجد غرامة لإلغاء اشتراك devX Plus؟','pro-cancel-refund'),('How do I cancel subscription renewal?','pro-cancel'),('Is the current subscription fee refundable?','pro-cancel-refund'),('Plus refund فيه غرامة؟','pro-cancel-refund'),('طب وإلغاء التجديد؟','pro-cancel')],
]


def main():
    d=ROOT/'backend/data/releases/expanded_v1'; spec=json.loads((d/'demo_company.json').read_bytes())
    before={name:hashlib.sha256((d/name).read_bytes()).hexdigest() for name in ('demo_company.json','development.json','holdout.json')}
    corrections=[]
    for f in spec['facts']:
        for lang,text in f['renderings'].items():
            revised=re.sub(r'(?<!devX )\bPlus subscription', 'devX Plus subscription',text)
            if text!=revised:
                corrections.append({'id':f['id'],'field':'renderings.'+lang,'before':text,'after':revised})
                f['renderings'][lang]=revised
    (d/'demo_company.json').write_text(json.dumps(spec,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    kb,ev=render(d/'demo_company.json'); (d/'talabat_kb.json').write_text(json.dumps(kb,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    corpus=load_corpus(d/'talabat_kb.json'); catalog=load_catalog(d/'talabat_kb.json',corpus)
    for split in ('development','holdout'):
        data=json.loads((d/(split+'.json')).read_bytes()); data['corpus_fingerprint']=corpus.fingerprint
        for row in data['items']:
            if not row['answerable']: continue
            pid=row['group_id']; n=int(pid[-3:]); i=int(row['id'].split('-q')[-1])-1
            if n<=10:
                q,suffix=ORIGINAL[n-1][i]; wanted=['fact-'+suffix]; row['question']=q
                row['expected_language']='ar-MSA' if i==3 else 'en' if i in (4,5) else 'ar-EG'
                row['expected_answer']='\n'.join(catalog.by_id(f).render(row['expected_language']) for f in wanted)
                row['required_fact_ids']=row['allowed_fact_ids']=wanted
                row['forbidden_fact_ids']=sorted({f.id for f in catalog.facts}-set(wanted))
            elif i==7:
                row['question']='طب وتفاصيلها إيه؟'
            if i==7:
                row['context']=[{'policy_ids':[pid],'fact_ids':[]}]
                row['antecedent']['policy_ids']=[pid]
        (d/(split+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (d/'eval.json').write_text(json.dumps({**ev,'corpus_fingerprint':corpus.fingerprint},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    text='# Fictional demo policies\n\n'+kb['disclaimer']+'\n\n'+'\n\n'.join(f"## {p['id']} — {p['title']}\n\n{p['text']}" for p in kb['entries'])+'\n'
    (d/'DEMO_POLICIES.md').write_text(text,encoding='utf-8')
    manifest=json.loads((d/'split_manifest.json').read_bytes())
    for split in ('development','holdout'):
        manifest['files'][split]['sha256']=hashlib.sha256((d/(split+'.json')).read_bytes()).hexdigest()
    manifest['editorial_review']='Original questions rewritten to ask only their labeled facet, rather than broad titles; follow-ups made elliptical. Corrected before any expanded answering evaluation or tuning.'
    manifest['frozen_question_labels_sha256']=hashlib.sha256(json.dumps([json.loads((d/(s+'.json')).read_bytes())['items'] for s in ('development','holdout')],sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    (d/'split_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (d/'EDITORIAL_REVIEW.json').write_text(json.dumps({'pre_review_hashes':before,'naming_changes':corrections,'reviewer':'implementing agent; no human review','reason':manifest['editorial_review']},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Editorial data review complete; final question labels frozen before tuning.')


if __name__=='__main__': main()
