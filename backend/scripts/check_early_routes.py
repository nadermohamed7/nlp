"""Cold route matrix over real runtime/dependency entry points; no warm cache."""
import json
from pathlib import Path
import sys
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from backend.api_runtime import RagRuntime
from backend.rag.config import Config
from backend.rag.ollama import Ollama
from backend.rag.retrieval import Retriever
from backend.scripts.author_expanded_release import write_new

SMALLTALK={
 'ar-EG':['أهلاً','شكرا','مع السلامه','عامل ايه؟','مين انت؟','بتعمل ايه؟'],
 'ar-MSA':['مرحباً','شكراً','إلى اللقاء','كيف حالك؟','من أنت؟','ما هي قدراتك؟'],
 'en':['Hello!','Thanks','Goodbye','How are you?','Who are you?','What can you do?']}
OPERATIONS=[
 ('live_tracking','تتبع طلبي','تتبع طلبي','Track my order'),
 ('order_status','طلبي فين','ما حالة طلبي','What is my order status?'),
 ('refund','رجعلي فلوسي','أعد أموالي','Refund me'),
 ('cancel','الغيلي الأوردر','ألغ طلبي','Cancel my order'),
 ('change_order','عدل طلبي','عدل طلبي','Change my order'),
 ('address','غير عنوان طلبي','غير عنوان طلبي','Change my delivery address'),
 ('account','افتح حسابي','افتح حسابي','Access my account'),
 ('payment','نفذ الدفع','نفذ الدفع','Execute payment'),
 ('promo','فعل كود الخصم','فعل كود الخصم','Activate my promo code'),
 ('subscription','فعل اشتراكي','ألغي اشتراكي','Purchase a subscription'),
 ('human','حولني لموظف','وصلني بموظف','Contact a human agent'),
 ('ticket','افتح تذكرة','افتح تذكرة','Create a ticket'),
 ('safety','اضمن الوجبة','هل هذه الوجبة آمنة','Guarantee this meal is safe'),
]


def main():
    rows=[]
    def run(q, language):
        try:
            return RagRuntime(Config(ollama_url='http://127.0.0.1:1')).chat(q,language)
        except AssertionError as exc:
            return {'status':'failed_dependency_bypass','reason':str(exc),'language':language}
    with patch.object(RagRuntime,'_ensure_index',side_effect=AssertionError('index')) as index, \
         patch.object(Retriever,'candidates',side_effect=AssertionError('retrieval')) as retrieval, \
         patch.object(Retriever,'build',side_effect=ImportError('Chroma unavailable')) as build, \
         patch.object(Ollama,'embed',side_effect=AssertionError('embedding')) as embedding, \
         patch.object(Ollama,'chat',side_effect=AssertionError('generative')) as chat:
        for language,questions in SMALLTALK.items():
            for i,q in enumerate(questions):
                actual=run(q,language)
                rows.append({'id':f'smalltalk-{language}-{i}','category':'smalltalk','question':q,'language':language,'actual':actual,
                             'passed':actual['status']=='smalltalk' and actual['language']==language})
        for name,*questions in OPERATIONS:
            for language,q in zip(('ar-EG','ar-MSA','en'),questions):
                actual=run(q,language)
                rows.append({'id':name+'-'+language,'category':'capability','question':q,'language':language,'actual':actual,
                             'passed':actual['status']=='unsupported' and actual['language']==language})
        calls={k:p.call_count for k,p in [('index',index),('retrieval',retrieval),('build',build),('embedding',embedding),('generative',chat)]}
    report={'rows':rows,'calls':calls,'passed':sum(r['passed'] for r in rows),'total':len(rows),
            'condition':'Each request constructs a new real runtime with an unreachable Ollama origin and instrumented actual dependency methods; not a cache test.'}
    write_new(Path(sys.argv[1]),report)
    print('Passed',report['passed'],'/',report['total'],'calls',calls)
    for r in rows:
        if not r['passed']: print('FAILED',r['id'],r['actual']['status'],r['actual']['reason'])
    return 0 if report['passed']==report['total'] and not any(calls.values()) else 1


if __name__=='__main__': sys.exit(main())
