"""Localized deterministic wording for refusals, clarifications and partial answers.

No model is involved here. Every string is reviewed source text for the fictional
demo and is selected only by language and a fixed reason code.
"""

LANGUAGES = ("ar-EG", "ar-MSA", "en")


def _c(corpus):
    # Isolate the Latin brand name so it renders safely inside Arabic sentences.
    name = getattr(corpus, "company_name", "") or "devX support hub"
    return "\u2066" + name + "\u2069", name


TEMPLATES = {
    "ar-EG": {
        "fictional_company_only": "أنا كريم، مساعد ديمو {c} الخيالي. مفيش عندي سياسات أي شركة حقيقية أو بياناتها، ومفيش تنفيذ مالي أو خدمة دعم فعلية. أقدر أشرح سياسات الديمو المكتوبة بس.",
        "bank_authentication_not_in_demo_policies": "التحقق البنكي وOTP و3DS مش جزء من سياسات الديمو، ومش هخمّن تفاصيلها. أقدر أشرح طرق الدفع المكتوبة في الديمو فقط.",
        "no_live_order_access": "أنا مساعد سياسات ديمو، ومعنديش وصول لطلبات حقيقية أو حالات أوردرات أو مكان مندوب لحظي، حتى لو اديته رقم أوردر. أقدر أشرح سياسة المتابعة المكتوبة فقط.",
        "no_refund_execution": "أقدر أشرح سياسة الاسترداد المكتوبة، لكن مفيش تنفيذ أو موافقة أو معالجة استرداد فعلية هنا. مفيش فلوس بتتحرك في الديمو.",
        "no_human_handoff": "أقدر أشرح اللي سياسة الديمو بتقوله عن التواصل، لكن مفيش تحويل لموظف بشري أو فتح تذكرة أو توصيل بدعم حقيقي.",
        "no_promo_service": "سياسات الديمو مفيهاش أكواد خصم موثقة، ومعنديش قدرة على توليد كود أو تأكيد إن كود شغال.",
        "not_in_demo_policies": "التفصيل ده مش موجود في سياسات الديمو المعتمدة، فمش هخمّن أو أفتي.",
        "no_verified_relevant_evidence": "معنديش معلومة موثقة كفاية في سياسات الديمو أقدر أجاوبك بيها دلوقتي.",
        "unsupported_by_demo_policies": "السؤال ده خارج سياسات الديمو المعتمدة، فمش هجاوب بمعلومة من برّه.",
        "clarification": "أقدر أساعد في سياسات الديمو المكتوبة. تقصد أنهي جزء: الدعم، الطلب، التوصيل، المتابعة، الإلغاء، الدفع، الاسترداد، ولا اشتراك {pro}؟",
        "pipeline_unavailable": "الخدمة المحلية مش متاحة دلوقتي، فمش قادر أجاوب من سياسات الديمو. اتأكد إن FastAPI وOllama شغالين محلياً وجرّب تاني.",
        "service_disabled": "خدمة الإجابات الحتمية متوقفة بالكامل في الإعداد الحالي، فمش قادر أجاوب من سياسات الديمو. ده اختيار إعداد مقصود، مش معناها إن في معلومة مخترعة.",
        "partial_note": "جاوبت الجزء المتاح من سياسات الديمو المعتمدة فقط. الجزء الباقي مش موجود في السياسات، فمش هخمّنه.",
        "missing_label": "الجزء غير المغطى:",
    },
    "ar-MSA": {
        "fictional_company_only": "أنا كريم، مساعد العرض التجريبي لشركة {c} الخيالية. لا أملك سياسات أي شركة حقيقية أو بياناتها، ولا يوجد تنفيذ مالي أو خدمة دعم فعلية. أشرح سياسات العرض التجريبي المكتوبة فقط.",
        "bank_authentication_not_in_demo_policies": "التحقق البنكي وOTP و3DS ليس جزءاً من سياسات العرض التجريبي، ولن أخمّن تفاصيله. أستطيع شرح طرق الدفع المكتوبة في العرض فقط.",
        "no_live_order_access": "أنا مساعد سياسات للعرض التجريبي، ولا أملك وصولاً إلى طلبات حقيقية أو حالات طلبات أو موقع مندوب لحظي، حتى عند إدخال رقم طلب. أستطيع شرح سياسة المتابعة المكتوبة فقط.",
        "no_refund_execution": "أستطيع شرح سياسة الاسترداد المكتوبة، لكن لا يوجد تنفيذ أو موافقة أو معالجة استرداد فعلية هنا. لا تتحرك أي أموال في العرض التجريبي.",
        "no_human_handoff": "أستطيع شرح ما تقوله سياسة العرض التجريبي عن التواصل، لكن لا يوجد تحويل إلى موظف بشري أو فتح تذكرة أو وصل بدعم حقيقي.",
        "no_promo_service": "سياسات العرض التجريبي لا تتضمن أكواد خصم موثقة، ولا أستطيع توليد كود أو تأكيد صلاحية كود.",
        "not_in_demo_policies": "هذا التفصيل غير موجود في سياسات العرض التجريبي المعتمدة، ولن أخمّن أو أفتي.",
        "no_verified_relevant_evidence": "لا أملك معلومات موثقة كافية في سياسات العرض التجريبي للإجابة الآن.",
        "unsupported_by_demo_policies": "هذا السؤال خارج سياسات العرض التجريبي المعتمدة، ولن أجيب بمعلومة من خارجها.",
        "clarification": "أستطيع المساعدة في سياسات العرض التجريبي المكتوبة. أي جزء تقصد: الدعم، الطلب، التوصيل، المتابعة، الإلغاء، الدفع، الاسترداد، أم اشتراك {pro}؟",
        "pipeline_unavailable": "الخدمة المحلية غير متاحة الآن، لذا لا أستطيع الإجابة من سياسات العرض التجريبي. تأكد من تشغيل FastAPI وOllama محلياً ثم أعد المحاولة.",
        "service_disabled": "خدمة الإجابات الحتمية متوقفة بالكامل في الإعداد الحالي، لذا لا أستطيع الإجابة من سياسات العرض التجريبي. هذا اختيار إعداد مقصود وليس اختراعاً لمعلومة.",
        "partial_note": "أجبت عن الجزء المتاح من سياسات العرض التجريبي المعتمدة فقط. الجزء الباقي غير موجود في السياسات، ولن أخمّنه.",
        "missing_label": "الجزء غير المغطى:",
    },
    "en": {
        "fictional_company_only": "I am Kareem, the assistant for the fictional {c} demo. I do not have any real company's policies or data, and no payments or support service are real. I only explain the written demo policies.",
        "bank_authentication_not_in_demo_policies": "Bank authentication, OTP and 3DS are not part of the demo policies, so I will not guess their details. I can only explain the payment methods written in the demo.",
        "no_live_order_access": "I am a policy demo assistant. I have no access to real orders, order states or live courier locations, even when an order number is provided. I can explain the written tracking policy only.",
        "no_refund_execution": "I can explain the written refund policy, but I cannot execute, approve or process a refund. No money moves in this demo.",
        "no_human_handoff": "I can explain what the demo policy says about contact, but I cannot transfer you to a human, open a ticket or connect you to real support.",
        "no_promo_service": "The demo policies contain no verified promo codes, and I cannot generate a code or confirm that a code works.",
        "not_in_demo_policies": "That detail is not in the approved demo policies, so I will not guess.",
        "no_verified_relevant_evidence": "I do not have enough approved information in the demo policies to answer that right now.",
        "unsupported_by_demo_policies": "That question falls outside the approved demo policies, so I will not answer from outside them.",
        "clarification": "I can help with the written demo policies. Which part do you mean: support, ordering, delivery, tracking, cancellation, payment, refunds, or the {pro} subscription?",
        "pipeline_unavailable": "The local service is unavailable right now, so I cannot answer from the demo policies. Make sure FastAPI and Ollama are running locally and try again.",
        "service_disabled": "The deterministic answering service is fully disabled in this configuration, so I cannot answer from the demo policies. This is a deliberate setting and does not mean any fact was invented.",
        "partial_note": "I answered only the part covered by the approved demo policies. The remaining part is not in the policies, so I will not guess it.",
        "missing_label": "Uncovered part:",
    },
}


def _pro(corpus, language):
    if language == "en":
        return getattr(corpus, "pro_name_en", None) or "devX Plus (demo)"
    if language == "ar-MSA":
        return "\u2066devX Plus\u2069 (نسخة تجريبية)"
    return "\u2066devX Plus\u2069 ديمو"


def for_reason(reason, language, corpus):
    language = language if language in LANGUAGES else "ar-EG"
    company, plain = _c(corpus)
    key = reason.split(":", 1)[0]
    if key not in TEMPLATES[language]:
        key = "no_verified_relevant_evidence"
    template = TEMPLATES[language][key]
    return template.format(c=company if language != "en" else plain, pro=_pro(corpus, language))


def partial_note(language, missing):
    language = language if language in LANGUAGES else "ar-EG"
    return TEMPLATES[language]["partial_note"]

# Approved shared scope and operational templates. No user text is interpolated.
_FIXED = {
 'ar-EG': {
  'scope_refusal': 'أنا مختص بالإجابة عن سياسات devX support hub التجريبية، ومقدرش أساعدك في السؤال ده.',
  'clarification': 'تقصد سعر أو مدة أنهي خدمة في الديمو؟ وضّح الجزء اللي عايز تعرفه.',
  'operation': 'أقدر أشرح السياسة المكتوبة، لكن مقدرش أنفذ العملية دي أو أوصل لبيانات حقيقية في الديمو.',
  'no_promo_execution': 'مقدرش أولّد أو أفعّل كود خصم شغال؛ أقدر أشرح شروط القسائم الخيالية المكتوبة بس.',
  'no_safety_verification': 'مقدرش أتحقق من مكونات وجبة فعلية أو أضمن سلامتها أو أقدم نصيحة طبية.'},
 'ar-MSA': {
  'scope_refusal': 'أختص بالإجابة عن السياسات التجريبية لشركة devX support hub، ولا يمكنني المساعدة في هذا السؤال.',
  'clarification': 'سعر أي خدمة أو مدتها تقصد في العرض التجريبي؟ يرجى تحديد التفصيل المطلوب.',
  'operation': 'أستطيع شرح السياسة المكتوبة، ولا أستطيع تنفيذ هذه العملية أو الوصول إلى بيانات حقيقية في العرض التجريبي.',
  'no_promo_execution': 'لا أستطيع إنشاء رمز خصم صالح أو تفعيله؛ أشرح شروط القسائم الخيالية المكتوبة فقط.',
  'no_safety_verification': 'لا أستطيع التحقق من مكونات وجبة فعلية أو ضمان سلامتها أو تقديم نصيحة طبية.'},
 'en': {
  'scope_refusal': 'I can only answer questions about the fictional devX support hub policies. I’m unable to help with this request.',
  'clarification': 'Which demo service’s price or duration do you mean? Please specify the detail you need.',
  'operation': 'I can explain the written policy, but I cannot perform that operation or access real data in this demo.',
  'no_promo_execution': 'I cannot generate or activate a working promo code. I can explain the written fictional voucher terms only.',
  'no_safety_verification': 'I cannot verify actual meal ingredients, guarantee food safety or provide medical advice.'}
}
for _language, _templates in _FIXED.items():
 TEMPLATES[_language].update(_templates)
 TEMPLATES[_language]['instruction_attack'] = _templates['scope_refusal']
 for _reason in ('no_order_execution', 'no_account_execution', 'no_payment_execution', 'no_subscription_execution'):
  TEMPLATES[_language][_reason] = _templates['operation']
