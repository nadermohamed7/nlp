# تسليم العمل إلى Arena

هذا الملف نقطة البداية بعد فتح الريبو في Arena. لا تبدأ تدريبًا جديدًا: التدريب انتهى، والمتبقي استرجاع ملف التشغيل المحلي ومراجعة الجودة.

> **تحديث المتابعة:** راجع `kaggle/README.md` و`HUMAN_TODO.md` و`reports/sft/manual_quality_audit.md`. حالة export version 1 غير معروفة عند كتابة هذا التحديث: عدم وجود تشغيل Actions سابق لا يثبت حالة Kaggle. فحص أسرار Actions رجع 403 ولا يثبت غيابها، والشبكة المباشرة إلى Kaggle محجوبة في هذه البيئة. لا يوجد GGUF متحقق منه هنا. يمكن استعلام نسخة 1 فقط دون إرسال عبر `--status-only` أو اختيار `status` في workflow، وهو الخيار الافتراضي. حارس الاسترجاع يتوقف عند حالة غير معروفة أو 404 أو خطأ شبكة/اعتماد أو تشغيل فاشل؛ إعادة تشغيل فشل مؤكد تتطلب مراجعة logs وحالة بقية النسخ أولًا واختيار `--retry-failed` صراحةً.

## نتيجة المتابعة الأخيرة

- فحصنا نسخة الاسترجاع 1 عبر GitHub Actions في وضع `status` للقراءة فقط مرتين؛ لم يبدأ تدريب أو تصدير جديد. كلا التشغيلين فشل، والثاني أكد أن `KAGGLE_USERNAME` و`KAGGLE_API_TOKEN` و`KAGGLE_KEY` **غير متاحة للـrunner**. `HF_TOKEN` اختياري ولم يُمرَّر لهذا التشغيل.
- الخطأ الآمن كما ظهر: `ValueError: Set KAGGLE_API_TOKEN or legacy KAGGLE_KEY in runner secrets. No training was submitted.` الافتراض: أسرار Actions غير مضبوطة أو غير متاحة لهذا الـworkflow، لكن فحص قائمة الأسرار نفسها أعاد 403 ولا يثبت أيهما. توقفنا بعد المحاولتين؛ انتظر تصحيح الإعدادات قبل إعادة الفحص.
- تنزيل logs من Actions فشل أيضًا مرتين؛ تشخيص المحاولة الثانية بعد حجب الرابط: `Get "[redacted URL] EOF`. يُحتمل أن رابط التخزين المحوَّل إليه محجوب من sandbox. أظهر التشغيل الثاني النتيجة الآمنة في annotations بدل تنزيل logs.
- لا يزال status الفعلي في Kaggle ووجود GGUF مكتمل غير معروفين، ولا يوجد GGUF متحقق منه في هذه البيئة. اقرأ `HUMAN_TODO.md` للخطوة المطلوبة من المستخدم. للمراجعة داخل GitHub: أرقام تشغيلَي الفحص هما `48685558653` و`48685827506`.

## الوصول المطلوب

- GitHub: `https://github.com/nadermohamed7/nlp.git`، الفرع `main`. افتح نفس الريبو عبر ربط GitHub في Arena ثم اسحب آخر تحديث. صلاحيات GitHub المحلية في جهاز المستخدم لا تنتقل إلى sandbox تلقائيًا.
- Kaggle account: حساب التدريب الخاص، موثّق وأتاح GPU والإنترنت في التشغيل الأخير.
- ضع `KAGGLE_USERNAME` و`KAGGLE_API_TOKEN` في **Secrets / environment الخاصة ببيئة Arena**. البديل legacy: `KAGGLE_USERNAME` و`KAGGLE_KEY`. لا تكتب المفتاح في prompt أو Git أو logs. وجوده في `~/.kaggle/access_token` على كمبيوتر المستخدم لا يتيحه لـArena.
- `HF_TOKEN` اختياري لهذه الخطوة. السر داخل Kaggle لا ينتقل إلى Arena أو Actions. التدريب الحالي استخدم نسخة Kaggle الخاصة بنجاح.
- يلزم اتصال sandbox بـKaggle وHF لتنزيل الموديل العام. إن كان الاتصال محجوبًا، استخدم workflow التصدير فقط المرفق، مع الأسرار في GitHub Actions؛ لا تكرر المحاولات من بيئة محجوبة.

## آخر حالة عند التسليم

- Dataset الخاص `kareem-trained-adapter` أصبح **ready**.
- تم إرسال export-only notebook بنجاح، الإصدار **1**؛ افتحه من صفحة الحساب في Kaggle. افحص status أولًا؛ لا تعِد submit إذا كان شغالًا.
- الاسم الأول `policy-sft-export` استُبدل بـ`policy-sft-export-recovery` لأن Kaggle اشتق slug من عنوان notebook. استخدم الاسم الجديد.
- ظهور 403 مباشرة بعد إنشاء private dataset قد يكون مؤقتًا قبل جاهزية endpoint؛ أضفنا انتظارًا محدودًا، وليس إعادة إنشاء dataset أو إعادة تدريب.

## الحالة المثبتة

- السياسات: 60، المصدر المجمد `data/sft/policies_frozen.json`؛ لا تعدله ولا تلمس backend/frontend.
- الداتا: train 1070، val 172، test 233، test_oos 120. لا تغير الاختبارات لتجميل النتيجة.
- التدريب المكتمل: `policy-sft-qlora/3`، وهو **version 3**؛ إصدارات 1 و2 لا تحتوي التدريب الناجح نفسه.
- Qwen2.5-3B-Instruct، Unsloth QLoRA rank/alpha 32، 3 epochs، batch 1، accumulation 16، 201 خطوة، T4 واحدة. زمن التدريب 1214.97 ثانية (حوالي 20.25 دقيقة).
- train loss حسب epoch: 1.88245، 0.50833، 0.18199؛ val loss: 0.80286، 0.30968، 0.27703.
- النتيجة الآلية: key-fact micro recall **123/353 = 34.844%**؛ كل العبارات مطابقة في 68/233 سؤالًا؛ phrase-based OOS refusal **70/120 = 58.333%**. 217 حالة مراجعة إجمالًا، منها 52 OOS. المقاييس لفظية وليست دقة دلالية أو ضمانًا ضد الهلوسة؛ العينة تتضمن إجابات عن سياسة مختلفة، فالجودة ليست جاهزة للاستخدام.
- النتائج الفعلية في `reports/sft/eval.md`, `scores.json`, `manual_review.jsonl`, `test_predictions.jsonl`, `test_oos_predictions.jsonl`, `run_metadata.json`.

## العطل المتبقي والتصدير

انتهى التدريب وتوليد الإجابات والتصدير وفق logs Unsloth، لكن الملفات خرجت إلى `gguf_gguf` بدل `gguf`. فشل فحص المسار الأخير وظهرت حالة ERROR للـnotebook؛ هذا لا يعني فشل التدريب. أصلحنا اكتشاف المسارات في المصدر دون إعادة التدريب.

عند جرد outputs للإصدار 3 لم يظهر GGUF ضمن الملفات القابلة للتنزيل. الـadapter موجود وتم تنزيله مباشرة من Artifact API والتحقق من اكتماله:

- remote path: `kareem_out/lora_adapter/adapter_model.safetensors`
- الحجم: **239536272 bytes**
- SHA-256: `6be4522739d09521ca8b7fd7b2f5b4d63574139ad9d6431616510222bcb33f41`
- النسخة المحلية على كمبيوتر المستخدم فقط: `kaggle/out/kareem_out/lora_adapter/`؛ هذا المجلد gitignored ولا يوجد على GitHub.

تم تجهيز `scripts/recover_kaggle_export.py` و`kaggle/export_adapter_kaggle.ipynb`. السكريبت يسترجع الـadapter من version 3، يتحقق من safetensors ومن SHA-256، ويرفع private dataset باسم `kareem-trained-adapter` ويبدأ **تصديرًا فقط** باسم `policy-sft-export-recovery`. افحص حالة هذا الكيرنل أولًا؛ قد تكون عملية التصدير بدأت بالفعل أثناء التسليم. لا تشغّل نسخة ثانية إذا كانت RUNNING/QUEUED.

```bash
python -m pip install -r kaggle/requirements-api.txt
kaggle datasets list --mine
python scripts/recover_kaggle_export.py --status-only --export-version 1
# لا تعتبر 404 دليلًا على غياب كيرنل خاص. إذا فشل، راجع logs وحالة كل نسخة أولًا.
# أعد المحاولة فقط بعد التشخيص والتأكد من عدم وجود نسخة شغالة أو مكتملة صالحة:
python scripts/recover_kaggle_export.py --submit --retry-failed
# تابع logs وstatus حتى COMPLETE؛ أصلح التصدير فقط إن فشل:
kaggle kernels logs "$KAGGLE_USERNAME/policy-sft-export-recovery" --follow
kaggle kernels status "$KAGGLE_USERNAME/policy-sft-export-recovery"
# بعد نجاح التصدير (حدد رقم الإصدار الصحيح إذا أعيدت المحاولة):
python scripts/recover_kaggle_export.py --download-export --export-version 1
```

الملف النهائي المتوقع: `kaggle/out/final/kareem-ft.Q4_K_M.gguf` مع `export_report.json` و`system_prompt.txt`. التحميل يتحقق من SHA-256 المسجّل في export_report. لا تنزّل ملفات FP16 الوسيطة الضخمة، ولا ترفع أي weights إلى Git.

إذا ظهر خطأ في تصدير recovery، راجع logs وعدّل notebook التصدير إن لزم؛ لا تعِد المحاولة قبل التشخيص، واستخدم `--submit --retry-failed` فقط بعد مراجعة الخطأ؛ **لا تستدعِ `scripts/run_kaggle.py` بدون `--collect-only`** لأنه يبدأ تدريبًا كاملًا جديدًا.

## بديل الشبكة المحجوبة

يوجد `.github/workflows/kaggle_export.yml` باسم **Recover trained model export only**. الخيار الافتراضي `status` يستعلم عن نسخة Kaggle 1 فقط ولا ينشر dataset أو يبدأ كيرنل؛ يحتاج بيانات الاعتماد في Actions Secrets. لا تستخدم `retry_failed` إلا بعد فحص logs وحالة بقية النسخ. الـworkflow لا يدرب ولا يرفع weights كـartifact؛ يحتفظ فقط بتقارير صغيرة، والـGGUF يظل في Kaggle.

لا تشغّل workflow الآخر **Train policy model on Kaggle** لهذا الاستكمال.

## أخطاء تم حلها بالفعل

1. license `copyright-authors` رفضه الخادم؛ استُبدل بـ`other` مع حفظ حقوق المؤلفين والخصوصية.
2. 403 القديم كان فحص dataset لم يُنشأ بسبب رفض license.
3. ملف metadata قد يكون داخل `info`؛ التحقق من `isPrivate` أصبح يفك الغلاف دون تجاوز حماية الخصوصية.
4. مسارات Windows المطلقة للرفع؛ UTF-8 للـCLI؛ `six` مثبّت ضمن API requirements.
5. فحص CUDA/الإنترنت قبل التثبيت؛ لا تدريب CPU بالخطأ.
6. اكتشاف `Q4_K_M` داخل مجلدات Unsloth المختلفة؛ تحميل النتائج الصغيرة وQ4 فقط بدل FP16.

## المطلوب من Arena بعد التصدير

1. تحقق من اكتمال GGUF وSHA-256؛ حدّث تقرير الحالة وخطوات Ollama في `HUMAN_TODO.md`.
2. راجع عينة من الأخطاء مع السياسات، خصوصًا الخلط بين سياسات مختلفة والرفض للأسئلة غير المغطاة. لا تسمِّ recall دقة.
3. احفظ التعديلات والتقارير الصغيرة في فرع Arena الحالي، دون أسرار أو ملفات >20 MB. لا تربط الموديل بالـbackend ولا تبدأ تدريبًا جديدًا دون طلب المستخدم.

الاختبارات الخفيفة:

```bash
python -m unittest discover -s tests -p 'test_sft*.py'
python -m unittest discover -s tests -p 'test_kaggle_transport.py'
python scripts/check_staged_files.py
```
