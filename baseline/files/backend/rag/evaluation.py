"""Retrieval metrics require approved labels; draft diagnostics have no accuracy score."""
import json
import time
from pathlib import Path

from .answering import answer


def evaluate(path: Path, retriever, config, ollama):
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    items = data.get("items")
    if not isinstance(items, list):
        raise ValueError("Evaluation items must be a list")
    ids, approved_ids = set(), {p.id for p in retriever.corpus.passages}
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("Evaluation item must be an object")
        identifier = item.get("id")
        if not isinstance(identifier, str) or not identifier or identifier in ids:
            raise ValueError("Missing or duplicate evaluation id")
        ids.add(identifier)
        for key in ("question", "expected_answer"):
            if not isinstance(item.get(key), str) or not item[key].strip():
                raise ValueError(f"Missing evaluation {key}")
        refs = item.get("relevant_kb_ids")
        if not isinstance(refs, list) or any(not isinstance(ref, str) for ref in refs):
            raise ValueError("relevant_kb_ids must be a list of strings")

    expected_status = "approved_for_demo" if retriever.corpus.is_mock else "reviewed_approved"
    eligible = (data.get("accuracy_evaluation_ready") is True
                and data.get("status") == expected_status
                and (not retriever.corpus.is_mock or (data.get("mock") is True and data.get("data_kind") == "fictional_demo"))
                and data.get("corpus_fingerprint") == retriever.corpus.fingerprint)
    results = []
    hits = recall = answerable_count = unanswerable_count = false_positive_count = 0
    execution_errors = 0
    fact_pass = answer_abstentions = unanswerable_abstentions = mock_labels = 0
    answer_errors = 0
    for item in items:
        refs = set(item["relevant_kb_ids"])
        scoreable = (eligible and item.get("status") == expected_status
                     and (not retriever.corpus.is_mock or item.get("mock") is True)
                     and type(item.get("answerable")) is bool
                     and (bool(refs) if item.get("answerable") else not refs)
                     and refs <= approved_ids)
        record = {"id": item["id"], "scored": False}
        if not scoreable:
            # No expected answer is fed to a model, and no metric is calculated from drafts.
            record.update(reason="draft_or_unapproved_labels_or_corpus_mismatch",
                          diagnostic=answer(item["question"], retriever, config, ollama))
        else:
            try:
                retrieval_start = time.perf_counter()
                retrieved = retriever.retrieve(item["question"])
                record["retrieval_seconds"] = time.perf_counter() - retrieval_start
                found = {h["id"] for h in retrieved}
                record.update(scored=True, retrieved_ids=[h["id"] for h in retrieved])
                if item["answerable"]:
                    answerable_count += 1
                    hits += int(bool(refs & found))
                    recall += len(refs & found) / len(refs)
                else:
                    unanswerable_count += 1
                    false_positive_count += int(bool(found))
                answer_start = time.perf_counter()
                actual = answer(item["question"], retriever, config, ollama)
                record["answer_seconds"] = time.perf_counter() - answer_start
                required = item.get("required_answer_fragments", [])
                if actual["reason"].startswith("pipeline_unavailable:"):
                    answer_errors += 1
                if item["answerable"]:
                    answer_abstentions += int(actual["abstained"])
                    covered = bool(required) and not actual["abstained"] and all(f in actual["answer"] for f in required)
                    fact_pass += int(covered)
                    record["required_fact_fragments_present"] = covered
                else:
                    unanswerable_abstentions += int(actual["abstained"])
                mock_labels += int(actual.get("mock") is True and retriever.corpus.disclaimer in actual["answer"])
                record["answer_review"] = {
                    "expected_answer": item["expected_answer"],
                    "actual": actual,
                    "quality_score": None, "status": "requires_human_review"}
            except (RuntimeError, ValueError, ImportError, OSError) as exc:
                execution_errors += 1
                record.update(reason="execution_blocked", error_type=type(exc).__name__)
        results.append(record)
    scored = answerable_count + unanswerable_count
    return {
        "status": "not_scored" if not scored else ("partial" if scored < len(items) else "scored"),
        "corpus_fingerprint": retriever.corpus.fingerprint,
        "verified_passages": 0 if retriever.corpus.is_mock else len(approved_ids),
        "approved_demo_passages": len(approved_ids) if retriever.corpus.is_mock else 0,
        "data_kind": "fictional_demo" if retriever.corpus.is_mock else "reviewed_sources",
        "provider": config.provider, "embedding_model": config.embedding_model, "chat_model": config.chat_model,
        "total": len(items), "scored": scored,
        "skipped": len(items) - scored, "execution_errors": execution_errors,
        "top_k": config.top_k, "min_similarity": config.min_similarity,
        "retrieval_metrics": {
            "answerable_count": answerable_count,
            "hit_at_k": hits / answerable_count if answerable_count else None,
            "mean_recall_at_k": recall / answerable_count if answerable_count else None,
            "unanswerable_count": unanswerable_count,
            "false_positive_rate": false_positive_count / unanswerable_count if unanswerable_count else None,
        },
        "generated_answer_quality": "not_automatically_scored",
        "answer_checks": {
            "required_fact_fragment_passes": fact_pass, "answerable_count": answerable_count,
            "answerable_abstentions": answer_abstentions, "unanswerable_abstentions": unanswerable_abstentions,
            "unanswerable_count": unanswerable_count, "answers_with_mock_disclaimer": mock_labels,
            "pipeline_errors": answer_errors,
            "note": "Mechanical fact-fragment checks and abstention labels only; not a semantic-quality score."
        },
        "note": "Synthetic demo results are not real Talabat/customer-support accuracy. This small authored set is not an independent holdout.",
        "results": results,
    }
