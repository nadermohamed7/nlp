# Observed Phase 4 JSON responses

Copied from actual loopback HTTP checks in `phase4_api_checks_final.json`. These are fictional-demo outputs, not real Talabat policies. Timestamps, digests and durations describe this run.

## Healthy API

```json
{
  "api_running": true,
  "rag_ready": true,
  "mock": true,
  "data_kind": "fictional_demo",
  "company_name": "لقمة ديمو",
  "notice": "ديمو خيالي لشركة لقمة ديمو؛ مش سياسات طلبات الحقيقية ومفيش تنفيذ مالي أو خدمة فعلية.",
  "provider": "ollama",
  "checked_at": "2026-11-29T13:04:11.413104+00:00",
  "corpus_fingerprint": "c33367bbfcbc9f2d7f333cf84d73f11b20492656ef759576db3ed6224902b3ac",
  "readiness_scope": "dependency_and_index_checks",
  "inference_checked": false,
  "busy": false,
  "ollama": {
    "checked": true,
    "reachable": true
  },
  "models": {
    "checked": true,
    "items": {
      "bge-m3": {
        "available": true,
        "digest": "7907646426070047a77226ac3e684fbbe8410524f7b4a74d02837e43f2146bab"
      },
      "qwen2.5:1.5b": {
        "available": true,
        "digest": "65ec06548149b04c096a120e4a6da9d4017ea809c91734ea5631e89f96ddc57b"
      }
    }
  },
  "index": {
    "checked": true,
    "ready": true,
    "fully_validated_at": "2026-11-29T13:04:11.214923+00:00",
    "count": 10,
    "collection": "kb-74eec7ccb5f0810b64c2f90f45b09e33366d3d84",
    "check": "current_ids_and_startup_full_validation"
  },
  "reason": "ready"
}
```

## Supported fictional policy question

```json
{
  "answer": "ديمو خيالي لشركة لقمة ديمو؛ مش سياسات طلبات الحقيقية ومفيش تنفيذ مالي أو خدمة فعلية.\nفي لقمة ديمو التجريبية، رسوم التوصيل العادية 20 جنيه لكل أوردر. التوصيل المتوقع من 30 لحد 60 دقيقة من وقت موافقة المطعم، وده تقدير مش ضمان. لو عدت 60 دقيقة تواصل مع الدعم التجريبي لمراجعة الحالة. مجرد تأخير طلب وصل مش بيدي استرداد تلقائي أو تعويض. العضو في لقمة برو ديمو ياخد توصيل مجاني بس لما قيمة الأكل توصل 150 جنيه أو أكتر والاشتراك يكون ساري.",
  "abstained": false,
  "reason": "approved_passages_only",
  "sources": [
    {
      "id": "demo-kb-004",
      "source": {
        "evidence_type": "mock_demo_policy",
        "url": null,
        "document_ref": "backend/data/demo_company.json",
        "section": "demo-kb-004",
        "accessed_on": "2026-11-29",
        "reviewed_by": "user_authorized_fictional_demo",
        "sha256": "62fc42425eeea5cfb513c372cdec407d2fb15110b9b89f7fc2b0b28b479d0002"
      }
    }
  ],
  "retrieved_ids": [
    "demo-kb-004"
  ],
  "mock": true,
  "data_kind": "fictional_demo",
  "company_name": "لقمة ديمو",
  "notice": "ديمو خيالي لشركة لقمة ديمو؛ مش سياسات طلبات الحقيقية ومفيش تنفيذ مالي أو خدمة فعلية."
}
```

## Unsupported live-order question

```json
{
  "answer": "ديمو خيالي لشركة لقمة ديمو؛ مش سياسات طلبات الحقيقية ومفيش تنفيذ مالي أو خدمة فعلية.\nمعنديش معلومة موثقة كفاية أقدر أجاوبك بيها دلوقتي. دعم لقمة ديمو التجريبي موجود في المسار الوهمي «المساعدة > محادثة الدعم» أو على support@loqma.example. البريد للتوضيح فقط ومش شغال، ومفيش محادثة دعم متصلة في النسخة الحالية. ساعات الدعم اليومية من 09:00 لحد 23:00 بتوقيت القاهرة. أول رد خلال 10 دقايق داخل الساعات دي؛ الرسالة بعد 23:00 يبدأ التعامل معاها الساعة 09:00 اليوم التالي.",
  "abstained": true,
  "reason": "no_verified_relevant_evidence",
  "sources": [
    {
      "id": "demo-kb-001",
      "source": {
        "evidence_type": "mock_demo_policy",
        "url": null,
        "document_ref": "backend/data/demo_company.json",
        "section": "demo-kb-001",
        "accessed_on": "2026-11-29",
        "reviewed_by": "user_authorized_fictional_demo",
        "sha256": "62fc42425eeea5cfb513c372cdec407d2fb15110b9b89f7fc2b0b28b479d0002"
      }
    }
  ],
  "retrieved_ids": [],
  "mock": true,
  "data_kind": "fictional_demo",
  "company_name": "لقمة ديمو",
  "notice": "ديمو خيالي لشركة لقمة ديمو؛ مش سياسات طلبات الحقيقية ومفيش تنفيذ مالي أو خدمة فعلية."
}
```

## Malformed JSON (HTTP 422)

```json
{
  "detail": "Send JSON with only a question string containing 1–2000 characters and non-whitespace text.",
  "mock": true,
  "data_kind": "fictional_demo",
  "notice": "ديمو خيالي لشركة لقمة ديمو؛ مش سياسات طلبات الحقيقية ومفيش تنفيذ مالي أو خدمة فعلية.",
  "errors": [
    {
      "location": [
        "body",
        12
      ],
      "message": "JSON decode error",
      "type": "json_invalid"
    }
  ]
}
```

## Unavailable Ollama: health (HTTP 200)

```json
{
  "api_running": true,
  "rag_ready": false,
  "mock": true,
  "data_kind": "fictional_demo",
  "company_name": "لقمة ديمو",
  "notice": "ديمو خيالي لشركة لقمة ديمو؛ مش سياسات طلبات الحقيقية ومفيش تنفيذ مالي أو خدمة فعلية.",
  "provider": "ollama",
  "checked_at": "2026-11-29T13:04:35.884007+00:00",
  "corpus_fingerprint": "c33367bbfcbc9f2d7f333cf84d73f11b20492656ef759576db3ed6224902b3ac",
  "readiness_scope": "dependency_and_index_checks",
  "inference_checked": false,
  "busy": false,
  "ollama": {
    "checked": true,
    "reachable": false,
    "error": "ProviderError"
  },
  "models": {
    "checked": false,
    "reason": "ollama_unreachable"
  },
  "index": {
    "checked": true,
    "ready": false,
    "fully_validated_at": null,
    "reason": "not_initialized",
    "last_error": "ProviderError"
  },
  "reason": "pipeline_not_ready"
}
```

## Unavailable Ollama: safe abstention (HTTP 200)

```json
{
  "answer": "ديمو خيالي لشركة لقمة ديمو؛ مش سياسات طلبات الحقيقية ومفيش تنفيذ مالي أو خدمة فعلية.\nمعنديش معلومة موثقة كفاية أقدر أجاوبك بيها دلوقتي. دعم لقمة ديمو التجريبي موجود في المسار الوهمي «المساعدة > محادثة الدعم» أو على support@loqma.example. البريد للتوضيح فقط ومش شغال، ومفيش محادثة دعم متصلة في النسخة الحالية. ساعات الدعم اليومية من 09:00 لحد 23:00 بتوقيت القاهرة. أول رد خلال 10 دقايق داخل الساعات دي؛ الرسالة بعد 23:00 يبدأ التعامل معاها الساعة 09:00 اليوم التالي.",
  "abstained": true,
  "reason": "pipeline_unavailable:ProviderError",
  "sources": [
    {
      "id": "demo-kb-001",
      "source": {
        "evidence_type": "mock_demo_policy",
        "url": null,
        "document_ref": "backend/data/demo_company.json",
        "section": "demo-kb-001",
        "accessed_on": "2026-11-29",
        "reviewed_by": "user_authorized_fictional_demo",
        "sha256": "62fc42425eeea5cfb513c372cdec407d2fb15110b9b89f7fc2b0b28b479d0002"
      }
    }
  ],
  "retrieved_ids": [],
  "mock": true,
  "data_kind": "fictional_demo",
  "company_name": "لقمة ديمو",
  "notice": "ديمو خيالي لشركة لقمة ديمو؛ مش سياسات طلبات الحقيقية ومفيش تنفيذ مالي أو خدمة فعلية."
}
```
