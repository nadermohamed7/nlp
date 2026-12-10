"""Inspect demo-only threshold tradeoffs from one batched local embedding call."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from backend.rag.config import BACKEND, Config
from backend.rag.ingestion import load_corpus
from backend.rag.normalization import normalize
from backend.rag.ollama import Ollama
from backend.rag.retrieval import Retriever


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new report path")
    config = Config.from_env()
    corpus = load_corpus(config.kb_path)
    if not corpus.is_mock:
        raise ValueError("This calibration script is for the fictional demo only")
    questions = json.loads((BACKEND / "data/calibration_facts.json").read_text(encoding="utf-8"))["items"]
    client = Ollama(config.ollama_url, config.timeout)
    retriever = Retriever(corpus, config, client)
    index = retriever.build()
    vectors = client.embed([normalize(q["question"]) for q in questions], config.embedding_model)
    found = retriever.collection.query(query_embeddings=vectors, n_results=config.top_k, include=["distances"])
    rankings = [{"id": q["id"], "answerable": q["answerable"], "gold_ids": q["relevant_kb_ids"],
                 "candidates": [{"id": i, "score": round(1 - d, 6)} for i, d in zip(found["ids"][n], found["distances"][n])]}
                for n, q in enumerate(questions)]
    sweep = []
    for threshold in (0.35, 0.4, 0.45, 0.5, 0.55, 0.6, 0.65):
        hits = recall = false_positives = 0
        for row in rankings:
            selected = {h["id"] for h in row["candidates"] if h["score"] >= threshold}
            if row["answerable"]:
                gold = set(row["gold_ids"])
                hits += int(bool(gold & selected))
                recall += len(gold & selected) / len(gold)
            else:
                false_positives += int(bool(selected))
        positive = sum(q["answerable"] for q in questions)
        negative = len(questions) - positive
        sweep.append({"threshold": threshold, "hit_at_k": hits / positive,
                      "mean_recall_at_k": recall / positive,
                      "unanswerable_retrieval_false_positive_rate": false_positives / negative})
    report = {"data_kind": "fictional_demo", "corpus_fingerprint": corpus.fingerprint,
              "measurement": "single normalized query, first top_k candidates, separate diagnostic from release multi-query orchestration",
              "k": config.top_k, "index_validation": index, "embedding_model": config.embedding_model,
              "note": "Calibration on the authored synthetic demonstration set only; not held-out or real-world accuracy. A retrieval false positive still requires the answerability gate to abstain.",
              "rankings": rankings, "threshold_sweep": sweep, "embedding_metrics": client.metrics}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
    print(json.dumps({"output": str(args.output), "threshold_sweep": sweep}, indent=2))


if __name__ == "__main__":
    main()
