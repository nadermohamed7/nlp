"""Customer-facing projection of approved facts, without changing the corpus.

Only exact, reviewed phrases are replaced. Policy amounts, conditions and
capability limitations remain intact; a changed phrase or an unreviewed demo
label fails closed instead of silently displaying stale or misleading text.
The original fact, source, hashes and provenance metadata are never modified.
"""
import hashlib
import json
import re
from pathlib import Path

# Explicitly reviewed projections of expanded-policy facts. Hash each original
# rendering so a future policy edit cannot silently reuse an outdated projection.
_EXPANDED_PRESENTATION = json.loads(Path(__file__).with_name('expanded_presentation.json').read_text(encoding='utf-8'))


class PresentationError(ValueError):
    pass


# (source phrase, displayed phrase). Each source phrase must occur exactly once.
_REWRITES = {
    'fact-support-channel': {
        'ar-EG': [('في ديمو ', 'في '), ('تقدر توصل للدعم من المسار الوهمي', 'السياسة بتذكر مسار الدعم'),
                  ('أو من البريد الوهمي', 'والبريد')],
        'ar-MSA': [('في العرض التجريبي لشركة ', 'في شركة '),
                   ('يمكن التواصل مع الدعم عبر المسار الوهمي', 'تذكر السياسة مسار الدعم'),
                   ('أو البريد الوهمي', 'والبريد')],
        'en': [('In the ', 'The '), (' demo, support is described at the placeholder path ', ' policy lists the support path '),
               (' or at the placeholder email ', ' and the email ')],
    },
    'fact-order-scope': {
        'ar-EG': [('الخدمة في ديمو ', 'حسب السياسة، الخدمة في ')],
        'ar-MSA': [('الخدمة في عرض ', 'حسب السياسة، الخدمة في '), (' التجريبي داخل', ' داخل')],
        'en': [(' demo serves', ' policy covers')],
    },
    'fact-order-steps': {
        'ar-EG': [('رقم أوردر تجريبي', 'رقم أوردر')],
        'ar-MSA': [('رقم طلب تجريبياً', 'رقم طلب')],
        'en': [('a demo order number', 'an order number')],
    },
    'fact-tracking-path': {
        'ar-EG': [('المتابعة المكتوبة في الديمو من', 'المتابعة حسب السياسة من')],
        'ar-MSA': [('المتابعة المكتوبة في العرض التجريبي من', 'المتابعة حسب السياسة من')],
        'en': [('In the demo, tracking is described', 'The policy describes tracking')],
    },
    'fact-delivery-late': {
        'ar-EG': [('الدعم التجريبي', 'الدعم')],
        'ar-MSA': [('الدعم التجريبي', 'الدعم')],
        'en': [('the demo support channel', 'support')],
    },
    'fact-delivery-pro-free': {
        'ar-EG': [('\u2069 ديمو', '\u2069')],
        'ar-MSA': [(' (نسخة تجريبية)', '')],
        'en': [(' (demo)', '')],
    },
    'fact-cancel-before': {
        'ar-EG': [('تقدر تلغي الأوردر من', 'حسب السياسة، إلغاء الأوردر موصوف في مسار'),
                  ('قبل موافقة المطعم بدون رسوم.', 'ومسموح قبل موافقة المطعم بدون رسوم.')],
        'ar-MSA': [('يمكن إلغاء الطلب من', 'تصف السياسة مسار إلغاء الطلب'),
                   ('قبل موافقة المطعم بدون رسوم.', 'وتسمح بالإلغاء قبل موافقة المطعم بدون رسوم.')],
        'en': [('You can cancel the order from', 'The policy describes the cancellation path'),
               ('before the restaurant accepts, with no fees.', 'and permits cancellation before the restaurant accepts, with no fees.')],
    },
    'fact-payment-methods': {
        'ar-EG': [('الديمو بيقبل الدفع', 'السياسة بتذكر الدفع')],
        'ar-MSA': [('يقبل العرض التجريبي الدفع', 'تذكر السياسة الدفع')],
        'en': [('The demo accepts', 'The payment policy lists')],
    },
    'fact-payment-wallet': {
        'ar-EG': [('المحفظة التجريبية', 'المحفظة')],
        'ar-MSA': [('المحفظة التجريبية', 'المحفظة')],
        'en': [('demo wallet', 'wallet')],
    },
    'fact-payment-pro-card': {
        'ar-EG': [('\u2069 ديمو', '\u2069')],
        'ar-MSA': [(' (نسخة تجريبية)', '')],
        'en': [(' (demo)', '')],
    },
    'fact-payment-demo': {
        'ar-EG': [('كل دي اختيارات وهمية، ومفيش', 'مفيش')],
        'ar-MSA': [('كل هذه الخيارات وهمية، ولا توجد', 'لا توجد')],
        'en': [('These are fictional choices; no payment gateway', 'No payment gateway')],
    },
    'fact-refund-steps': {
        'ar-EG': [('لطلب استرداد وهمي في الديمو، افتح', 'سياسة الاسترداد بتذكر المسار'),
                  ('واكتب رقم الأوردر والسبب والصنف المتأثر.', 'مع ذكر رقم الأوردر والسبب والصنف المتأثر.')],
        'ar-MSA': [('لطلب استرداد وهمي في العرض التجريبي، افتح', 'تذكر سياسة الاسترداد المسار'),
                   ('واكتب رقم الطلب والسبب والصنف المتأثر.', 'مع ذكر رقم الطلب والسبب والصنف المتأثر.')],
        'en': [('To request a demo refund, open', 'The refund policy describes the path'),
               ('and write the order number, reason and affected item.', 'with the order number, reason and affected item.')],
    },
    'fact-refund-timing': {
        'ar-EG': [('المحفظة التجريبية', 'المحفظة')],
        'ar-MSA': [('المحفظة التجريبية', 'المحفظة')],
        'en': [('demo wallet', 'wallet')],
    },
    'fact-pro-price': {
        'ar-EG': [('\u2069 ديمو اشتراك وهمي', '\u2069 اشتراك')],
        'ar-MSA': [('\u2069 (نسخة تجريبية) اشتراك وهمي', '\u2069 اشتراك')],
        'en': [(' (demo)\u2069 is a fictional subscription', '\u2069 is a subscription')],
    },
    'fact-pro-cancel-refund': {
        'ar-EG': [('وصف لسياسة الديمو', 'وصف للسياسة')],
        'ar-MSA': [('وصف لسياسة العرض التجريبي', 'وصف للسياسة')],
        'en': [('describes demo policy', 'describes the policy')],
    },
}

# The original renewal path includes a demo-only product label. Rather than
# inventing a different UI path, present the rule without that path. This
# paraphrase is bound to the complete approved renderings' digest.
_PRO_CANCEL_SHA256 = 'edd878fdb0021ebf1b1cd8789089308af7fc9ef032ed8b4d80a5072d3248df17'
_PRO_CANCEL = {
    'ar-EG': 'السياسة بتسمح بإلغاء تجديد الاشتراك في أي وقت قبل الخصم القادم. الإلغاء بيوقف الخصم القادم فقط، والمزايا بتفضل لحد نهاية فترة الـ30 يوم المدفوعة. المساعد ما يقدرش يلغي الاشتراك، ومفيش شاشة اشتراك منفذة هنا.',
    'ar-MSA': 'تسمح السياسة بإلغاء تجديد الاشتراك في أي وقت قبل الخصم القادم. يوقف الإلغاء الخصم القادم فقط، وتبقى المزايا حتى انتهاء فترة الثلاثين يوماً المدفوعة. لا يستطيع المساعد إلغاء الاشتراك، ولا توجد شاشة اشتراك منفذة هنا.',
    'en': 'The policy allows renewal to be cancelled at any time before the next charge. Cancellation stops only the next charge, and benefits continue until the paid 30-day period ends. The assistant cannot cancel subscriptions, and no subscription screen is implemented here.',
}

# These limitations are true of the running assistant, and prevent policy
# descriptions from implying that an unconnected operation can be performed.
_LIMITATIONS = {
    'fact-support-hours': {
        'ar-EG': 'لكن مفيش محادثة دعم متصلة في النسخة الحالية.',
        'ar-MSA': 'لكن لا توجد محادثة دعم متصلة في النسخة الحالية.',
        'en': 'However, no support chat is connected in this version.',
    },
    'fact-tracking-path': {
        'ar-EG': 'المساعد ده معندوش وصول لحالة الأوردر أو مكان المندوب.',
        'ar-MSA': 'لا يملك هذا المساعد وصولاً إلى حالة الطلب أو موقع المندوب.',
        'en': 'This assistant cannot access an order status or courier location.',
    },
    'fact-delivery-late': {
        'ar-EG': 'لكن مفيش محادثة دعم متصلة في النسخة الحالية، والمساعد ما يقدرش يوصلك بالدعم.',
        'ar-MSA': 'لكن لا توجد محادثة دعم متصلة في النسخة الحالية، ولا يستطيع المساعد وصلك بالدعم.',
        'en': 'However, no support chat is connected in this version, and the assistant cannot connect you to support.',
    },
    'fact-cancel-before': {
        'ar-EG': 'المساعد ده ما يقدرش ينفّذ إلغاء الطلب.',
        'ar-MSA': 'لا يستطيع هذا المساعد تنفيذ إلغاء الطلب.',
        'en': 'This assistant cannot cancel an order.',
    },
    'fact-payment-methods': {
        'ar-EG': 'لكن مفيش بوابة دفع متصلة في النسخة الحالية.',
        'ar-MSA': 'لكن لا توجد بوابة دفع متصلة في النسخة الحالية.',
        'en': 'However, no payment gateway is connected in this version.',
    },
    'fact-payment-wallet': {
        'ar-EG': 'المساعد ما يقدرش يشوف الرصيد أو ينفّذ استرداد.',
        'ar-MSA': 'لا يستطيع المساعد الاطلاع على الرصيد أو تنفيذ استرداد.',
        'en': 'The assistant cannot view the balance or process a refund.',
    },
    'fact-payment-pro-card': {
        'ar-EG': 'المساعد ما يقدرش يفعّل اشتراك أو يعالج دفعة.',
        'ar-MSA': 'لا يستطيع المساعد تفعيل اشتراك أو معالجة دفعة.',
        'en': 'The assistant cannot activate a subscription or process a payment.',
    },
    'fact-refund-steps': {
        'ar-EG': 'مفيش محادثة دعم متصلة هنا، والمساعد ما يقدرش يعالج طلب الاسترداد.',
        'ar-MSA': 'لا توجد محادثة دعم متصلة هنا، ولا يستطيع المساعد معالجة طلب الاسترداد.',
        'en': 'No support chat is connected here, and the assistant cannot process a refund request.',
    },
    'fact-refund-decision': {
        'ar-EG': 'المساعد ده ما يقدرش يستقبل بلاغ أو يقرر استرداد.',
        'ar-MSA': 'لا يستطيع هذا المساعد استقبال بلاغ أو تقرير استرداد.',
        'en': 'This assistant cannot receive a report or decide a refund.',
    },
    'fact-refund-timing': {
        'ar-EG': 'المساعد ما يقدرش يعالج استرداد أو يشوف حالته.',
        'ar-MSA': 'لا يستطيع المساعد معالجة استرداد أو الاطلاع على حالته.',
        'en': 'The assistant cannot process a refund or view its status.',
    },
    'fact-pro-price': {
        'ar-EG': 'المساعد ما يقدرش يفعّل اشتراك أو يعالج دفعة.',
        'ar-MSA': 'لا يستطيع المساعد تفعيل اشتراك أو معالجة دفعة.',
        'en': 'The assistant cannot activate a subscription or process a payment.',
    },
}

# Free-trial language is a substantive policy condition, not a demo label.
_UNREVIEWED_LABEL = re.compile(
    r'\b(?:demo|fictional|mock)\b|ديمو|خيال[ىي]?|وهمي|العرض التجريبي|عرض تجريبي|نسخة تجريبية|التجريبية|تجريبياً',
    re.IGNORECASE,
)


def render_fact(fact, language):
    text = fact.render(language)
    if not isinstance(text, str) or not text.strip():
        raise PresentationError('Missing approved fact rendering')
    projection = _EXPANDED_PRESENTATION.get(fact.id, {}).get(language)
    if projection:
        if hashlib.sha256(text.encode('utf-8')).hexdigest() != projection['source_sha256']:
            raise PresentationError('Expanded rendering changed and needs presentation review')
        text = projection['text']
    if fact.id == 'fact-pro-cancel':
        raw = json.dumps(fact.renderings, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')
        if hashlib.sha256(raw).hexdigest() != _PRO_CANCEL_SHA256:
            raise PresentationError('Renewal rendering changed and needs presentation review')
        text = _PRO_CANCEL[language]
    else:
        for old, new in _REWRITES.get(fact.id, {}).get(language, ()):
            if text.count(old) != 1:
                raise PresentationError(f'Presentation phrase changed for {fact.id}')
            text = text.replace(old, new, 1)
        limitation = _LIMITATIONS.get(fact.id, {}).get(language)
        if limitation:
            text += ' ' + limitation
    if _UNREVIEWED_LABEL.search(text):
        raise PresentationError(f'Unreviewed presentation for {fact.id}')
    return text
