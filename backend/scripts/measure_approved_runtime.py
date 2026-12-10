"""Reproducible local deterministic benchmark; never calls chat or pulls a model."""
import argparse
from dataclasses import replace
import json
import math
from pathlib import Path
import statistics
import time
from backend.api_runtime import RagRuntime
from backend.rag.config import Config, BACKEND


def distribution(rows):
    values = sorted(r["seconds"] for r in rows if r["status"] != "unavailable")
    return {"count": len(rows), "successes": len(values), "failures": len(rows)-len(values),
            "p50_seconds": statistics.median(values) if values else None,
            "p95_seconds": values[max(0, math.ceil(.95*len(values))-1)] if values else None}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new output")
    config = replace(Config.from_env(), chat_model="", provider="extractive")
    questions = json.loads((BACKEND/"data/calibration_facts.json").read_text(encoding="utf-8"))["items"][:8]
    runtime = RagRuntime(config)
    runtime.client.chat = lambda *a, **k: (_ for _ in ()).throw(AssertionError("Unexpected chat"))
    cold = []
    for _ in range(3):
        runtime.client.request("/api/embed", {"model": config.embedding_model, "input": [], "keep_alive": 0})
        before = runtime.client.request("/api/ps")
        runtime = RagRuntime(config)
        begin = time.perf_counter()
        runtime.initialize()
        initialization = time.perf_counter()-begin
        result = runtime.chat(questions[0]["question"], "ar-EG")
        cold.append({"seconds": time.perf_counter()-begin, "initialization_seconds": initialization,
                     "status": result["status"], "reason": result["reason"],
                     "resident_before": before, "embedding_metrics": list(runtime.client.metrics)})
    warmups=[]
    for q in questions:
        runtime.retriever.query_cache.clear()
        start=time.perf_counter(); result=runtime.chat(q["question"], "ar-EG")
        warmups.append({"seconds":time.perf_counter()-start,"status":result["status"]})
    uncached=[]
    for i in range(40):
        q=questions[i%8]; runtime.retriever.query_cache.clear()
        start=time.perf_counter(); result=runtime.chat(q["question"], "ar-EG")
        uncached.append({"id":q["id"],"seconds":time.perf_counter()-start,"status":result["status"],
                         "reason":result["reason"],"fact_ids":result["fact_ids"]})
    for q in questions: runtime.chat(q["question"], "ar-EG")
    cached=[]
    for i in range(40):
        q=questions[i%8]; start=time.perf_counter(); result=runtime.chat(q["question"], "ar-EG")
        cached.append({"seconds":time.perf_counter()-start,"status":result["status"]})
    failed=RagRuntime(replace(config,ollama_url="http://127.0.0.1:1",timeout=.25))
    failures=[]
    for _ in range(3):
        start=time.perf_counter(); result=failed.chat(questions[0]["question"])
        failures.append({"seconds":time.perf_counter()-start,"status":result["status"],"reason":result["reason"]})
    report={"answering_mode":"approved_facts","chat_model":"", "chat_calls":sum(m["operation"]=="chat" for m in runtime.client.metrics),
            "index_path":str(config.index_path),"embedding_keep_alive":"5m", "warmup_count":len(warmups),
            "cold_definition":"existing validated index, bge-m3 explicitly unloaded before each new runtime; excludes Python interpreter startup",
            "cold": {"summary":distribution(cold),"samples":cold},
            "warmups":warmups,"uncached":{"summary":distribution(uncached),"samples":uncached},
            "cached":{"summary":distribution(cached),"samples":cached},
            "dependency_outage":{"summary":distribution(failures),"samples":failures},
            "note":"Local authored workload; nearest-rank p95. No generation. Index creation cold start recorded separately in initial calibration timing."}
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({k:v["summary"] for k,v in report.items() if isinstance(v,dict) and "summary" in v}))

if __name__=="__main__": main()
