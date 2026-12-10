# Phase 5: local React text chat

Both the floating ChatWidget and full ChatPage use one typed client, `services/chatApi.ts`, one conversation hook `hooks/useTextChat.ts`, and shared message/status/source components. The orange RTL text-chat layouts are preserved. Every question is sent unchanged as `{"question":"original text","reply_language":"auto|ar-EG|ar-MSA|en"}` to `http://127.0.0.1:8000/api/chat`. Arabic, English and surrounding whitespace are preserved in the request. The frontend sends no conversation history; the existing RAG answers each question independently. Answers render their own `lang`/`dir`, status (answered, partial, clarification, unsupported, unavailable), missing parts and approved sources.

This is **devX support hub**, a fictional academic project. Persistent notices identify the demo; successful answers, partial answers, clarifications and refusals preserve the backend's notice. The homepage, headers and chat surfaces avoid claims of live order access or real support. The former login/signup screens were removed from the flow; no account is required.

## Start on Windows PowerShell

Use the existing backend venv, installed BGE-M3 and qwen2.5:1.5b, approved KB and existing Chroma index. No model/dataset downloads or ingestion command is needed for ordinary startup. Node.js and the locked frontend dependencies are required. In this workspace Node 24.15.0 and npm 11.12.1 were used.

Terminal 1, from the project root:

```powershell
Set-Location 'C:\Users\mnz62\Documents\academy\nlp\nlp-project'
$ollamaExe = Join-Path $env:LOCALAPPDATA 'Programs\Ollama\ollama.exe'
$env:OLLAMA_HOST = '127.0.0.1:11434'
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
if (-not $ollamaReady) { throw 'Local Ollama did not become reachable.' }

$env:OLLAMA_BASE_URL = 'http://127.0.0.1:11434'
$env:RAG_PROVIDER = 'ollama'
$env:RAG_EMBEDDING_MODEL = 'bge-m3'
$env:RAG_CHAT_MODEL = 'qwen2.5:1.5b'
$env:RAG_TOP_K = '3'
$env:RAG_MIN_SIMILARITY = '0.45'
backend/.venv/Scripts/python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --workers 1
```

Terminal 2:

```powershell
Set-Location 'C:\Users\mnz62\Documents\academy\nlp\nlp-project'
# Only if node_modules is absent: npm ci --no-audit --no-fund
npm run dev
```

Open **http://localhost:3000**, then either open the floating robot button or choose «افتح صفحة المحادثة». Vite binds localhost port 3000 with `strictPort: true`; an occupied port fails clearly instead of silently choosing an origin the API rejects. Do not use 127.0.0.1:3000, another port, or the preview server. CORS remains exactly http://localhost:3000.

Keep FastAPI, Ollama and Vite running while using chat. Ctrl+C in either foreground server terminal stops that server. Closing/stopping FastAPI makes requests fail; stopping Ollama prevents inference even if FastAPI still runs. The UI shows actionable failure/unavailable messages and permits another attempt. Restart the missing service before retrying. Stop only processes you started; do not terminate an existing shared Ollama process.

In a third terminal, inspect readiness:

```powershell
Invoke-RestMethod 'http://127.0.0.1:8000/health' | ConvertTo-Json -Depth 10
```

`api_running: true` alone is not RAG readiness. Check `rag_ready`, `busy` and `reason`; health checks dependencies/index, not a completed inference. Do not poll readiness during a benchmark or assume a busy pipeline is broken. Full health semantics remain in [PHASE4.md](PHASE4.md).

## Rendering and failure behavior

- A pending send disables input/send, shows loading dots, and uses a synchronous guard against duplicate submissions. The backend returns a complete JSON result; the UI adds one complete answer after waiting. There is no simulated streaming or empty assistant bubble.
- HTTP 200 `abstained: true` has a visible unsupported-question label. `pipeline_unavailable:*` and `provider_disabled` get a service-unavailable label instead. The backend answer/notice is retained.
- Network failures, HTTP 422, HTTP 500 and invalid JSON/response shapes produce nonempty Egyptian Arabic error messages, clear loading in `finally`, and allow another send. Requests time out after 180 seconds and are aborted when a chat component unmounts. A browser abort does not necessarily stop server inference; avoid repeated retries during a slow call.
- The client checks required fields, fictional-data labels, nonempty answer/notice, notice inclusion, and source/selected-ID consistency. It returns typed source metadata to the hook; this phase displays answer/status/notice, not a source browser or a health dashboard.
- Conversation messages are local component state, with no persistence, authentication or multi-turn RAG memory. Navigating between views can reset that view's conversation.

## Removed functionality and keys

Image-mode buttons, image-size controls, image states/handlers, generated-image previews, and `generateImage()` are removed from both surfaces. `services/geminiService.ts` is deleted, including its text-streaming code, Gemini image calls and invented-promo-code prompt. The unused `@google/genai` dependency and its unused dependency tree are removed from package.json/lock. The obsolete CDN SDK import map was removed too. No replacement image service or cloud AI provider was added.

`vite.config.ts` no longer loads/exposes GEMINI_API_KEY or API_KEY into frontend JavaScript. There is no frontend secret requirement. Source, package/lock and generated bundle audits found no Gemini SDK, API-key injection, promo prompt or image-generation flow. Historical backend phase documents retain descriptions of the removed service; these are not executable references. Existing static illustrations, texture, Tailwind/font/icon CDNs remain and are unrelated to image generation. These assets can require internet/cache even though AI requests stay local.

For future fictional branding changes, update backend `data/demo_company.json` and regenerate through the existing reviewed workflow, then update `constants/demo.ts`, widget accessibility labels, static page metadata/title and any displayed copy. The backend response notice replaces the initial frontend fallback notice. Do not change only a label and leave incompatible policies behind.

## Checks

```powershell
node --test tests/chatApi.test.ts
node_modules/.bin/tsc --noEmit
npm run build
```

The Node tests use built-in testing and mocked fetch, with no new test dependency. The commands above check client contracts, types and production compilation; they do not replace the real browser/API checks. Supported browser example: «التوصيل العادي بكام وبيوصل في قد إيه؟». Unsupported example: «الأوردر رقم 654 المندوب بتاعه فين دلوقتي بالظبط؟». Stop only your FastAPI process to check outage messaging, restart it, and resend to check recovery in both surfaces.

See [reports/phase5_validation.md](reports/phase5_validation.md) for actual results and installation footprint. These are fictional-demo functional checks, not real customer-support accuracy.
