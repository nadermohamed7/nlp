# Phase 5 validation — 2026-11-29

Phase 5 is usable end to end locally: React at http://localhost:3000 → FastAPI at 127.0.0.1:8000 → existing Ollama/Chroma pipeline. This is the fictional **لقمة ديمو** academic demo. No real customer-support accuracy or live financial/order/support capability is claimed.

## Actual browser checks

The Vite app was opened at the exact allowed localhost origin using the browser automation tool. A temporary single-worker FastAPI instance used the existing selected models (`bge-m3`, `qwen2.5:1.5b`), approved corpus and index. The existing Ollama process was reused.

| Case | ChatWidget | ChatPage |
| --- | --- | --- |
| Supported delivery question | Complete policy answer: EGP 20, estimated 30–60 minutes, authored conditions and fictional notice | Same approved delivery policy; bilingual question `What is the delivery fee? التوصيل بكام؟` accepted |
| Unsupported live courier location for order 654 | Visible insufficient-policy-information label and backend abstention | Same explicit abstention label and backend notice |
| Loading and rapid second submit | Dots visible, input/send disabled, one user message and one answer | Same; extra Return during pending request did not duplicate the question |
| FastAPI intentionally stopped, Vite left running | Nonempty actionable FastAPI/Ollama connection error; loading ended | Same; textbox usable again, send disabled only while input empty |
| FastAPI restarted, supported question retried | New successful answer in the same widget after the error | Successful policy response after navigating back to page |
| Notice/design/image removal | Persistent fictional notice, orange RTL text layout, no image controls | Same; final screenshot inspected with full reply and recovered input |

The API access log recorded **six successful POST /api/chat requests**: four supported/unsupported checks across the two surfaces, then two recovery questions. Two extra Return attempts during loading did not add requests. Outage attempts could not reach the stopped API. Browser error-log query at the final check returned no error entries; the visible error/recovery checks above are the primary evidence. No complete browser network trace was captured. The sole app AI fetch path is the local typed client, corroborated by API access logs and source/bundle inspection; no Gemini runtime/import/key code remains.

Browser checks exercised actual model inference. The two API-down cases used a stopped API owned by this task; the real Ollama service was never stopped. HTTP 422/500/invalid-body/timeout checks below used fetch fixtures rather than inducing backend faults through the browser. A real Ollama outage was not induced in Phase 5; HTTP 200 unavailable-result handling was checked at the typed-client level and classified separately in the shared hook.

## Build, client contracts, dependency and integrity checks

- `node --test tests/chatApi.test.ts`: **7/7 passed**, covering exact Arabic/English/whitespace request preservation, one POST, source metadata, HTTP 200 abstention/unavailable results, HTTP 422/500, malformed JSON/unsafe shapes, network failure, timeout and invalid input without a request.
- `node_modules/.bin/tsc --noEmit`: passed.
- `npm run build`: passed with Vite 6.4.1, 41 modules, 1.15 kB HTML and 226.85 kB JS (68.57 kB gzipped). The first sandbox attempt could not create dist/assets (EPERM); the successful build ran with normal filesystem access. Final whitespace cleanup produced the same bundle hash.
- Runtime source/package/lock/bundle search found no Gemini, @google/genai, generateImage, image-mode state, API-key injection, old streaming service or invented-promo token. A broad image-size substring also matches React's own static-image preload support; it is not application image-generation code. Whole-project Gemini matches remain in historical backend descriptions and current removal documentation only.
- `node_modules` was absent initially. Available space was **83,320,451,072 bytes** before installation. Offline locked install failed because Vite 6.4.1 was not cached; the subsequent `npm ci --no-audit --no-fund` installed **68 packages**. No new dependency was introduced. Removing the SDK removed **66 lockfile package records**; every retained package version stayed unchanged and no new package record appeared.
- Installed node_modules file contents total **69,640,289 bytes** (about 66.4 MiB). At the post-install audit free space was **82,994,200,576 bytes**, a decrease of 326,250,496 bytes (about 311.1 MiB). The drive delta includes npm cache/build/other concurrent filesystem activity and is not an exact dependency-only allocation measurement. No Python package was installed in this phase.
- SHA-256 comparison against pre-edit files found no changes to backend RAG/API code, approved data, policy definitions, model configuration or prior validation reports. No model/dataset was pulled, replaced, deleted or downloaded. Existing collections and caches were reused; no standalone reingestion was run.
- Initial inspection found no applicable AGENTS.md in the workspace/checked ancestors. Git status reported this directory is not a Git repository. No Git initialization, commit, push or deployment was performed.

Temporary Vite/FastAPI servers and test browser tab were stopped/closed after testing; the pre-existing Ollama service was left running. Start the application using [../PHASE5.md](../PHASE5.md).

## Source/documentation inventory

Added: `services/chatApi.ts`, `hooks/useTextChat.ts`, `constants/demo.ts`, `tests/chatApi.test.ts`, `backend/PHASE5.md`, this report.

Changed: `components/ChatWidget.tsx`, `components/ChatPage.tsx`, `types.ts`, `vite.config.ts`, `package.json`, `package-lock.json`, `index.html`, `metadata.json`; fictional/demo copy in `components/Navbar.tsx`, `Footer.tsx`, `Hero.tsx`, `Features.tsx`, `Stats.tsx`, `LoginPage.tsx`, `SignupPage.tsx`; root `README.md`, `backend/README.md`, `backend/DEMO_RUNBOOK.md`.

Removed: `services/geminiService.ts`, its invented-promo instructions/text-streaming/image generation, the unused Gemini SDK/dependency tree and CDN import map, both image-generation UIs/states/handlers/previews, the obsolete image message field, and frontend key definitions. Existing static illustrations remain. Build output/node_modules and local test logs are generated/ignored artifacts.

## Remaining limits

Services must be running locally at the documented ports; CORS permits only http://localhost:3000. Health does not guarantee inference; the UI makes no ready/connected claim. Requests are serialized by the unchanged backend and model reloads can be slow; the client timeout is 180 seconds. No history persistence or conversational RAG memory, source-view UI, real account service, image generation or real support actions are provided. Static visual assets still use existing external CDNs. The small mock corpus and authored synthetic checks do not establish general answer quality. There is no remaining Phase 5 blocker on this machine.
