# أسامة — HF provisional policy assistant

This checkout is the application. Start all commands from this repository root; there is no second application under `nlp/`.

The assistant is named **أسامة / Osama** throughout the UI and conversation templates. The existing Ollama model keeps its artifact name **`kareem-hf-provisional:latest`**. It uses the exported Qwen2.5-3B-Instruct adapter from Kaggle kernel `nadermohamed11/hf-bucket-grounded-sft/1`, as recorded in [model_runtime.json](backend/data/model_runtime.json). Model weights are installed locally in Ollama and are not committed to GitHub.

The active policy release is **expanded_v1: 60 policies and 132 atomic facts**. [active_release.json](backend/data/active_release.json) selects the corpus and index. The homepage reads current counts from `/api/health`, rather than hardcoding them.

Supported reply languages are Egyptian Arabic, Modern Standard Arabic and English. Approved facts supply the answer; the HF model phrases supported answers, with the existing validation and factual fallback retained. Small talk, clarification and capability limits keep their deterministic routes. The model remains provisional; these changes do not approve its quality or retrain it.

The fictional-demo notice appears once above each chat and remains in the API's separate `notice` field. It is not prepended to reply text. Standalone requests such as «ماذا تقصد؟» return `clarification` without retrieval.

## Run locally on Windows

Prerequisites: Node.js, Python 3.10+, local Ollama with **`kareem-hf-provisional:latest`** and **`bge-m3:latest`** already installed. The launcher does not download or retrain models.

First-time dependency setup:

```powershell
python -m venv backend/.venv
backend/.venv/Scripts/python.exe -m pip install -r backend/requirements.txt
npm ci
```

Start the application:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/start.ps1
```

Open **http://localhost:3000**. The launcher selects the checked-in HF runtime and expanded corpus, starts FastAPI on 8000, builds the frontend and starts its preview on 3000. It checks existing services before reusing ports and refuses a different runtime. Logs are in ignored `logs/`. Both Vite development and preview proxy `/api` to FastAPI; `/health` also remains available directly on 8000.

Verify `http://localhost:3000/api/health`: `chat_model` must be `kareem-hf-provisional:latest`, `chat_generation` must be `provisional`, `policy_count` must be 60 and `fact_count` must be 132. The index initializes lazily on the first policy question. `generation_stats` and `inference_checked` distinguish actual model attempts from template replies and factual fallback.

For frontend development after starting the backend, stop the preview process on 3000 and run `npm run dev` from this root.

## Checks

```powershell
$env:TEMP = (Get-Location).Path
$env:TMP = $env:TEMP
backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -q
node --test tests/chatApi.test.ts tests/chatUi.test.mjs
npx tsc --noEmit
npm run build
```

Training, baseline files and previous reports are historical artifacts, not alternate application launch paths. Older phase runbooks describe earlier runtimes; this README and the two active configuration files define the current app. Source-file hashes require CRLF for both `demo_company.json` files, enforced by `.gitattributes`.
