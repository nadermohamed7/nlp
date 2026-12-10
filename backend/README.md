# Current fictional academic demo

This is a local academic demo for **devX support hub**, a fictional company. The user authorized mock policies; real-company source approval is not required. The active KB contains ten approved-for-demo policies, with 32 reviewable atomic facts and localized Egyptian Arabic, MSA and English renderings. Every backend reply identifies the rules as fictional. Deterministic answering is enabled by default; chat generation is disabled and no chat model is required. The whole-service kill switch is `RAG_SERVICE_ENABLED=false`.

Start with [APPROVED_FACTS_RUNBOOK.md](APPROVED_FACTS_RUNBOOK.md) for the connected React text chat, [DEMO_RUNBOOK.md](DEMO_RUNBOOK.md), and [DEMO_POLICIES.md](DEMO_POLICIES.md). The exact rules and names live in `data/demo_company.json`; regenerate and validate with `backend/.venv/Scripts/python.exe backend/scripts/prepare_demo_data.py --write`. Original drafts are under `data/archive/phase1_drafts/`. All previous reports and dataset artifacts are preserved. Both React chat surfaces now use the local API; image generation, the Gemini service/SDK and frontend API-key injection are removed. [PHASE4.md](PHASE4.md) records the unchanged FastAPI contract and backend checks. Historical phase reports below describe earlier states.

The following Phase 1/import documentation is preserved as a historical record; its statements about no pipeline having been built describe that earlier stage.

# Phase 1: draft support data (historical)

This directory contains data preparation only. No RAG pipeline, vector index, embeddings, FastAPI application, Ollama integration, or React integration has been built or tested. The only Python packages installed are `datasets` and `huggingface_hub`, in `backend/.venv`, for importing the datasets below; no models were installed or run.

```text
backend/
  README.md
  requirements.txt       # datasets, huggingface_hub
  scripts/
    import_datasets.py   # downloads the three datasets + writes the report
  data/
    talabat_kb.json
    eval.json
    dataset_import_report.json   # splits, columns, cache files per dataset
    samples/                     # first 5 rows of every split, per dataset
    raw/bitext/                  # local copy of the Bitext CSV (git-ignored)
```

`backend/` is at the existing React workspace root, alongside `components/` and `services/`. There is no separate frontend directory in the supplied project. This placement keeps all Phase 1 files within the workspace without moving the React project.

## Imported Hugging Face datasets

`scripts/import_datasets.py` downloads the three support-domain sources and records what arrived. All three repositories are public, so no `huggingface-cli login` or token is needed; the login comments in Hugging Face's copy-paste snippets are boilerplate.

```bash
backend/.venv/Scripts/python.exe backend/scripts/import_datasets.py
```

To recreate the environment: `python -m venv backend/.venv` then `backend/.venv/Scripts/python.exe -m pip install -r backend/requirements.txt`.

| Dataset | Splits (rows) | Columns | Language |
| --- | --- | --- | --- |
| `oddadmix/arabic-rag-support-25K` | train 27,427 · test 500 | `id`, `company_id`, `company`, `domain`, `country`, `chunks` (list), `question`, `answer`, `answerable`, `gold_chunk_ids` (list), `question_type`, `tone`, `n_tokens` | ar |
| `MBZUAI-Paris/Egyptian-SFT-Mixture` | train 1,817,288 · test 35,838 | `messages` (list of `{role, content}`), `dataset`, `id`, `length_tokens` | arz |
| `bitext/Bitext-customer-support-llm-chatbot-training-dataset` | train 26,872 | `flags`, `instruction`, `category`, `intent`, `response` | en |

`arabic-rag-support-25K` is the most directly usable source for retrieval: each row already pairs a question with an answer plus the source `chunks` and the `gold_chunk_ids` that answered it, so its `chunks` are candidate knowledge-base documents and its `gold_chunk_ids` give retrieval targets. It is general Arabic (companies across several countries), not Talabat- or Egypt-specific. `Egyptian-SFT-Mixture` is Egyptian Arabic instruction data with no retrieval pairs. Bitext is English support intents/responses — useful as a schema reference and for cross-lingual evaluation only, not as Arabic policy text.

Nothing here changes `talabat_kb.json` or `eval.json`; the placeholder entries and the `accuracy_evaluation_ready: false` flag stand. None of these datasets supplies Talabat Egypt refund or Talabat Pro policy.

To reuse the downloaded copies without re-downloading them, point the caches at the project before importing `datasets`:

```python
import os
os.environ["HF_HOME"] = "backend/.hf_cache"
os.environ["HF_DATASETS_CACHE"] = "backend/.ds"

from datasets import load_dataset
arabic_rag = load_dataset("oddadmix/arabic-rag-support-25K")        # train 27,427 / test 500
egyptian = load_dataset("MBZUAI-Paris/Egyptian-SFT-Mixture")          # train 1,817,288 / test 35,838

# Bitext must be read from the local copy on Windows (see "Windows path limits").
bitext = load_dataset(
    "csv",
    data_files=["backend/data/raw/bitext/Bitext_Sample_Customer_Support_Training_Dataset_27K_responses-v11.csv"],
)                                                                    # train 26,872
```

Without the two variables, `datasets` falls back to the default user cache under `~/.cache/huggingface` and downloads everything again. Loading the two cached hub datasets takes 2–4 seconds each.

### Where the files live

- `backend/.hf_cache/` — downloaded hub files (1.9 GB, mostly the Egyptian parquet shards).
- `backend/.ds/` — Arrow files prepared by `datasets` (3.7 GB); `load_dataset` reads from here on later runs.
- `backend/data/raw/bitext/` — local copy of the Bitext CSV (19 MB).
- `backend/data/dataset_import_report.json` — row counts, column types and cache paths per dataset.
- `backend/data/samples/<key>.jsonl` — the first five rows of every split for quick inspection.

All three caches are git-ignored; expect roughly 5.6 GB of disk for the downloaded data.

### Windows path limits

Two limits in the 260-character `MAX_PATH` bit during the first import, and the script works around both:

- The Arrow cache is set to `backend/.ds` rather than left under `HF_HOME`, because `datasets` embeds the cache path in its lock-file names.
- Bitext is downloaded with `snapshot_download` into `data/raw/bitext` and then loaded as CSV, because its 72-character CSV filename makes the hub snapshot path too long to symlink.

If a re-run fails on a cache path, delete the affected directory under `backend/.hf_cache/hub/` and run again; the script rebuilds it.

## Inspection before changes

- The root README only lists Node.js as a prerequisite. The project uses React 19, TypeScript, Vite 6, and `@google/genai`.
- No AGENTS.md, Plan 1 notes, Python code, or notebooks were found in the project or the neighboring `nlp` directory. Ancestor AGENTS.md paths were also checked. Neighboring teaching materials are PDFs; their contents were not reviewed. No existing RAG technologies or notebook data structure could be established. Provide the missing notebook or its path before planning reuse.
- `components/Features.tsx` advertises RAG and order-history awareness, but no retrieval or order-history integration was found. UI claims and statistics are not policy evidence.
- `services/geminiService.ts` creates an SDK chat using `gemini-2.5-flash`, a system instruction, and temperature 0.7. Both `ChatPage.tsx` and `ChatWidget.tsx` call `sendMessageStream({ message: userText })`, concatenate `chunk.text`, and store messages as `{ role: 'user' | 'model', text, image?, timestamp: Date }`. There is no existing custom HTTP request/response contract. The image branch calls `generateImage(prompt, size)` and returns a PNG data URL or null, using a separate Gemini image model.
- The system instruction asks the assistant to invent a promo code. That instruction is not a verified promotion and was not used as knowledge. Review this conflict before any later grounded-answer integration. The service and UI remain unchanged.
- Before changes, `git status --short` returned `fatal: not a git repository (or any of the parent directories): .git`. A Git diff or clean/dirty state cannot be reported for this supplied directory; no repository was initialized.

## Evidence and limitations

Eight short KB entries are paraphrases supported by indexed excerpts from the [official Talabat Egypt FAQ](https://www.talabat.com/egypt/faq), inspected on 2026-11-29. Opening the full FAQ returned HTTP 403. Their status is `source_backed_draft_requires_review`, not fully verified current policy. `source.section` gives a paraphrased topic locator rather than a verbatim heading; `source.evidence_type` records the access limitation. `last_reviewed` records the excerpt review date, not a policy effective date.

Two slots, `kb-009` and `kb-010`, are explicitly labeled placeholders for refunds and Talabat Pro. Their sources and review dates are null. They establish no policy and require user confirmation with supporting evidence. Refund snippets were not adopted as Egypt policy; Pro terms were not established. No refund amounts, fixed delivery guarantees, subscription terms, or active discount codes have been supplied.

The ten Egyptian Arabic evaluation questions are drafts. **This set is not yet suitable for accuracy evaluation**, including the eight source-backed topics, until source and answer review is complete. The last two answers are proposed abstentions for missing evidence, not policy answers. No retrieval or model evaluation has been run.

## Review or provide before Phase 2

1. Confirm Egypt as the target market and Egyptian Arabic as the answer language; both are working assumptions from the request.
2. Review `kb-001` through `kb-008` against the current Egypt app or an accessible official source. Confirm navigation labels, payment availability, and the Arabic paraphrases. Provide dated official extracts or screenshots if the FAQ remains inaccessible.
3. For refunds, provide approved Egypt documentation covering eligibility (including missing/wrong items and cancellations), request steps, refund destination, payment-specific processing times, and any amount or fee rules. Until supported, these details remain unknown.
4. For Talabat Pro, confirm whether it is offered in Egypt and provide approved prices/currency, billing period, benefits, eligibility/exclusions, renewal, cancellation, and any refund terms. Confirm an explicit out-of-scope decision if it should not be covered.
5. Review all ten draft questions, their reference answers, and KB links. Replace the placeholder answers after evidence is available, or explicitly exclude those topics from accuracy scoring. Approve the final evaluation scope and acceptable answer wording.
6. Supply the referenced Plan 1 and existing RAG notebook/code (or confirm they are unavailable), including source-data samples with personal information removed. Their technologies and schema are currently unknown.
7. Confirm where the actual Git repository is, if change tracking is expected. Review the existing invented-promotion instruction and unsupported UI claims as later work; Phase 1 does not alter them.

## Maintaining the files later

Both files are UTF-8 JSON objects with `schema_version` and metadata. KB records live in `entries`; evaluation records live in `items`.

- Add a KB entry with a unique stable `id`, `topic`, `title`, concise `text`, `source` object (`url`, `section`, `evidence_type`), `last_reviewed` (ISO date or null), and `status`. Use an official Egypt source or an identified, approved project document. Keep market-specific claims separate; do not generalize policies from another country.
- Use `placeholder_requires_user_confirmation` for missing evidence, prefix the title with `PLACEHOLDER`, state exactly what is missing, and leave source/date null. Do not place proposed policy in the text as fact. Future retrieval must exclude placeholders; no filtering implementation exists yet.
- After reviewing evidence, replace a placeholder with supported content and its source/date. Adopt an explicit approved status such as `reviewed_approved` only after actual review; do not relabel drafts merely to make a pipeline run.
- Add an evaluation item with a unique `id`, an Egyptian Arabic `question`, a source-supported `expected_answer`, and `relevant_kb_ids` that resolve to existing KB records. These IDs express intended relevance, not measured retrieval performance. Avoid private order data and invented order states.
- Keep `accuracy_evaluation_ready` false while placeholders or unapproved answers remain in the evaluation scope. Document any excluded topics. Set readiness true only after the chosen scope and evidence have actually been approved; readiness alone does not mean evaluation has run.
- Validate JSON syntax, required fields, unique IDs, and all KB references after edits. Retrieval, grounding, and answer quality require separate testing in a later phase.
