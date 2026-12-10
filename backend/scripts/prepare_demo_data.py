"""Generate clearly fictional KB/eval/facts from one editable company definition."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from backend.rag.facts import ensure_complete, load_catalog
from backend.rag.ingestion import load_corpus

DATA = ROOT / "backend/data"
SOURCE = DATA / "demo_company.json"


def render(source_path=SOURCE):
    source_ref = source_path.resolve().relative_to(ROOT).as_posix()
    raw = source_path.read_bytes()
    spec = json.loads(raw)
    values = {**spec["rules"], "company_name": spec["company_name"], "pro_name": spec["pro_name"]}
    notices = spec["localization"]["notices"]
    disclaimer = notices["ar-EG"]
    entries = []
    for p in spec["policies"]:
        entries.append({"id": p["id"], "topic": p["topic"], "title": p["title"],
                        "text": p["text_template"].format_map(values), "mock": True,
                        "status": "approved_for_demo", "last_reviewed": spec["effective_date"],
                        "source": {"evidence_type": "mock_demo_policy", "url": None,
                                   "document_ref": source_ref,
                                   "section": p["id"], "accessed_on": spec["effective_date"],
                                   "reviewed_by": "user_authorized_fictional_demo",
                                   "sha256": hashlib.sha256(raw).hexdigest()}})
    kb = {"schema_version": "3.0", "market": "EG", "language": "ar-EG", "data_kind": "fictional_demo",
          "company_name": spec["company_name"], "mock": True, "disclaimer": disclaimer,
          "status": "approved_for_demo", "accuracy_evaluation_ready": True,
          "facts_source": {"document_ref": source_ref,
                           "sha256": hashlib.sha256(raw).hexdigest()},
          "localization": spec["localization"], "topic_aliases": spec["topic_aliases"],
          "facts": spec["facts"],
          "source_notes": "Entirely invented under explicit user authorization. Academic demo only; unrelated to any real provider.",
          "entries": entries}
    items = []
    for row in spec["evaluation"]:
        item = {k: v for k, v in row.items() if not k.endswith("_template")}
        item.update(question=row["question_template"].format_map(values),
                    expected_answer=row["expected_answer_template"].format_map(values),
                    status="approved_for_demo", mock=True)
        item["required_answer_fragments"] = [s.format_map(values) for s in row["required_answer_fragments"]]
        items.append(item)
    ev = {"schema_version": "3.0", "language": "ar-EG", "data_kind": "fictional_demo", "mock": True,
          "status": "approved_for_demo", "accuracy_evaluation_ready": True,
          "notes": "Ten authored synthetic questions: eight answerable, two unanswerable. Separate from all Hugging Face corpora. Mechanical fact coverage is not real-world accuracy or independent test-set validation.",
          "items": items}
    return kb, ev



def policy_document(kb):
    return ("# Fictional demo policies\n\n" + kb["disclaimer"] +
                     "\n\nThese rules are invented for a local academic demo. All app paths, support contacts, payments, refunds, and subscriptions are simulated descriptions; no such services are connected. They are unrelated to any real company or policy.\n\n" +
                     f"Source of truth: `{kb['facts_source']['document_ref']}`. Generated with `backend/scripts/prepare_demo_data.py --write`. Amounts are EGP, prices include tax, and hours use Cairo time.\n\n" +
                     "\n\n".join(f"## {p['id']} — {p['title']}\n\n{p['text']}" for p in kb["entries"]) + "\n")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true", help="Regenerate active demo KB/eval after preserving original drafts")
    parser.add_argument('--source', type=Path, default=SOURCE)
    parser.add_argument('--output-dir', type=Path, default=DATA)
    args = parser.parse_args()
    kb, ev = render(args.source)
    kb_path, ev_path = args.output_dir / "talabat_kb.json", args.output_dir / "eval.json"
    policies_path = ROOT / "backend/DEMO_POLICIES.md" if args.output_dir == DATA else args.output_dir / 'DEMO_POLICIES.md'
    policies_text = policy_document(kb)
    if args.write:
        args.output_dir.mkdir(parents=True, exist_ok=True)
        if args.output_dir != DATA and any(p.exists() for p in (kb_path, ev_path, policies_path)):
            raise FileExistsError('Versioned outputs already exist; choose a new release directory')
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
    catalog = load_catalog(kb_path, corpus)
    ensure_complete(catalog, corpus)
    assert len(corpus.passages) == len(kb["entries"]) == len(json.loads(args.source.read_bytes())['policies']) and not corpus.excluded
    assert len(catalog.facts) == len(kb["facts"]) >= 10
    ids = {p.id for p in corpus.passages}
    for row in ev["items"]:
        assert set(row["relevant_kb_ids"]) <= ids
        assert set(row.get("abstention_rationale_kb_ids", [])) <= ids
        assert bool(row["relevant_kb_ids"]) == row["answerable"]
        texts = "\n".join(p.text for p in corpus.passages if p.id in row["relevant_kb_ids"])
        assert all(fragment in texts for fragment in row["required_answer_fragments"]), row["id"]
    print(f"PASS: {len(corpus.passages)} approved mock KB entries; {len(catalog.facts)} reviewed atomic facts; "
          "three localized renderings each; source hashes, templates, IDs and expected facts valid.")


if __name__ == "__main__":
    main()
