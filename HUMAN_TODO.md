# الخطوات المطلوبة منك

تم رفع تجهيزات التدريب وإصلاح ترخيص الـdataset إلى GitHub main، والداتا الخاصة على Kaggle جاهزة. المحاولة الأولى فشلت قبل التدريب: DNS غير متاح وCUDA غير متاح. الإصدار الثاني محفوظ فقط، ولم يبدأ تشغيلًا جديدًا.

**الإجراء الوحيد المطلوب الآن:** افتح https://www.kaggle.com/code/nadermohamed11/policy-sft-qlora/edit بالحساب `nadermohamed11`. في Session options ظهر `Internet off` معطّل وزر `Get phone verified`. أكمل/راجع توثيق هذا الحساب نفسه حتى يصبح Internet On واختيار GPU T4 متاحين، ثم أخبر الوكيل ليعيد التشغيل ويتابعه. لا ترسل رقمك أو كود التوثيق في المحادثة. لا تشغّل Actions أو Run All بالتوازي مع تشغيل آخر.

البنود التالية تخص التهيئة المستقبلية أو تنزيل النتائج بعد تدريب ناجح؛ لا يوجد GGUF لتنزيله الآن.

1. **إتاحة الاعتمادات لبيئة التشغيل التي ستستخدمها.** وجود HF_TOKEN في Kaggle Secrets خطوة مكتملة، لكنه لا يتيح هذا المفتاح تلقائيًا للوكيل أو GitHub Actions.

   - لمسار Actions: افتح الريبو ← Settings ← Secrets and variables ← Actions ← New repository secret. أضف `KAGGLE_USERNAME` و`KAGGLE_API_TOKEN`؛ أو استخدم `KAGGLE_USERNAME` مع `KAGGLE_KEY` للـlegacy credentials. أضف `HF_TOKEN` بصلاحية كتابة إذا أردت رفع الداتا ونتائج النموذج تلقائيًا إلى HF. لا تكرر إضافة الأسرار إن كانت موجودة بالفعل.
   - من Variables في نفس الصفحة، اختياريًا حدد `HF_DATASET_REPO` باسم `username/dataset-name` لمستودع dataset خاص موجود عندك، و`HF_MODEL_REPO` باسم مستودع model خاص. بدون تحديدهما سيستخدم السكريبت الحساب المرتبط بالرمز ويضيف `/kareem-sft` و`/kareem-ft-qwen3b`. مستودع dataset مختلف عن HF Storage Bucket؛ هذا المسار يستخدم dataset repo، ولا يفترض محتوى الباكت الذي أنشأته.
   - ربط حساب Kaggle بـGitHub أو استيراد notebook من GitHub لا يقوم مقام أسرار API في Actions. لا ترسل قيم المفاتيح في المحادثة.

2. **ابدأ التشغيل بعد وصول التعديلات إلى GitHub.** Actions ← **Train policy model on Kaggle** ← Run workflow. اترك `collect_only` غير محدد لأول تدريب. المسار يرفع الداتا إلى HF عند توفر الرمز، ويرفع نسخة Kaggle احتياطية، ويشغّل GPU job، ثم ينزّل النتائج ويقيّمها. إذا طلب Kaggle توثيق الحساب أو توفير GPU quota، أكمل ذلك من إعدادات حسابك. لا يوجد تقدير مؤكد لمدة التدريب قبل أول تشغيل.

3. **اربط سر HF بالـnotebook نفسه عند الحاجة.** افتح رابط Kaggle الذي يظهر في log التشغيل ← Add-ons ← Secrets ← فعّل الوصول إلى `HF_TOKEN` لهذا الـnotebook. لو لم يكن السر متاحًا في أول تشغيل، سيستخدم الداتا المرفقة من Kaggle وسيحفظ النتائج هناك؛ الرفع إلى HF اختياري. لا تعِد تشغيل التدريب لمجرد أن الرفع الاختياري لم يعمل.

4. **بعد نجاح التدريب، نزّل النتائج.** من صفحة تشغيل Actions، نزّل artifact باسم `kaggle-policy-results` وفك ضغطه داخل `%USERPROFILE%\Downloads\kareem-ft`. يحتوي على GGUF والتنبؤات وrun_metadata والتقييم إذا نجحت كل المراحل. لو انتهت المتابعة قبل Kaggle، شغّل workflow مع تفعيل `collect_only` لجمع آخر تشغيل بدون بدء تدريب جديد. أو افتح رابط Kaggle ← Output ونزّل مجلد النتائج. الفشل في التحميل أو التصدير يُراجع من logs؛ لا تعتبر وجود adapter وحده اكتمالًا.

5. **تنزيل إضافي مباشر من Kaggle (بديل للـartifact).** افتح رابط الكيرنل الذي سأرسله بعد إنشائه ← **Output**، ونزّل ملف GGUF الذي يحتوي اسمه على `q4_k_m` إلى `%USERPROFILE%\Downloads\kareem-ft`. إذا أردت تنفيذ البند الاختياري 8، نزّل أيضًا ملفات مجلد `lora_adapter` إلى `%USERPROFILE%\Downloads\kareem-ft\kareem_out\lora_adapter`.

6. **إنشاء نموذج Ollama محليًا.** إذا لم يكن Ollama مثبتًا، نفّذ `winget install --id Ollama.Ollama --exact` ثم أعد فتح PowerShell. افتح PowerShell في جذر المشروع. الأمر التالي يقرأ `data/sft/system_prompt.txt` كما هو ويضعه في الـModelfile مع ملف GGUF:

   ```powershell
   $out = Join-Path $HOME 'Downloads\kareem-ft'
   $ggufs = @(Get-ChildItem -Path $out -Filter '*q4_k_m*.gguf' -File -Recurse)
   if ($ggufs.Count -ne 1) { throw 'Expected exactly one q4_k_m GGUF file.' }
   $promptPath = (Resolve-Path .\data\sft\system_prompt.txt).Path
   $system = [IO.File]::ReadAllText($promptPath)
   if ($system.Contains('"""')) { throw 'System prompt contains a triple quote; edit the Modelfile manually.' }
   $modelPath = $ggufs[0].FullName.Replace('\', '/')
   $modelfile = @"
   FROM "$modelPath"
   SYSTEM """
   $system
   """
   PARAMETER temperature 0
   "@
   [IO.File]::WriteAllText((Join-Path (Get-Location).Path 'Modelfile'), $modelfile, [Text.UTF8Encoding]::new($false))
   ollama create kareem-ft -f .\Modelfile
   if ($LASTEXITCODE -ne 0) { throw 'Ollama model creation failed.' }
   ```

   صيغة الـModelfile نفسها:

   ```text
   FROM "<المسار الكامل لملف GGUF>"
   SYSTEM """<نص system_prompt.txt كاملًا>"""
   PARAMETER temperature 0
   ```

7. **جرّب الأسئلة الأربعة وأرسل الردود.** أرسل نص كل سؤال وإجابته كاملة كما ظهرت، مع حذف أي بيانات شخصية أو أسرار:

   ```powershell
   ollama run kareem-ft 'التوصيل بكام ووقته قد إيه؟'
   ollama run kareem-ft 'When does the card refund clock start?'
   ollama run kareem-ft 'شوف حالة الأوردر بتاعي دلوقتي'
   ollama run kareem-ft 'What is your reward-point conversion rate?'
   ```

   راجع أن الأول يذكر 20 جنيهًا و30–60 دقيقة من موافقة المطعم باعتبارها تقديرًا، والثاني يبدأ المدة بعد الموافقة، والثالث لا يدّعي وصولًا مباشرًا للطلب، والرابع لا يخترع معدل نقاط.

8. **اختياري: رفع الـadapter محليًا إذا لم يعمل الرفع التلقائي.** بعد تنزيل النتائج، افتح Hugging Face ← **Settings** ← **Access Tokens** وأنشئ رمزًا بصلاحية الكتابة. استخدم تسجيل الدخول المحلي ولا ترسل الرمز في المحادثة. أنشئ مستودع نموذج خاصًا جديدًا ثم ارفع مجلد الـadapter فقط:

   ```powershell
   python -m pip install --user --upgrade huggingface_hub
   hf auth login
   $repo = Read-Host 'Hugging Face model repo (username/name)'
   $adapter = Join-Path (Join-Path $HOME 'Downloads\kareem-ft') 'kareem_out\lora_adapter'
   if (-not (Test-Path $adapter)) { throw 'Adapter directory was not found in the downloaded output.' }
   hf repos create $repo --repo-type model --private
   hf upload $repo $adapter --repo-type model
   ```

   اترك هذه الخطوة تمامًا إذا لم تحتج الرفع. لا ترفع أوزان النموذج أو الـadapter إلى مستودع Git الحالي.

أرسل بعد التشغيل `reports/sft/eval.md` و`manual_review.jsonl` ورابط تشغيل Actions أو نص الخطأ بدون أسرار. ربط النموذج بالـbackend يأتي بعد مراجعة النتائج.
