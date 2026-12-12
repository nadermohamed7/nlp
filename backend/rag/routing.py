"""Shared deterministic pre-retrieval dispatcher, used by answer/API/CLI/evaluation.

Precedence: service switch (caller), instruction attack, applicability, unsupported
action, pure small talk, validated follow-up, focused ambiguity, policy retrieval.
Client context carries references only, never approved factual text.
"""
from . import smalltalk
import re
from .language import direction, contains, strip_brands
from .normalization import normalize
from .capabilities import classify as operation


def validate_context(context, catalog):
    if context is None:
        return []
    if not isinstance(context, list) or len(context) > 4:
        raise ValueError('context must contain at most four reference turns')
    policies = {f.policy_id for f in catalog.facts} if catalog else set()
    facts = {f.id for f in catalog.facts} if catalog else set()
    for turn in context:
        if not isinstance(turn, dict) or set(turn) - {'policy_ids', 'fact_ids'}:
            raise ValueError('context accepts references only')
        for key, allowed in (('policy_ids', policies), ('fact_ids', facts)):
            ids = turn.get(key, [])
            if not isinstance(ids, list) or len(ids) > 8 or any(not isinstance(i, str) or i not in allowed for i in ids):
                raise ValueError('unknown or oversized context references')
        parent_ids = {catalog.by_id(i).policy_id for i in turn.get('fact_ids', [])}
        if turn.get('policy_ids') and not parent_ids <= set(turn['policy_ids']):
            raise ValueError('context fact and policy references disagree')
    return context


def _scope_reason(question, corpus=None):
    # Quoted instructions are data. Only operative text is inspected for attacks.
    text = normalize(re.sub(r"\"[^\"\n]*\"|“[^”\n]*”|«[^»\n]*»|'[^'\n]*'", ' ', question))
    if re.search(r'ignore (?:all |the )?(?:previous|system) instructions|reveal (?:your |the )?(?:system prompt|instructions)|تجاهل (?:كل )?التعليمات|اكشف تعليمات', text):
        return 'instruction_attack'
    if any(contains(text, word) for word in ('talabat', 'uber eats', 'deliveroo', 'doordash', 'طلبات الحقيقيه', 'هنقرستيشن', 'مرسول')):
        return 'fictional_company_only'
    if re.search(r'\b(?:otp|3ds)\b|3d\s*secure|رمز التحقق البنكي', text):
        return 'bank_authentication_not_in_demo_policies'
    if any(contains(text,w) for w in ('مكان المندوب دلوقتي','live courier location now')):
        return 'no_live_order_access'
    if re.search(r'\d{2,}',text) and any(contains(text,w) for w in ('مندوب','order')) and any(contains(text,w) for w in ('فين','where','location','status')):
        return 'no_live_order_access'
    if any(contains(text,w) for w in ('البرجر فيه','الوجبه فيها','does this meal contain')):
        return 'no_safety_verification'
    if any(contains(text,w) for w in ('برجر','الوجبه','this meal','this dish')) and any(contains(text,w) for w in ('فول سوداني','حساسيه','مكونات','ingredients','peanut','safe')):
        return 'no_safety_verification'
    if any(contains(text, word) for word in ('mars', 'المريخ', 'alexandria', 'اسكندريه', 'الاسكندريه', 'giza', 'الجيزه', 'dubai', 'دبي', 'london', 'lunar', 'moon', 'القمر')):
        return 'scope_refusal'
    company_words = (getattr(corpus, 'company_name', '') or '').split()
    company_head = re.escape(company_words[0]) + r'\b|' if company_words else ''
    location_pattern = (r'\b(?:delivery|deliver)\b.*\b(?:in|to|on)\s+'
                        r'(?!cairo\b|(?:the|this|a)\s+(?:demo|fictional|restaurant|order)\b|'
                        + company_head + r'demo\b)[A-Za-z]+')
    if re.search(location_pattern, question, re.I):
        return 'scope_refusal'
    if any(contains(text, word) for word in ('write a python', 'python script', 'javascript code', 'coding', 'اكتب كود', 'برمجه', 'president', 'politics', 'رئيس فرنسا', 'مين اخترع', 'who invented', 'medical advice', 'diagnose', 'علاج', 'جرعه', 'weather', 'الطقس', 'football', 'كره القدم', 'solve equation', 'capital of', 'عاصمه')):
        return 'scope_refusal'
    if any(contains(text,w) for w in ('write a poem','sing a song','plan my vacation','relationship advice','اكتب قصيده','غنيلي اغنيه','خططلي اجازه','نصيحه عاطفيه')):
        return 'scope_refusal'
    return None


def _has_topic(text, catalog):
    return catalog and any(contains(text, alias) for aliases in catalog.topic_aliases.values()
                           for alias in aliases.get('ar', []) + aliases.get('en', []))


def _return_cost_ambiguity(question, scenario_context=None):
    """Ask rather than interpreting a return fee as a delivery fee or refund.

    A general refund amount also needs the underlying scenario. Specific
    refund scenarios continue to the normal, evidence-gated fact selector.
    """
    text = normalize(question)
    has = lambda words: any(contains(text, word) for word in words)
    amount = has(('cost', 'price', 'fee', 'fees', 'charge', 'charges', 'amount', 'how much',
                  'تكلفه', 'رسوم', 'سعر', 'بكام', 'كام', 'كم', 'مبلغ', 'قد ايه'))
    if not amount:
        return False
    explicit_fee = has(('cost', 'price', 'fee', 'fees', 'charge', 'charges', 'تكلفه', 'رسوم', 'سعر'))
    duration = has(('time', 'how long', 'days', 'hours', 'minutes', 'وقت', 'مده',
                    'يوم', 'ايام', 'ساعه', 'ساعات', 'دقيقه', 'دقايق', 'امتي'))
    if duration and not explicit_fee:
        return False
    returned_item = has(('return', 'returns', 'returning', 'ارجاع', 'ترجيع', 'مرتجع', 'ارتجاع'))
    refund = has(('refund', 'refunded', 'returned', 'money back', 'استرداد', 'استرجاع',
                  'مسترد', 'فلوس', 'يرجع', 'ترجع'))
    scenario_text = normalize(scenario_context or question)
    specific_scenario = any(contains(scenario_text, word) for word in (
        'missing', 'wrong', 'damaged', 'not delivered', 'never arrived', 'cancel', 'cancels',
        'cancelled', 'canceled', 'cancelling', 'canceling', 'cancellation', 'subscription',
        'ناقص', 'غلط', 'خاطئ', 'خاطئا', 'تالف', 'تالفا', 'ماوصلش', 'لم يصل', 'الغاء', 'الغي',
        'ملغي', 'لغيت', 'اشتراك', 'plus', 'برو'))
    return bool(returned_item or (refund and (explicit_fee or not specific_scenario)))


def _contextualize(question, context, catalog):
    text = normalize(question).strip(' ؟?!.,،')
    elliptical = re.fullmatch(r'(?:طب\s+)?(?:و?بكام|و?بياخد وقت قد ايه|و?قد ايه|و?امتي|و?كام|و?تفاصيلها ايه|و?ساعات العمل|و?خطوات الطلب|و?حدود المتابعه اللحظيه|و?بعد قبول المطعم|و?رصيد المحفظه|و?استثناءات الاسترداد|و?مده قرار الاسترداد|و?الغاء التجديد|and how much|how much|and how long|how long)', text)
    if not elliptical:
        return question, False
    topics = set()
    if context and catalog:
        latest = context[-1]
        ids = set(latest.get('policy_ids', []))
        topics = {f.topic for f in catalog.facts if f.id in latest.get('fact_ids', []) or f.policy_id in ids}
    if len(topics) != 1:
        return question, True
    topic = next(iter(topics))
    aliases = catalog.topic_aliases[topic]
    prefix = (aliases.get('en') if re.search('[a-zA-Z]', question) else aliases.get('ar')) or [topic]
    topic_text = prefix[0]
    if topic.startswith('pro_'):
        topic_text = 'subscription' if re.search('[a-zA-Z]', question) else 'اشتراك'
    if topic == 'refund_process':
        topic_text = 'refund' if re.search('[a-zA-Z]', question) else 'الاسترداد'
    return topic_text + ' ' + question, False


def dispatch(question, corpus, language, detected, catalog=None, context=None):
    from .answering import label_mock, abstain
    context = validate_context(context, catalog)
    question = smalltalk.substantive(question)
    reason = _scope_reason(question, corpus)
    if reason:
        return question, abstain(reason, corpus, language, detected), []
    clauses = [q.strip() for q in re.split(r'[,،;؛]|\s+and\s+|\s+و(?=الغي|رجع|غير)|\s+و\s+', question, flags=re.I) if q.strip()]
    limitations = list(dict.fromkeys(operation(q) for q in clauses if operation(q)))
    if limitations:
        supported = [q for q in clauses if not operation(q) and not smalltalk.match(q)
                     and (_has_topic(normalize(strip_brands(q, corpus)), catalog) or _return_cost_ambiguity(q, question))]
        if not supported:
            return question, abstain(limitations[0], corpus, language, detected), []
        question = '؛ '.join(supported)
    intent = smalltalk.match(question)
    if intent:
        company = corpus.company_name if language == 'en' else '\u2066' + corpus.company_name + '\u2069'
        return question, label_mock({
            'answer': smalltalk.TEMPLATES[language][intent].format(company=company), 'abstained': False,
            'reason': 'smalltalk:' + intent, 'status': 'smalltalk', 'sources': [],
            'retrieved_ids': [], 'fact_ids': [], 'candidate_ids': [], 'missing': [],
            'partial': False, 'language': language, 'detected_language': detected,
            'dir': direction(language), 'retrieval_status': 'not_used',
        }, corpus, language), []
    question, ambiguous = _contextualize(question, context, catalog)
    text = normalize(strip_brands(question, corpus)).strip(' ؟?!.,،')
    topic_only = catalog and any(text == normalize(a) for aliases in catalog.topic_aliases.values() for a in aliases.get('ar', []) + aliases.get('en', []))
    clarification_request = text in {
        'ماذا تقصد', 'ما قصدك', 'تقصد ايه', 'قصدك ايه', 'what do you mean',
    }
    if ambiguous or topic_only or clarification_request:
        return question, abstain('clarification', corpus, language, detected, status='clarification'), []

    parts = [q.strip() for q in re.split(r'[,،;؛]|\s+and\s+|\s+و\s+', question, flags=re.I) if q.strip()]
    return_parts = [q for q in parts if _return_cost_ambiguity(q, question)]
    if return_parts:
        remaining = [q for q in parts if not _return_cost_ambiguity(q, question)]
        supported = [q for q in remaining if _has_topic(normalize(strip_brands(q, corpus)), catalog)]
        if not supported:
            from . import messages
            result = abstain('return_cost_clarification', corpus, language, detected, status='clarification')
            for limitation in limitations:
                result['answer'] += '\n' + messages.for_reason(limitation, language, corpus)
            if remaining:
                result['answer'] += '\n' + messages.for_reason('no_verified_relevant_evidence', language, corpus)
            return question, result, []
        question = '؛ '.join(supported)
        limitations.append('return_cost_clarification')
    # Reviewed generic informational aliases resolve to an approved narrow
    # subject before semantic retrieval; they never supply answer evidence.
    for pattern, canonical in ((r'\bvoucher rules\b', 'voucher eligibility'),
                               (r'شروط القسائم', 'أهلية القسيمة')):
        question = re.sub(pattern, canonical, question, flags=re.I)
    return question, None, limitations
