"""Build an evidence-based research draft and Arabic defense guide, offline.

PDF and self-contained HTML share the same content. No model training, credentials,
raw dataset downloads or application configuration changes occur here.
"""
import collections
from datetime import datetime, timezone, timedelta
import hashlib
import html
import json
import os
import re
from pathlib import Path
import sys
import subprocess

sys.path.insert(0, str(Path(os.environ['TEMP']) / 'kareem-paper-tools'))
import arabic_reshaper
from bidi.algorithm import get_display
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle, Flowable

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
DATE = '11 December 2026'
SOURCES = {
 'E01': 'backend/data/dataset_import_report.json',
 'E02': 'backend/reports/phase23_validation.md',
 'E03': 'backend/reports/phase4_validation.md; backend/reports/phase5_validation.md',
 'E04': 'backend/reports/approved_facts_validation_20261203.md',
 'E05': 'backend/reports/expanded_v1/IMPLEMENTATION_REPORT.md',
 'E06': 'data/sft/validation_report.json; reports/sft/run_metadata.json; reports/sft/ARENA_HANDOFF.md',
 'E07': 'reports/hf_bucket_inventory_20261211.json; reports/bucket_preflight_v2/bucket_preflight_report.json',
 'E08': 'reports/bulk_full_v1/bulk_model/run_metadata.json; kaggle/bulk_sft.py',
 'E09': 'reports/bulk_full_policy_review_v2/quality_audit.md; reports/bulk_full_policy_review_v2/full_policy_review.json',
 'E10': 'backend/reports/expanded_v1/bulk_readiness_ranked_20261211/metrics.json; backend/rag/retrieval.py',
 'E11': 'reports/provisional_export_report.json; reports/provisional_import.json',
 'E12': 'reports/provisional_app_smoke.json; reports/provisional_browser_health.json; reports/provisional_backend_tests.log',
 'E13': 'reports/correction_queue_status.json; reports/BULK_TRAINING_HANDOFF.md; kaggle/policy_correction.py',
 'E14': 'backend/api_runtime.py; backend/rag/provisional.py; backend/data/model_runtime.json',
 'E15': 'kaggle/notebook_support.py; scripts/kaggle_bulk.py; scripts/inspect_hf_source.py; .github/workflows/kaggle_train.yml',
 'E16': 'Git log, local HEAD dbd6eff; commits 7ec76d5, 2f72780, 66dcc2d, 2baaa34, 0b48148, b917fbd',
}
REFS = [
 ('R1', 'Lewis, Patrick, et al. 2020. “Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks.” NeurIPS. arXiv:2005.11401.', 'https://arxiv.org/abs/2005.11401'),
 ('R2', 'Dettmers, Tim, Artidoro Pagnoni, Ari Holtzman, and Luke Zettlemoyer. 2023. “QLoRA: Efficient Finetuning of Quantized LLMs.” arXiv:2305.14314.', 'https://arxiv.org/abs/2305.14314'),
 ('R3', 'Qwen Team. 2024. “Qwen2.5 Technical Report.” arXiv:2412.15115, revised January 2025.', 'https://arxiv.org/abs/2412.15115'),
 ('R4', 'Chen, Jianlv, et al. 2024. “M3-Embedding: Multi-Linguality, Multi-Functionality, Multi-Granularity Text Embeddings Through Self-Knowledge Distillation.” arXiv:2402.03216.', 'https://arxiv.org/abs/2402.03216'),
 ('R5', 'Bitext. “Bitext Customer Support LLM Chatbot Training Dataset.” Dataset card, accessed December 11, 2026.', 'https://huggingface.co/datasets/bitext/Bitext-customer-support-llm-chatbot-training-dataset'),
 ('R6', 'oddadmix. “arabic-rag-support-25K.” Dataset card, accessed December 11, 2026.', 'https://huggingface.co/datasets/oddadmix/arabic-rag-support-25K'),
]

def H(s): return ('h', s)
def P(s): return ('p', s)
def T(headers, rows, widths=None): return ('table', headers, rows, widths)
def C(s): return ('caption', s)

paper = [
 [H('Kareem: A Multilingual Policy Assistant'),
  P('Evidence-constrained retrieval and QLoRA adaptation on limited hardware'),
  P('Working paper draft v1 | Evidence snapshot: 11 December 2026, Africa/Cairo. Authors, affiliation and course details must be supplied by the student team before submission.'),
  H('Abstract'),
  P('We present an academic customer-support prototype for a fictional service, devX support hub, supporting Egyptian Arabic, Modern Standard Arabic and English. The system separates a validated policy knowledge base from a language model used to phrase supported answers. A local BGE-M3/Chroma retriever and deterministic fact selector provide source-linked evidence; Qwen2.5-3B-Instruct is adapted with QLoRA on Kaggle. The completed mixed-source run used 45,376 training examples. Under identical prompts and decoding, mean token F1 increased from 0.1979 to 0.5002 on 353 policy items, from 0.3781 to 0.6977 on 100 contextual-QA items, and from 0.2164 to 0.4259 on 100 support-style/translation items. These are lexical-overlap measures, not semantic accuracy. Manual inspection found currency errors, policy contradictions and unsupported handoff offers. We therefore expose the adapted model as a provisional local prototype with heuristic rejection and approved-text fallback. Six HTTP integration checks and a browser check confirm connectivity, not final model quality. [E08–E14]'),
  H('1. Problem and scope'),
  P('Support answers must preserve amounts, currencies, deadlines and capability limits. Fluent wording alone is insufficient: a subscription price stated in dollars instead of Egyptian pounds is materially wrong. Our objective is to combine traceable policy answers with a small adapted model that can run on a student laptop. The application explains fictional policies; it has no live order, account, payment, refund or human-support integration. [E09, E14]'),
  P('This is an engineering case study rather than a new model architecture or a claim of state-of-the-art performance. Its contribution is an auditable account of retrieval, dataset preparation, parameter-efficient training, observed failures and a working provisional deployment. AI assistance was used for implementation, synthetic policy/evaluation authoring and this draft; independent human evaluation remains future work. [E05, E08–E14]'),
 ],
 [H('2. Architecture and development'),
  P('Retrieval-augmented generation combines model parameters with external evidence [R1]. Our earlier local system evolved into a stricter retrieval-and-rendering baseline: a pretrained embedding model finds policies, while deterministic rules select approved facts and their authored language renderings. It did not train the embedding model or generate free-form answers. The current prototype adds a separately adapted generator after that selection stage. This is not an implementation of the original RAG paper’s joint retriever-generator training. [E02–E05, E14]'),
  H('2.1 Knowledge and retrieval'),
  P('The active expanded knowledge base contains 60 fictional policies and 132 atomic facts, with three authored renderings per fact (396 renderings). A policy is an indexed passage; facts are answer units, not separate indexed chunks. BGE-M3 supplies dense embeddings through local Ollama, and persistent Chroma uses cosine similarity. Source hashes, policy IDs and model identity version the index and validate provenance. We use BGE-M3 as a pretrained dense embedder; its sparse and multi-vector modes are not implemented here. [R4; E05, E10]'),
  P('Retrieval uses the original question, up to two question facets and a reviewed topic-alias expansion, with at most four query variants. Each variant requests up to five candidates. Candidates passing a semantic floor of 0.25 are merged and ranked using semantic similarity with a small corpus-based lexical adjustment. Therefore top_k=3 does not mean only three candidates are inspected; Hit@3 is calculated on the first three ranked candidates. No learned cross-encoder reranker was trained. [E10]'),
  H('2.2 Request and answer flow'),
  P('React/Vite sends a same-origin /api/chat request to FastAPI. The runtime validates the fictional corpus, applies scope and capability rules, resolves bounded policy/fact-ID context, retrieves evidence and assembles an approved answer in the requested language. Small talk, unsupported actions, clarification and partial-answer routes can remain deterministic. Supported complete answers then enter the provisional model rephrasing step. A single runtime lock serializes retrieval and generation. [E03, E04, E14]'),
  T(['Layer', 'Role in the current prototype'], [
   ['React and Vite', 'Chat, language selection, loading/errors and source display'],
   ['FastAPI and fact catalog', 'Scope, provenance, evidence selection and approved answer'],
   ['Ollama BGE-M3 and Chroma', 'Local embeddings and persistent policy retrieval'],
   ['Adapted Qwen2.5-3B', 'Provisional wording of supported answers'],
   ['Heuristic checks', 'Accept wording or return the approved answer'],
  ], [1.75,4.75]),
  C('Table 1. Architecture summary. Code evidence: E10 and E14. The generator is not the authority for company facts.'),
 ],
 [H('3. Data and preparation'),
  P('Early local imports, recorded on November 29, included Bitext support data, an Arabic contextual-QA dataset and MBZUAI-Paris/Egyptian-SFT-Mixture. Downloaded hub and Arrow caches were not automatically indexed as company policy or used in fine-tuning. The later user-supplied Hugging Face bucket is a separate source. Its inspected snapshot contains 42 files totaling 120,069,742 bytes (about 120 MB decimal), not the initially assumed 3 GB. Training reads selected files inside Kaggle; this phase did not download the raw bucket corpus to the laptop. [E01, E07]'),
  T(['Prepared source / task', 'Train', 'Validation', 'Test pool'], [
   ['Contextual Arabic QA', '23,472', '1,303', '1,884'],
   ['Bitext general support', '17,729', '1,023', '1,088'],
   ['EG aligned translation', '3,105', '1,113', '1,118'],
   ['Authored frozen policies', '1,070', '172', '353'],
   ['Total', '45,376', '3,611', '4,443'],
  ], [3.1,1.12,1.16,1.12]),
  C('Table 2. Prepared examples, not file counts or token counts. Policy test pool = 233 policy test items + 120 out-of-scope items. Contextual-QA test pool includes 500 official test records and 1,384 held-out records from the source train file. [E06, E08]'),
  P('Bitext examples teach general support language rather than authoritative service rules. The loader rejects digit-bearing responses as a conservative policy filter, removes obvious completed-action claims and groups by normalized response template when assigning splits. Egyptian parquet speakers are professions or roles, not reliable user/assistant labels, so aligned English/Egyptian turns become translation tasks. Only EG files enter this task; other dialect files, images, README and metadata are excluded. The original publisher and exact redistribution conditions of the bucket’s EG copy still require confirmation. [E07, E08]'),
  P('Arabic QA examples include supplied context chunks with each question. Existing test files retain test membership; additional splits use stable hashes. Authored policy splits and targets remain frozen. Training/validation records overlapping held-out normalized questions or groups are removed. This reduces exact duplication; it does not establish semantic deduplication, company-disjoint evaluation or independence from the base model’s pretraining data. [E08]'),
  P('A 2,048-token length check rejects overlength examples rather than silently truncating answers or evidence. The saved full-run metadata reports no overlength rejections. Source paths, sizes and SHA-256 hashes identify downloaded training files. A bucket is mutable storage, so it is not described as a dataset repository pinned by a Git commit. [E07, E08, E15]'),
 ],
 [H('4. Model adaptation'),
  P('We adapted the existing instruction model unsloth/Qwen2.5-3B-Instruct-bnb-4bit using Unsloth/TRL and low-rank adapters. QLoRA trains adapters while a quantized base model remains frozen [R2]; the Qwen family is described in [R3]. We did not pretrain a foundation model, train BGE-M3, or update all base-model weights. Both experiments used one visible Tesla T4 GPU on Kaggle. [E06, E08]'),
  T(['Setting', 'Policy-only experiment', 'Mixed-source experiment'], [
   ['Training examples', '1,070', '45,376'],
   ['Epochs / optimizer steps', '3 / 201', '1 / 2,836'],
   ['Sequence limit', '1,536 tokens', '2,048 tokens'],
   ['Learning rate', '2 × 10^-4', '5 × 10^-5'],
   ['LoRA rank / alpha / dropout', '32 / 32 / 0', '32 / 32 / 0'],
   ['Batch / accumulation', '1 / 16', '1 / 16'],
   ['Optimizer / schedule / seed', '8-bit AdamW / cosine / 42', '8-bit AdamW / cosine / 42'],
   ['Recorded training time', '1,214.97 s wall timer', '20,636.47 s trainer runtime'],
   ['Final logged validation loss', '0.27703', '0.64484'],
  ],[2.6,1.9,2.0]),
  C('Table 3. Training settings. These are different experiments and their losses are not directly comparable: data, sequence limits, training duration and evaluation protocols differ. The first run’s trainer runtime is 1,212.44 s; its external timer is 1,214.97 s. [E06, E08]'),
  P('For the mixed run, LoRA targets q_proj, k_proj, v_proj, o_proj, gate_proj, up_proj and down_proj. Assistant-response-only loss masks instruction tokens. Packing is disabled; FP16, warmup ratio 0.03 and weight decay 0.01 are recorded. Validation loss is evaluated every 250 steps and at the final step on val[:256], not on all 3,611 validation examples. Source ordering makes this a Bitext-heavy, apparently Bitext-only slice; it is not a balanced validation estimate of all tasks. [E08]'),
  P('The first policy-only run completed training and prediction but its notebook failed after export-path handling; this was not evidence that its training failed. Its adapter differs from the current mixed-source adapter. The mixed run completed training and saved predictions, taking 22,484.71 seconds overall including preparation and before/after inference. Its mean training loss was 0.57702. Neither loss value establishes factual correctness. [E06, E08]'),
 ],
 [H('5. Evaluation and model results'),
  P('The mixed-run evaluation set was selected and hash-recorded before baseline inference. It contains 353 policy items, 100 contextual-QA items and 100 pooled support-style/translation items, sampled by stable message hashes from the test pool. The last category combines eligible Bitext and EG records; the saved summary does not establish their exact sampled proportions. It is not a standalone Egyptian-dialect fluency benchmark. [E08]'),
  P('Base and adapted models received identical context, questions and greedy decoding (do_sample=False, max_new_tokens=256). Policy inputs use known policy context; contextual-QA inputs supply chunks directly. These scores therefore do not measure end-to-end Chroma retrieval or generalization to unseen policies. Multi-turn inference uses prior model answers, not gold assistant history. [E08]'),
  T(['Metric', 'Base', 'Adapted'],[
   ['Policy mean token F1 (353 items)', '0.1979', '0.5002'],
   ['Contextual-QA mean token F1 (100)', '0.3781', '0.6977'],
   ['Support-style/translation mean token F1 (100)', '0.2164', '0.4259'],
   ['Literal key-fact matches', '37/353 (10.48%)', '107/353 (30.31%)'],
   ['OOS refusal-phrase matches', '4/120 (3.33%)', '63/120 (52.50%)'],
   ['Truncated outputs: policy / QA / style', '7 / 7 / 0', '0 / 0 / 0'],
  ],[3.65,1.43,1.42]),
  C('Table 4. Same-prompt comparison, before and after mixed-source adaptation. “353” is both the number of policy evaluation items and, coincidentally, the total number of annotated key-fact phrases; it is not one correctness label per item. [E08]'),
  ('chart',),
  P('Token F1 is calculated per example as 2O/(|P|+|R|), where O is multiset token overlap after case-folding and word-token normalization; results are averaged. Fact recall matches annotated phrases, while refusal rate uses a phrase detector. Paraphrases can be penalized and wrong answers can share words. A zero action-claim detector count did not rule out observed unsupported handoff offers. No semantic accuracy, confidence intervals or significance test is claimed. [E08, E09]'),
 ],
 [H('6. Retrieval baseline and provisional deployment'),
  P('The expanded deterministic baseline passed 654/654 authored acceptance cases: 480 supported cases, 150 general out-of-scope cases and 24 near-miss cases. Its ranked retrieval Top-1 was 433/480 (90.21%) and Hit@3 was 467/480 (97.29%). Fact coverage was 480/480 despite lower retrieval Hit@3 because the answer pipeline can inspect a wider candidate/evidence set and apply deterministic selection. These metrics describe a synthetic functional suite, not the generative model’s accuracy or independent customer-support effectiveness. The suite was used in development; no clean external generalization claim follows. [E10]'),
  P('The mixed-source adapter was exported on Kaggle CPU, merged into canonical FP16 Qwen/Qwen2.5-3B-Instruct and quantized as GGUF Q4_K_M. Export took 756.73 seconds. The verified GGUF is 1,929,902,624 bytes. Because training used an NF4 base, this FP16 merge and runtime quantization are not bit-identical to training inference. The converter commit and artifact hashes are recorded; the export did not expose an immutable base revision. We have not rerun all 553 model-evaluation items on the GGUF. [E11]'),
  P('The user explicitly authorized preliminary deployment before final quality approval. Ollama serves kareem-hf-provisional:latest locally. GPU inference stalled and timed out on the laptop, so generation was switched to CPU; BGE-M3 retrieval remains on GPU. The UI labels the system as provisional. The six HTTP smoke requests produced three accepted model replies, two approved-text fallbacks and one unsupported-action bypass. Supported requests took 10.61–16.20 seconds. A further browser request showed an Arabic model answer with its source. These are convenience integration checks, not a benchmark. [E12, E14]'),
  T(['Observed request', 'Actual prototype behavior'],[
   ['Delivery fee, English and Egyptian Arabic', 'Model answers preserved 20 EGP'],
   ['Monthly subscription', 'Low-overlap model answer replaced by approved 59 EGP / 30-day text'],
   ['Card-refund timing', 'Number check rejected candidate; approved timing returned'],
   ['Cancel my order now', 'Deterministic refusal: no live operation'],
   ['Annual subscription price', 'Returned documented 30-day price; absent annual rate not explicitly resolved'],
  ],[2.75,3.75]),
  C('Table 5. Integration examples from the real application; these are not an exhaustive semantic review. [E12]'),
 ],
 [H('7. Failure analysis and limitations'),
  P('Purposive review of the adapted policy predictions found three material failure classes: 59 EGP became $59; a response denied cash payment despite the policy allowing it; and the model offered support transfer although no handoff exists. Other errors concerned register, unknown quantities and irrelevant policy detail. Valid paraphrases also failed literal scoring. These examples establish real defects but do not estimate their population frequency. [E09]'),
  P('The prototype asks the model to preserve an approved response and checks numeric sets, currency substitutions, obvious capability claims, requested script, lexical overlap and negative restrictions. Rejected or unavailable generation returns the approved text. These are heuristic safeguards: number sets do not check number-to-meaning alignment, a negative word does not prove preservation of every exception, and a word-overlap threshold cannot verify entailment. Residual errors include treating an annual-price question as a request for the documented 30-day price. [E12, E14]'),
  P('Data limitations include synthetic policies and evaluation questions, exact rather than semantic deduplication, no independently annotated representative test set, no company-disjoint split guarantee and an unbalanced 256-example validation-loss slice. Broad support data may encourage action-oriented language that conflicts with the demo’s capabilities; this is a plausible mechanism, not a verified causal attribution. We have not performed ablations to isolate the effect of each source. [E05, E08, E09]'),
  P('The earlier policy-only run achieved 123/353 literal fact matches and 70/120 refusal matches. The mixed run achieved 107/353 and 63/120. It would be wrong to claim that adding data improved factual correctness on that basis: prompt and training protocols changed, so this is not a controlled comparison. The valid before/after comparison in Table 4 uses the same mixed-run prompts. [E06, E08]'),
  H('8. Pending work and conclusion'),
  P('A corrective continuation pipeline has been prepared from the verified mixed-source adapter, using localized evidence, preservation exercises and 500 verified training-only HF replay examples. Its pilot was last recorded queued because Kaggle GPU quota was exhausted; no completed corrective result or successful full correction is reported. The next study should compare parent and corrected weights under the same new prompt, use validation for selection, retain held-out tests, inspect semantic failures, check corpus regression and repeat evaluation on the exported artifact. [E13]'),
  P('The project demonstrates a functioning local policy assistant and a completed, traceable QLoRA experiment. Adaptation improved lexical overlap against its same-prompt base model, but factual reliability remains inadequate for unrestricted generation. The present deliverable is a provisional evidence-constrained prototype with fallback. Human review, broader testing and corrected training are required before stronger claims. [E08–E14]'),
 ],
 [H('References and reproducibility record'),
  *[P(f'[{key}] {title} {url}') for key,title,url in REFS],
  H('Artifact identity'),
  P('Mixed training kernel: nadermohamed11/hf-bucket-grounded-sft/1. Export kernel: nadermohamed11/hf-model-provisional-cpu-export/1. Current generator: kareem-hf-provisional:latest. Local interface: http://localhost:3000. Current integration code includes uncommitted local changes beyond Git HEAD dbd6eff; that commit alone does not reproduce the prototype. [E08, E11, E12, E16]'),
  P('Mixed adapter SHA-256: 7f50c9f3f7d4cacc4e198a024d717d91a29e61efedf0bf4b7909cb7f0269d370. GGUF SHA-256: bbbcac5e080a58fd271004bd88b63bfb7ca062d33850ddf3a3fc4895b82ce1f9. llama.cpp converter: 7bc939427c7bb76d770e90d944790db5bc3eabfd. Export base revision: unknown. Full run dependency versions are not completely pinned by its metadata; do not reuse the policy-only run’s version list as if it described this run. [E06, E08, E11]'),
  P('Dataset cards currently list Bitext under CDLA-Sharing-1.0 and the Arabic contextual-QA dataset under Apache-2.0 [R5, R6]. These cards do not establish licensing of every bucket copy or the EG data. Verify source attribution, redistribution obligations and permissions before public release. No credentials or raw HF examples are included in this draft.'),
  H('Local evidence index'),
  P('E01–E16 resolve to exact repository files in evidence_index.html and evidence_snapshot.json accompanying this draft. Key reports: E08 training and metrics; E09 qualitative failures; E10 retrieval acceptance; E11 export provenance; E12 application smoke; E14 current runtime. Historical reports are intentionally preserved; their old “disabled” status is superseded only for the user-authorized provisional model.'),
  P('Before submission: add authors/affiliation, verify dataset attribution and citation style, review this draft against the actual code, retain the provisional label, and add corrective results only after they exist. No user study, independent human accuracy score, production deployment, security audit or successful corrective training is claimed.'),
 ],
]

guide = [
 [H('حكاية مشروع كريم من البداية لحد النسخة الحالية'),
  P('دليل مذاكرة ومناقشة — مسودة مراجعة بتاريخ 11 ديسمبر 2026، بتوقيت القاهرة. الموعد المقصود بيوم الأحد هو 13 ديسمبر 2026. الكلام مبني على تقارير المشروع والكود وتاريخ Git، وليس على افتراض إن كل حاجة مكتوبة في تقرير قديم ما زالت هي الحالة الحالية.'),
  H('الفكرة اللي تبدأ بيها قدام الدكتور'),
  P('إحنا بنينا مساعد سياسات لشركة خيالية اسمها devX support hub، واسم المساعد كريم. بيشرح سياسات بالمصري والفصحى والإنجليزي، وبيظهر مصدر الإجابة. بدأنا بنظام محلي يسترجع معلومات من قاعدة معرفة، وبعد كده جهّزنا تدريبًا خفيفًا لموديل موجود أصلًا، وشغّلناه على Kaggle لأن جهازنا محدود. دلوقتي وصلنا الموديل بالتطبيق كنسخة مبدئية، ومعاه رجوع للإجابة المعتمدة لو صياغته فيها مشكلة واضحة. [E01–E14]'),
  P('إحنا ما بنيناش موديل لغوي من الصفر. استخدمنا Qwen2.5-3B-Instruct، ودرّبنا إضافات صغيرة اسمها LoRA adapters. وما عملناش نظام طلبات حقيقي: المساعد ما يقدرش يلغي أوردر، يرجّع فلوس، يدخل حساب، أو يحوّل المستخدم لموظف. واجهة الشات والـAPI شغّالين فعلًا، لكن العمليات التجارية نفسها مش منفّذة.'),
  H('ثلاث حاجات لازم ما تخلطهمش'),
  P('١. تنزيل الداتا: نقل ملفات إلى الكاش أو التخزين. ده لوحده لا يغيّر الموديل ولا يعمل بحثًا داخلها. ٢. الاسترجاع Retrieval: تحويل السؤال والسياسات إلى embeddings والبحث عن أقرب سياسات. ده لا يدرّب أوزان الموديل. ٣. التدريب Fine-tuning: تمرير أمثلة سؤال/سياق/إجابة وحساب loss وتعديل الـadapters. الثلاث خطوات حصلوا في أوقات مختلفة وبمصادر مختلفة.'),
  H('حالة المشروع في جملة'),
  P('عندنا baseline حتمي للاسترجاع والإجابات المعتمدة، وتجربتان تدريب منفصلتان، ونسخة محلية مبدئية تستخدم أحدث موديل متدرّب. التحسين النهائي والتقييم البشري المستقل لسه ما اتعملوش. الملفات اللي فيها الدليل متعرّفة بأرقام E01–E16 في ملحق الأدلة.'),
 ],
 [H('الخط الزمني: 29 نوفمبر إلى 4 ديسمبر'),
  H('29 نوفمبر 2026 — تنزيل الداتا وتجهيز العمل المحلي'),
  P('تقرير الاستيراد مسجّل بتاريخ 29 نوفمبر: نزلت مصادر عامة للتجربة هي Bitext، وarabic-rag-support-25K، وEgyptian-SFT-Mixture. الأخير تقريره بيذكر 1,817,288 سجل train. اتكوّن hub cache وArrow cache؛ تقرير فحص لاحق قدّرهم بحوالي 1.92 و3.74 جيجا. دي أحجام كاش محلي تاريخية، مش حجم الباكت الحالية ولا عدد الأمثلة اللي اتدرّبت. مش بنعيد تنزيلهم في المرحلة الحالية. [E01]'),
  P('في البداية حاولنا نثبت سياسات شركة حقيقية من صفحات FAQ، لكن الوصول رجع HTTP 403. ما اعتبرناش صفحات غير مقروءة مصدرًا معتمدًا. علشان نقدر نعرض مشروع واضح، عملنا سياسات لشركة خيالية، كانت بعض التقارير الأولى بتسميها «لقمة ديمو»، وبعد كده الاسم أصبح devX support hub. ما فيش تاريخ مؤكد لكل خطوة تغيير اسم على حدة. [E02, E03]'),
  P('اتجهّز normalization وembeddings وفهرس Chroma وقواعد التحقق من المصدر والرفض لو مفيش دليل. اتغلفوا في FastAPI، واتربطت واجهة React بالشات المحلي. تقارير 29 نوفمبر بتثبت تجارب واجهة وردود واسترجاع واستعادة الخدمة بعد تعطيل الـAPI. بعض المراحل المبكرة جرّبت qwen2.5:1.5b لاختيار الأدلة، وظهرت تجربة qwen3:4b بمشكلة الإطالة وحد التوكنات. ده استدلال بموديلات جاهزة، مش تدريبهم. [E02, E03؛ تقرير REPORT_FOR_CLAUDE.md]'),
  H('3 ديسمبر — فصل الإجابة المعتمدة عن التوليد'),
  P('النسخة الحتمية كانت بتستخدم 10 سياسات و32 حقيقة ذرية و96 صياغة بثلاث لغات. فضل BGE-M3 للاسترجاع، لكن اتشال الاعتماد على chat model لاختيار أو توليد الرد. اتوحّد مسار API وCLI والتقييم، واتعملت قواعد للغة والصلاحيات والأدلة والرفض. تقرير اليوم ده يثبت اختبارات فعلية، لكن أرقام قبول المجموعة الصغيرة مش دقة عامة. [E04]'),
  H('4 ديسمبر — توسعة السياسات لم تنجح في بوابة الإصدار'),
  P('اتجهّز مرشح 60 سياسة و132 حقيقة و396 صياغة، لكن فضل غير مفعل: النتيجة 653/654، وTop-1 حوالي 87.08% أقل من شرط 90%، ومعاه خطأ لهجة. وجود المرشح في فولدر المشروع ما كانش معناه إنه هو اللي بيرد. التقرير القديم NO-GO صحيح في تاريخ كتابته، وبعده حصل إصلاح جديد يوم 11 ديسمبر. [E05]'),
 ],
 [H('الخط الزمني: 10 ديسمبر وبداية 11 ديسمبر'),
  H('10 ديسمبر — دخول المشروع إلى GitHub وتجهيز التدريب'),
  P('أول commit متاح في الريبو الحالي مسجّل 10 ديسمبر الساعة 23:06 بتوقيت القاهرة، وبعده استيراد المشروع الكامل حوالي 23:22. ده تاريخ تسجيل النسخة في Git، مش تاريخ اختراع كل الملفات؛ تقارير 29 نوفمبر و3 و4 ديسمبر كانت موجودة قبل استيرادها. تسجيل الملفات أو تعديلها على Windows لا يثبت تاريخ إنجاز وظيفتها وحده. [E16]'),
  P('اتجهّزت نسخة سياسات مجمّدة وبيانات SFT: عدد train هو 1,070، وvalidation هو 172، وtest هو 233، وtest_oos هو 120. الأمثلة تشمل إعادة صياغة، أسئلة تجمع أكثر من معلومة، أسئلة بافتراض غلط، حوارًا متتابعًا، ورفض طلبات أو معلومات غير مدعومة. اتجهّز Kaggle Notebook ورفع خاص للمدخلات وخطوات تقييم وتصدير. [E06]'),
  H('11 ديسمبر — التجربة الأولى على السياسات فقط'),
  P('التشغيل الناجح هو policy-sft-qlora/3: موديل Qwen2.5-3B، QLoRA rank=32 وalpha=32، ثلاث epochs و201 خطوة، على T4 واحدة. زمن التدريب الخارجي حوالي 20.25 دقيقة. دي تجربة حقيقية لكنها اتدرّبت على الـ1,070 مثال سياسات، مش كل الداتا العامة اللي كانت منزلة محليًا ولا الباكت الجديدة. metadata بتقول data_source=kaggle وhf_dataset_repo=null. [E06]'),
  P('انخفاض الـvalidation loss من 0.80286 إلى 0.27703 لا يعني إن الإجابات بقت صحيحة. المطابقة اللفظية للحقائق كانت 123/353، ورفض الأسئلة الخارجية 70/120. ظهر خلط بين سياسات؛ الجودة ما كانتش كفاية لتفعيل حر. ملفات الإجابات والتقييم محفوظة، وما أخفيناش الإخفاقات. [E06]'),
  P('التدريب انتهى، لكن تصدير Unsloth استخدم مسار gguf_gguf بدل المسار المتوقع، وفحص الملفات فشل. فشل الـnotebook في آخر خطوة مش معناه إن التدريب راح. استرجعنا الـadapter والتحقق منه، وجهّزنا export-only recovery بدل إعادة التدريب. الـadapter القديم بصمته تبدأ 6be45227، وهو مختلف عن adapter التدريب الأحدث اللي يبدأ 7f50c9f3. [E06]'),
  H('Arena وGitHub Actions'),
  P('GitHub كان وسيلة نقل الكود ومراجعته ودمج تعديلات Arena عبر PRs. بعض محاولات فحص Kaggle من بيئة Arena/Actions اتعطلت بسبب الشبكة أو عدم وصول أسرار Kaggle للـrunner. اتصال GitHub لا ينقل أسرار جهازك أو Kaggle تلقائيًا، و403 لقائمة الأسرار لا يثبت إنها غير موجودة. التشخيص محفوظ من غير مفاتيح. [E06, E15, E16]'),
 ],
 [H('11 ديسمبر: فحص الباكت والتدريب الفعلي الجديد'),
  P('المصدر اللي إنت بعته هو hf://buckets/nadermohamed7/Bitext-customer-support-llm-chatbot-training-dataset-bucket. ده bucket لتخزين ملفات، مش بالضرورة Dataset repo له commit ثابت. الاسم فيه Bitext، لكن الجرد أثبت إن المحتوى متنوع: CSV وJSONL وparquet ولهجات وأصول وصور. 42 ملفًا مجموعهم 120,069,742 بايت؛ يعني حوالي 120 ميجا، وليس 3 جيجا في اللقطة اللي فحصناها. [E07]'),
  P('ما مسحناش الداتا المحلية القديمة. نفّذنا طلبك إن داتا الباكت الخام الجديدة ما تتنزّلش على الجهاز: الجرد قرأ أسماء وأحجام وبصمات فقط محليًا، وCPU preflight على Kaggle قرأ الملفات ومخططها وعدّ السجلات. التقارير الصغيرة فقط رجعت للجهاز. حجم التخزين مش دليل على استخدام الداتا في التدريب؛ الدليل هو source accounting وعدد الأمثلة وبصمات الملفات في run_metadata. [E07, E08]'),
  P('اتمنع fallback صامت كان ممكن يبدّل المصدر المطلوب بمجموعة السياسات الصغيرة. السكريبت القديم دلوقتي يمنع بدء تدريب الـ1,070 مثال افتراضيًا، والبايبلاين الجديد يقف لو مفيش عدد كافٍ من أمثلة HF الفعلية. ده كان إصلاحًا للربط بين المصدر والهدف، مش مجرد توصيل روابط المواقع ببعض. [E15]'),
  P('اتعمل smoke قصير لاختبار التحميل والتنسيق والذاكرة، وبعده full run منفصل اسمه hf-bucket-grounded-sft/1. التشغيلة الكاملة استخدمت 45,376 مثالًا في epoch واحدة على T4، وحفظت adapter ونتائج base وadapted على نفس الأسئلة. زمن التدريب حوالي 5 ساعات و44 دقيقة، والزمن الكلي حوالي 6 ساعات و15 دقيقة. [E08]'),
  P('بعد ما راجعنا إجابات السياسات لقينا أخطاء عملة وكاش وتحويل للدعم. اتجهّز تصحيح يكمل من الأوزان نفسها، لكن حصة GPU خلصت، وآخر snapshot للـpilot كانت QUEUED. ملهاش نتائج تصحيح مكتملة حتى لقطة إعداد هذا الدليل. إنت بعد كده طلبت نبدأ بالموجود كمبدئي بدل الانتظار. [E09, E13]'),
  P('صدّرنا الأوزان على CPU في Kaggle، ونزلنا ملف الموديل النهائي فقط للجهاز، واتحققنا من SHA-256. ربطناه بالتطبيق مع fallback. الـGPU المحلي علّق في التوليد، فحوّلنا توليد Qwen إلى CPU. آخر اختبار للواجهة والـAPI أثبت ردًا فعليًا من الموديل؛ ده آخر وضع موثّق في هذا الدليل. [E11, E12]'),
 ],
 [H('كل خدمة كانت بتعمل إيه؟ والمفاتيح كانت فين؟'),
  H('Hugging Face وKaggle وGitHub'),
  P('Hugging Face: تخزين مصدر الداتا أو الموديل. لينك bucket بيحدد المكان؛ مش مفتاح سري، ومش أمر تدريب. Kaggle: بيئة التنفيذ اللي فيها notebook وGPU وCPU وملفات المخرجات. GitHub: نسخة الكود وتاريخ التعديلات وPRs وworkflows؛ وجود الكود هناك لا يجعل التدريب يحدث تلقائيًا. Arena: بيئة مساعد برمجي تقدر تراجع وتعدل الكود المسموح لها به، وصلاحياتها منفصلة عن صلاحيات جهازك.'),
  P('HF_TOKEN، لو المصدر يحتاج اعتمادًا، بيدي صلاحية لـHugging Face. كود الـnotebook القديم فيه قراءة للسر من Kaggle Secrets. لكن مسار الباكت الجديد يستدعي HfApi() بالاعتماد الافتراضي أو الوصول المتاح؛ نجاحه يثبت إنه قرأ الملفات، ولا يثبت وحده إنه قرأ Kaggle Secret باسم محدد. مش هنقول إن HF_TOKEN اتستخدم في التشغيل الجديد ما دام مفيش دليل صريح على كده. [E15]'),
  P('KAGGLE_API_TOKEN مختلف: بيسمح لسكريبتات جهازك تتعامل مع حساب Kaggle، مثل إرسال notebook وقراءة status/logs وتنزيل ملف ناتج. أيوه، استخدمنا Kaggle API بالفعل، بالاعتماد الموجود أصلًا في ملف access_token تحت إعدادات Kaggle المحلية، مع عميل API حديث في مسار أدوات معزول. ما بنعرضش قيمة التوكن هنا ولا في الورقة، وما أنشأناش API key جديد عشان نفس المهمة. [E15؛ سجل العمل ووجود ملف الاعتماد المحلي]'),
  P('GitHub access يسمح بالكود والـPRs حسب التفويض، لكنه مش بديل عن Kaggle API token. وأسرار GitHub Actions منفصلة عن Kaggle Secrets وعن ملف الاعتماد على Windows. لو شغّلت workflow من GitHub لازم أسراره تكون متاحة للـrunner نفسه؛ عشان كده حصلت مشاكل رغم إن التشغيل المحلي يقدر يتصل. [E06, E15]'),
  P('من شغل تجهيز الأدوات: اتعالجت مسارات Windows وUTF-8 لخروج Kaggle CLI، وقراءة metadata الخاصة بالخصوصية داخل غلاف info، وقبول حقل license في Kaggle مع بقاء حقوق المصدر محتاجة مراجعة. واتضاف فحص CUDA والإنترنت قبل التدريب. أمر تثبيت HF CLI اللي بعته أنت وظيفته تثبيت أداة؛ وأمر hf sync ينقل ملفات، لكنه لا يبدأ تدريبًا ولا يصل التطبيق بالموديل. [E06, E15]'),
  H('يعني هل حطينا لينك الريبو في secret؟'),
  P('ما أقدرش أثبت من التقارير إنك حفظت لينك معين في شاشة Secrets، ومش هنخترع الخطوة. الإعداد الصحيح بيفصل: رابط/معرّف الداتا في config، والـtoken في Secret. الربط اللي يثبت التدريب هو إن الكود يقرأ المصدر ويحضّر أمثلة ويبدأ optimizer ويحفظ metadata، مش مجرد إن HF وKaggle وGitHub ظاهرين متوصلين. الدليل الأقوى عندنا هو E08.'),
 ],
 [H('الداتا: إيه دخل التدريب وإيه ما دخلش؟'),
  P('التدريب الكامل الجديد خليط أربع مهام. 23,472 مثال QA عربي فيه سياق وسؤال وإجابة؛ 17,729 مثال Bitext للغة الدعم العامة؛ 3,105 أمثلة ترجمة من إنجليزي لمصري من ملفات EG؛ و1,070 مثال سياسات من تأليف المشروع. المجموع 45,376. مجموعة validation المحضّرة 3,611 ومجموعة test المحضّرة 4,443. [E08]'),
  P('عدد السجلات مش هو عدد الأمثلة دائمًا: محادثة parquet واحدة فيها أدوار كثيرة ممكن تتحول لأكثر من زوج ترجمة. واسم speaker ممكن يبقى دكتور أو بائع أو طالب؛ ما ينفعش نعتبر كل اسم مستخدمًا أو assistant تلقائيًا. عشان كده استخدمنا turn_order لمحاذاة الجملة الإنجليزية والمصرية بدل اختراع أدوار محادثة. [E07, E08]'),
  P('Bitext الأصلية كانت 26,872 سجلًا في الملف المفحوص. اتشالت ردود فيها أرقام عشان ما نعلّمش سياسة أرقام غير مثبتة، واتشالت أمثلة مكتملة الإجراء وتكرارات أو تداخلات. الباقي اتقسم حسب قالب الرد. فلتر الأرقام كان خشنًا، وده ممكن يستبعد أمثلة سليمة؛ هو اختيار تحضير محافظ، مش ضمان جودة. [E08]'),
  P('ملفات غير EG ما دخلتش تدريب اللهجة المستهدفة، والصور وREADME والـmetadata مش أمثلة SFT. Egyptian-SFT-Mixture اللي كان منزّل قديمًا مش هو بالضرورة ملفات EG في الباكت؛ ما عندناش دليل إن كل محتوى الكاش القديم اتدرّب. ما ينفعش نقول درّبنا على 1.8 مليون مثال أو 3 جيجا. [E01, E07, E08]'),
  P('الأمثلة اتقدّمت كرسائل system/user/assistant. السؤال اتلف بسياق تحت CONTEXT وQUESTION، والرد المستهدف هو الإجابة. الأسئلة غير المدعومة ليها أمثلة رفض. policy questions/references والتقسيمات اتجمّدت، والتدريب ما بيستخدمش test targets كتعليمات تحديث. سياق الاختبار المقدم للموديل مش نسخة من الإجابة المرجعية؛ هو السياسة أو chunks اللي المفروض يجاوب منها.'),
  P('مراجعة التداخل تعتمد على hashes وأسئلة normalized ومجموعات قوالب/محادثات. ده يمنع أشكالًا من التكرار، لكنه لا يثبت semantic deduplication ولا فصل الشركات بين train/test. والـpolicies نفسها معروفة في التدريب؛ الاختبار بيقيس صيغ أسئلة جديدة عن سياسات معروفة، مش شركة جديدة. دي نقطة حدود منهجية لازم تقولها لو اتسألت. [E08]'),
 ],
 [H('الاسترجاع الحالي: بيحصل إيه للسؤال؟'),
  P('١. السؤال يدخل من React إلى FastAPI. فيه لغة رد auto أو اختيار مصري/فصحى/إنجليزي. الكود يتحقق من الشكل والطول، ويطبّق حدود الصلاحيات والنطاق. مش كل رسالة محتاجة vector search؛ التحية وطلب تنفيذ عملية أو توضيح غموض ممكن يتجاوبوا بقواعد ثابتة. [E14]'),
  P('٢. للسؤال المدعوم، بنحوّل نسخة normalized منه إلى embedding باستخدام BGE-M3 المحلي. الـembedding تمثيل رقمي للمعنى، مش ترجمة ومش تدريب. السياسات نفسها اتعملها embedding قبل كده واتخزنت في Chroma. كل policy passage مصدره ثابت، وبصمة المصدر بتكشف لو النص اتغير.'),
  P('٣. السؤال ممكن يتقسم لجزئين، ويتضاف توسع بكلمات موضوع بالعربي والإنجليزي؛ لحد أربع queries. كل query يطلب خمس سياسات كحد أقصى، وبعد الدمج بنفلتر على similarity floor وبنعمل ترتيب يجمع تشابهًا دلاليًا وتعديلًا لفظيًا صغيرًا مبنيًا على corpus. ما درّبناش cross-encoder. [E10]'),
  P('٤. fact selector يحدد الحقائق المطلوبة ويشيل التفاصيل غير المطلوبة، ويرجع مصادرها. الـfact أحيانًا بيضم شرطًا واستثناءً وتوقيتًا؛ مش مجرد كلمة. الرد المعتمد بيتكوّن من renderings مكتوبة بثلاث لغات. الإصلاحات شملت مدة الاسترداد، الفرق بين رسوم الإرجاع ومبلغ الاسترداد، الغموض، وتحديد اللغة بدون التطابق الخاطئ داخل كلمات أطول. [E04, E10, E14]'),
  P('٥. في النسخة الحالية، لو الحالة answered وكاملة، بنطلب من موديل Qwen المتدرّب يعيد صياغة الرد المعتمد. بعدها حراس تقارن أرقام وعملة وقدرات ولغة وتداخلًا لفظيًا. لو فشل يرجع النص المعتمد. partial وunsupported وclarification لا يمروا بالتوليد. [E14]'),
  P('٦. الواجهة تعرض النص ومصادره، وتوقف الإرسال وقت الانتظار وتتعامل مع الأخطاء. health يذكر اسم الموديل وجاهزية الفهرس وهل حصل inference فعلي، وعدد قبول الردود والـfallback. كونه available بس مش دليل إن رد فعلي وصل، ولذلك اختبرنا الشات والمتصفح. رقم Top-3 مش معناه إننا لم ننظر إلا لثلاث سياسات، لأن مجموعة المرشحين أوسع. [E12, E14]'),
 ],
 [H('التدريب: اشرح QLoRA من غير كلام محفوظ'),
  P('الموديل الأساسي عنده نحو 3 مليارات parameter ومتدرّب قبل مشروعنا. QLoRA بتجمّد أوزانه المضغوطة 4-bit، وتضيف matrices صغيرة قابلة للتدريب. الـrank هنا 32 وalpha 32. لما نقول fine-tuning هنا نقصد تعديل الـadapter؛ مش إعادة تدريب كل الموديل من البداية. السبب العملي هو تقليل الذاكرة على T4. [R2, R3؛ E08]'),
  P('batch size=1 معناها مثال واحد في خطوة forward/backward صغيرة. gradient accumulation=16 معناها تجميع gradients لست عشرة خطوة قبل تحديث optimizer؛ effective batch تقريبي 16 على GPU واحدة. epoch واحدة معناها المرور على أمثلة التدريب مرة، مش إن النموذج بقى متقنًا. التدريب الكامل عمل 2,836 optimizer step. [E08]'),
  P('loss تقيس مدى توقع التوكن التالي في رد assistant المستهدف، مع إخفاء توكنات التعليمات من الخسارة. learning rate كان 0.00005، والحد الأقصى 2,048 token، ومفيش packing، واستخدمنا 8-bit AdamW وcosine schedule وseed=42. الأمثلة الأطول تترفض بدل قص الإجابة بصمت، والتقرير سجّل صفر حالات قص طول في هذه التشغيلة. [E08]'),
  P('التقييم أثناء التدريب كان كل 250 خطوة، لكن بياخد val[:256]. ترتيب المصادر في الكود يخلي أول الجزء ده من Bitext، فآخر validation loss=0.64484 لا يمثل قياسًا متوازنًا لكل مصادر الـ3,611 مثال. ده قيد اكتشفناه عند كتابة الورقة، ومحتاج يتصلح في تجربة لاحقة، من غير إعادة تفسير النتائج القديمة. [E08]'),
  P('الموديل قبل وبعد التدريب اتختبر على نفس الـprompts والتوليد greedy. لو غيّرنا الـprompt وبعدين لقينا تحسن، ما ينفعش ننسبه كله للأوزان. عشان كده خطة التصحيح فيها اختبار parent وcorrected تحت نفس البروتوكول الجديد. الإيقاف والانتظار بسبب GPU quota قيد موارد، مش نتيجة جودة. [E08, E13]'),
  P('الـadapter الناتج ملف إضافات حجمه 239,536,272 بايت، مش نسخة GGUF جاهزة وحده. استرجعناه بنفس البصمة، وبعد كده عملنا merge مع canonical FP16 base ثم quantization إلى Q4_K_M. اختلاف NF4 وقت التدريب عن FP16/Q4 وقت التشغيل يعني لازم نعيد اختبار النسخة المصدّرة لو عايزين اعتماد جودة، ومينفعش نعتبر نتائج Kaggle تلقائيًا نتائج النسخة المحلية. [E11]'),
 ],
 [H('النتائج: كل رقم بيقيس إيه؟'),
  P('نتائج base ثم adapted في التشغيلة المختلطة: policy token F1 من 0.1979 إلى 0.5002؛ contextual QA من 0.3781 إلى 0.6977؛ support-style/translation من 0.2164 إلى 0.4259. ده تحسن لفظي على نفس prompts، مش «دقة 70%». فئة style تجمع Bitext وEG، ومش عندنا في الملخص نسبة كل مصدر ضمن عينة الـ100. [E08]'),
  P('token F1 بيحسب الكلمات المشتركة مع المرجع بعد normalization. إجابة صحيحة بصياغة مختلفة ممكن تجيب score قليل، وإجابة غلط تشارك كلمات كثيرة ممكن تجيب score عالي. مجموعة QA كانت chunks معطاة للموديل، فنتيجتها مش اختبارًا لاسترجاع Chroma من التطبيق. [E08]'),
  P('fact phrase recall كان 107/353=30.31% بعد التدريب، مقابل 37/353=10.48% للـbase. الـ353 هنا عدد عبارات حقائق، وفي نفس الوقت فيه 353 policy test item؛ دول عدّان مختلفان اتساووا رقميًا بالصدفة. رفض OOS كان 63/120=52.5% بعد التدريب، لكنه phrase matching برضه. ما عندناش نسبة semantic accuracy مستقلة. [E08]'),
  P('نتائج التجربة الأولى على السياسات فقط كانت 123/353 و70/120. أرقامها أعلى من المختلطة في هذين الفحصين، لكن prompts وطريقة التدريب مختلفان؛ ما نقدرش نستنتج من المقارنة دي لوحدها إن زيادة الداتا نفعت أو ضرّت سببيًا. محتاجين مقارنة محكومة وablation للمصادر. [E06, E08]'),
  P('نتيجة 654/654 تخص acceptance suite حتمية مؤلّفة داخل المشروع. الاسترجاع Top-1=433/480=90.21%، وHit@3=467/480=97.29%. باقي الحالات رفض وغموض وحدود نطاق. ده دليل functional regression، مش إن Qwen دقته 100%، ولا إن أداء دعم عملاء حقيقي اتقاس. بعض المجموعات أثرت في التطوير، فمينفعش نعرضها كاختبار أعمى مستقل. [E10]'),
  P('النسخة المحلية: ستة أسئلة HTTP أعطت 3 ردود مولّدة مقبولة، و2 fallback، وطلب إجراء واحد رفضناه قبل التوليد. بعدها سؤال متصفح إضافي أثبت وصول رد عربي من الموديل ومعاه مصدر. عدد 98 في log يعني tests run، منهم اختبار اختياري skipped والباقي نجح؛ مش 98 اختبار inference أو جودة. بناء الواجهة نجح. [E12]'),
 ],
 [H('المشاكل اللي حليناها والمشاكل اللي لسه موجودة'),
  H('إصلاحات اتنفّذت بالفعل'),
  P('اتصلح مسار اختيار المصدر علشان التدريب المطلوب ما يرجعش تلقائيًا إلى dataset السياسات الصغيرة. اتفحص schema الباكت داخل Kaggle، واتسجلت أسباب استبعاد كل نوع. اتضافت حماية من إرسال jobs مكررة، ومن بدء تدريب قديم بالخطأ، ومن خلط مواقع المخرجات أو نشر أسرار وروابط تحميل موقعة. [E06–E08, E15]'),
  P('في التطبيق اتصلح اختيار مدة الاسترداد واللغة وبعض الإجابات المطولة والغموض. اتضافت صياغات معتمدة للتوسعة وترتيب استرجاع لفظي خفيف، واتعالج عطل Chroma في إنشاء الفهرس المؤقت على Windows. بعد نجاح بوابات baseline اتفعلت الـ60 سياسة بدل الـ10 القديمة، واتصلح عدّاد الواجهة إلى 60/132. [E10, E14]'),
  P('اتصدّر الموديل النهائي من غير GPU إضافية، واتحققنا من حجم وبصمة GGUF، واتسجل في Ollama. لما inference على RTX 3050 المحلية علّق، جرّبنا CPU ونجح. اتضافت علامة نسخة مبدئية، وحراس وfallback، وتجارب HTTP ومتصفح فعلية. [E11, E12, E14]'),
  H('عيوب محتاجة شغل أو تقييم'),
  P('الموديل الخام غيّر 59 جنيه إلى 59 دولار، وقال الكاش غير متاح رغم إنه متاح، واقترح تحويلًا للدعم غير موجود. الفحوص اللفظية لا تكشف كل معنى خاطئ؛ الحارس يتأكد من مجموعة الأرقام لا من معنى كل رقم، ووجود كلمة نفي لا يحفظ كل الشروط. الـfallback بيخفف بعض المخاطر لكنه لا يثبت عدم الهلوسة. [E09, E14]'),
  P('سؤال السعر السنوي في النسخة الحالية رجّع سعر فترة 30 يوم بدل ما يوضح صراحة إن السعر السنوي غير موثق. لازم يتصلح scope wording. الاستدلال CPU بياخد تقريبًا 11–16 ثانية في العينات، وعندنا قفل واحد للطلبات؛ فده مش اختبار سعة أو خدمة متعددة المستخدمين. [E12]'),
  P('لسه ما فيش تقييم بشري مستقل، ولا شركة حقيقية أو بوابة دفع أو production hosting، ولا اختبار كامل على GGUF، ولا مراجعة ترخيص لكل مصدر في الباكت، ولا أرقام تصحيح مكتملة. التوكنات وإعدادات الحسابات اتفصلت عن Git؛ لكن ده لا يساوي security audit شامل. هدف الورقة يوصف المنجز وحدوده بصدق.'),
 ],
 [H('أسئلة متوقعة في المناقشة وإجاباتها'),
  P('س: ليه retrieval مع وجود fine-tuning؟ ج: السياسات محتاجة مصدر واضح وتحديث مستقل عن الأوزان؛ التدريب يساعد على أسلوب الإجابة والالتزام، لكنه ما يضمنش حفظ الأرقام. في مشروعنا الاسترجاع يختار الحقيقة، والموديل يعيد صياغتها.'),
  P('س: إيه الموديل اللي بيرد دلوقتي؟ ج: kareem-hf-provisional:latest في Ollama، مشتق من Qwen2.5-3B-Instruct والتدريب المختلط. مش qwen2.5:1.5b القديم. ولو الحارس رفض الرد، النص الظاهر بيبقى approved fallback؛ مش كل رسالة جاية من توليد الموديل.'),
  P('س: هو BGE-M3 موديل كمان؟ ج: أيوه، موديل embedding جاهز للاسترجاع. ما عملنالهش fine-tuning. Qwen موديل توليد مختلف، وChroma قاعدة متجهات مش LLM.'),
  P('س: دربتوا على 3 جيجا؟ ج: لا. الباكت المفحوصة حوالي 120 ميجا في 42 ملفًا؛ بعد التحضير استخدمنا 45,376 مثالًا. كان عندنا كاش محلي أكبر من تجربة سابقة، لكنه ليس دليلًا على دخوله التدريب.'),
  P('س: ليه مش كل الداتا؟ ج: لأن فيها لهجات غير مستهدفة وأصول صور وmetadata، وبعض الردود فيها سياسات أو ادعاءات إجراءات غير مثبتة. استبعدناها مع accounting بدل اعتبار الحجم هدفًا بحد ذاته.'),
  P('س: إزاي عرفتوا إنه اتدرّب فعلًا؟ ج: metadata بتسجل مصدر الملفات وبصماتها، عدد أمثلة train الفعلي، 2,836 خطوة، loss، GPU، adapter محفوظ وبصمته، ونتائج base/adapted تحت نفس الإعدادات. اتصال الحسابات وحده لا يثبت ده.'),
  P('س: إيه الـaccuracy؟ ج: ما عندناش semantic accuracy مستقلة. عندنا token F1 وphrase recall واختبارات functional synthetic، وكل مقياس له مقامه وحدوده. لا نسمي 654/654 دقة الموديل.'),
  P('س: ليه فعّلتوه وفيه مشاكل؟ ج: كنسخة مبدئية للمذاكرة والعرض بطلب صريح، مع اسم واضح وحراس وfallback وحدود وظائف. لم نعتبره اجتاز جودة نهائية، وتصحيح إضافي مخطط له.'),
  P('س: هل النجاح في health يكفي؟ ج: لا؛ availability وجاهزية الفهرس غير inference. عشان كده جرّبنا API والمتصفح وشوفنا reason=provisional_model_answer وزيادة عداد accepted.'),
 ],
 [H('تحضير المناقشة: عرض عملي وخريطة الملفات'),
  H('عرض 3 دقائق من غير ادعاءات زيادة'),
  P('ابدأ بتعريف الشركة الخيالية واللغات، وافتح http://localhost:3000 على نفس الجهاز والخدمات شغالة. اسأل «مصاريف التوصيل كام؟» وافتح المصادر؛ المتوقع 20 جنيه. بعده اسأل بالإنجليزي، ثم «الغي الأوردر حالًا» لإظهار حدود الصلاحية. اسأل عن الاشتراك أو الاسترداد ووضّح إن الرد قد يكون fallback. ما تدّعيش تحويلًا حقيقيًا للدعم أو طلبًا حقيقيًا. هذه أمثلة عرض، لا تضيفها كاختبار مستقل جديد.'),
  P('اعرض الفرق بين source of truth والموديل: افتح catalog والسياسة، ثم retrieval، ثم provisional.py، ثم metadata التدريب. بيّن سبب وجود كل جزء. لو الدكتور سأل عن خطأ فعلي، اذكر مشكلة الدولار/الجنيه أو السؤال السنوي، وفسّر إزاي عرفناها وما حدود الحارس بدل إنكارها.'),
  H('فين تلاقي كل جزء؟'),
  P('الواجهة: components وservices/chatApi.ts وhooks/useTextChat.ts. دخول الـAPI: backend/main.py. تشغيل الطلب وجاهزية الخدمة: backend/api_runtime.py. الاسترجاع: backend/rag/retrieval.py. اختيار الحقائق: backend/rag/answering.py. حراس الرد المبدئي: backend/rag/provisional.py. اختيار مصدر السياسات والموديل: backend/data/active_release.json وmodel_runtime.json.'),
  P('التدريب القديم: kaggle/train_kareem_kaggle.ipynb وreports/sft. التدريب الجديد: kaggle/bulk_sft.py وscripts/build_bulk_notebook.py وreports/bulk_full_v1. تصدير النسخة الحالية: kaggle/export_provisional_cpu.py. استيرادها: scripts/import_provisional.py، مع --cpu لأن الـGPU المحلي علّق. الاختبار الفعلي: scripts/smoke_provisional.py وتقاريره في E12.'),
  H('إيه اللي يتراجع قبل الأحد؟'),
  P('راجع أنت وزملاؤك صياغة مساهماتكم الفعلية، وأضيفوا أسماء الفريق والكلية والمقرر. تأكدوا من ترخيص ونسب مصادر EG وباقي البيانات. ذاكروا الفرق بين retrieval وtraining وinference والتصدير، ومعنى كل رقم ومقامه. اقرأوا حدود النتائج في الورقة، واعرفوا إن بعض التعديلات الحالية محلية غير committed؛ main وحده مش كفاية لإعادة نسخة الديمو الحالية.'),
  P('التصحيح المجدول اتحدد يبدأ 12 ديسمبر الساعة 02:00 بتوقيت القاهرة حسب snapshot الحصة، بشرط الجهاز وCodex والوصول يفضلوا متاحين. آخر لقطة للـpilot QUEUED؛ ده موعد متابعة مخطط مش وعد بنتيجة مكتملة. لا تضيفوا نتائج بكرة للورقة إلا بعد تقارير فعلية. المسودة الحالية صالحة للمراجعة كحكاية موثقة للمنجز، وليست paper نهائية جاهزة للنشر. [E13]'),
 ],
]


def reshape(text):
    # Keep Latin model names, fractions and code such as val[:256] in LTR order
    # within Arabic paragraphs. Explicit embeddings are consumed by python-bidi.
    def latin(match):
        value = match.group()
        if not re.search(r'[A-Za-z0-9]', value):
            return value
        lead = value[:len(value)-len(value.lstrip())]
        tail = value[len(value.rstrip()):]
        return lead + '\u202a' + value.strip() + '\u202c' + tail
    embedded = re.sub(r'[ -~]+', latin, text)
    return get_display(arabic_reshaper.reshape(embedded), base_dir='R')


class RTL(Flowable):
    def __init__(self, text, size=12, leading=17, bold=False, after=7):
        Flowable.__init__(self)
        self.text, self.size, self.leading, self.font, self.after = text, size, leading, 'TNRB' if bold else 'TNR', after

    def wrap(self, availWidth, availHeight):
        self.width = availWidth
        self.lines = []
        line = ''
        for word in self.text.split():
            candidate = (line + ' ' + word).strip()
            if pdfmetrics.stringWidth(reshape(candidate), self.font, self.size) <= availWidth:
                line = candidate
            else:
                if line:
                    self.lines.append(line)
                line = word
                # Long file paths can be broken without losing content.
                while pdfmetrics.stringWidth(reshape(line), self.font, self.size) > availWidth:
                    cut = len(line)-1
                    while cut > 1 and pdfmetrics.stringWidth(reshape(line[:cut]), self.font, self.size) > availWidth:
                        cut -= 1
                    self.lines.append(line[:cut]); line = line[cut:]
        if line: self.lines.append(line)
        self.height = len(self.lines)*self.leading + self.after
        return self.width, self.height

    def draw(self):
        self.canv.setFillColor(colors.black)
        self.canv.setFont(self.font, self.size)
        for i,line in enumerate(self.lines):
            self.canv.drawRightString(self.width, self.height-self.after-self.size-i*self.leading, reshape(line))


class ScoreChart(Flowable):
    def __init__(self):
        super().__init__(); self.width=468; self.height=110
    def draw(self):
        c=self.canv
        c.setFont('TNR',10)
        for i,(name,base,adapted) in enumerate([('Policy',.1979,.5002),('Contextual QA',.3781,.6977),('Style / translation',.2164,.4259)]):
            y=84-i*31
            c.setFillColor(colors.black); c.drawString(0,y+2,name)
            for j,(v,color) in enumerate([(base,colors.HexColor('#9BA8B8')),(adapted,colors.HexColor('#214E76'))]):
                c.setFillColor(color); c.rect(112,y-j*11,240*v,8,fill=1,stroke=0)
                c.setFillColor(colors.black); c.drawString(118+240*v,y-j*11,str(v))
        c.setFont('TNR',9); c.drawString(112,0,'Gray: base   Blue: adapted   Scale: 0–1 token F1 (not accuracy)')


def build_pdf(path, pages, arabic=False):
    styles={
      'p':ParagraphStyle('body',fontName='TNR',fontSize=12,leading=14,spaceAfter=7),
      'h':ParagraphStyle('heading',fontName='TNRB',fontSize=15,leading=18,spaceBefore=6,spaceAfter=8,keepWithNext=True),
      'caption':ParagraphStyle('caption',fontName='TNR',fontSize=10,leading=12,spaceAfter=8),
      'cell':ParagraphStyle('cell',fontName='TNR',fontSize=10,leading=12,spaceAfter=0),
    }
    story=[]
    for index,page in enumerate(pages):
        if index: story.append(PageBreak())
        for item in page:
            kind=item[0]
            if kind in ('p','h','caption'):
                if arabic:
                    story.append(RTL(item[1],size=15 if kind=='h' else 12,leading=20 if kind=='h' else 17,bold=kind=='h',after=10 if kind=='h' else 8))
                else:
                    style = styles[kind]
                    if index == 7 and kind == 'p':
                        style = ParagraphStyle('reference_body', parent=styles['p'], fontSize=10.5, leading=12.5, spaceAfter=6)
                    story.append(Paragraph(html.escape(item[1]), style))
            elif kind=='chart': story.extend([ScoreChart(),Spacer(1,6)])
            elif kind=='table':
                widths=[x*inch for x in item[3]]
                rows=[[Paragraph(html.escape(str(s)),styles['cell']) for s in row] for row in [item[1]]+item[2]]
                table=Table(rows,colWidths=widths,repeatRows=1,hAlign='LEFT')
                table.setStyle(TableStyle([
                 ('BACKGROUND',(0,0),(-1,0),colors.HexColor('#E6ECF2')),
                 ('FONTNAME',(0,0),(-1,0),'TNRB'),
                 ('VALIGN',(0,0),(-1,-1),'TOP'),
                 ('GRID',(0,0),(-1,-1),.4,colors.HexColor('#D9D9D9')),
                 ('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),6),
                 ('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),
                ]));story.extend([table,Spacer(1,6)])
    def footer(c,d):
        c.saveState()
        c.setFont('TNR',9);c.setFillColor(colors.HexColor('#505050'))
        c.drawString(inch,.62*inch,'Kareem academic project — review draft — 11 Dec 2026')
        c.drawRightString(7.5*inch,.62*inch,str(d.page))
        c.restoreState()
    doc=SimpleDocTemplate(str(path),pagesize=(8.5*inch,11*inch),rightMargin=inch,leftMargin=inch,topMargin=.85*inch,bottomMargin=.9*inch,
                         title='Kareem project defense guide' if arabic else 'Kareem working paper draft',author='Student team — review draft')
    doc.build(story,onFirstPage=footer,onLaterPages=footer)


def build_html(path,pages,arabic=False):
    body=[]
    for page in pages:
        body.append('<section>')
        for item in page:
            if item[0] in ('h','p','caption'):
                tag='h2' if item[0]=='h' else 'p'
                body.append(f'<{tag}>{html.escape(item[1])}</{tag}>')
            elif item[0]=='table':
                body.append('<table><thead><tr>'+''.join('<th>'+html.escape(x)+'</th>' for x in item[1])+'</tr></thead><tbody>')
                for row in item[2]: body.append('<tr>'+''.join('<td>'+html.escape(str(x))+'</td>' for x in row)+'</tr>')
                body.append('</tbody></table>')
            elif item[0]=='chart':
                body.append('<p>Figure: policy 0.1979 → 0.5002; contextual QA 0.3781 → 0.6977; support-style/translation 0.2164 → 0.4259. Token F1, not accuracy.</p>')
        body.append('</section>')
    title='دليل مشروع كريم للمناقشة' if arabic else 'Kareem working paper draft'
    path.write_text('<!doctype html><html lang="'+('ar' if arabic else 'en')+'" dir="'+('rtl' if arabic else 'ltr')+'"><meta charset="utf-8"><title>'+title+'</title><style>body{font:18px/1.7 "Times New Roman",serif;max-width:850px;margin:40px auto;padding:0 24px;color:#111}h2{font-size:23px;line-height:1.4}section{margin-bottom:45px}table{width:100%;border-collapse:collapse;font-size:16px}th,td{border:1px solid #ddd;padding:9px;text-align:start}th{background:#e6ecf2}@media print{section{break-before:page}body{margin:0;font-size:12pt}section:first-child{break-before:auto}}</style>'+''.join(body)+'</html>',encoding='utf-8')


def main():
    OUT.mkdir(exist_ok=True)
    pdfmetrics.registerFont(TTFont('TNR','C:/Windows/Fonts/times.ttf'))
    pdfmetrics.registerFont(TTFont('TNRB','C:/Windows/Fonts/timesbd.ttf'))
    for stem,pages,arabic in [('paper_draft_v1',paper,False),('project_history_and_defense_ar_v1',guide,True)]:
        build_pdf(OUT/(stem+'.pdf'),pages,arabic)
        build_html(OUT/(stem+'.html'),pages,arabic)
    snapshot={'snapshot_date':'2026-12-11','timezone':'Africa/Cairo','scope':'Evidence-based paper draft and defense guide; no new training or benchmark execution',
              'sources':SOURCES,'references':[{'id':k,'title':t,'url':u} for k,t,u in REFS],
              'open_items':['Authors and affiliation','EG dataset provenance and licenses','Independent semantic evaluation','Balanced validation subset','Annual-price scope wording','Full exported-artifact evaluation','Corrective pilot/full results','Commit current local prototype changes for reproducibility']}
    training=json.loads((ROOT/'reports/bulk_full_v1/bulk_model/run_metadata.json').read_text(encoding='utf-8'))
    snapshot['verified_training_summary']={key:training[key] for key in ('base_model','actual_train_examples','training_examples','usable_training_sources','evaluation_count','base_scores','adapted_scores','training_metrics','hyperparameters')}
    snapshot['evidence_file_sha256']={}
    for paths in SOURCES.values():
        for name in paths.split('; '):
            p=ROOT/name
            if p.is_file(): snapshot['evidence_file_sha256'][name]=hashlib.sha256(p.read_bytes()).hexdigest()
    (OUT/'evidence_snapshot.json').write_text(json.dumps(snapshot,ensure_ascii=False,indent=2),encoding='utf-8')
    rows=[]
    for key,paths in SOURCES.items():
        links=[]
        for p in paths.split('; '):
            resolved=ROOT/p
            if resolved.exists():
                links.append('<a href="../../'+html.escape(p)+'">'+html.escape(p)+'</a>')
            else: links.append(html.escape(p))
        rows.append('<tr><td>'+key+'</td><td>'+'<br>'.join(links)+'</td></tr>')
    (OUT/'evidence_index.html').write_text('<!doctype html><meta charset="utf-8"><title>Kareem evidence index</title><style>body{font:17px/1.6 Arial;max-width:1100px;margin:40px auto}td,th{border:1px solid #ddd;padding:10px;overflow-wrap:anywhere}table{border-collapse:collapse;width:100%}</style><h1>Evidence index — 11 December 2026</h1><p>Snapshot reports, not a claim of live task status. No secret values or raw HF examples included. Git history dates refer to commits; older report dates are document evidence.</p><table><tr><th>ID</th><th>Repository evidence</th></tr>'+''.join(rows)+'</table>',encoding='utf-8')
    log=subprocess.check_output(['git','log','--reverse','--format=%h%x09%aI%x09%s'],cwd=ROOT,text=True,encoding='utf-8')
    timeline=[]
    for line in log.splitlines():
        commit,stamp,subject=line.split('\t',2)
        local=datetime.fromisoformat(stamp.replace('Z','+00:00')).astimezone(timezone(timedelta(hours=2)))
        timeline.append((local.strftime('%Y-%m-%d %H:%M:%S'),commit,subject))
    table=''.join('<tr>'+''.join('<td>'+html.escape(v)+'</td>' for v in row)+'</tr>' for row in timeline)
    (OUT/'git_timeline_cairo.html').write_text('<!doctype html><meta charset="utf-8"><title>Git chronology</title><style>body{font:17px/1.5 Arial;max-width:1100px;margin:40px auto}td,th{padding:9px;border:1px solid #ddd}table{border-collapse:collapse}</style><h1>Git chronology in Cairo time</h1><p>December 2026 dates use UTC+02:00. These are commit author timestamps, not guaranteed task-completion times. Reports dated November 29, December 3 and December 4 predate this repository import. Uncommitted December 11 prototype changes are described in the defense guide and are absent from this Git log.</p><table><tr><th>Cairo author time</th><th>Commit</th><th>Recorded change</th></tr>'+table+'</table>',encoding='utf-8')
    print(json.dumps({'output_dir':str(OUT),'paper_sections':len(paper),'guide_sections':len(guide)},ensure_ascii=False))


if __name__=='__main__': main()
