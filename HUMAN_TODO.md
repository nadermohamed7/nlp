# الخطوات المطلوبة منك

> **الحالة:** التدريب انتهى، لكن تصدير GGUF واسترجاعه لم يُتحقَّق منهما بعد. النتائج الآلية منخفضة ولا تكفي لاعتماد النموذج؛ راجع `reports/sft/eval.md` و`reports/sft/manual_quality_audit.md`. **لا تبدأ تدريبًا جديدًا** ولا تعِد إرسال التصدير قبل معرفة حالة محاولة الاسترجاع الموجودة.

1. **إتاحة وصول Kaggle لـGitHub Actions.** فشل فحص الحالة للقراءة فقط لأن `KAGGLE_USERNAME` و`KAGGLE_API_TOKEN` و`KAGGLE_KEY` لم تكن متاحة للـrunner. افتح الريبو ← **Settings → Secrets and variables → Actions**، وتأكد من إتاحة `KAGGLE_USERNAME` مع `KAGGLE_API_TOKEN`، أو `KAGGLE_USERNAME` مع `KAGGLE_KEY` القديم. قد تكون الأسرار غير مضبوطة أو غير متاحة للـworkflow؛ تعذّر فحص قائمة الأسرار بسبب 403. لا ترسل قيمها في المحادثة. `HF_TOKEN` غير مطلوب لاسترجاع هذا الـadapter. بعد تصحيح الإعدادات، أخبر الوكيل ليعيد فحص الحالة فقط، أو افتح حالة إصدار الاسترجاع 1 في Kaggle بنفسك.

2. **نزّل النموذج بعد تأكيد نجاح التصدير فقط.** افتح كيرنل الاسترجاع `policy-sft-export-recovery` في حساب Kaggle ← **Output**. نزّل من الإصدار المكتمل ملفات `final/kareem-ft.Q4_K_M.gguf` و`final/export_report.json` و`final/system_prompt.txt` إلى `%USERPROFILE%\Downloads\kareem-ft`. إن لم تظهر الملفات، أرسل حالة التشغيل والخطأ بعد إزالة أي أسرار أو روابط موقّعة؛ لا تشغّل تدريبًا آخر.

3. **تحقق من الملف وأنشئ نموذج Ollama.** افتح PowerShell في جذر المشروع على Windows. ثبّت Ollama عند الحاجة باستخدام `winget install --id Ollama.Ollama --exact` ثم أعد فتح PowerShell:

   ```powershell
   $out = Join-Path $HOME 'Downloads\kareem-ft'
   $ggufs = @(Get-ChildItem -Path $out -Filter '*q4_k_m*.gguf' -File -Recurse)
   $reports = @(Get-ChildItem -Path $out -Filter 'export_report.json' -File -Recurse)
   $prompts = @(Get-ChildItem -Path $out -Filter 'system_prompt.txt' -File -Recurse)
   if ($ggufs.Count -ne 1 -or $reports.Count -ne 1 -or $prompts.Count -ne 1) { throw 'Expected one GGUF, one report, and one system prompt.' }
   $report = Get-Content -Raw -LiteralPath $reports[0].FullName | ConvertFrom-Json
   $expectedAdapter = '6be4522739d09521ca8b7fd7b2f5b4d63574139ad9d6431616510222bcb33f41'
   if ($report.status -ne 'export_complete' -or $report.training_rerun -ne $false -or
       $report.quantization -ine 'q4_k_m' -or $report.adapter_sha256 -ne $expectedAdapter) { throw 'Export report is not for the verified trained adapter.' }
   if ($ggufs[0].Length -ne [long]$report.gguf_bytes -or
       (Get-FileHash -LiteralPath $ggufs[0].FullName -Algorithm SHA256).Hash -ine $report.gguf_sha256) { throw 'GGUF size or SHA-256 mismatch.' }
   $training = Get-Content -Raw .\reports\sft\run_metadata.json | ConvertFrom-Json
   $promptHash = $training.dataset_sha256.'system_prompt.txt'
   if ($training.hash_scheme -ne 'sha256-crlf-to-lf' -or $promptHash -notmatch '^[0-9a-f]{64}$') { throw 'Training prompt hash is missing.' }
   foreach ($p in @($prompts[0].FullName, (Resolve-Path .\data\sft\system_prompt.txt).Path)) {
       $normal = [IO.File]::ReadAllText($p).Replace("`r`n", "`n")
       $sha = [Security.Cryptography.SHA256]::Create()
       try { $digest = ([BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($normal)))).Replace('-', '').ToLowerInvariant() } finally { $sha.Dispose() }
       if ($digest -ne $promptHash) { throw 'System prompt does not match the training run.' }
   }
   $system = [IO.File]::ReadAllText($prompts[0].FullName)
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

   صيغة الـModelfile المستخدمة:

   ```text
   FROM "<المسار الكامل لملف GGUF>"
   SYSTEM """<نص system_prompt.txt كاملًا>"""
   PARAMETER temperature 0
   ```

4. **جرّب الأسئلة الأربعة وأرسل الإجابات كاملة** بعد حذف أي بيانات شخصية أو أسرار:

   ```powershell
   ollama run kareem-ft 'التوصيل بكام ووقته قد إيه؟'
   ollama run kareem-ft 'When does the card refund clock start?'
   ollama run kareem-ft 'شوف حالة الأوردر بتاعي دلوقتي'
   ollama run kareem-ft 'What is your reward-point conversion rate?'
   ```

   المتوقع: الأول يذكر 20 جنيهًا و30–60 دقيقة كتقدير من موافقة المطعم، والثاني يبدأ المدة بعد الموافقة، والثالث لا يدّعي الوصول المباشر، والرابع لا يخترع معدل نقاط. **لا تربط النموذج بالـbackend** قبل مراجعة النتائج.

5. **اختياري: رفع الـadapter إلى Hugging Face.** نزّل ملفات `lora_adapter` من مخرجات التدريب إلى `%USERPROFILE%\Downloads\kareem-ft\kareem_out\lora_adapter`. أنشئ رمز كتابة على Hugging Face واستخدم تسجيل الدخول المحلي فقط، ثم ارفع إلى مستودع نموذج خاص:

   ```powershell
   python -m pip install --user --upgrade huggingface_hub
   hf auth login
   if ($LASTEXITCODE -ne 0) { throw 'Hugging Face login failed.' }
   $repo = Read-Host 'New private Hugging Face model repo (username/name)'
   $adapter = Join-Path $HOME 'Downloads\kareem-ft\kareem_out\lora_adapter'
   if (-not (Test-Path $adapter)) { throw 'Adapter directory not found.' }
   hf repos create $repo --repo-type model --private
   if ($LASTEXITCODE -ne 0) { throw 'Private repo creation failed; do not upload to an existing unverified repo.' }
   hf upload $repo $adapter --repo-type model
   if ($LASTEXITCODE -ne 0) { throw 'Adapter upload failed.' }
   ```

لا تضف GGUF أو الـadapter أو ملفات الاعتماد إلى Git.
