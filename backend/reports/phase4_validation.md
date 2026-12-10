# Phase 4 validation — 2026-11-29

Implemented a loopback FastAPI wrapper for the existing fictional **لقمة ديمو** RAG pipeline. The API delegates to existing corpus loading, Chroma initialization/retrieval, Ollama evidence selection, approved mock policy rendering, source metadata and abstention. No RAG algorithm, policy, evaluation label, frontend, or Gemini file was changed.

## Installed dependencies

Before editing, the backend venv had Uvicorn 0.54.0, HTTPX 0.29.0 and Pydantic 2.14.4, but lacked FastAPI and Starlette. The command `backend/.venv/Scripts/python.exe -m pip install 'fastapi>=0.115,<1'` installed only **FastAPI 0.162.5** and its required **Starlette 1.7.0** dependency. No models/datasets were downloaded, pulled, replaced, or deleted. `pip check` reports no broken requirements.

## Implementation

- `POST /api/chat`: strict question-only JSON input, 1–2000 characters and non-whitespace text; existing result plus fictional notice, mock/data-kind labels, complete source metadata and selected evidence IDs.
- `GET /health`: liveness separate from freshly checked local Ollama/model availability and current index IDs. Full source/content validation is performed by the existing builder at initialization, with its timestamp recorded. Health explicitly marks inference as not tested by that endpoint.
- One validated corpus/client/retriever per API process. A single lock serializes state, startup/retry and inference; query/metrics caches are bounded. Health reports busy without waiting for GPU work. One worker is documented.
- Initialization is reused rather than rebuilding on each question. Temporary upstream failure starts a degraded API and the next chat can retry initialization after recovery.
- Models are restricted to BGE-M3 and `qwen2.5:1.5b`, with a localhost-only Ollama adapter. No silent model/provider switch.
- CORS allows only `http://localhost:3000`, matching the existing Vite config. No wildcard or credential-enabled CORS.
- Validation failures are HTTP 422; safe unsupported/unavailable-pipeline abstentions are HTTP 200; unexpected programming errors are sanitized HTTP 500. Chat/health/error JSON contains the Arabic fictional notice; transport responses carry fictional-demo headers.

## Tests actually run

The first sandboxed TestClient runs blocked while Windows asyncio created its local socket pair, before application startup. A traceback established that cause. Only the two owned test processes and their Python children were stopped; the tests then ran successfully with local socket access. This was an environment restriction, not a passing concurrency test or a model failure.

The final full command `backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -v` discovered **42 tests: 41 passed, one skipped**. The skipped case is the existing opt-in tiny-model test. The twelve API tests use fake dependencies for contract/concurrency/failure assertions; they do not constitute actual model inference. They cover input types/length/whitespace/JSON/extra fields, fictional response metadata, CORS allow/deny, checked readiness, missing models, outage/recovery, disabled provider, source/index reuse, corruption indication, concurrent access, sanitized unexpected errors and model/origin restrictions.

Actual model-backed HTTP checks were run twice through temporary Uvicorn servers. Both runs passed **12/12** cases. `phase4_api_checks_final.json` is the final wrapper/cleanup run; the first run remains in `phase4_api_checks.json`. The selected models were the existing `bge-m3` and `qwen2.5:1.5b` only. Raw JSON examples are copied into `phase4_response_examples.md`.

Final measured HTTP results:

| Case | Status/result | Seconds |
| --- | --- | ---: |
| Initial `/health` | 200, API running and checked dependencies/index ready | 2.2105 |
| Supported delivery-policy question | 200, non-abstaining approved mock text and valid source ID | 10.2662 |
| Unsupported live courier-location question | 200, safe abstention; no selected evidence IDs | 3.8807 |
| Malformed JSON | 422, labeled validation error | 0.0027 |
| Whitespace-only question | 422 | 0.0023 |
| 2001-character question | 422 | 0.0026 |
| Allowed local Vite preflight | 200, exact allowed origin | 0.0023 |
| Disallowed origin preflight | 400, no allowed-origin header | 0.0023 |
| Two simultaneous supported requests | Both 200, sequential model access; queued response durations | 3.6558 / 6.7039 |
| Health during active chat | 200, API alive, busy, checks deferred rather than stale readiness | 0.0230 |
| Health after chats | 200, same collection and full-validation timestamp | 0.1215 |
| Unavailable-upstream health | 200, API running, RAG not ready, Ollama unreachable | 3.0312 |
| Unavailable-upstream chat | 200, `pipeline_unavailable:ProviderError`, safe labeled abstention | 2.0262 |

Outage injection used a different local closed port for a second test API's upstream URL. The real Ollama service was not stopped or modified. The final script stops only its owned ASGI process trees, and a process check confirmed no temporary `backend.main:app` server remains. The test log paths are ignored `.log` runtime artifacts.

The concurrent unit test observed at most one fake model call in flight and one index build; real HTTP checks confirmed concurrent requests succeed while busy health stays responsive. The index collection and full-validation timestamp remained unchanged across live requests. These checks do not assert GPU-wide serialization across multiple independent API/CLI processes; the run command uses one worker/instance.

Python compilation and dependency checks passed. The frontend build was not run because this phase changed no frontend code. These are local synthetic functional results, not real customer-support accuracy or latency guarantees.

Final SHA-256 comparison confirms exactly three existing files changed (requirements and two current backend documents), nine files were created, and none were deleted. All pre-existing frontend/Gemini, `backend/rag`, KB/eval/data, and report files match their pre-phase hashes. Both live JSON reports parsed and retained the fictional labels/notices on every checked chat outcome.

## Changed files

Created:

- `backend/main.py`: HTTP models, lifecycle, routes, CORS, error/fictional response labeling.
- `backend/api_runtime.py`: serialized lifetime/state adapter over existing RAG modules.
- `backend/tests/test_api.py`: focused contract, readiness, errors, CORS and concurrency tests.
- `backend/scripts/check_phase4_api.py`: actual loopback/model-backed HTTP checks and owned-server cleanup.
- `backend/PHASE4.md`: exact Windows commands, JSON contract, readiness semantics and limitations.
- `backend/reports/phase4_api_checks.json`: initial real HTTP run.
- `backend/reports/phase4_api_checks_final.json`: final real HTTP run.
- `backend/reports/phase4_response_examples.md`: exact observed JSON response bodies.
- `backend/reports/phase4_validation.md`: this report.

Modified:

- `backend/requirements.txt`: declare FastAPI and Uvicorn directly.
- `backend/README.md`: link to the Phase 4 entry point; Phase 5 remains frontend integration.
- `backend/DEMO_RUNBOOK.md`: current API scope and link to start/check instructions.

## Limits and current state

No required blocker remains. No persistent API was left running after verification; start it with the command in `backend/PHASE4.md`. Keep one worker and loopback binding. KB changes require regeneration and API restart because the runtime holds a validated snapshot. Readiness is dependency/index readiness, not a generation probe; busy readiness is deferred. The existing model selection/abstention and synthetic-data limitations remain unchanged.

React, ChatWidget, ChatPage, Gemini, all existing RAG modules, KB/eval files, datasets, models, and prior reports were preserved. No Git repository was initialized; no commit, push, PR, deployment or publishing was performed.
