> Historical model-selector runbook. For current startup, configuration, evaluation and performance use [APPROVED_FACTS_RUNBOOK.md](APPROVED_FACTS_RUNBOOK.md). The model download/activation commands and disabled-provider default below describe earlier phases and are not current instructions.

# Local fictional-company demo

**devX support hub is invented for an academic demonstration. Its policies, contacts, amounts, deadlines, app labels and subscription are fictional and are not real company policies.** Support addresses use the reserved `.example` domain and do not work. No order service, payments, refunds, support desk, or subscription UI is connected. Both React text chat surfaces call the local API. Image generation and Gemini have been removed from the frontend.

Phase 2 is Chroma retrieval; Phase 3 is local model setup. Phase 4 adds a loopback FastAPI wrapper around that same pipeline: [PHASE4.md](PHASE4.md) records the JSON contract and readiness semantics. **[PHASE5.md](PHASE5.md) is the current end-to-end local startup guide**, including React at http://localhost:3000. The public Hugging Face data and prior reports are preserved and are not used as policy evidence or evaluation ground truth here.

## Policy definition and editing

[DEMO_POLICIES.md](DEMO_POLICIES.md) gives every exact policy. The editable source of truth is `backend/data/demo_company.json`:

- `company_name`, `pro_name`, and contact/path fields control fictional branding.
- `rules` contains amounts, hours, durations, claim windows and subscription thresholds.
- `policies` contains ten stable `demo-kb-*` IDs and text templates. Edit the text when changing conditions; do not just alter the evaluation answer.
- `evaluation` contains the ten `eval-*` IDs, Egyptian Arabic question/answer templates, relevance labels and mechanical fact checks.

All amounts are EGP and tax-inclusive. The refund amount is explicitly a formula: affected-item price for partial problems, actual order payment including any paid delivery fee for qualifying full-order refunds; no invented fixed compensation. Pro membership charges are distinct from order refunds.

After changing a name, rule, or condition, review affected questions and expected answers, then run:

```powershell
backend/.venv/Scripts/python.exe backend/scripts/prepare_demo_data.py --write
backend/.venv/Scripts/python.exe backend/scripts/prepare_demo_data.py
backend/.venv/Scripts/python.exe -m backend.rag.cli audit
```

The generator updates `talabat_kb.json`, `eval.json`, the evaluation corpus fingerprint, and the policy document together. The initial original files are archived once under `backend/data/archive/phase1_drafts/`; those backups are never replaced by later regeneration. The no-flag generator command validates without writing.

Every active record has `mock: true`, `status: approved_for_demo`, and `source.evidence_type: mock_demo_policy`. Its source identifies the real local configuration file, exact policy ID, authorization and SHA-256. The loader rejects missing fictional disclaimers, unmarked demo rows, stale source hashes, changed text, unknown source IDs and attempts to place demo records in a real-source corpus. This is authorization to use invented demo rules, not verification of any real service.

## Models and environment

Existing Python dependencies, including ChromaDB 1.5.9, are reused. No new Python/Node package is needed for this update. Ollama's model installation commands are:

```powershell
$ollamaExe = "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe"
Get-PSDrive C
& $ollamaExe list
& $ollamaExe pull bge-m3
& $ollamaExe pull qwen3:4b
& $ollamaExe pull qwen2.5:1.5b  # selected fallback after the observed Qwen3 behavior failure
& $ollamaExe list
nvidia-smi --query-gpu=name,memory.total,memory.used,memory.free --format=csv
```

The CLI executable is used directly because the current shell's PATH does not include it. Model files live in Ollama's model store; existing tiny models and dataset caches are preserved. New pull logs are `reports/demo_pull_bge-m3.log` and `reports/demo_pull_qwen3-4b.log`.

The default provider remains `disabled` to require deliberate activation. For this demo shell:

```powershell
$env:RAG_PROVIDER = 'ollama'
$env:RAG_EMBEDDING_MODEL = 'bge-m3'
$env:RAG_CHAT_MODEL = 'qwen2.5:1.5b'
$env:RAG_TOP_K = '3'
$env:RAG_MIN_SIMILARITY = '0.45'
backend/.venv/Scripts/python.exe -m backend.rag.cli doctor
backend/.venv/Scripts/python.exe -m backend.rag.cli smoke
```

Other settings remain documented in the historical configuration table in `PHASE23.md`. The local origin defaults to `http://127.0.0.1:11434`; cloud origins, cloud model aliases and remote model definitions are rejected. There are no cloud credentials in these backend tools.

Both requested target models were installed. The first Qwen3 call returned verbose English reasoning and exhausted the 256-token budget instead of producing a short greeting. It used partial CPU/GPU offload at a 4096-token context. Adding native `think: false` plus Qwen's documented `/no_think` system control did not make that smoke check complete; the adapter now rejects token-limit-truncated replies. The selected smaller alternative is **qwen2.5:1.5b**, an instruction model without Qwen3's hybrid-thinking control. Qwen3 is retained on disk, not deleted. See the latest model reports for the fallback's actual test results.

Model references used for this technical choice: [Qwen3 controls](https://qwenlm.github.io/blog/qwen3/) and the [official Qwen2.5 1.5B Ollama entry](https://ollama.com/library/qwen2.5:1.5b). No real-company policy research was involved.

The current demo default similarity threshold is **0.45**, replacing the earlier uncalibrated 0.65. The executed threshold sweep in `reports/demo_threshold_calibration.json` retained all eight answerable questions' gold passages within Top-3 at 0.45 and returned no passages for these two unanswerable questions. This threshold was chosen using the same authored demo set, so it is calibration evidence only and can overfit these examples; recheck it with new questions when changing rules.

To repeat the score inspection with one batched embedding request:

```powershell
backend/.venv/Scripts/python.exe backend/scripts/calibrate_demo_retrieval.py --output backend/reports/my_new_threshold_sweep.json
```

## Ingestion and questions

```powershell
backend/.venv/Scripts/python.exe -m backend.rag.cli audit
backend/.venv/Scripts/python.exe -m backend.rag.cli index
backend/.venv/Scripts/python.exe -m backend.rag.cli retrieve 'الاسترداد بيرجع فين وإمتى؟'
backend/.venv/Scripts/python.exe -m backend.rag.cli ask 'لقمة برو ديمو بكام وإزاي ألغيه؟'
backend/.venv/Scripts/python.exe -m backend.rag.cli ask 'المندوب بتاع أوردر 654 فين دلوقتي؟'
```

Collections are versioned by corpus content/source metadata, Arabic normalization version and installed embedding digest. Building checks every stored ID, document and source against the active approved demo corpus. Old collections are retained, not deleted. Every returned hit carries its stable ID, source and mock label. Repeated normalized questions are cached within one retriever instance only, avoiding redundant embedding reloads during evaluation; restarting the CLI creates a fresh snapshot/cache.

Ollama selects `answerable` plus approved passage IDs, not free-form policy prose. Only the selected authored text reaches the answer. An unsupported question, invalid selection, malformed response or provider failure leads to abstention. Specific live order/courier data, restaurant ingredients/allergens, and real Talabat policies cannot be supplied by this fictional policy set. Answers, including abstentions and support directions, carry the explicit fictional disclaimer. Nearest-neighbor retrieval alone is not proof that a question is answerable.

Card-payment support does not imply knowledge of a bank's OTP/3DS/authentication rules. Such requests are explicitly declined unless an approved `bank_authentication` topic is added to the corpus. No bank's code format or security procedure is invented.

## Evaluation and separation of results

```powershell
backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -v
backend/.venv/Scripts/python.exe -m backend.rag.cli evaluate
backend/.venv/Scripts/python.exe -m backend.rag.cli --output backend/reports/my_new_demo_evaluation.json evaluate
backend/.venv/Scripts/python.exe backend/scripts/check_demo_scope.py --output backend/reports/my_new_scope_checks.json
```

Use a **new** report path each time; the CLI refuses overwriting. The ten questions have eight answerable labels and two unanswerable labels (live courier location and restaurant allergens). Unanswerable examples have empty `relevant_kb_ids`; an optional `abstention_rationale_kb_ids` describes a limitation without pretending the unavailable fact exists. They remain separate from all Hugging Face datasets.

The report distinguishes:

- **Retrieval:** hit@3, mean recall@3 and false-positive retrieval rate for unanswerable questions. A related passage for an unanswerable question is a retrieval false positive even if the model later abstains.
- **Answers:** counts of answerable abstentions, correct unanswerable abstentions, required fact-fragment coverage, fictional disclaimers and pipeline errors. Fragment matching is a mechanical check, not a semantic answer-quality score. Actual answers and source IDs are saved for inspection.

The expected answers are authored from the same synthetic policy specification, so this is a small functional demo validation set, not an independent holdout and not real customer-support accuracy. Neither normal word matching nor plausible model output proves dialect fluency or generalization.

## Memory and performance measurement

```powershell
backend/.venv/Scripts/python.exe backend/scripts/benchmark_demo_models.py --output backend/reports/my_new_model_benchmark.json
& $ollamaExe ps
nvidia-smi --query-gpu=name,memory.total,memory.used,memory.free --format=csv
```

The benchmark runs two sequential embedding calls and two sequential chat calls with the adapter's `keep_alive: 0`; it records wall times and native load/evaluation timing. A sampling thread records GPU-wide memory, system RAM and Ollama per-model memory. Separate three-second keep-alive probes capture each model's residency and explicitly stop it before probing the other. Sampling is a lower bound on peaks, and GPU-wide numbers can include other applications. This does not require both models to remain in the RTX 3050's 4 GB VRAM simultaneously. Reloading models trades latency for conservative residency.

## Executed results and limits

See [reports/demo_validation.md](reports/demo_validation.md) for the full executed results, intermediate failures and file inventory. Current results:

| Check | Observed result |
| --- | --- |
| Ingestion/index integrity | 10/10 approved mock records; stored IDs/text/source metadata match |
| Retrieval at demo threshold 0.45 | 8/8 answerable hit@3; mean recall@3 1.0; 0/2 unsupported retrieval false positives |
| Final selected-model answers | Required facts present in 8/8 answerable examples; 2/2 unsupported evaluation cases declined; all 10 outputs labeled fictional |
| Additional guarded scope probes | 4/4 declined; no provider errors counted as a pass |
| Unit tests | 29 passed, one opt-in tiny-model test skipped (30 discovered) |
| Selected models | `bge-m3` + `qwen2.5:1.5b`; `qwen3:4b` remains installed with failure evidence |
| Short-call timings including reload | BGE 4.21–4.62 s; fallback chat 3.13–3.63 s |
| Actual answerable policy questions | Retrieval + selection 6.53–9.53 s |
| Separate residency probes | BGE 733 MiB device use; fallback 1199 MiB device use, all its model bytes on GPU; explicit stops unloaded both |

Raw current artifacts are `demo_index_validation.json`, `demo_model_evaluation_final.json`, `demo_scope_checks_guarded.json`, `demo_selected_model_readiness.json`, `demo_selected_model_smoke.json`, and `demo_selected_models_benchmark.json` under `reports/`. The original/revised prompt failures and initial 0.65 retrieval run are preserved separately rather than overwritten. Older files such as `draft_evaluation.json`, `local_model_readiness.json` and `phase23_validation.md` describe the pre-mock run.

These are small authored synthetic checks refined on the same examples, not a held-out dataset or real customer-support accuracy. The selector can still include extra related paragraphs and may fail on unfamiliar questions. Memory/timing observations are machine/load-specific, not guarantees.

The local HTTP API and React chat are available through the Phase 5 start commands. There is no live order state, real support channel, financial execution, fine-tuning or cloud inference. No Git repository is initialized and no commit, push or deployment is performed. Phase 5 changed no model, dataset, approved RAG policy, or retrieval code. The model-pull commands above document historical Phase 3 installation; do not run them to start Phase 5.
