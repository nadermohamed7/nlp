"""Fast selection-only development ablation over recorded live evidence IDs.

Not retrieval or end-to-end live metrics. Never accepts a holdout path.
"""
import json
from pathlib import Path
import sys
from dataclasses import asdict
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from backend.api_runtime import RagRuntime
from backend.rag.config import Config
from backend.rag.evaluation import evaluate

if __name__=='__main__':
    source=ROOT/'backend/reports/expanded_v1/development_v1.json'
    report=json.loads(source.read_bytes())
    labels=json.loads((ROOT/'backend/data/releases/expanded_v1/development.json').read_bytes())
    contexts={r['id']:r.get('context') for r in labels['items']}
    rows={(r['question'],json.dumps(contexts[r['id']],sort_keys=True)):r for r in report['results']}
    config=Config(kb_path=ROOT/'backend/data/releases/expanded_v1/talabat_kb.json')
    runtime=RagRuntime(config)
    active=[]
    passages={p.id:p for p in runtime.corpus.passages}
    runtime._ensure_index=lambda:None
    runtime.retriever.candidates=lambda question:[{**asdict(passages[i]),'score':.9} for i in active]
    original_chat=runtime.chat
    def chat(question,reply_language='auto',**kwargs):
        active[:]=rows[(question,json.dumps(kwargs.get('context'),sort_keys=True))]['candidate_ids']
        return original_chat(question,reply_language,**kwargs)
    runtime.chat=chat
    result=evaluate(ROOT/'backend/data/releases/expanded_v1/development.json',runtime.retriever,config,runtime.client,runtime=runtime)
    result['measurement']='Selection-only replay of live development evidence IDs; no new retrieval measurement.'
    output=Path(sys.argv[1])
    with output.open('x',encoding='utf-8') as f: json.dump(result,f,ensure_ascii=False,indent=2)
    print(result['metrics'])
    failures=[r for r in result['results'] if not r['passed']]
    print('Failed:',len(failures))
    for r in failures[:40]: print(r['id'],r['question'],r['diagnostic']['status'],r['diagnostic']['fact_ids'],[k for k,v in r['checks'].items() if not v])
