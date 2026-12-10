# التشغيل المحلي على Windows

كل التدريب والتقييم والتصدير محلي. البيئة train/.venv منفصلة عن backend/.venv، والـcache في train/hf_cache. تنزيل المكتبات والأوزان يضعها على الجهاز؛ الداتا والنتائج لا تُرفع، والتتبع الخارجي معطّل.

1. افتح PowerShell وفعّل البيئة:

   ```powershell
   Set-Location 'C:\Users\mnz62\Documents\academy\nlp\nlp-project'
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   . ./train/.venv/Scripts/Activate.ps1
   python --version
   python scripts/train_local.py --check-cuda
   ```

   الفحص ينفذ NF4 backward وخطوة paged AdamW فعلية. عند فشل CUDA أو bitsandbytes توقف وأرسل الخطأ كاملاً وtrain/cuda_check.json إن وُجد. المكتبات في train/requirements-local.txt، وPyTorch هو torch==2.8.0 من https://download.pytorch.org/whl/cu128.

2. أغلق التطبيقات الثقيلة بعد حفظ شغلك. افتح Task Manager بـCtrl+Shift+Esc > Processes وراجع GPU وMemory. لا تشغل لعبة أو تدريباً آخر بالتوازي. إذا كان Ollama محملاً أوقف الاسم الظاهر:

   ```powershell
   ollama ps
   # استبدل NAME بالاسم الفعلي، فقط لو فيه موديل محمل:
   ollama stop NAME
   nvidia-smi
   ```

   أغلق البرامج الثقيلة على RAM قبل دمج CPU أيضاً.

3. راجع الداتا والتوزيع الفعلي للأطوال:

   ```powershell
   python scripts/validate_sft.py
   python scripts/train_local.py --analyze-only
   Get-Content ./train/out/length_stats.json
   ```

   راجع data/sft/review_20.jsonl مقابل policies_frozen.json دون تعديل المصدر. حد الطول أصغر قيمة بين أطول محادثة فعلية في train و512. التقرير يحوي p50/p90/p95/p99 وعدد الأمثلة المختصرة والإجابات الجزئية. تُخفى توكنات system والمستخدم وpadding من loss في كل الأدوار. يتوقف السكربت إذا اختفت أهداف الإجابة كلها من مثال، فلا يحذفه بصمت.

4. ابدأ التدريب الكامل بنفسك بعد مراجعة تقرير smoke؛ لم يبدأ تلقائياً:

   ```powershell
   python scripts/train_local.py --model Qwen/Qwen2.5-1.5B-Instruct --epochs 3 --lr 2e-4
   ```

   الإعداد: batch=1، accumulation=16، LoRA r=32 على all-linear، NF4 مع double quantization، وBF16 إن كان مدعوماً وإلا FP16. تقييم كل epoch وcheckpoints كل عشر خطوات وعند نهاية epoch. يُحفظ أفضل adapter حسب val loss في train/out/lora_adapter، والـloss في train/out/log.csv.

   الاستكمال تلقائي بتشغيل الأمر نفسه، أو بتحديد checkpoint موجود:

   ```powershell
   python scripts/train_local.py --resume auto
   # مثال؛ استبدل الرقم بمجلد موجود:
   python scripts/train_local.py --resume ./train/out/checkpoint-10
   ```

   لا تغيّر النموذج أو الداتا أو epochs/lr عند الاستكمال. لتجربة مستقلة استخدم --output-dir ./train/out_new. بعد تنزيل الأوزان يمكن إضافة --offline. smoke يكتب في مجلد منفصل ولا يستبدل المحول النهائي؛ لإعادة قياس محدود اختر مجلداً جديداً:

   ```powershell
   python scripts/train_local.py --smoke-steps 5 --smoke-dir ./train/smoke_repeat --resume none
   ```

5. بعد اكتمال التدريب شغل التقييم:

   ```powershell
   python scripts/eval_local.py --adapter ./train/out/lora_adapter
   Get-Content ./train/out/eval/scores.json
   ```

   يستخدم greedy generation المكافئة لـtemperature=0 دون retrieval. المخرجات test_predictions.jsonl وtest_oos_predictions.jsonl وscores.json وmanual_review.jsonl. في المحادثات المتعددة تدخل إجابات الموديل السابقة فقط، دون تسريب الإجابات المرجعية.

   key_facts_recall تقدير من مقاطع المرجع والكلمات والأرقام، وليس صحة دلالية مؤكدة. يدعم --key-facts path.jsonl لمرجع بشري: كل سطر يحوي split وrow يبدأ من 1 وkey_facts: [{"text":"...","variants":["..."]}]. الرفض بقائمة عبارات عربية/إنجليزية وفحص لغة الرد؛ الحالات غير الواضحة والتوليد المقطوع تُعلّم للمراجعة. للمقارنة مع النموذج الأساسي:

   ```powershell
   python scripts/eval_local.py --base-only --output-dir ./train/out/eval_base
   ```

6. بعد خروج Python وتحرير الذاكرة ادمج وصدّر إلى Ollama:

   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File ./scripts/export_ollama.ps1
   ollama run kareem-ft
   ```

   الدمج على CPU فقط إلى FP16 في train/out/merged_fp16، مع tokenizer وقالب المحادثة. يُكتب Modelfile بالنظام نفسه وtemperature=0، ثم ollama create kareem-ft -q q4_K_M -f Modelfile. إذا فشل الاستيراد أرسل الخطأ ولا تحذف المخرجات؛ لإعادة خطوة Ollama بعد دمج ناجح:

   ```powershell
   ollama create kareem-ft -q q4_K_M -f ./train/out/merged_fp16/Modelfile
   ```

   لا تعِد الدمج فوق مجلد غير فارغ؛ استخدم -MergedDir ./train/out/merged_fp16_new لدمج جديد. جرّب: التوصيل بكام ووقته قد إيه؟ ثم When does the card refund clock start? ثم شوف حالة الأوردر بتاعي دلوقتي ثم What is your reward-point conversion rate?

7. أرسل النتائج التالية، مع ردود الأسئلة اليدوية وأي حالات مختلف عليها في manual_review.jsonl:

   ```powershell
   Get-Content ./train/out/log.csv -Tail 20
   Get-Content ./train/out/training_report.json
   Get-Content ./train/out/eval/scores.json
   ollama ps
   ```

   عند فشل التدريب أرسل traceback كاملاً وtrain/out/failure.json إن وُجد. تقرير smoke في train/smoke_1p5b/smoke_report.json؛ seconds/step تعني خطوة optimizer تشمل 16 microsteps، والتقدير يستبعد validation الكامل وحفظ checkpoints والتغير الحراري.
