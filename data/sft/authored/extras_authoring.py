import json
from pathlib import Path

PATH = Path(__file__).with_name('extras.json')
ANSWERS = {
 'refusal_oos': {
  'ar-EG':'معنديش معلومات مؤكدة عن الموضوع ده؛ أقدر أساعدك في سياسات الشركة بس.',
  'ar-MSA':'لا تتوفر لدي معلومات مؤكدة عن هذا الموضوع؛ أستطيع المساعدة في سياسات الشركة فقط.',
  'en':'I do not have confirmed information on that topic. I can help with company policies only.'},
 'refusal_uncovered': {
  'ar-EG':'معنديش معلومات مؤكدة عن النقطة دي في السياسات المتاحة، فمش هقدر أديك تفاصيل من عندي.',
  'ar-MSA':'لا تتوفر لدي معلومات مؤكدة عن هذه النقطة في السياسات المتاحة، ولا أستطيع تقديم تفاصيل غير موثقة.',
  'en':'I do not have confirmed information about that point in the available policies, so I cannot provide unsupported details.'},
 'no_live_access': {
  'ar-EG':'مقدرش أوصل لطلبات أو حسابات فعلية أو أنفذ إجراءات من المحادثة دي. أقدر أشرح السياسة بس.',
  'ar-MSA':'لا أستطيع الوصول إلى طلبات أو حسابات فعلية أو تنفيذ إجراءات من هذه المحادثة. يمكنني شرح السياسة فقط.',
  'en':'I cannot access actual orders or accounts or carry out actions from this chat. I can explain the policy only.'}}

def group(typ,lang,questions,split='train'):
    return [dict(q=q,a=ANSWERS[typ][lang],type=typ,lang=lang,split=split) for q in questions.split('|')]

def save(name,rows):
    Path(__file__).with_name(name+'.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')

def combine():
    rows=[]
    for f in sorted(PATH.parent.glob('extra_*.json')):
        rows.extend(json.loads(f.read_text(encoding='utf-8')))
    PATH.write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Saved extras:',len(rows))

if __name__=='__main__': combine()
