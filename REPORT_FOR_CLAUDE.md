# Backend audit for Claude (read-only)

Scope: `backend/` plus the project root. Date: 2026-12-10. No project file was modified; only `ls`/`du`-style reads and tiny Python inspections. Sizes are on-disk sums.

## 1. Backend folder tree (2 levels) and the large data

```text
backend/                         (~6.4 GB total including caches and .venv)
  main.py               5.8 KB   FastAPI app: /health, POST /api/chat
  api_runtime.py        6.4 KB   RagRuntime: lock, health, index bootstrap
  requirements.txt                datasets, huggingface_hub, chromadb>=1,<2, fastapi, uvicorn
  README.md 12.9 KB; PHASE23.md 13 KB; PHASE4.md 9.3 KB; PHASE5.md 7.3 KB
  APPROVED_FACTS_RUNBOOK.md 6 KB; DEMO_RUNBOOK.md 13 KB; DEMO_POLICIES.md 8.5 KB
  rag/                  0.19 MB  17 Python files: config, ingestion, facts, retrieval, answering,
                                  language, routing, messages, evaluation, ollama, cli, ...
  scripts/              0.25 MB  16 scripts: import/prepare/author/validate/accept data,
                                  replay, benchmark, calibrate, measure, API checks
  tests/                0.12 MB  test_rag.py 26.9 KB, test_api.py 13.5 KB, test_routing.py,
                                  test_evidence.py, test_approved_runtime.py
  data/                 29.7 MB  active KB, demo source, eval sets, releases
    raw/bitext/         18.3 MB   one Bitext CSV (27K English support rows)
    releases/expanded_v1 11 MB    60-policy candidate release (not active)
    samples/            0.05 MB   first-5-rows JSONL previews of the HF datasets
    *.json                        talabat_kb 58 KB (active corpus), demo_company 62 KB
                                  (authoring source), eval/final/heldout sets 5-30 KB each
  reports/              32.1 MB  validation logs, JSON results, screenshots
    expanded_v1/        24.1 MB   candidate-release reports, replays, acceptance dirs
  .chroma/              1.24 MB  active Chroma DB: two 10-passage collections (20 embeddings)
  .chroma-approved-validation 0.71 MB; .chroma-expanded-v1 1.92 MB
  .test-chroma-*/ (x34) 41.8 MB  leftover per-test Chroma directories
  .t-bdwala3u/          0.02 MB  leftover temp DB
  .ds/                  3.74 GB  Hugging Face `datasets` Arrow cache
  .hf_cache/            1.92 GB  Hugging Face hub download cache
  .venv/                559 MB   Python 3.10.5 virtualenv (chromadb 1.5.9, fastapi 0.162.5)
```

The ~2 GB item is `backend/.hf_cache` (1.92 GB, 27 blobs; 10 are ~181 MB parquet shards, the rest are 77 MB down to a few KB). It holds three public Hugging Face datasets, downloaded by `scripts/import_datasets.py` (HF_HOME/`HF_DATASETS_CACHE` are pointed at `backend/.hf_cache` and `backend/.ds`): `MBZUAI-Paris/Egyptian-SFT-Mixture` (Egyptian Arabic `arz`, SFT chat data, ~1.8 GB of parquet shards), `oddadmix/arabic-rag-support-25K` (MSA Arabic QA + chunks), and `bitext/Bitext-customer-support-llm-chatbot-training-dataset` (English intents). `backend/.ds` (3.74 GB) is their Arrow conversion; ~3.6 GB of it is the 8 local Egyptian-SFT train shards. The Bitext CSV copy is `data/raw/bitext/...v11.csv` (18.3 MB). None of these caches is read by the runtime pipeline: only `scripts/import_datasets.py` and the small `data/samples/*.jsonl` previews touch them. The active RAG corpus is `data/talabat_kb.json`.

## 2. Policies

- **Count:** 10 active policies (`demo-kb-001` … `demo-kb-010`), 32 atomic facts, 96 renderings. A separate 60-policy / 132-fact candidate exists under `data/releases/expanded_v1/` but is explicitly **not active** (`data/active_release.json` keeps `talabat_kb.json` because the candidate failed release gates).
- **Files/format:** authoring source `data/demo_company.json` (`schema_version` 2.0, `policies[]`, `facts[]`, `topic_aliases`, `rules`); generated active corpus `data/talabat_kb.json` (`schema_version` 3.0, `entries[]`). Both UTF-8 JSON, hash-linked: each entry's `source.sha256` must match `demo_company.json`, and text must equal `text_template.format_map(rules)`.
- **Policy fields:** `id`, `topic`, `title`, `text_template`. Generated KB entry fields: `id`, `topic`, `title`, `text`, `mock`, `status` (`approved_for_demo`), `last_reviewed`, `source{evidence_type, url, document_ref, section, accessed_on, reviewed_by, sha256}`. Fact fields: `id`, `policy_id`, `topic`, `facets`, `keywords`, `evidence_fragments`, `renderings{ar-EG, ar-MSA, en}`.
- **Languages:** policy bodies and titles are Egyptian Arabic (`ar-EG`); every fact has authored `ar-EG`, `ar-MSA` and `en` renderings; notices exist in all three. There is no machine translation.

Three entries, verbatim from `data/talabat_kb.json` (titles + text):

```text
demo-kb-003 | tracking | متابعة حالة الأوردر
تتابع أوردر devX support hub الوهمي من «طلباتي > تفاصيل الطلب». الحالات بالترتيب: تم الاستلام، وافق المطعم، بيتجهز، مع المندوب، تم التسليم؛ والطلب الملغي يظهر «ملغي». المساعد الحالي بيشرح السياسة بس، ومعندوش وصول لطلبات حقيقية أو حالات أوردرات أو مكان مندوب لحظي، حتى لو اديته رقم أوردر.

demo-kb-006 | payment | وسائل الدفع المقبولة
devX support hub التجريبية بتقبل الدفع كاش عند التسليم أو مسبقاً بكارت Visa أو MasterCard بالجنيه المصري. مفيش محافظ موبايل أو تقسيط. رصيد المحفظة التجريبية الناتج عن استرداد كاش ينفع يتخصم من أوردر أكل لاحق، والباقي كاش أو كارت؛ الرصيد ملوش انتهاء ومش بيتسحب نقداً. اشتراك devX Plus ديمو بيتدفع بكارت فقط ومش من رصيد المحفظة. دي اختيارات وهمية، ومفيش بوابة دفع متصلة.

demo-kb-010 | pro_cancellation | إلغاء برو ومصير الفترة المدفوعة
لإلغاء تجديد devX Plus ديمو الوهمي، استخدم «حسابي > devX Plus ديمو > إلغاء التجديد» في أي وقت قبل عملية الخصم القادمة. الإلغاء يوقف الخصم القادم فقط، والمزايا تفضل لحد انتهاء فترة الـ30 يوم المدفوعة. رسوم الفترة الحالية 59 جنيه غير قابلة للاسترداد، ومفيش رد نسبي للأيام الباقية. مفيش غرامة إلغاء أو التزام بفترة إضافية. المسار ده وصف لسياسة الديمو ومش شاشة اشتراك منفذة.
```

## 3. Current pipeline, step by step

1. **API:** `POST /api/chat` with `{question (1–2000 chars), reply_language: auto|ar-EG|ar-MSA|en, context: ≤4 turns of policy/fact IDs}`. `RagRuntime` serializes all work behind one `threading.Lock`.
2. **Corpus:** `data/active_release.json` selects `backend/data/talabat_kb.json` and `backend/.chroma`. `load_corpus` requires `market=EG`, `language=ar-EG`, `mock=true`, `status=approved_for_demo`, fictional notices in 3 languages, no old brand tokens; placeholders/stale hashes are excluded or rejected. `load_catalog` re-hashes `demo_company.json` and requires exactly matching facts/aliases.
3. **Chunking:** none. One passage = one policy (287–560 characters). Embedding input is `normalize(title + "\n" + text)`; documents/metadata (source JSON, topic, last_reviewed) are upserted in batches of 32. The 32 facts are answer units, not embedded.
4. **Embedding:** `bge-m3` served by local Ollama (`/api/embed`, `truncate=false`, `keep_alive="5m"`); 1024-dim vectors. `RagRuntime` refuses any other embedding model.
5. **Vector DB:** Chroma 1.5.9 `PersistentClient`, HNSW cosine. Collection name `kb-<sha256[:40]>` over corpus fingerprint + model + model digest + normalization version + metric, so a changed corpus/model gets a fresh collection. Startup revalidates every stored ID/document/metadata against the approved corpus and raises on mismatch. The active `.chroma` file holds two 10-passage collections (20 embeddings), one per corpus fingerprint.
6. **Query expansion/top-k:** queries = original question, up to 2 clause facets, plus one topic-alias-expanded query (max 4 queries). Each query asks `n_results = min(max(top_k, 5), 10)` = 5 by default; results are merged by max cosine score; per-question results are cached by normalized question.
7. **Similarity threshold:** config `min_similarity=0.45`, but the retrieval floor is `max(0.20, min(min_similarity, 0.45) - 0.20)` = **0.25** by default. The threshold is only a candidate filter; answerability is decided by the fact selector. No reranker / cross-encoder exists; ordering is plain cosine score.
8. **Fact selection:** deterministic cascade in `rag/answering.py`: reviewed topic aliases, keyword/facet hints, plus ~40 hand-written rules for refund/payment/subscription/cancellation ambiguity. Only facts whose `policy_id` appears in the retrieved candidates are eligible. When no fact matches, it abstains; when only part of a multi-clause question is covered, it returns `partial` plus `partial_note`.
9. **Language:** heuristic only (`rag/language.py`): Arabic vs Latin script counts, then Egyptian-vs-MSA marker counts (`ايه/ازاي/بكام...` vs `هل/كيف/...`). Defaults to `ar-EG`. No translation; the answer uses the pre-authored rendering for the resolved language.
10. **Answer assembly:** selected fact renderings joined by newlines (fallback `ar-EG`), limitation messages appended, then the fictional-demo notice is prepended by `label_mock`. Sources are policy IDs; `retrieved_ids` are the selected policy IDs. Rewriting by a model is not used.

**Abstention logic:** pre-retrieval routing refuses instruction attacks, real-company questions, OTP/3DS, live-order/location, food-safety/medical, out-of-scope places/topics, and unsupported operations; small talk and topic-only/elliptical questions get fixed templates or `clarification`. After retrieval, `no_verified_relevant_evidence` (no candidates/selected facts), `partial` (missing facet), or `pipeline_unavailable:<Exception>` (embedding/index failure) are returned with `abstained=true` and empty `sources`. Wording comes from `rag/messages.py` in three languages.

**Prompt to the LLM:** **not found — no prompt is built in the release path.** `chat_generation` must be `"disabled"` (`Config.__post_init__` raises otherwise), `chat_model` defaults to `""`, and `reports/revision_performance_final.json` records `chat_calls: 0`. `Ollama.chat()` exists but is reachable only from CLI smoke/benchmark scripts. Its only system message is the Qwen3 control `"/no_think"` (appended to an existing system message or inserted as the first one); the sole other system string in the repo is a non-runtime data-authoring fixture in `scripts/author_expanded_release.py`: `ديمو أكاديمي خيالي؛ مفيش عمليات حقيقية.`

## 4. LLM

- **Runtime chat model:** none. Deterministic/extractive answering is the product; `RAG_PROVIDER` defaults to `extractive` (`ollama` is a legacy alias that now means local embeddings only); `RAG_SERVICE_ENABLED=false` is the whole-service kill switch.
- **Installed Ollama models** (`ollama list`): `bge-m3:latest` 1.2 GB (566.7 M params, F16, 1024-dim, 8192 ctx) — the only model used; `qwen2.5:1.5b` 986 MB (1.5 B, Q4_K_M, 32768 ctx); `qwen3:4b` 2.5 GB (4.0 B, Q4_K_M); `gemma3:270m` 291 MB; `embeddinggemma:300m-qat-q4_0` 238 MB.
- **Serving:** local Ollama at `http://127.0.0.1:11434` via native `/api/*`, using `urllib` with proxies disabled and redirects rejected. Cloud models, remote models and auto-downloads are refused; model presence is verified by digest.
- **Generation settings (code path, currently unused):** `temperature=0`, `num_ctx=4096`, `num_predict=256`, `stream=false`, `keep_alive=0`, optional `format=json`; Qwen3 adds `think=false` and `/no_think`; a response with `done_reason=length` is rejected as incomplete. Embeddings use `keep_alive=5m`.

## 5. Evaluation

- **Test sets (all UTF-8 JSON, `approved_for_demo`, matching the current corpus fingerprint `3c157afc…`):** `data/eval.json` (10), `data/calibration_facts.json` (10), `data/final_acceptance.json` (18, `regression-final-v2`), `data/final_facts.json` (18), `data/final_release.json` (16), `data/heldout_facts.json` (17), `data/heldout_questions.json` (17 raw questions). Candidate-only sets: `data/releases/expanded_v1/development.json` (458) and `holdout.json` (196).
- **Scripts:** `python -m backend.rag.cli evaluate` (`rag/evaluation.py`), `scripts/replay_development.py`, `measure_approved_runtime.py`, `check_demo_scope.py`, `check_early_routes.py`, `check_phase4_api.py`, `accept_expanded_release.py`, `validate_expanded_release.py`, `benchmark_demo_models.py`, `calibrate_demo_retrieval.py`.
- **Unit tests:** 5 files, 60 tests in `reports/revision_tests_final.log`, **1 failure, 1 skip** (`test_disabled_provider_stays_disabled` expects `provider_disabled`, gets `service_disabled`).
- **Headline results:** `revision_final.json` 17/18 passed, hit@3 1.0, retrieval false-positive rate 0.0; `revision_regression.json` 17/17; `revision_acceptance.json` 17/18, hit@3 0.9167, 1 false refusal; `revision_heldout_v1.json` 11/17, hit@3 1.0, **false-positive rate 0.2857 (2/7 unanswerable)**, 5 extra-fact cases, 0/2 correct clarifications; `revision_performance_final.json` cold p50 4.83 s, p95 6.94 s, chat calls 0. Stale (old brand corpus `c33367…`): `demo_model_evaluation_final.json` 10/10 scored, 8/8 required-fact coverage, 2/2 unsupported declined — this was the removed Qwen2.5 selector run.
- **Known failure cases:** `final-011` "What is the card refund timing in business days?" returned 8 unrelated payment/refund facts (status answered instead of the expected refusal/partial); `heldout-ambiguous-001` ("تقصد إيه؟") and `heldout-ambiguous-002` ("حاول") dumped 15–16 facts instead of clarifying; `heldout-ar-EG-003` missed the minimum-order fact; `heldout-ar-EG-008` (real-company refund question) answered with many facts. `qwen3:4b` returned verbose English reasoning and hit the 256-token cap (`demo_qwen3_failure_confirmation.json`). The OTP/bank scope leak (3/4) was fixed by a routing boundary (`scope_checks_guarded.json` 4/4). The 0.65 threshold found only 2/8 answerable examples; 0.45 was chosen on the same 10 authored examples, so these are functional checks, not independent accuracy.

## 6. Environment

- OS: Windows 11 Home, version 10.0.26300, 64-bit.
- Python: 3.10.5 in `backend/.venv`; Node 24.15.0 / npm 11.12.1 used for the frontend (per `PHASE5.md`).
- GPU: NVIDIA GeForce RTX 3050 Laptop GPU, **4096 MiB VRAM**, driver 610.91; plus Intel UHD integrated graphics.
- RAM: 15.7 GB visible. Ollama is the local inference server; no cloud calls.

## 7. Things that look wrong, fragile or half-finished

- **One test is knowingly red:** `backend/tests/test_api.py:176` expects reason `provider_disabled`, but `Config.enabled`/`abstain` now return `service_disabled`; the final test log is 60 run / 1 failure / 1 skip.
- **`select_facts` is a large hand-written rule table** (~40 keyword branches) and uses policy-ID ordering as semantics: `int(f.policy_id[-3:]) > 10` decides "narrow new policy" behavior. Renaming/reordering IDs silently changes answers; the heldout run shows the cost (15–16-fact dumps, 2/7 unanswerable false positives).
- **The "0.45 threshold" is not an answerability gate:** the actual candidate floor is 0.25, unsupported questions can still retrieve, and there is no reranker. The docs' threshold language is easy to misread as a refusal threshold.
- **Workspace debris and stale artifacts:** 34 `.test-chroma-*` dirs (41.8 MB), 3 extra Chroma roots (`.chroma-approved-validation`, `.chroma-expanded-v1`, `.t-bdwala3u`), and project-root leftovers (`chroma-*`, `tmp-chroma-*`, five `edge-offline-*` dirs). `reports/demo_index_validation.json` still describes fingerprint `c33367…`, not the current `3c157…`; the retriever refuses an incomplete existing collection and requires a new index path, which is operationally brittle.
- **Documentation and code contain dead/removed paths:** `demo_validation.md` documents a Qwen2.5 LLM selector and the old `لقمة ديمو` / `support@loqma.example` brand, both absent from the current code; `ABSTENTION` in `answering.py` is unused; `_legacy_answer` concatenates approved passages for non-mock corpora without fact selection (a half-finished legacy branch).
