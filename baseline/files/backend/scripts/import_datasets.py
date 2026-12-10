"""Import the support-domain Hugging Face datasets used by the backend corpus.

Downloads each dataset into the project-local Hugging Face cache
(``backend/.hf_cache``) and writes an inspection report so the later
normalization / RAG steps know exactly what arrived.

Run from the project root:

    HF_HOME=backend/.hf_cache backend/.venv/Scripts/python.exe \
        backend/scripts/import_datasets.py

All three sources are public: no Hugging Face login or token is required.
"""

from __future__ import annotations

import json
import os
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPORT_PATH = BACKEND_DIR / "data" / "dataset_import_report.json"
SAMPLES_DIR = BACKEND_DIR / "data" / "samples"

# Set the caches before importing datasets so everything stays in the project.
# HF_HOME holds the downloaded hub files; HF_DATASETS_CACHE holds the prepared
# Arrow files. The latter must stay short: datasets embeds the cache path in its
# lock-file names, and Windows rejects paths longer than 260 characters.
os.environ.setdefault("HF_HOME", str(BACKEND_DIR / ".hf_cache"))
os.environ.setdefault("HF_DATASETS_CACHE", str(BACKEND_DIR / ".ds"))
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

from datasets import load_dataset  # noqa: E402  (import after HF_HOME is set)

SAMPLE_ROWS = 5

DATASETS = [
    {
        "key": "arabic_rag_support_25k",
        "repo_id": "oddadmix/arabic-rag-support-25K",
        "language": "ar",
        "role": "Arabic customer-support RAG question/answer pairs",
    },
    {
        "key": "egyptian_sft_mixture",
        "repo_id": "MBZUAI-Paris/Egyptian-SFT-Mixture",
        "language": "arz",
        "role": "Egyptian Arabic SFT mixture (instruction/chat data)",
    },
    {
        "key": "bitext_customer_support",
        "repo_id": "bitext/Bitext-customer-support-llm-chatbot-training-dataset",
        "language": "en",
        "role": "English customer-support intent/response corpus",
        # The CSV filename is 72 characters long, which pushes the hub snapshot
        # path past the Windows 260-character limit. Downloading it into a short
        # local directory first avoids that limit.
        "local_dir": "data/raw/bitext",
        "loader": "csv",
    },
]


def jsonable(value):
    """Make a dataset row value safe for json.dump."""
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return str(value)


def flatten_paths(value) -> list[str]:
    """Collect file paths from the nested cache_files structures datasets uses."""
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [p for v in value.values() for p in flatten_paths(v)]
    if isinstance(value, (list, tuple)):
        return [p for v in value for p in flatten_paths(v)]
    return []


def describe(ds) -> dict:
    """Split names, row counts and column types for a DatasetDict."""
    splits = {}
    features = {}
    for name, split in ds.items():
        splits[name] = len(split)
        for column, feature in split.features.items():
            features.setdefault(column, str(feature))
    return {"splits": splits, "features": features}


def write_samples(key: str, ds) -> str | None:
    """Save the first rows of every split as JSONL for quick inspection."""
    SAMPLES_DIR.mkdir(parents=True, exist_ok=True)
    path = SAMPLES_DIR / f"{key}.jsonl"
    rows_written = 0
    with path.open("w", encoding="utf-8") as handle:
        for split_name, split in ds.items():
            for i in range(min(SAMPLE_ROWS, len(split))):
                row = {"_split": split_name, "_index": i}
                row.update({k: jsonable(v) for k, v in split[i].items()})
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")
                rows_written += 1
    if rows_written == 0:
        path.unlink(missing_ok=True)
        return None
    return str(path.relative_to(BACKEND_DIR))


def load_spec(spec: dict):
    """Load a dataset, copying to a short local path when MAX_PATH demands it."""
    if "local_dir" not in spec:
        return load_dataset(spec["repo_id"])

    from huggingface_hub import snapshot_download

    local_dir = BACKEND_DIR / spec["local_dir"]
    snapshot_download(repo_id=spec["repo_id"], repo_type="dataset", local_dir=str(local_dir))
    data_files = sorted(
        str(path)
        for path in local_dir.iterdir()
        if path.suffix.lower() in {".csv", ".json", ".jsonl", ".parquet"}
    )
    if not data_files:
        raise FileNotFoundError(f"no data files found in {local_dir}")
    return load_dataset(spec["loader"], data_files=data_files)


def import_one(spec: dict) -> dict:
    entry = {
        "key": spec["key"],
        "repo_id": spec["repo_id"],
        "language": spec["language"],
        "role": spec["role"],
    }
    print(f"\n==> {spec['repo_id']}", flush=True)
    try:
        ds = load_spec(spec)
        entry.update(describe(ds))
        entry["cache_files"] = [
            str(Path(p).relative_to(BACKEND_DIR)) if str(p).startswith(str(BACKEND_DIR)) else str(p)
            for p in flatten_paths(getattr(ds, "cache_files", []))
            if p.endswith((".arrow", ".parquet"))
        ]
        entry["sample_file"] = write_samples(spec["key"], ds)
        entry["status"] = "imported"
        print(f"    ok: {entry['splits']}", flush=True)
    except Exception as exc:  # keep the other imports going
        entry["status"] = "failed"
        entry["error"] = f"{type(exc).__name__}: {exc}"
        traceback.print_exc()
    return entry


def main() -> int:
    print(f"Hub cache:      {os.environ['HF_HOME']}")
    print(f"Datasets cache: {os.environ['HF_DATASETS_CACHE']}")
    results = [import_one(spec) for spec in DATASETS]

    report = {
        "schema_version": "1.0",
        "imported_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "hf_home": os.environ["HF_HOME"],
        "hf_datasets_cache": os.environ["HF_DATASETS_CACHE"],
        "sample_rows_per_split": SAMPLE_ROWS,
        "datasets": results,
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print("\n--- summary ---")
    for entry in results:
        if entry["status"] == "imported":
            print(f"{entry['repo_id']:65} {entry['splits']}")
        else:
            print(f"{entry['repo_id']:65} FAILED {entry['error']}")
    print(f"\nReport: {REPORT_PATH}")

    return 0 if all(e["status"] == "imported" for e in results) else 1


if __name__ == "__main__":
    sys.exit(main())
