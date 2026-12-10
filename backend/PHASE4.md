# Phase 4: local fictional-demo FastAPI service

This API serves **devX support hub**, an invented academic demo. It cannot access real orders, issue refunds, contact real support, verify promo codes or represent any real company. Answers are assembled deterministically from approved atomic facts with per-language renderings; source metadata is preserved and validated. Frontend integration is described in [PHASE5.md](PHASE5.md).

## Start locally on Windows

Run from PowerShell. This starts the existing Ollama installation only if its local API is unavailable. It does **not** pull or replace models:

```powershell
Set-Location 'C:\Users\mnz62\Documents\academy\nlp\nlp-project'
$ollamaExe = Join-Path $env:LOCALAPPDATA 'Programs\Ollama\ollama.exe'
try {
    Invoke-RestMethod 'http://127.0.0.1:11434/api/tags' -TimeoutSec 2 | Out-Null
} catch {
    Start-Process -FilePath $ollamaExe -ArgumentList 'serve' -WindowStyle Hidden
}
$ollamaReady = $false
for ($attempt = 0; $attempt -lt 20; $attempt++) {
    try {
        Invoke-RestMethod 'http://127.0.0.1:11434/api/tags' -TimeoutSec 2 | Out-Null
        $ollamaReady = $true
        break
    } catch { Start-Sleep -Milliseconds 500 }
}
if (-not $ollamaReady) { throw 'Local Ollama did not become reachable; inspect its local server.' }

$env:OLLAMA_BASE_URL = 'http://127.0.0.1:11434'
$env:RAG_PROVIDER = 'ollama'
$env:RAG_EMBEDDING_MODEL = 'bge-m3'
$env:RAG_CHAT_MODEL = 'qwen2.5:1.5b'
$env:RAG_TOP_K = '3'
$env:RAG_MIN_SIMILARITY = '0.45'
backend/.venv/Scripts/python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --workers 1
```

Keep that terminal running; Ctrl+C stops the API. Use **one worker and one API instance**: its in-process lock serializes inference on the laptop GPU. Do not add workers or run concurrent CLI/model benchmarks against the same GPU while measuring this API. The verification script starts its own short-lived loopback servers and stops only those children; a persistent API was not left running after verification.

The existing venv already had Uvicorn 0.54.0. Only the missing FastAPI 0.162.5 and its required Starlette 1.7.0 dependency were installed. Other dependencies were reused, and `pip check` passed. `requirements.txt` now declares FastAPI and Uvicorn directly. No model/dataset download, deletion, replacement, or package upgrade was performed for Phase 4.

## Try the endpoints

In a second PowerShell terminal:

```powershell
Set-Location 'C:\Users\mnz62\Documents\academy\nlp\nlp-project'
Invoke-RestMethod 'http://127.0.0.1:8000/health' | ConvertTo-Json -Depth 10

$body = @{ question = 'التوصيل العادي بكام وبيوصل في قد إيه؟' } | ConvertTo-Json
Invoke-RestMethod 'http://127.0.0.1:8000/api/chat' -Method Post `
    -ContentType 'application/json; charset=utf-8' -Body ([System.Text.Encoding]::UTF8.GetBytes($body)) |
    ConvertTo-Json -Depth 10

$body = @{ question = 'الأوردر رقم 654 المندوب بتاعه فين دلوقتي بالظبط؟' } | ConvertTo-Json
Invoke-RestMethod 'http://127.0.0.1:8000/api/chat' -Method Post `
    -ContentType 'application/json; charset=utf-8' -Body ([System.Text.Encoding]::UTF8.GetBytes($body)) |
    ConvertTo-Json -Depth 10
```

Interactive API documentation is at `http://127.0.0.1:8000/docs` after startup. This is a JSON API, not the Gemini SDK's streaming chat interface; Phase 5 will connect the existing frontend separately.

## Contract and failures

`POST /api/chat` accepts only this JSON object:

```json
{"question": "التوصيل بكام؟"}
```

The question must be a string of 1–2000 Unicode characters, including at least one non-whitespace character. Extra fields, numbers/null/arrays, whitespace-only text, an overlong string, and malformed JSON produce **HTTP 422** with a clear `detail`, sanitized validation `errors`, `notice`, `mock: true`, and `data_kind: "fictional_demo"`. The original valid user text is passed unchanged to the RAG layer.

A normal answer or safe abstention is **HTTP 200** and includes:

- `answer`: approved mock policy text, prefixed with the existing fictional notice.
- `abstained` and `reason`: the existing pipeline result.
- `sources`: stable KB IDs and complete existing source objects, including the local policy reference and hash.
- `retrieved_ids`: the existing answer function's selected evidence IDs, not all raw nearest-neighbor candidates. An abstention can cite the mock support passage while returning an empty selected-ID list.
- `mock: true`, `data_kind: "fictional_demo"`, `company_name`, and `notice`.

An unavailable Ollama, missing model, or unavailable index produces the existing safe abstention (`pipeline_unavailable:...`) rather than guessed policy text. This remains HTTP 200; inspect the body and `/health` to distinguish it from a successful answer. Unexpected programming failures return a sanitized **HTTP 500** with the fictional notice. HTTP 404/405 responses are labeled too. Transport responses such as CORS preflights carry `X-Demo-Notice` and `X-Data-Kind` headers; JSON chat/health/errors also carry the full Arabic notice in the body.

Full observed success, unsupported, validation, health and unavailable-service JSON examples are in [reports/phase4_response_examples.md](reports/phase4_response_examples.md). They are copied from actual local HTTP checks, not invented endpoint output.

## Honest health semantics

`GET /health` returns HTTP 200 when the API is running, including during dependency failure. Check `rag_ready` separately:

- Each non-busy health check probes local Ollama, verifies the two installed model definitions/digests, and reads the current index IDs against the startup-approved corpus snapshot.
- The RAG builder performs full document/source/index validation at initialization; `index.fully_validated_at` records that validation. Health does not rebuild/re-embed the index or repeat full source validation on every request.
- `readiness_scope: "dependency_and_index_checks"` and `inference_checked: false` explicitly mean health is not a generation/smoke test or a guarantee about a future model call. Actual HTTP chat checks separately exercised inference.
- While a chat owns the pipeline lock, health quickly returns `api_running: true`, `rag_ready: false`, `busy: true`, reason `pipeline_busy`, and checks marked not performed. It does not reuse stale readiness or block behind GPU work.
- The default provider is still disabled unless `RAG_PROVIDER=ollama` is set; disabled is never marked RAG-ready.

Startup refuses a non-demo/incomplete corpus, remote Ollama origin, Qwen3 override, or an unsupported provider. If only Ollama/models/index initialization are temporarily unavailable, the API starts degraded. After the dependency recovers, the next chat retries initialization; health alone never creates an index. If policy files change, regenerate them with the existing tool and **restart the API** to load a new validated snapshot.

## Reuse and concurrency

`backend/main.py` supplies only HTTP schemas, lifecycle, CORS, and error formatting. `backend/api_runtime.py` creates one corpus, Ollama client and retriever per process and delegates to existing `load_corpus`, `Retriever.build`, and `answer`. No RAG algorithm, prompt, source policy, threshold, or model adapter was duplicated or changed.

One lock covers initialization, shared Chroma/retriever state, query cache, Ollama calls and metrics. Synchronous routes run in FastAPI's worker thread pool, so the event loop is not held during model requests. The lock stays with the worker operation even if an HTTP client disconnects. Concurrent chat requests wait their turn; no model is assumed to fit concurrently with another. The long-lived query cache and API metrics are capped at 128 entries each. A healthy initialized retriever is reused; the index is not rebuilt on every question.

CORS permits exactly `http://localhost:3000`, the existing Vite port, GET/POST, and `Content-Type`, without credentials or wildcard origins. `http://127.0.0.1:3000` and port 5173 are intentionally not additional origins. Browse Vite using the documented localhost origin in Phase 5. CORS does not replace authentication; this service is bound to loopback for the local demo.

## Repeat the checks

```powershell
backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -v
backend/.venv/Scripts/python.exe backend/scripts/check_phase4_api.py --output backend/reports/my_new_phase4_checks.json
backend/.venv/Scripts/python.exe -m pip check
```

Choose a new output filename; the live script refuses to overwrite reports/logs. It exercises the installed models through real temporary Uvicorn HTTP servers. For the unavailable-Ollama test, only the test API's upstream URL points to a local closed port; the real Ollama service and models are left untouched. On sandboxed Windows, these checks require loopback/socket access even for TestClient because asyncio creates a local socket pair.

See [reports/phase4_validation.md](reports/phase4_validation.md) for actual outcomes/times and changed files. These remain fictional-demo functional checks, not real customer-support accuracy. No real order/financial/support action, frontend change, Git initialization, commit, push, or deployment is included.

Implementation references: [FastAPI lifespan](https://fastapi.tiangolo.com/advanced/events/), [CORS](https://fastapi.tiangolo.com/tutorial/cors/), and [error handling](https://fastapi.tiangolo.com/tutorial/handling-errors/), consulted during this phase.
