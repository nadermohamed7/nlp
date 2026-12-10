# Phase 2/3 — fictional academic demo

The user clarified that this project represents a fictional food-delivery company, **لقمة ديمو**, and authorized invented policies. Official Talabat policies are no longer a prerequisite. No official-policy search was performed for this update.

The active KB and ten evaluation questions now contain explicitly labeled, approved-for-demo mock material. Every backend answer includes a fictional-company notice. Original Phase 1 drafts are preserved under `data/archive/phase1_drafts/`; earlier reports remain unchanged. The old version of this document is also copied to `reports/archive/PHASE23_pre_mock.md`.

Use [DEMO_RUNBOOK.md](DEMO_RUNBOOK.md) for current setup/ingestion/evaluation commands and [DEMO_POLICIES.md](DEMO_POLICIES.md) for every exact fictional rule. `data/demo_company.json` is the editable source of company names, numeric rules, policy templates, and evaluation labels. The legacy filename `talabat_kb.json` is retained for path compatibility; its active contents are unrelated to real Talabat.

Scope remains Chroma retrieval (Phase 2) and local Ollama model setup (Phase 3). There is no FastAPI endpoint or React integration. Frontend/Gemini files remain untouched.

Both requested models were installed. The selected chat default is the smaller `qwen2.5:1.5b` after observed Qwen3 truncated-output failures; BGE-M3 remains the embedder. The final demo checks and measured memory/latency are in `reports/demo_validation.md`. No required Phase 2/3 machine action remains blocked.

# Historical pre-mock implementation notes

Everything below describes the earlier real-policy assumption. Its source-approval and missing-model blockers are historical; use the demo runbook and latest demo reports for current state.

Implementation is present; end-to-end Talabat accuracy and recommended-model readiness are **not complete**. The recovered plan defines Phase 2 as RAG retrieval and Phase 3 as local model setup. ChromaDB is used as requested; configurable BGE/Qwen defaults follow the later agent report. FastAPI and React wiring are Phases 4/5 and remain outside this change.

## Files and boundaries

```text
backend/rag/config.py          environment configuration; disabled by default
backend/rag/ingestion.py       validation and approval filter
backend/rag/normalization.py   Arabic normalization on retrieval copies
backend/rag/ollama.py          local embedding/chat native API adapter
backend/rag/retrieval.py       content/model-versioned Chroma collections
backend/rag/answering.py       abstention and approved-passage answers
backend/rag/evaluation.py      approved-label retrieval metrics and draft diagnostics
backend/rag/cli.py             offline commands; JSON output
backend/tests/test_rag.py      artificial software fixtures, no policy labels
backend/reports/               inspection notes and executed-check artifacts
backend/.chroma/               ignored runtime collections (created only with approved data)
```

Original KB, eval data, import scripts/reports, samples, and caches are preserved. General public datasets are not automatically merged into Talabat's policy corpus. No training or fine-tuning is performed.

## Running from the project root (PowerShell)

The existing `backend/.venv` is used. ChromaDB 1.5.9 was installed there. To reproduce dependencies later, run `backend/.venv/Scripts/python.exe -m pip install -r backend/requirements.txt`. Ollama's native HTTP API uses Python's standard library; there is no Ollama SDK dependency or cloud provider.

```powershell
backend/.venv/Scripts/python.exe -m backend.rag.cli audit
backend/.venv/Scripts/python.exe -m backend.rag.cli doctor
backend/.venv/Scripts/python.exe -m backend.rag.cli index
backend/.venv/Scripts/python.exe -m backend.rag.cli retrieve 'أكلم الدعم إزاي؟'
backend/.venv/Scripts/python.exe -m backend.rag.cli ask 'فلوسي هترجع إمتى؟'
backend/.venv/Scripts/python.exe -m backend.rag.cli evaluate
```

`doctor` returns nonzero when prerequisites are missing. `index` reports zero documents for the current KB without embedding anything. With the present data, retrieval returns no passages and `ask` abstains. There is no fabricated channel in that answer because no support-channel record is approved yet. If a support record is later approved, abstention appends its exact text and source automatically.

Save any command's result to a **new** file by placing the global `--output` before the subcommand:

```powershell
backend/.venv/Scripts/python.exe -m backend.rag.cli --output backend/reports/my_new_check.json audit
```

The CLI refuses existing output paths. Chroma upserts only missing IDs into a versioned collection; it never deletes old collections or user data.

## Configuration and provider state

| Environment variable | Default | Meaning |
| --- | --- | --- |
| `RAG_KB_PATH` | `backend/data/talabat_kb.json` | KB file; resolution of the default is independent of working directory |
| `RAG_INDEX_PATH` | `backend/.chroma` | Local persistent Chroma directory |
| `OLLAMA_BASE_URL` | `http://127.0.0.1:11434` | Local HTTP origin only; no credentials, paths, redirects, proxies, or remote origins |
| `RAG_EMBEDDING_MODEL` | `bge-m3` | Must already be installed locally |
| `RAG_CHAT_MODEL` | `qwen3:4b` | Must already be installed locally |
| `RAG_PROVIDER` | `disabled` | `disabled`, `extractive`, or `ollama` |
| `RAG_TOP_K` | `3` | Maximum returned passages (1–20) |
| `RAG_MIN_SIMILARITY` | `0.65` | Minimum cosine similarity; **uncalibrated**, not an accuracy guarantee |
| `RAG_TIMEOUT` | `120` | Positive request timeout in seconds |

Environment variables are read directly; `.env` loading and browser/Vite variables are not involved. The adapter never pulls a model or automatically switches to another model/provider. Missing models fail explicitly or cause an abstention. Cloud-marked/remote models are rejected.

```powershell
$env:RAG_PROVIDER = 'extractive'
backend/.venv/Scripts/python.exe -m backend.rag.cli ask 'سؤال عن معلومة تمت مراجعتها'
$env:RAG_PROVIDER = 'ollama'
backend/.venv/Scripts/python.exe -m backend.rag.cli ask 'سؤال عن معلومة تمت مراجعتها'
$env:RAG_PROVIDER = 'disabled'
```

Extractive mode returns retrieved, approved texts unchanged. Ollama mode uses the local model only to choose relevant IDs from retrieved evidence; generated prose is discarded, invalid IDs or malformed output cause abstention, and the backend renders the chosen approved Arabic text. This intentionally limits unsupported policy statements. It is not free-form answer generation, and similarity/selection can still pick irrelevant evidence. Human relevance evaluation and threshold calibration are required before use.

Commands process a single question. There is no conversational history endpoint/session yet, and no order-data integration. The existing Gemini frontend continues independently and does not acquire these safeguards automatically. Its image branch remains untouched.

## Approving data honestly

All ten current records remain excluded. The loader accepts only entries with:

- KB-level `market: "EG"` and `language: "ar-EG"`.
- Unique nonempty stable ID; nonempty topic/title/text; no placeholder title.
- `status: "reviewed_approved"` and a real ISO `last_reviewed` date.
- Source `section`, `reviewed_by`, and ISO `accessed_on` values.
- Either `evidence_type: "official_full_page"` with an HTTPS Talabat Egypt URL, or `evidence_type: "approved_project_document"` with a durable `document_ref` identifying the user-approved Egypt material.

These fields record an actual review; they do not perform verification. **Do not change status/evidence flags just to populate the index.** Verify each claim against accessible official material or user-approved project evidence first. A blocked page or a search excerpt does not satisfy this loader. Keep refund/Pro placeholders unchanged until evidence is available. Evidence can be supplied without private customer data.

Normalization applies NFKC, diacritic/tatweel removal, Alef variant folding, Alef-maqsura folding, case folding, and whitespace cleanup to embedding inputs only. Original text and sources are retained for output. Each collection name depends on approved content/metadata, normalization version, embedding model, and installed model digest, so changes do not reuse an older approval snapshot. Restart/recreate a retriever after KB changes; an in-memory retriever holds a snapshot for that command.

## Evaluation

```powershell
backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -v
backend/.venv/Scripts/python.exe -m backend.rag.cli evaluate
```

The current ten questions are skipped for scoring. Their diagnostic outputs are recorded separately and do not establish that expected answers are correct. The executed report `reports/draft_evaluation.json` has `scored: 0`, `skipped: 10`, null retrieval metrics, and ten abstentions.

For a later approved evaluation file, retain the original draft file and create a separate reviewed file. It must have global `status: "reviewed_approved"`, `accuracy_evaluation_ready: true`, and a `corpus_fingerprint` copied from `audit` **after actual review**. Each item must have the existing four fields, `status: "reviewed_approved"`, and boolean `answerable`. Answerable questions must reference approved KB IDs. Unanswerable questions must have no relevant IDs and an approved expected abstention. Re-review labels whenever corpus coverage changes; the fingerprint prevents silently scoring stale labels.

The evaluator reports hit@k and mean recall@k only for approved answerable questions, plus false-positive retrieval rate for approved unanswerable questions. Counts and execution blocks are explicit. Generated/selected answers and references are available for human review; answer quality is never automatically claimed or conflated with retrieval metrics. No target Top-3 accuracy has been established.

## Local model checks

`doctor` confirmed the recommended models are absent. No large model download was performed. The existing tiny models are suitable only for testing API transport:

```powershell
backend/.venv/Scripts/python.exe -m backend.rag.cli smoke --embedding-model embeddinggemma:300m-qat-q4_0 --chat-model gemma3:270m
```

The executed `reports/local_transport_smoke.json` records a 768-dimensional embedding and a nonempty chat reply. It does not establish Egyptian dialect quality, policy accuracy, GPU utilization, or recommended-model compatibility. The adapter uses `keep_alive: 0` to release each model after a call, limiting concurrent model residency on the 4 GB GPU.

An additional opt-in test with the real installed embedding model and Chroma passed an artificial identity lookup and unrelated-text rejection at similarity 0.99. This checks the vector transport/storage round trip, not natural-language retrieval accuracy. To repeat it without downloading models:

```powershell
$env:RUN_LOCAL_OLLAMA_TESTS = '1'
backend/.venv/Scripts/python.exe -m unittest backend.tests.test_rag.RagTests.test_local_embedding_chroma_round_trip -v
Remove-Item Env:RUN_LOCAL_OLLAMA_TESTS
```

Once the model download decision is made, the prior report's commands are `ollama pull bge-m3` and `ollama pull qwen3:4b`. They were not run here. If the CLI is absent from PATH, use its executable under `C:\Users\mnz62\AppData\Local\Programs\Ollama\ollama.exe`. Run `doctor` and `smoke` with the defaults after installing them; those checks are still pending.

API implementation references: [Ollama embeddings](https://docs.ollama.com/api/embed), [Ollama chat](https://docs.ollama.com/api/chat), [Chroma configuration](https://docs.trychroma.com/docs/collections/configure), and [Chroma queries](https://docs.trychroma.com/docs/querying-collections/query-and-get), consulted 2026-11-29.

## Remaining gates

1. Provide accessible approved Egypt sources and review the eight draft KB paraphrases, including the support channel. Refund eligibility/destination/amount/fees/timing and Pro availability/pricing/benefits/renewal/cancellation remain unknown. Explicitly exclude these topics if they are outside scope.
2. Approve answerable/unanswerable evaluation labels against the resulting corpus. Run real semantic retrieval tests with the intended embedding model and calibrate the threshold. Artificial software fixture results are not Talabat accuracy.
3. Decide on/install the recommended larger models, or explicitly approve a different local stack. Verify the target model transport, speed, and Egyptian Arabic behavior afterward.
4. Supply the missing Plan 1/notebook if exact reuse or the original E5 embedding stack is required. That stack is not represented as implemented.
5. Before later frontend integration, move existing Gemini credentials out of the Vite bundle and replace the invented-promo instruction. Those existing frontend issues remain unchanged here.

`npm run build` was attempted but blocked because Vite/node_modules are not installed. No Node packages were installed for this backend-only change. Python tests and `pip check` ran separately; they do not substitute for a frontend build. No commit, push, PR, deployment, or publishing was performed.
