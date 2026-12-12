# Resumed at the user's request — 2026-12-11

## Research and defense drafts prepared

The user requested an evidence-based paper and detailed Arabic project history for the Sunday, 13 December discussion. `reports/paper/paper_draft_v1.pdf` (8 pages) and `project_history_and_defense_ar_v1.pdf` (12 pages) are review drafts with matching editable HTML sources. `evidence_index.html`, `evidence_snapshot.json` and `git_timeline_cairo.html` map claims to source files/hashes and distinguish report dates from commit times. No new training or quality benchmark was run while drafting. The drafts explicitly identify the val[:256] validation-loss limitation, pooled Bitext/EG style evaluation, synthetic acceptance suite, unknown EG provenance, and incomplete GGUF/corrective quality evaluation. Future results must not be retroactively attributed to this snapshot.

## Latest authorization: provisional use now

The user explicitly waived final-quality approval for the CURRENT trained checkpoint and requested a preliminary model-backed application immediately, to study the project and prepare the paper before Sunday. Do not require another approval or keep the current checkpoint disconnected solely because its quality is preliminary. Preserve the honest `quality_approved=false` label. The scheduled correction remains authorized; keep the preliminary app available while improving it tomorrow.

CPU-only export `nadermohamed11/hf-model-provisional-cpu-export/1` is COMPLETE, without using GPU quota. It verified the same adapter, merged into canonical FP16 `Qwen/Qwen2.5-3B-Instruct` and exported GGUF Q4_K_M. Downloaded only the final GGUF (1,929,902,624 bytes), report and prompt; no HF raw corpus. Verified GGUF SHA-256: `bbbcac5e080a58fd271004bd88b63bfb7ca062d33850ddf3a3fc4895b82ce1f9`. See `reports/provisional_export_report.json`. This is not bit-identical to NF4 training inference. Base revision was not exposed (null); converter commit is recorded.

The provisional model IS NOW CONNECTED and verified at `http://localhost:3000`: `kareem-hf-provisional:latest`, persisted in `backend/data/model_runtime.json`, provider Ollama, generation provisional, final quality false. Local CUDA inference stalled and timed out, so this model uses `PARAMETER num_gpu 0` (CPU); bge-m3 retrieval remains on GPU. Do not silently restore GPU inference. Reimport command: `..\backend\.venv\Scripts\python.exe scripts/import_provisional.py --export-dir train/out/provisional_full_v1/final --activate --cpu`. Backend actual process was 24072 (launcher 3552) on port 8000; frontend remains 5584 on 3000. Verify current ownership before process control.

Real integration smoke: 6 requests through Vite `/api/chat`, 3 model answers, 2 factual fallbacks, 1 unsupported action bypass. Detailed outputs/timing/health: `reports/provisional_app_smoke.json`. Supported request time was 10.61–16.20 seconds on CPU. Monthly subscription and refund responses fell back due to overlap/number checks. The annual-price question returned the documented 30-day price, not an annual quote; scope wording still merits review tomorrow. Actual browser chat also displayed a model-generated Arabic delivery-fee answer and its source. Health confirms real inference, available model and ready policy index. Backend: 98 tests OK, 1 skipped; frontend build successful. This is integration evidence, not model-quality approval.

Supported answers use experimental model phrasing, with heuristic currency/number/capability/language/overlap fallback. Existing unsupported/action/clarification routes bypass generation. The UI says `نسخة مبدئية`. `reports/PROVISIONAL_EXPERIMENT.md` gives honest paper/study notes. All historical statements below claiming current weights must remain disconnected are superseded for this current authorized prototype.

Automation `5b151ec1-09ee-4af5-888f-c02798fd8ff1` was UPDATED (still ACTIVE, schedule unchanged) to preserve this user-authorized preliminary version rather than disabling it for lack of final quality. Future correction candidates still need actual review before replacing the preliminary model. All older “keep unapproved model disconnected” instructions below describe the superseded pre-prototype requirement.

## Authorized scheduled continuation

The user explicitly requested automatic continuation when GPU quota renews, quality testing, application integration only if quality passes, and notification of the result. A local heartbeat attached to this same chat is ACTIVE: `5b151ec1-09ee-4af5-888f-c02798fd8ff1`, named `استكمال تصحيح الموديل وتفعيله`. Its first scheduled start is 12 December 2026 at 02:00 Africa/Cairo. At its first run it should update itself to hourly checks while unfinished, without creating a duplicate. Stop it after completion and notification; if user action is necessary, explain the blocker and suspend the follow-up. This supersedes historical statements below that no automation had yet been created. The task needs this computer and Codex available to access local code and credentials.

The user said `continue`; the earlier pause is revoked. Full training version 1 is COMPLETE. Metadata is in `reports/bulk_full_v1/bulk_model/run_metadata.json`. Training itself took 20,636 seconds, with 45,376 examples; all predictions were saved. The verified adapter SHA-256 is `7f50c9f3f7d4cacc4e198a024d717d91a29e61efedf0bf4b7909cb7f0269d370` (239,536,272 bytes).

The model is NOT approved: policy fact phrase recall is 107/353 and refusal phrase rate 63/120; these are not semantic accuracy. Actual policy answers contain a $59/59 EGP currency error, denial of cash payment, and false offers of a support handoff. See `reports/bulk_full_policy_review_v2/quality_audit.md` and the policy-only review JSON. CPU review kernel version 2 is COMPLETE. No HF raw records or corpus predictions were downloaded locally.

A new continuation pipeline, `kaggle/policy_correction.py`, loads that exact saved adapter, supplies reviewed context in the requested language, adds train-only evidence-preservation exercises, and replays 500 verified HF training examples on Kaggle. Original frozen questions/references/splits are unchanged. It compares before/after under the SAME new prompt protocol and chooses the full checkpoint using validation loss before held-out evaluation. Builder: `scripts/build_policy_correction.py`; four preparation/guard tests passed.

Pilot version 1 was submitted: https://www.kaggle.com/code/nadermohamed11/hf-bucket-policy-correction-pilot . Last checked QUEUED. Do not submit a duplicate. It performs only 3 optimizer steps and evaluates 8 validation examples, not official tests. On success, inspect finite loss/trainable adapter and source hash before building/submitting the full correction (two epochs). No full corrective job was submitted yet. Keep model integration disabled until actual quality and exported-artifact validation pass.

The queue has a confirmed external resource blocker: Kaggle reports GPU time used about 25,505.744 seconds versus a 21,600-second allowance, no time reserved, and reset `2026-12-12T00:00:00Z` (12 December 02:00 Africa/Cairo). Snapshot: `reports/correction_queue_status.json`. Do not purchase extra compute or switch to another unapproved model. The pilot remains queued; no monitor or reminder automation was created.

`scripts/run_policy_correction.py` now supports status and metadata/policy-only collection; full submission requires a completed pilot report with matching parent adapter, finite loss, trainable parameters and post-training predictions. Five correction tests pass. The collection regex excludes actual HF examples/predictions and weights.

The fixed application was started and verified through its real Vite proxy at `http://localhost:3000/api/chat`. Public frontend is now port 3000, PID 5584; backend is port 8000, actual PID 3888 (launcher PID 20616), both running from this nested checkout. Verify owners before controlling processes. Ollama is PID 19936 on 11434. Health confirms ready=true, 132 facts, expanded fingerprint `55258cb6cdc88ea851248874dad63695b1b6c43866dd4f0935422d7ebeb572b9`, generation disabled. Voucher and refund-duration smoke questions answered correctly. Snapshot: `reports/resumed_app_smoke.json`. New trained weights remain disconnected because their raw policy responses failed quality review.

At resume, only Ollama was listening on port 11434. The old frontend/API and staged API from the earlier session are no longer running. Start services from this nested Git checkout when ready; do not assume the old PIDs below are live.

## Historical pause checkpoint

The existing Kaggle training was NOT cancelled during the earlier pause. No automation was created.

## Resume from the existing job

Full training version 1: https://www.kaggle.com/code/nadermohamed11/hf-bucket-grounded-sft . Last observed RUNNING. Query status before any submission. Do not start a duplicate job.

Actual source: `hf://buckets/nadermohamed7/Bitext-customer-support-llm-chatbot-training-dataset-bucket`. Public bucket: 42 files, 120,069,742 bytes, not 3 GB. User prohibits downloading raw corpus locally. Raw files and corpus predictions must remain on Kaggle; collect only small metadata reports and policy-only reviews of existing local policy data.

Smoke version 1 completed successfully: `hf-bucket-sft-smoke`. Metadata: `reports/bulk_smoke_v1/bulk_smoke/run_metadata.json`. Prepared train 45,376 / val 3,611 / test 4,443. Training sources: RAG 23,472; Bitext 17,729; Egyptian translation 3,105; existing policies 1,070. Three optimizer steps are technical validation, not quality approval. Smoke policy answers still contain errors: `reports/bulk_policy_smoke_review/policy_only_review.json`.

New pipeline: `kaggle/bulk_sft.py`, `scripts/build_bulk_notebook.py`, `scripts/kaggle_bulk.py`. Full recipe: Qwen2.5-3B, QLoRA r32, one epoch, LR 5e-5, max sequence 2048, batch 1 / accumulation 16, one T4. Same fixed evaluation items before/after adaptation. Deployment remains disabled. Literal recall/token overlap are not semantic correctness.

On completion, collect ONLY `^bulk_model/run_metadata.json$` from the exact version. Audit policy-only predictions remotely, assess quality honestly, then export the NEW adapter on Kaggle, verify GGUF, re-evaluate the exported model, and only then integrate it. Historical export recovery is COMPLETE but belongs to the old weak model.

## Application state

Actual Git checkout is this nested `nlp` folder; workspace parent is an older non-Git running copy.

Fixed silent HF fallback, expanded presentation (83 hash-protected projections), refund duration routing, language marker substring matching, Windows Chroma temporary-directory creation, and multilingual corpus-only lexical reranking. Original frozen policies/tests were preserved.

Validation: backend 91 tests passed, 1 optional skipped; bulk tests 5, inventory 7, transport 28, SFT 19 passed. Frontend build passed. Final live release report: `backend/reports/expanded_v1/bulk_readiness_ranked_20261211/metrics.json`: all gates GO, development 458/458, holdout 196/196, top1 90.208%, hit@3 97.292%. Synthetic acceptance does not establish real-world accuracy. Earlier failed reports are retained.

This checkout's `backend/data/active_release.json` selects expanded_v1. A staged API is running on port 8001, launched hidden from this checkout with the parent workspace's backend virtualenv; Start-Process returned PID 1860 (verify port owner before controlling it). Live smoke confirmed ready=true, 132 facts, generation disabled. Logs: `backend/reports/expanded_api_8001.*.log`.

Original public frontend/API remain on ports 3000/8000, still using the older copy. No new trained model has been connected. Switch frontend/backend consistently when deployment is ready: their notice contracts differ. Ollama remains on 11434; do not stop it.

HF CLI installed and independently verified, version 2.7.0. Modern Kaggle API is available in gitignored `train/api_clients`; the system's older Kaggle client is unsuitable. Use the existing secure local authentication; never print credentials. The attempted separate API virtualenv installation was stopped and is not ready.

All changes are local and uncommitted. No branch, push, PR or automation was created. No local training or monitor loop remains active.
