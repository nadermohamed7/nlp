"""Approved-facts evaluation. Dependency failures never count as correct refusals."""
import json
import time
from pathlib import Path
from .answering import answer
from .facts import load_catalog, ensure_complete


def evaluate(path: Path, retriever, config, ollama, *, runtime=None):
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    items = data.get("items")
    if not isinstance(items, list):
        raise ValueError("Evaluation items must be a list")
    catalog = load_catalog(config.kb_path, retriever.corpus) if retriever.corpus.is_mock else None
    if catalog:
        ensure_complete(catalog, retriever.corpus)
    if runtime is None and retriever.corpus.is_mock:
        from ..api_runtime import RagRuntime
        runtime = RagRuntime(config, client_factory=lambda *_: ollama,
                             retriever_factory=lambda *_: retriever)
    expected = "approved_for_demo" if retriever.corpus.is_mock else "reviewed_approved"
    eligible = (data.get("accuracy_evaluation_ready") is True and data.get("status") == expected
                and data.get("corpus_fingerprint") == retriever.corpus.fingerprint
                and (not retriever.corpus.is_mock or (data.get("mock") is True and data.get("data_kind") == "fictional_demo")))
    fact_ids = {f.id for f in catalog.facts} if catalog else set()
    policy_ids = {p.id for p in retriever.corpus.passages}
    rows, seen = [], set()
    for item in items:
        if not item.get("id") or item["id"] in seen:
            raise ValueError("Missing or duplicate evaluation id")
        seen.add(item["id"])
        for key in ("question", "expected_answer"):
            if not isinstance(item.get(key), str) or not item[key].strip():
                raise ValueError("Missing evaluation " + key)
        if not isinstance(item.get("relevant_kb_ids"), list):
            raise ValueError("relevant_kb_ids must be a list")
        for key in ("required_fact_ids", "allowed_fact_ids", "forbidden_fact_ids"):
            if key in item and (not isinstance(item[key], list) or not set(item[key]) <= fact_ids):
                raise ValueError("Unknown or invalid " + key)
        if not set(item["relevant_kb_ids"]) <= policy_ids:
            if eligible:
                raise ValueError("Unknown relevant evidence")
        for group in item.get("acceptable_evidence_sets", []):
            if not isinstance(group, list) or not set(group) <= policy_ids:
                raise ValueError("Unknown acceptable evidence")
        start = time.perf_counter()
        context_options = {"context": item["context"]} if item.get("context") else {}
        actual = (runtime.chat(item["question"], item.get("reply_language", "auto"), **context_options) if runtime else
                  answer(item["question"], retriever, config, ollama,
                         reply_language=item.get("reply_language", "auto"), catalog=catalog))
        elapsed = time.perf_counter() - start
        scored = (eligible and item.get("status") == expected and type(item.get("answerable")) is bool
                  and (not catalog or (item.get("mock") is True and all(key in item for key in (
                      "required_fact_ids", "allowed_fact_ids", "forbidden_fact_ids",
                      "expected_language", "expected_status", "acceptable_evidence_sets")))))
        available = actual.get("status") != "unavailable"
        required = set(item.get("required_fact_ids", []))
        forbidden = set(item.get("forbidden_fact_ids", []))
        facts = set(actual.get("fact_ids", []))
        allowed = set(item.get("allowed_fact_ids", required))
        candidates = actual.get("candidate_ids", actual.get("retrieved_ids", []))
        evidence = item.get("acceptable_evidence_sets", [item["relevant_kb_ids"]])
        checks = {
            "required_facts": required <= facts and (not item.get("answerable", False) or not actual["abstained"]),
            "forbidden_facts": not bool(forbidden & facts),
            "no_extra_facts": not bool(facts - allowed) if "required_fact_ids" in item else None,
            "language": actual.get("language") == item.get("expected_language", actual.get("language")),
            "status": actual.get("status") == item.get("expected_status", "answered" if item.get("answerable", False) else "unsupported"),
            "evidence": (any(set(group) <= set(actual["retrieved_ids"]) for group in evidence)
                         if item.get("answerable", False) else not actual["sources"]),
        }
        rows.append({"id": item["id"], "question": item["question"], "scored": scored,
                     "available": available, "seconds": elapsed, "candidate_count": len(candidates),
                     "candidate_ids": candidates, "checks": checks,
                     "extra_fact_ids": sorted(facts - allowed),
                     "passed": scored and available and all(v is not False for v in checks.values()),
                     "expected_status": item.get("expected_status", "answered" if item.get("answerable") else "unsupported"), "diagnostic": actual, "answerable": item.get("answerable", False), "answer_review": {"actual": actual},
                     "hit_at_3": bool(set(item["relevant_kb_ids"]) & set(candidates[:3]))})
    scored = [r for r in rows if r["scored"]]
    supported = [r for r in scored if r["answerable"]]
    unsupported = [r for r in scored if r["expected_status"] == "unsupported"]
    clarification = [r for r in scored if r["expected_status"] == "clarification"]
    return {"status": "scored" if len(scored) == len(items) else "not_scored",
            "split": data.get("split", "legacy_authored"), "answering_mode": "approved_facts",
            "corpus_fingerprint": retriever.corpus.fingerprint, "total": len(items), "scored": len(scored),
            "skipped": len(items) - len(scored),
            "retrieval_metrics": {"measured_k": 3, "answerable_count": len(supported), "unanswerable_count": len(unsupported),
                                  "hit_at_k": sum(r["hit_at_3"] for r in supported)/len(supported) if supported else None,
                                  "false_positive_rate": sum(bool(r["candidate_ids"]) for r in unsupported)/len(unsupported) if unsupported else None},
            "execution_errors": sum(not r["available"] for r in scored),
            "retrieval": {"per_query_candidates": min(max(config.top_k, 5), len(retriever.corpus.passages)),
                          "max_queries": 4, "merged_candidate_counts": [r["candidate_count"] for r in rows],
                          "effective_floor": max(.20, min(config.min_similarity, .45) - .20),
                          "hit_at_3": sum(r["hit_at_3"] for r in supported) / len(supported) if supported else None,
                          "measurement": "first three merged candidates only; guarded refusals skip retrieval"},
            "metrics": {"passed": sum(r["passed"] for r in scored),
                        "supported_count": len(supported), "unsupported_count": len(unsupported),
                        "clarification_count": len(clarification),
                        "correct_clarification": sum(r["available"] and r["checks"]["status"] for r in clarification),
                        "fact_coverage_passes": sum(r["available"] and r["checks"]["required_facts"] for r in supported),
                        "language_passes": sum(r["available"] and r["checks"]["language"] for r in scored),
                        "extra_fact_cases": sum(bool(r["extra_fact_ids"]) for r in scored),
                        "false_refusals": sum(r["available"] and r["answer_review"]["actual"]["abstained"] for r in supported),
                        "correct_unsupported": sum(r["available"] and r["checks"]["status"] and r["answer_review"]["actual"]["abstained"] for r in unsupported),
                        "unsupported_capability_answers": sum(r["available"] and not r["answer_review"]["actual"]["abstained"] for r in unsupported)},
            "note": "Authored fictional-demo labels; not real-world accuracy. Unavailable results fail all-case acceptance.",
            "results": rows}
