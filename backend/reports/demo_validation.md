# Fictional academic demo validation — 2026-11-29

This run uses user-authorized invented policies for **لقمة ديمو**, not the real Talabat service. No official policy was searched for or awaited. All active KB/evaluation records and backend answers are labeled fictional/mock. Prior reports are retained as historical records.

## Data and chosen rules

Ten `demo-kb-*` policy records replace the active drafts. The original KB/eval files are preserved byte-for-byte under `data/archive/phase1_drafts/`. The complete invented rules are in `../DEMO_POLICIES.md`; editable values, policy templates and evaluation labels live in `../data/demo_company.json`.

- Orders: Cairo only, one restaurant per order, minimum food basket 50 EGP, orders from 09:00 to before 22:00 Cairo time; fictional order tracking screens, no live order data.
- Delivery: 20 EGP ordinarily, estimated 30–60 minutes from restaurant acceptance, no guaranteed arrival or automatic delay compensation.
- Cancellation: customer cancellation before restaurant acceptance is free and returns actual order payment including paid delivery; no customer cancellation after acceptance. Merchant/company cancellation also returns actual order payment. Unpaid cash has nothing to refund.
- Payment: cash on delivery or prepaid Visa/MasterCard; no mobile wallet or installments. Demo refund-wallet credit can pay for later food orders and has no expiry or cash withdrawal; Pro requires a card.
- Refunds: missing/wrong/damaged item claims within 24 hours of delivery; approved refund is affected-item price including tax, excluding delivery. Confirmed non-delivery and qualifying cancellations refund actual full order payment including paid delivery. Non-delivery must be reported within 24 hours after the latest delivery estimate. Taste preference alone and late-but-delivered orders do not qualify. No extra compensation is invented.
- Refund steps/time: order number, reason and affected item through simulated support; photos for wrong/damaged items, not required for missing items. Decision within 24 hours of reporting. After approval, original card within five business days (Sunday–Thursday, excluding public holidays); paid cash to the demo wallet within 24 calendar hours. No different-bank transfer or cash payout. No financial execution is connected.
- Pro: 59 EGP tax-inclusive per 30 days, card-paid automatic renewal, no free trial; unlimited free delivery for eligible Cairo food orders of at least 150 EGP while active, otherwise the normal 20 EGP fee. Food is not discounted. A failed renewal ends access at current expiry.
- Pro cancellation: stop future renewal before the next charge; benefits remain to the paid period's end; no current-period or prorated membership refund, cancellation penalty, or additional commitment.
- Support: simulated `المساعدة > محادثة الدعم`, reserved nonworking email `support@loqma.example`, daily 09:00–23:00 Cairo; initial response within ten minutes during hours, after-hours messages handled from the next opening. These contacts/screens are descriptions only.

Every monetary value is EGP and tax-inclusive. These conditions are fictional choices, not verified facts about any real company.

## Retrieval results

`demo_index_validation.json` confirms all ten indexed IDs/documents/source metadata exactly match the active approved mock corpus. `demo_audit.json` reports ten approved demo passages and zero verified real-company passages. Source file SHA-256, policy IDs and rendered content are checked at load time.

The initial 0.65 threshold found relevant evidence for only 2/8 answerable examples. The recorded threshold sweep selected 0.45 for this demonstration. At 0.45, the existing evaluation flow's extractive run recorded:

- Hit@3: 8/8 answerable examples.
- Mean gold-passage recall@3: 1.0, including both gold passages for multi-part questions.
- Unanswerable retrieval false positives: 0/2 examples.

Artifacts: `demo_extractive_baseline.json` (0.65), `demo_threshold_calibration.json` (all tested thresholds and ranked scores), `demo_extractive_calibrated.json` (0.45). The same ten authored examples were used for calibration and checking; this is not an independent holdout or real customer-support accuracy.

## Answer results

The extractive baseline contained all required fact fragments in 8/8 answerable examples and abstained on 2/2 unanswerable examples. All ten outputs included the fictional disclaimer. Its outputs also included some unrelated neighboring passages, so mechanical fragment coverage does not establish answer relevance or quality.

The first Qwen2.5 selection run (`demo_model_evaluation.json`) contained all required facts in 6/8 answerable examples; retrieval had found the right passages, but the selector omitted necessary evidence in the support and cancellation cases. The generic selector was revised to use a concise English instruction, include passage titles/topics, and place the original Egyptian Arabic question after the evidence. No expected answers or gold IDs are passed to the model.

The subsequent existing-flow run (`demo_model_evaluation_final.json`) scored all ten authored examples:

- Required fact-fragment coverage: 8/8 answerable examples; no answerable abstentions.
- Unsupported evaluation questions declined: 2/2; no invented live courier or allergen data.
- Fictional disclaimer: 10/10 outputs; pipeline errors: zero.
- Retrieval remains separately 8/8 hit@3 and mean recall@3 1.0, with 0/2 unsupported retrieval false positives.
- For the eight answerable questions, answer selection took 3.42–4.60 seconds; retrieval plus answer took 6.53–9.53 seconds. These actual policy-question times include serialized model reloads and a within-command query cache; they are distinct from short-greeting benchmark timings.

All selected text is copied from approved mock passages; model prose is not returned. Some responses still include additional related policy paragraphs. Fragment coverage is not semantic grading, conciseness, or a real-world accuracy score. The same authored set informed prompt/threshold refinement, so these are functional demo results, not independent validation.

Additional scope probes are stored separately from the ten questions. The initial prompt declined all four (`demo_scope_checks.json`), but the revised selector incorrectly used card-payment information for a bank-specific OTP question (`demo_scope_checks_final.json`, 3/4). A corpus-topic boundary now rejects OTP/3DS/bank-authentication requests when no approved `bank_authentication` topic exists; it is not keyed to evaluation IDs or answers. After that change, `demo_scope_checks_guarded.json` passes 4/4: real Talabat policy, bank-specific OTP, active promo code, and restaurant ingredient/allergen questions. Actual reasons distinguish a scope rejection from a broken provider. Unknown questions beyond these examples still need testing; the boundary is not a complete intent classifier.

## Models, memory and performance

Initial observation: 88,553,680,896 bytes free on C:, RTX 3050 Laptop with 4096 MiB VRAM, GPU memory used 0 MiB (3962 MiB reported free). System visible RAM was about 16 GB, with about 4 GB free at inspection. Ollama initially contained only `gemma3:270m` and `embeddinggemma:300m-qat-q4_0`.

Both requested models were installed successfully. `bge-m3` was used for the index and retrieval runs. `qwen3:4b` passed transport but failed the brief-greeting behavior check: it returned verbose English reasoning, consuming the 256-token budget. Native `think: false` plus a `/no_think` system control did not fix it. `demo_qwen3_failure_confirmation.json` records the explicit `done_reason=length` rejection. This is an observed behavior/configuration failure on this setup, not a claim that every Qwen3 use or machine fails.

The initial measured BGE two-text calls took 4.96 and 3.27 seconds including model reload. Qwen3 calls took 23.06 and 24.56 seconds while generating 256 tokens. The residency probe measured BGE at 689,187,061 bytes entirely on GPU (733 MiB device memory used), and Qwen3 at 3,534,917,467 bytes total with 2,344,636,907 bytes in VRAM (2315 MiB device memory used). Ollama reported about 34% CPU / 66% GPU for Qwen3 at context 4096. Both probes showed an empty resident-model list after their explicit stop; the GPU returned to 0 MiB used. See `demo_models_benchmark_initial.json` for raw samples. These initial transport timings do not establish usable Qwen3 answer quality.

The smaller instruction-only alternative `qwen2.5:1.5b` was installed and selected because the requested Qwen3 setup did not reliably produce a completed concise response and the smaller model provides more VRAM headroom. Its readiness check passed and its smoke test returned a brief Arabic greeting with 1024-dimensional BGE embeddings. The requested models and original tiny models are retained. Raw pull logs are ignored runtime artifacts.

The selected-stack benchmark (`demo_selected_models_benchmark.json`) passed both serialized calls per model. BGE's two-text requests took 4.62 and 4.21 seconds including reload. Qwen2.5's brief chat calls took 3.13 and 3.63 seconds including reload; these are short greetings, not full RAG-question latency. At context 4096, the residency probe measured the fallback at 1,169,382,440 bytes total, all in VRAM, with 1199 MiB device memory used. BGE's probe showed 733 MiB device use. Both explicit stops again left no resident models and 0 MiB device use. During the fallback probe about 2.65 GB of system RAM remained available. Disk space after the selected-stack benchmark was 83,527,606,272 bytes free. No out-of-memory failure occurred in these measured runs.

Only individual model residency is claimed. Sampled peaks are lower bounds, and the GPU-wide reading can include other applications. OS file/kernel caches were not cleared. `keep_alive: 0` releases models between calls, so these timings include reload overhead but are not cold-computer benchmarks. The greeting is transport/conciseness evidence, not a validated Egyptian-dialect score.

The adapter sends `keep_alive: 0` and processes embedding/chat operations sequentially. The benchmark script measures actual residency and cold-call latency, with separate short-residency probes and explicit stops; it does not assume both models fit simultaneously.

## Checks and preservation

- Generator validation: ten approved demo entries, eight answerable and two unanswerable questions; source hashes, templates, references and expected fact fragments valid.
- Offline unit suite: 30 discovered, 29 passed and one opt-in live tiny-model test skipped. Original draft-exclusion tests continue against archived drafts, not relabeled active demo data. New tests cover the Qwen control without changing user text, rejection of token-limit-truncated replies, and the bank-authentication boundary.
- Chroma corruption test confirms a stored source mismatch is refused.
- Python compilation and `pip check` passed; no new package installation was needed for this update.
- Final JSON validation parsed 22 active/report JSON files and checked active mock IDs, references and corpus fingerprint. The bank-authentication boundary matches none of the ten evaluation questions, so it does not alter the recorded final ten-question run.
- Hash comparison checked 24 preserved frontend/Gemini/report/import/sample files. Original KB/eval and archived pre-mock PHASE23 document match their pre-edit hashes exactly.
- No frontend build was repeated because frontend files/dependencies were untouched; the earlier missing-Vite build result remains historical.
- No Git repository was initialized; no commit, push, deployment or publishing was performed.

Final source/report inventory: 12 existing files modified, 30 new files created, zero existing files deleted (excluding generated/ignored runtime artifacts from the inventory). Final hashes confirm all frontend/Gemini files and all pre-existing report files remain unchanged.

## Change inventory

Modified: `data/talabat_kb.json`, `data/eval.json`, `rag/config.py`, `rag/ingestion.py`, `rag/retrieval.py`, `rag/answering.py`, `rag/ollama.py`, `rag/evaluation.py`, `rag/cli.py`, `tests/test_rag.py`, `README.md`, and `PHASE23.md`.

Created policy/operation files: `data/demo_company.json`, `data/archive/phase1_drafts/talabat_kb.json`, `data/archive/phase1_drafts/eval.json`, `scripts/prepare_demo_data.py`, `scripts/calibrate_demo_retrieval.py`, `scripts/benchmark_demo_models.py`, `scripts/check_demo_scope.py`, `DEMO_POLICIES.md`, and `DEMO_RUNBOOK.md`.

Created reports: `reports/archive/PHASE23_pre_mock.md`, `reports/demo_audit.json`, `reports/demo_index.json`, `reports/demo_index_validation.json`, `reports/demo_extractive_baseline.json`, `reports/demo_extractive_calibrated.json`, `reports/demo_threshold_calibration.json`, `reports/demo_model_readiness.json`, `reports/demo_model_smoke.json`, `reports/demo_models_benchmark_initial.json`, `reports/demo_model_smoke_non_thinking.json`, `reports/demo_qwen3_failure_confirmation.json`, `reports/demo_selected_model_readiness.json`, `reports/demo_selected_model_smoke.json`, `reports/demo_selected_models_benchmark.json`, `reports/demo_model_evaluation.json`, `reports/demo_model_evaluation_final.json`, `reports/demo_scope_checks.json`, `reports/demo_scope_checks_final.json`, `reports/demo_scope_checks_guarded.json`, and this file. The first Qwen3 smoke artifact is transport-only and is superseded by the explicit failure confirmation for response completion. Ignored Chroma/test/bytecode files and model pull logs are runtime artifacts; existing caches/models were not deleted.

## Current completion and limitations

Phase 2/3 work is complete for this offline academic demo; no required machine action remains blocked. Both requested models were installed and tested, with an observed Qwen3 failure leading to the documented smaller default. No official-company approval is needed for this fictional dataset.

The provider stays disabled by default until `RAG_PROVIDER=ollama` is set as documented. There is no HTTP backend or frontend integration, live order access, real financial/support service, fine-tuning, broad held-out benchmark, or production-accuracy claim. Future policy changes require regeneration/reindexing and evaluation on new questions. FastAPI and React integration remain outside this task.
