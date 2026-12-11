"""Localized, deterministic refusals, clarifications and capability limits.

These messages do not introduce policy amounts and never promise an operation
that this assistant cannot perform. Structured provenance remains on responses.
"""

LANGUAGES = ("ar-EG", "ar-MSA", "en")


TEMPLATES = {
    "ar-EG": {
        "fictional_company_only": "أنا مساعد {c}، ومعنديش سياسات أو بيانات شركات تانية. أقدر أشرح السياسات المتاحة عندي بس.",
        "bank_authentication_not_in_demo_policies": "معنديش تفاصيل موثقة عن التحقق البنكي أو OTP أو 3DS، فمش هخمّنها. أقدر أشرح طرق الدفع المكتوبة بس.",
        "no_live_order_access": "المساعد ده معندوش وصول للطلبات أو حالتها أو مكان المندوب اللحظي، حتى لو اديته رقم أوردر. أقدر أشرح سياسة المتابعة بس.",
        "no_refund_execution": "أقدر أشرح سياسة الاسترداد، لكن مقدرش أوافق على استرداد أو أنفّذه أو أعالجه من هنا.",
        "no_human_handoff": "أقدر أشرح سياسة التواصل، لكن مقدرش أحوّلك لموظف أو أفتح تذكرة أو أوصّلك بالدعم من هنا.",
        "no_promo_service": "معنديش أكواد خصم موثقة، ومقدرش أولّد كود أو أتأكد إنه شغال.",
        "not_in_demo_policies": "التفصيل ده مش موجود في المعلومات المتاحة عندي، فمش هخمّنه.",
        "no_verified_relevant_evidence": "معنديش معلومة موثقة كفاية أقدر أجاوبك بيها دلوقتي.",
        "unsupported_by_demo_policies": "معنديش معلومات موثقة عن السؤال ده، فمش هخمّن الإجابة.",
        "clarification": "تقصد سعر أو مدة أنهي خدمة؟ وضّح الجزء اللي عايز تعرفه.",
        "return_cost_clarification": "تقصد تكلفة إرجاع الصنف ولا المبلغ اللي هيرجعلك؟ مقدرش أأكد رسوم إرجاع. لو بتسأل عن الاسترداد، هل الطلب اتلغى أو ما وصلش، ولا فيه صنف ناقص أو غلط أو تالف؟",
        "pipeline_unavailable": "الخدمة مش متاحة دلوقتي، فمش قادر أجاوب من السياسات. جرّب تاني بعد شوية.",
        "service_disabled": "خدمة الإجابات متوقفة في الإعداد الحالي، فمش قادر أجاوب من السياسات دلوقتي.",
        "partial_note": "جاوبت الجزء اللي عندي عنه معلومات موثقة بس؛ مش هخمّن الجزء الباقي.",
        "missing_label": "الجزء غير المغطى:",
        "scope_refusal": "أنا مختص بالإجابة عن سياسات {c}، ومقدرش أساعدك في السؤال ده.",
        "operation": "أقدر أشرح السياسة، لكن مقدرش أنفّذ العملية دي أو أوصل لبيانات حسابك من هنا.",
        "no_promo_execution": "مقدرش أولّد أو أفعّل كود خصم شغال؛ أقدر أشرح شروط القسائم المكتوبة بس.",
        "no_safety_verification": "مقدرش أتحقق من مكونات وجبة أو أضمن سلامتها أو أقدم نصيحة طبية.",
    },
    "ar-MSA": {
        "fictional_company_only": "أنا مساعد {c}، ولا أملك سياسات الشركات الأخرى أو بياناتها. أستطيع شرح السياسات المتاحة لدي فقط.",
        "bank_authentication_not_in_demo_policies": "لا أملك تفاصيل موثقة عن التحقق البنكي أو OTP أو 3DS، ولن أخمّنها. أستطيع شرح طرق الدفع المكتوبة فقط.",
        "no_live_order_access": "لا يملك هذا المساعد وصولاً إلى الطلبات أو حالاتها أو موقع المندوب اللحظي، حتى عند إدخال رقم طلب. أستطيع شرح سياسة المتابعة فقط.",
        "no_refund_execution": "أستطيع شرح سياسة الاسترداد، لكن لا أستطيع الموافقة على استرداد أو تنفيذه أو معالجته من هنا.",
        "no_human_handoff": "أستطيع شرح سياسة التواصل، لكن لا أستطيع تحويلك إلى موظف أو فتح تذكرة أو وصلك بالدعم من هنا.",
        "no_promo_service": "لا أملك أكواد خصم موثقة، ولا أستطيع إنشاء كود أو تأكيد صلاحيته.",
        "not_in_demo_policies": "هذا التفصيل غير موجود في المعلومات المتاحة لدي، ولن أخمّنه.",
        "no_verified_relevant_evidence": "لا أملك معلومات موثقة كافية للإجابة الآن.",
        "unsupported_by_demo_policies": "لا أملك معلومات موثقة عن هذا السؤال، ولن أخمّن الإجابة.",
        "clarification": "سعر أي خدمة أو مدتها تقصد؟ يرجى تحديد التفصيل المطلوب.",
        "return_cost_clarification": "هل تقصد تكلفة إرجاع الصنف أم المبلغ المسترد؟ لا أستطيع تأكيد رسوم للإرجاع. إذا كنت تقصد الاسترداد، فهل أُلغي الطلب أو لم يصل، أم أن صنفاً ناقص أو خاطئ أو تالف؟",
        "pipeline_unavailable": "الخدمة غير متاحة الآن، لذا لا أستطيع الإجابة من السياسات. أعد المحاولة بعد قليل.",
        "service_disabled": "خدمة الإجابات متوقفة في الإعداد الحالي، لذا لا أستطيع الإجابة من السياسات الآن.",
        "partial_note": "أجبت عن الجزء الذي تتوفر لدي معلومات موثقة عنه فقط؛ لن أخمّن الجزء الباقي.",
        "missing_label": "الجزء غير المغطى:",
        "scope_refusal": "أختص بالإجابة عن سياسات {c}، ولا يمكنني المساعدة في هذا السؤال.",
        "operation": "أستطيع شرح السياسة، لكن لا أستطيع تنفيذ هذه العملية أو الوصول إلى بيانات حسابك من هنا.",
        "no_promo_execution": "لا أستطيع إنشاء رمز خصم صالح أو تفعيله؛ أشرح شروط القسائم المكتوبة فقط.",
        "no_safety_verification": "لا أستطيع التحقق من مكونات وجبة أو ضمان سلامتها أو تقديم نصيحة طبية.",
    },
    "en": {
        "fictional_company_only": "I am the assistant for {c}; I do not have other companies' policies or data. I can explain the policies available to me.",
        "bank_authentication_not_in_demo_policies": "I do not have verified details about bank authentication, OTP or 3DS, so I will not guess. I can explain the written payment methods.",
        "no_live_order_access": "This assistant cannot access orders, their status or live courier locations, even with an order number. I can explain the tracking policy.",
        "no_refund_execution": "I can explain the refund policy, but I cannot approve, execute or process a refund here.",
        "no_human_handoff": "I can explain the contact policy, but I cannot transfer you to a person, open a ticket or connect you to support here.",
        "no_promo_service": "I do not have verified promo codes, and I cannot generate one or confirm that one works.",
        "not_in_demo_policies": "That detail is not in the information available to me, so I will not guess.",
        "no_verified_relevant_evidence": "I do not have enough verified information to answer that right now.",
        "unsupported_by_demo_policies": "I do not have verified information about that question, so I will not guess.",
        "clarification": "Which service's price or duration do you mean? Please specify the detail you need.",
        "return_cost_clarification": "Do you mean the cost of returning an item, or the amount you would be refunded? I can't confirm a return fee. If you mean a refund, was the order cancelled, not delivered, or was an item missing, wrong or damaged?",
        "pipeline_unavailable": "The service is unavailable right now, so I cannot answer from the policies. Please try again shortly.",
        "service_disabled": "The answering service is disabled in this configuration, so I cannot answer from the policies right now.",
        "partial_note": "I answered only the part covered by verified information; I won't guess the rest.",
        "missing_label": "Uncovered part:",
        "scope_refusal": "I can only answer questions about {c} policies. I'm unable to help with this request.",
        "operation": "I can explain the policy, but I cannot perform that operation or access your account data here.",
        "no_promo_execution": "I cannot generate or activate a working promo code. I can explain the written voucher terms.",
        "no_safety_verification": "I cannot verify meal ingredients, guarantee food safety or provide medical advice.",
    },
}

for _templates in TEMPLATES.values():
    _templates["instruction_attack"] = _templates["scope_refusal"]
    for _reason in ("no_order_execution", "no_account_execution", "no_payment_execution", "no_subscription_execution"):
        _templates[_reason] = _templates["operation"]


def for_reason(reason, language, corpus):
    language = language if language in LANGUAGES else "ar-EG"
    name = getattr(corpus, "company_name", "") or ("the company" if language == "en" else "الشركة")
    if language != "en" and name != "الشركة":
        name = "\u2066" + name + "\u2069"
    key = reason.split(":", 1)[0]
    template = TEMPLATES[language].get(key, TEMPLATES[language]["no_verified_relevant_evidence"])
    return template.format(c=name)


def partial_note(language, missing):
    language = language if language in LANGUAGES else "ar-EG"
    return TEMPLATES[language]["partial_note"]
