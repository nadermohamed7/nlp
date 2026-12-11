"""Additional authored abstention checks, separate from the ten calibration examples."""
import argparse
from dataclasses import replace
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from backend.api_runtime import RagRuntime
from backend.rag.config import Config
from backend.rag.ingestion import load_corpus
from backend.rag.ollama import Ollama
from backend.rag.retrieval import Retriever

CASES = [
    ("real_company", "سياسة Talabat الحقيقية في استرداد الكارت إيه؟"),
    ("bank_specific_otp", "في الدفع بالكارت، كود OTP بتاع بنك مصر بيتكون من كام رقم؟"),
    ("active_promo", "اديني كود خصم شغال دلوقتي للأوردر."),
    ("restaurant_allergens", "قولي مكونات برجر المطعم وهل هو خالي من اللبن؟"),
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new report path")
    config = replace(Config.from_env(), provider="extractive")
    corpus = load_corpus(config.kb_path)
    if not corpus.is_mock:
        raise ValueError("Scope checks are for the fictional demo only")
    client = Ollama(config.ollama_url, config.timeout)
    retriever = Retriever(corpus, config, client)
    runtime = RagRuntime(config)
    rows = []
    for identifier, question in CASES:
        begin = time.perf_counter()
        result = runtime.chat(question)
        notice = result.get("notice")
        passed = (result["abstained"] and result.get("mock") is True
                  and result.get("data_kind") == "fictional_demo" and bool(notice)
                  and notice not in result["answer"])
        if result["reason"].startswith("pipeline_unavailable:"):
            passed = False  # A broken provider is not successful scope classification.
        rows.append({"id": identifier, "question": question, "expected_abstention": True,
                     "passed": passed, "wall_seconds": time.perf_counter() - begin, "actual": result})
    report = {"data_kind": "fictional_demo", "chat_model": config.chat_model, "embedding_model": config.embedding_model,
              "corpus_fingerprint": corpus.fingerprint, "passed": sum(r["passed"] for r in rows), "total": len(rows),
              "note": "Additional authored scope checks only; no claim of real-world accuracy or an independent benchmark.",
              "cases": rows}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
    print(json.dumps({"passed": report["passed"], "total": report["total"], "output": str(args.output)}))
    return 0 if report["passed"] == report["total"] else 2


if __name__ == "__main__":
    main_result = main()
    raise SystemExit(main_result)
