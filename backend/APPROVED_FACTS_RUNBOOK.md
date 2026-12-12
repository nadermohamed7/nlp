> Historical deterministic-runtime guide. For the current HF provisional application, use [README.md](../README.md) and `scripts/start.ps1`. Do not use the disabled-generation startup below for the current app.

# Current release: deterministic approved-fact answering

This guide supersedes model-selector instructions in PHASE23/4/5 and DEMO_RUNBOOK. The approved policy sources and structured fictional-data provenance are unchanged; the customer-facing chat does not repeat the notice. Capability limitations remain visible. No model or dataset download is required or performed by these steps. Use the existing backend virtual environment and installed **bge-m3**. No chat model is needed.

## Configuration and readiness

- `RAG_SERVICE_ENABLED=true` enables the deterministic answering service; `false` disables all answers, including templates, returns `status=unavailable`, `reason=service_disabled`, and skips initialization/retrieval. Health remains available and `rag_ready=false`.
- `RAG_CHAT_GENERATION=disabled` is independent of the service switch. This release rejects any other value. There is no optional generation path or LLM selector in release answering.
- `RAG_CHAT_MODEL` is an unused transport-smoke argument, empty by default. It is never checked by release initialization/readiness or used to answer.
- `RAG_PROVIDER=extractive` is the compatibility default. Legacy `ollama` also means local embedding retrieval plus deterministic facts; it does not turn on chat. Legacy `disabled` aliases the whole-service kill switch. Prefer `RAG_SERVICE_ENABLED` for new configurations.
- `RAG_EMBEDDING_MODEL=bge-m3` is required for this release. Ollama must be local. Missing embeddings/index dependencies return `unavailable`, not a correct unsupported-answer refusal. Readiness checks the embedding model and fully validated index, not chat inference.
- `RAG_MIN_SIMILARITY=0.45` produces a candidate floor of **0.25**, using `max(0.20,min(min_similarity,0.45)-0.20)`. Each query requests at least five candidates (`max(top_k,5)`, bounded by corpus size). Up to four normalized/expanded queries are merged and are not capped to top_k. The selector uses explicit reviewed topic aliases and approved atomic facts; similarity alone never establishes intent.
- Embeddings remain resident for five minutes (`keep_alive=5m`) to avoid unloading bge-m3 between requests. Query results are cached with a 128-entry server bound. No generation is kept alive.

## Start the built application

From the project root, in PowerShell:

```powershell
$env:PYTHONUTF8 = '1'
$env:RAG_SERVICE_ENABLED = 'true'
$env:RAG_CHAT_GENERATION = 'disabled'
$env:RAG_PROVIDER = 'extractive'
$env:RAG_CHAT_MODEL = ''
$env:RAG_EMBEDDING_MODEL = 'bge-m3'
# Optional isolated validation index; never delete or replace the existing index.
$env:RAG_INDEX_PATH = Join-Path (Get-Location) 'backend/.chroma-approved-validation'
# In the restricted desktop runner, SQLite requires a usable temporary directory.
$env:TEMP = (Get-Location).Path
$env:TMP = $env:TEMP
backend/.venv/Scripts/python.exe -m backend.rag.cli doctor
backend/.venv/Scripts/python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Keep Ollama running locally. In a second terminal:

```powershell
npm run build
npm run preview -- --host localhost --port 3000
```

Open `http://localhost:3000`. Both surfaces use same-origin `/api/chat`; Vite's dev and preview servers proxy `/api` to `http://127.0.0.1:8000`. A different server hosting `dist` must configure the same reverse proxy. Local fonts, SVG icons, favicon and illustration ship in dist. The asset test requires only the local static server. Most policy answers additionally require FastAPI, Ollama, bge-m3 and Chroma; small talk, fixed refusals and the return-cost clarification do not require the embedding service. The service can create a missing separate index; it never pulls a model or deletes an existing index.

The approved source hashes were recorded for CRLF bytes. A fresh checkout honors `.gitattributes`; after pulling into an older checkout, `stale_demo_source_hash` can mean the source files still have LF endings. Back up local edits first, then run `git restore --worktree -- backend/data/demo_company.json backend/data/releases/expanded_v1/demo_company.json` to refresh the files using their required checkout endings.

## Reproduce checks

Use new output filenames; previous JSON reports are never overwritten by the CLI.

```powershell
backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -v
node --test tests/chatApi.test.ts tests/chatUi.test.mjs
node_modules/.bin/tsc --noEmit
backend/.venv/Scripts/python.exe -m backend.rag.cli --output backend/reports/new_calibration.json evaluate --eval backend/data/calibration_facts.json
backend/.venv/Scripts/python.exe -m backend.rag.cli --output backend/reports/new_release.json evaluate --eval backend/data/final_release.json
backend/.venv/Scripts/python.exe -m backend.scripts.check_demo_scope --output backend/reports/new_scope.json
backend/.venv/Scripts/python.exe -m backend.scripts.measure_approved_runtime --output backend/reports/new_performance.json
backend/.venv/Scripts/python.exe -m backend.scripts.check_built_offline --output backend/reports/new_browser.json
```

API, CLI ask, scope checks and evaluation use `RagRuntime.chat` with the same validated catalog. `evaluate` also wraps supplied mock retrievers/clients in that runtime when no runtime is passed. `retrieve` is a raw candidate diagnostic. `calibrate_demo_retrieval.py` remains explicitly a single-query threshold diagnostic on calibration only, not end-to-end release evaluation.

`backend/scripts/check_built_offline.py` is the automated clean-profile Edge/CDP check. It refuses occupied ports 3000/8000/9222. Its built-asset server proxies `/api/chat` to the local API. It blocks non-loopback page traffic, uses a refusing proxy for other browser traffic, checks assets before starting any API, then checks both surfaces with real local embeddings, duplicate submits, language/direction/sources, API transport failure and recovery, real embedding-dependency failure and recovery. It only stops processes it creates. It defaults to `revision_browser_verified.json` and refuses an existing report; use `--output` with a fresh path when repeating.

## Evaluation labels and history

See `data/label_review.md`. Calibration contains E1–E8 plus two scope refusals. The former held-out set and two failed final sets are now regression sets. Only `final_release.json` is the final set that did not inform logic changes. Each case has required/allowed/forbidden fact IDs, language/status and acceptable complete evidence sets. Unavailable results always fail acceptance. Candidate hit@3 uses only the first three merged candidates; reports also show actual merged counts and the effective floor.

The results are internal synthetic acceptance, not independent real-world accuracy or statistical generalization. Historical phase/model/evaluation reports are retained unchanged; consult `reports/approved_facts_validation_20261203.md` for current evidence and limitations.
