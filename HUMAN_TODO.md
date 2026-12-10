# الخطوات المطلوبة منك

> **الحالة:** لم يُنشأ كيرنل Kaggle ولم يبدأ التدريب بعد. نفّذ البنود من 2 إلى 5 فقط بعد إبلاغك بنجاح التشغيل وظهور ملف GGUF؛ لا توجد نتائج أو رابط كيرنل فعلي الآن.

1. **بيانات Kaggle والاتصال.** افتح Kaggle ← صورة الحساب ← **Settings** ← **API**؛ يظهر هناك **Create/Generate New Token**. للحصول تحديدًا على متغيرَي الاعتماد المطلوبين هنا، استخدم **Legacy API Credentials** ← **Create Legacy API Key** واستخرج اسم المستخدم والمفتاح محليًا؛ الرمز الجديد المنفرد لا يصلح كقيمة لـ`KAGGLE_KEY`. إذا طلب الموقع توثيق الهاتف، أكمله من إعدادات الحساب. أضف `KAGGLE_USERNAME` و`KAGGLE_KEY` كأسرار متغيرات بيئة لبيئة تشغيل الوكيل، وليس في المحادثة أو ملفات Git؛ احذف ملف الاعتماد المنزّل بعد حفظ القيم بأمان. اتصال `kaggle.com` من بيئة الوكيل فشل؛ اطلب إتاحته أو استخدم بيئة تسمح به، ثم أعد طلب تشغيل التدريب. لا ترسل بيانات الاعتماد في المحادثة.

2. **تنزيل النموذج بعد نجاح التدريب.** افتح رابط الكيرنل الذي سأرسله بعد إنشائه ← **Output**، ونزّل ملف GGUF الذي يحتوي اسمه على `q4_k_m` إلى `%USERPROFILE%\Downloads\kareem-ft`. إذا أردت تنفيذ البند الاختياري 5، نزّل أيضًا ملفات مجلد `lora_adapter` إلى `%USERPROFILE%\Downloads\kareem-ft\kareem_out\lora_adapter`.

3. **إنشاء نموذج Ollama محليًا.** إذا لم يكن Ollama مثبتًا، نفّذ `winget install --id Ollama.Ollama --exact` ثم أعد فتح PowerShell. افتح PowerShell في جذر المشروع. الأمر التالي يقرأ `data/sft/system_prompt.txt` كما هو ويضعه في الـModelfile مع ملف GGUF:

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

4. **جرّب الأسئلة الأربعة وأرسل الردود.** أرسل نص كل سؤال وإجابته كاملة كما ظهرت، مع حذف أي بيانات شخصية أو أسرار:

   ```powershell
   ollama run kareem-ft 'التوصيل بكام ووقته قد إيه؟'
   ollama run kareem-ft 'When does the card refund clock start?'
   ollama run kareem-ft 'شوف حالة الأوردر بتاعي دلوقتي'
   ollama run kareem-ft 'What is your reward-point conversion rate?'
   ```

   راجع أن الأول يذكر 20 جنيهًا و30–60 دقيقة من موافقة المطعم باعتبارها تقديرًا، والثاني يبدأ المدة بعد الموافقة، والثالث لا يدّعي وصولًا مباشرًا للطلب، والرابع لا يخترع معدل نقاط.

5. **اختياري: رفع الـadapter إلى Hugging Face.** بعد تنزيل النتائج، افتح Hugging Face ← **Settings** ← **Access Tokens** وأنشئ رمزًا بصلاحية الكتابة. استخدم تسجيل الدخول المحلي ولا ترسل الرمز في المحادثة. أنشئ مستودع نموذج خاصًا جديدًا ثم ارفع مجلد الـadapter فقط:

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
