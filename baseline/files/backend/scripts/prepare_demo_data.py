"""Generate clearly fictional KB/eval from one editable company/policy definition."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from backend.rag.ingestion import load_corpus

DATA = ROOT / "backend/data"
SOURCE = DATA / "demo_company.json"


def render(source_path=SOURCE):
    raw = source_path.read_bytes()
    spec = json.loads(raw)
    values = {**spec["rules"], "company_name": spec["company_name"], "pro_name": spec["pro_name"]}
    disclaimer = f"ديمو خيالي لشركة {spec['company_name']}؛ مش سياسات طلبات الحقيقية ومفيش تنفيذ مالي أو خدمة فعلية."
    entries = []
    for p in spec["policies"]:
        entries.append({"id": p["id"], "topic": p["topic"], "title": p["title"],
                        "text": p["text_template"].format_map(values), "mock": True,
                        "status": "approved_for_demo", "last_reviewed": spec["effective_date"],
                        "source": {"evidence_type": "mock_demo_policy", "url": None,
                                   "document_ref": "backend/data/demo_company.json",
                                   "section": p["id"], "accessed_on": spec["effective_date"],
                                   "reviewed_by": "user_authorized_fictional_demo",
                                   "sha256": hashlib.sha256(raw).hexdigest()}})
    kb = {"schema_version": "2.0", "market": "EG", "language": "ar-EG", "data_kind": "fictional_demo",
          "company_name": spec["company_name"], "mock": True, "disclaimer": disclaimer,
          "status": "approved_for_demo", "accuracy_evaluation_ready": True,
          "source_notes": "Entirely invented under explicit user authorization. Academic demo only; unrelated to Talabat or any real provider.",
          "entries": entries}
    items = []
    for row in spec["evaluation"]:
        item = {k: v for k, v in row.items() if not k.endswith("_template")}
        item.update(question=row["question_template"].format_map(values),
                    expected_answer=row["expected_answer_template"].format_map(values),
                    status="approved_for_demo", mock=True)
        item["required_answer_fragments"] = [s.format_map(values) for s in row["required_answer_fragments"]]
        items.append(item)
    ev = {"schema_version": "2.0", "language": "ar-EG", "data_kind": "fictional_demo", "mock": True,
          "status": "approved_for_demo", "accuracy_evaluation_ready": True,
          "notes": "Ten authored synthetic questions: eight answerable, two unanswerable. Separate from all Hugging Face corpora. Mechanical fact coverage is not real-world accuracy or independent test-set validation.",
          "items": items}
    return kb, ev


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true", help="Regenerate active demo KB/eval after preserving original drafts")
    args = parser.parse_args()
    kb, ev = render()
    kb_path, ev_path = DATA / "talabat_kb.json", DATA / "eval.json"
    policies_path = ROOT / "backend/DEMO_POLICIES.md"
    policies_text = ("# Fictional demo policies\n\n" + kb["disclaimer"] +
                     "\n\nThese rules are invented for a local academic demo. All app paths, support contacts, payments, refunds, and subscriptions are simulated descriptions; no such services are connected. They are unrelated to real Talabat policies.\n\n" +
                     "Source of truth: `backend/data/demo_company.json`. Generated with `backend/scripts/prepare_demo_data.py --write`. Amounts are EGP, prices include tax, and hours use Cairo time.\n\n" +
                     "\n\n".join(f"## {p['id']} — {p['title']}\n\n{p['text']}" for p in kb["entries"]) + "\n")
    if args.write:
        archive = DATA / "archive/phase1_drafts"
        archive.mkdir(parents=True, exist_ok=True)
        for path in (kb_path, ev_path):
            backup = archive / path.name
            if not backup.exists():
                shutil.copy2(path, backup)
        kb_path.write_text(json.dumps(kb, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        ev["corpus_fingerprint"] = load_corpus(kb_path).fingerprint
        ev_path.write_text(json.dumps(ev, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        policies_path.write_text(policies_text, encoding="utf-8")
    else:
        ev["corpus_fingerprint"] = load_corpus(kb_path).fingerprint
        if json.loads(kb_path.read_text(encoding="utf-8")) != kb or json.loads(ev_path.read_text(encoding="utf-8")) != ev:
            raise ValueError("Generated data is stale; review edits and run --write")
        if policies_path.read_text(encoding="utf-8") != policies_text:
            raise ValueError("Generated policy documentation is stale")
    corpus = load_corpus(kb_path)
    assert len(corpus.passages) == len(kb["entries"]) == 10 and not corpus.excluded
    ids = {p.id for p in corpus.passages}
    for row in ev["items"]:
        assert set(row["relevant_kb_ids"]) <= ids
        assert set(row.get("abstention_rationale_kb_ids", [])) <= ids
        assert bool(row["relevant_kb_ids"]) == row["answerable"]
        texts = "\n".join(p.text for p in corpus.passages if p.id in row["relevant_kb_ids"])
        assert all(fragment in texts for fragment in row["required_answer_fragments"]), row["id"]
    print("PASS: 10 approved mock KB entries; 8 answerable + 2 unanswerable questions; source hashes, templates, IDs and expected facts valid.")


if __name__ == "__main__":
    main()
