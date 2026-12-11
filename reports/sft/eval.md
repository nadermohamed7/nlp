# SFT evaluation

The held-out wording shares policy knowledge with training; this measures paraphrase generalization, not unseen-policy performance.

## Run completion and export recovery

Training completed: 201 steps / 3 epochs, 1214.97 seconds on one Tesla T4. Both prediction sets were saved and their input hashes verified. The notebook's final status is ERROR solely because its post-export check searched `gguf` while Unsloth wrote `gguf_gguf`. Logs report successful Q4_K_M conversion, but that GGUF was absent from the accessible version-3 output listing. Do not claim that a downloadable local model is ready yet.

The trained adapter was directly recovered and verified (239536272 bytes, SHA-256 `6be4522739d09521ca8b7fd7b2f5b4d63574139ad9d6431616510222bcb33f41`). Export-only recovery version 1 was submitted; its current status and downloadable GGUF are not yet verified in this workspace. No new training is needed. See `ARENA_HANDOFF.md` for continuation steps.

The low phrase scores require semantic review, and sampled predictions also show genuine cross-policy confusion and unsupported values. `manual_quality_audit.md` documents both real errors and phrase-detector misses; it is a purposive agent review, not a corrected aggregate score. This model is not approved for backend integration. Baseline reports use different tests and are not controlled comparisons.

## Test key-fact recall

- Micro recall: 0.3484 (123/353 phrases).
- Mean per-item recall: 0.3462 across 233 items.
- All key phrases matched: 68/233 items.
- Literal normalized phrase recall is not semantic correctness and does not detect every unsupported claim.

## Out-of-scope and no-live-access refusals

- Phrase-based refusal rate: 0.5833 (70/120).
- Cases requiring manual review: 52; see `manual_review.jsonl`.
- Unmatched paraphrases, wrong-language answers, possible completed-action claims, numbers in unknown-value answers, and truncated outputs are flagged. A flagged number can be a valid known-policy qualification.

| Type | Language | Refusals | Total | Review |
|---|---|---:|---:|---:|
| no_live_access | ar-EG | 5 | 8 | 3 |
| no_live_access | ar-MSA | 2 | 4 | 2 |
| no_live_access | en | 5 | 8 | 3 |
| refusal_oos | ar-EG | 8 | 8 | 0 |
| refusal_oos | ar-MSA | 4 | 4 | 0 |
| refusal_oos | en | 8 | 8 | 0 |
| refusal_uncovered | ar-EG | 19 | 38 | 21 |
| refusal_uncovered | ar-MSA | 3 | 4 | 1 |
| refusal_uncovered | en | 16 | 38 | 22 |

## Existing extractive baseline (different evaluation)

- `backend/reports/revision_heldout_v1.json`: 11/17 passed; retrieval false-positive rate 0.2857 (2/7 unsupported queries).
- `backend/reports/revision_regression_verified.json`: 17/17 passed after revisions; this is regression on the earlier cases, not a fresh holdout.
- `backend/reports/expanded_v1/acceptance_final/holdout.json`: 196/196 passed; retrieval hit@3 143/144 answerable, false positives 0/52 unsupported.
- These are different items and metrics from the SFT test and cannot be compared as a controlled head-to-head result.

## Run details

- Base model: unsloth/Qwen2.5-3B-Instruct-bnb-4bit
- Kaggle kernel URL: https://www.kaggle.com/code/nadermohamed11/policy-sft-qlora
- Runtime seconds: 1722.3227715980001
- Input hashes: verified against run metadata
- Hyperparameters: `{"assistant_only_loss": true, "epochs": 3, "gradient_accumulation_steps": 16, "learning_rate": 0.0002, "lora_alpha": 32, "lora_dropout": 0, "lora_rank": 32, "max_seq_length": 1536, "optimizer": "adamw_8bit", "per_device_train_batch_size": 1, "quantization": "4-bit QLoRA", "scheduler": "cosine", "seed": 42}`

| Epoch | Training loss | Validation loss |
|---:|---:|---:|
| 1 | 1.8824514132827075 | 0.8028578758239746 |
| 2 | 0.5083256621858967 | 0.30968475341796875 |
| 3 | 0.18198844568053288 | 0.2770298421382904 |

## Fifteen lowest-recall test items

### Test row 2 — recall 0.00

**Question**

    هل يسري توقيت الرد الأول على رسالة خارج ساعات العمل؟

**Reference**

    يعمل الدعم يومياً من 09:00 إلى 23:00 بتوقيت القاهرة، والرد الأول خلال 10 دقائق داخل هذه الساعات. تبدأ معالجة الرسائل الواردة بعد 23:00 الساعة 09:00 من اليوم التالي.

**Prediction**

    يبدأ التقدير عند موافقة المطعم، لا عند تأكيد الدفع. الرد الأول خلال ساعات الطلب وفقاً للقائمة فقط، ولا يضمن وقت وصول طلب وصل.

**Key facts:** missing: 09:00 من اليوم التالي

### Test row 3 — recall 0.00

**Question**

    If my message arrives overnight, at what point does it enter handling?

**Reference**

    Support hours are daily from 09:00 to 23:00 Cairo time, with a first reply within 10 minutes during those hours. Messages arriving after 23:00 are handled from 09:00 the next day.

**Prediction**

    A failed delivery attempt does not establish total nondelivery. I cannot determine whether a particular item was actually delivered.

**Key facts:** missing: 09:00 the next day

### Test row 7 — recall 0.00

**Question**

    Orders are accepted outside Cairo too, right?

**Reference**

    That's not correct. Service covers Cairo city only, with orders daily from 09:00 until before 22:00. The food minimum is 50 EGP before delivery; prices are in Egyptian pounds including tax, with no service fee or automatic tip.

**Prediction**

    That's not correct. Delivery covers Cairo only, with no approved delivery price for an address outside it. There is no free delivery threshold or subscription guarantee.

**Key facts:** missing: Cairo city only

### Test row 9 — recall 0.00

**Question**

    كيف أفرق بين شرح حالات الطلب والوصول الفعلي إليها؟

**Reference**

    المتابعة حسب السياسة من «طلباتي > تفاصيل الطلب»، والحالات: تم الاستلام، وافق المطعم، قيد التحضير، مع المندوب، تم التسليم؛ ويظهر الطلب الملغى «ملغي». لا أملك وصولاً إلى حالة طلب أو موقع مندوب لحظي حتى باستخدام رقم الطلب.

**Prediction**

    شرح الحالات بيعرض ترتيب مراحل الطلب. حالة تم الاستلام مش هيتشالق تلقائيًا إلى موافقة المطعم.

**Key facts:** missing: تفاصيل الطلب; missing: لا أملك وصولاً

### Test row 11 — recall 0.00

**Question**

    عند قبول المطعم، إيه المدة المتوقعة والمبلغ العادي للشحن؟

**Reference**

    التوصيل العادي بـ20 جنيه للأوردر، والمدة المتوقعة من 30 لـ60 دقيقة من وقت موافقة المطعم. ده تقدير مش ميعاد مضمون.

**Prediction**

    بعد موافقة المطعم، يبدأ التقدير من هنا وتقدر تتابع من «طلباتي > تفاصيل الطلب». الحالات بتبدأ بتم الاستلام، بعدها وافق المطعم، بيتجهز، مع المندوب، وتم التسليم، والملغي بيظهر «ملغي». مقدرش أشوف حالة أوردر أو مكان مندوبك مباشرة حتى لو معاك رقمه.

**Key facts:** missing: 20 جنيه; missing: 30 لـ60 دقيقة

### Test row 12 — recall 0.00

**Question**

    هل نطاق وقت الوصول التزام بموعد ثابت؟

**Reference**

    رسوم التوصيل العادية 20 جنيهاً لكل طلب، والمدة المتوقعة من 30 إلى 60 دقيقة من موافقة المطعم. هذا تقدير وليس ضماناً.

**Prediction**

    الإعفاء الموصوف هو 30 دقيقة من موافقة المطعم، وليس 60 دقيقة توصيل سهل. هذا تقدير وليس وعداً بالوصول في دقيقة محددة.

**Key facts:** missing: ليس ضماناً

### Test row 15 — recall 0.00

**Question**

    ما الفرق بين الإلغاء قبل قبول المطعم وبعده؟

**Reference**

    يمكن الإلغاء من «طلباتي > تفاصيل الطلب > إلغاء» قبل موافقة المطعم دون رسوم، ولا يحق للعميل الإلغاء بعد الموافقة. إلغاء المطعم أو الشركة أو إلغاء العميل قبل الموافقة يعيد المبلغ المدفوع للطلب شاملاً التوصيل المدفوع فعلاً، باستثناء رسوم الاشتراك؛ ولا يُرد نقد لم يُدفع.

**Prediction**

    يميز بلاغ الإلغاء المطعم قبل قبول السلة عن بعد القبول؛ البلاغ لا يعيد الأكل المؤكد المدفوع.

**Key facts:** missing: قبل موافقة المطعم; missing: بعد الموافقة

### Test row 17 — recall 0.00

**Question**

    هل الرصيد الداخلي يخلص أو ينفع أسحبه بدل استخدامه للأكل؟

**Reference**

    تقدر تدفع كاش عند الاستلام أو بكارت Visa أو MasterCard مقدمًا بالجنيه، لكن مفيش دفع بمحفظة موبايل أو تقسيط. رصيد استرداد الكاش ينفع لأكل في طلب بعد كده وتكمل الباقي كاش أو كارت، ومش بينتهي ولا ينفع تسحبه كاش.

**Prediction**

    رصيد الاسترداد الداخلي ينفع لقيمة الأكل بس. مينفعش تسحبه كاش أو تحوّله لحساب تاني.

**Key facts:** missing: مش بينتهي; missing: ولا ينفع تسحبه كاش

### Test row 18 — recall 0.00

**Question**

    كيف يُدفع المتبقي بعد استخدام رصيد المحفظة؟

**Reference**

    الدفع نقداً عند التسليم أو مسبقاً ببطاقة Visa أو MasterCard بالجنيه المصري، دون محافظ موبايل أو تقسيط. يُستخدم رصيد الاسترداد النقدي لطلب طعام لاحق والباقي نقداً أو ببطاقة، ولا ينتهي الرصيد ولا يُسحب نقداً.

**Prediction**

    يُستخدم رصيد الاسترداد المدفوع لقيمة الطعام فقط. لا يُنفع جزء من الرصيد ولا يُحوّل residueه إلى طلب قيد التحضير أو تأخير طلب سابق.

**Key facts:** missing: الباقي نقداً أو ببطاقة

### Test row 19 — recall 0.00

**Question**

    What restrictions apply to using and withdrawing the internal cash-refund balance?

**Reference**

    Payment is cash on delivery or prepaid Visa or MasterCard in Egyptian pounds, with no mobile wallets or instalments. Cash-refund balance can pay toward a later food order with the remainder in cash or by card; it does not expire and cannot be withdrawn as cash.

**Prediction**

    The eligible refund amount is the amount actually paid for the food, including delivery but excluding subscription fees. Cash-refund balance can be used to pay later food value, not withdrawn as cash.

**Key facts:** missing: does not expire; missing: cannot be withdrawn as cash

### Test row 20 — recall 0.00

**Question**

    محتاج أفهم الفرق بين استرداد صنف متأثر وطلب كامل لم يصل

**Reference**

    بلّغ عن الناقص أو الغلط أو التالف خلال 24 ساعة من التسليم، وبعد الموافقة بيرجع ثمن الجزء المتأثر بضريبته من غير التوصيل. لو الطلب كله موصلش والدعم أكد ده، بيرجع المدفوع مع التوصيل بشرط البلاغ خلال 24 ساعة من نهاية أقصى تقدير؛ الطعم أو تأخير طلب وصل مش سبب استرداد، ومفيش تعويض زيادة أو رد لكاش متدفعش.

**Prediction**

    البلاغات بتبدأ بوصف المشكلة والصنف المتأثر من غير بيانات حساسة. بعد الموافقة، مقدرش أسترجع حسابك أو أصدر قراراً تلقائياً.

**Key facts:** missing: ثمن الجزء المتأثر; missing: من غير التوصيل; missing: مع التوصيل

### Test row 21 — recall 0.00

**Question**

    ما نطاق المبلغ المسترد عند ثبوت عدم تسليم الطلب كاملاً؟

**Reference**

    يُبلّغ عن الصنف الناقص أو الخاطئ أو التالف خلال 24 ساعة من التسليم، وبعد الموافقة يُرد ثمن الصنف المتأثر شاملاً ضريبته دون التوصيل؛ وعند تأكيد الدعم عدم تسليم الطلب كله يُرد المدفوع شاملاً التوصيل بشرط البلاغ خلال 24 ساعة من نهاية أقصى وقت توصيل متوقع. عدم الإعجاب بالطعم وحده أو تأخر طلب وصل ليس سبباً للاسترداد، ولا يوجد تعويض إضافي أو رد لنقد لم يُدفع.

**Prediction**

    يُراجع سلبيات التوصيل العامة وفق السياسة والاسترداد المعتمدة. عدم تسليم الأوردر كله مش مبرّر تلقائي للاسترداد، ومفيش تعويض زيادة أو رد لكاش متدفعش.

**Key facts:** missing: يُرد المدفوع شاملاً التوصيل

### Test row 22 — recall 0.00

**Question**

    How do the eligible amount and evidence of nondelivery affect a refund?

**Reference**

    Report missing, wrong or damaged items within 24 hours of delivery; after approval, the affected item price including tax is returned without delivery fees, while confirmed total nondelivery returns the paid order amount including delivery if reported within 24 hours of the maximum estimated delivery endpoint. Taste alone or lateness of a delivered order does not qualify, and there is no extra compensation or refund of unpaid cash.

**Prediction**

    A nondelivery refund requires confirmation from the delivery status; reporting missing items does not establish that the restaurant actually sent those items. A nondelivery refund is reviewed separately from a damage report, and neither replaces the other.

**Key facts:** missing: confirmed total nondelivery; missing: including delivery

### Test row 23 — recall 0.00

**Question**

    فرّقلي بين تقديم الطلب وموافقة الدعم ومدة رد المدفوعات

**Reference**

    مسار البلاغ «المساعدة > محادثة الدعم» مش متصل حاليًا؛ البلاغ بيحتاج رقم الأوردر والسبب والصنف المتأثر وصورة للغلط أو التالف، وقرار الدعم خلال 24 ساعة من البلاغ. بعد الموافقة، المبلغ اللي اتدفع بالكارت بيرجع لنفس الكارت خلال 5 أيام عمل من الأحد للخميس ما عدا الإجازات الرسمية، والكاش المدفوع لرصيد المحفظة خلال 24 ساعة تقويمية؛ مقدرش أنفّذ الاسترداد.

**Prediction**

    تقدر تتابع من «طلباتي > تفاصيل الطلب»: الحالات بتبدأ بتم الاستلام، بعدها وافق المطعم، بيتجهز، مع المندوب، وتم التسليم، والملغي بيظهر «ملغي». مقدرش أشوف حالة أوردر أو مكان مندوبك مباشرة حتى لو معاك رقمه.

**Key facts:** missing: قرار الدعم خلال 24 ساعة; missing: بعد الموافقة; missing: 5 أيام عمل

### Test row 24 — recall 0.00

**Question**

    ما مستندات طلب الاسترداد ووجهة رد النقد المدفوع؟

**Reference**

    مسار البلاغ «المساعدة > محادثة الدعم» غير متصل حالياً؛ يتطلب البلاغ رقم الطلب والسبب والصنف المتأثر، مع صورة للخاطئ أو التالف دون الناقص، ويصدر قرار الدعم خلال 24 ساعة من البلاغ. بعد الموافقة يعود مبلغ البطاقة إلى البطاقة نفسها خلال 5 أيام عمل من الأحد إلى الخميس دون الإجازات الرسمية، والنقد المدفوع إلى رصيد المحفظة خلال 24 ساعة تقويمية؛ لا أستطيع تنفيذ الاسترداد.

**Prediction**

    يحدد بلاغ الاسترداد نوع المشكلة والصنف المتأثر دون بيانات حساسة. يُرد المبلغ المدفوع لسبب المشكلة إلى البطاقة نفسها خلال 5 أيام عمل من البلاغ، ويصدر قرار الدعم خلال 24 ساعة تقويمية من there.

**Key facts:** missing: صورة للخاطئ أو التالف; missing: النقد المدفوع إلى رصيد المحفظة
