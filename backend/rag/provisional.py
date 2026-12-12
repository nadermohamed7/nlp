"""Experimental model phrasing with factual fallback; these checks are not semantic proof."""
from collections import Counter
import re
import unicodedata

SYSTEM = (
    'You are Osama (أسامة), a customer-support assistant. Answer the question using only the supplied approved response. '
    'Preserve its facts, numbers, currencies, deadlines, exceptions and capability limits. '
    'Do not offer account actions, support handoff, contact, payments, cancellation or refunds. '
    'Do not add information. Keep the answer concise and natural. '
    'The fictional-demo notice is displayed in a separate chat banner. Return only the answer, without repeating that notice.'
)
SYSTEM_AR = (
    'أنت أسامة، مساعد دعم يشرح السياسات فقط. معك إجابة مرجعية معتمدة. '
    'أجب {register} بجمل قصيرة وواضحة. '
    'التزم بكل المعلومات والأرقام والشروط والاستثناءات الموجودة في الإجابة المرجعية، ولا تضف معلومات. '
    'لو الإجابة المرجعية واضحة، انقلها كما هي من غير إعادة صياغة أو كلمات حشو. '
    'لا تدّع تنفيذ عمليات أو الوصول لحسابات أو تحويل للدعم. '
    'تنبيه الديمو ظاهر في بانر منفصل، فلا تكرره في إجابتك. اكتب الإجابة فقط.'
)
LANGUAGES = {'ar-EG': 'Egyptian Arabic', 'ar-MSA': 'Modern Standard Arabic', 'en': 'English'}
STOP = set('the a an is are to of for in on and or i you your it this that can be with from '
           'دي ده دا هو هي في من على عن او و ال انا انت ايوه نعم تمام اكيد'.split())
CLAIM = re.compile(r"\b(?:i can|i will|i'll|i have|i've|let me)\s+(?:transfer|connect|contact|cancel|update|process|refund|activate|check)\b|(?:يمكنني|اقدر|هقدر|سوف)\s*(?:تحويلك|احولك|اتواصل|الغاء|الغي|ارجع|افحص)|تم\s+(?:الغاء طلبك|رد المبلغ|تحديث حسابك)", re.I)


def normalized(text):
    text = unicodedata.normalize('NFKC', text).casefold()
    text = text.translate(str.maketrans('٠١٢٣٤٥٦٧٨٩أإآى', '0123456789اااي'))
    return re.sub(r'[\u064b-\u065f\u0670\u0640]', '', text)


def tokens(text):
    return [word for word in re.findall(r'\w+', normalized(text)) if word not in STOP]


def rejection(candidate, approved, language):
    if not isinstance(candidate, str) or not candidate.strip() or len(candidate) > 6000:
        return 'empty_or_oversized'
    norm = normalized(candidate)
    source = normalized(approved)
    if re.search(r'EGP|Egyptian pounds?|جنيه|جنيها', approved, re.I) and re.search(r'\$|\bUSD\b|\bdollars?\b|دولار', candidate, re.I):
        return 'currency_changed'
    number_pattern = r'\d+(?:[.,:]\d+)*'
    if set(re.findall(number_pattern, norm)) != set(re.findall(number_pattern, source)):
        return 'numbers_changed_or_omitted'
    for match in CLAIM.finditer(norm):
        prefix = norm[max(0, match.start()-12):match.start()]
        if not re.search(r'(?:لا|لن|مش|ما)\s*$', prefix):
            return 'unsupported_action_or_handoff'
    arabic = bool(re.search(r'[\u0621-\u064a]', candidate))
    if language == 'en' and arabic or language != 'en' and not arabic:
        return 'wrong_language'
    predicted, expected = Counter(tokens(candidate)), Counter(tokens(approved))
    overlap = sum((predicted & expected).values())
    precision = overlap / max(1, sum(predicted.values()))
    recall = overlap / max(1, sum(expected.values()))
    if precision < .65 or recall < .65:
        return 'low_evidence_overlap'
    # Missing a negative restriction is especially risky in financial policies.
    negatives = r'\b(?:not|no|never|cannot|لا|لن|مش|مفيش|بدون)\b|can.t|مقدرش|مايقدرش'
    if re.search(negatives, source) and not re.search(negatives, norm):
        return 'missing_restriction'
    return None


def rewrite(question, result, client, model):
    if result.get('status') != 'answered' or result.get('abstained'):
        return result, 'not_attempted'
    language = result['language']
    approved = result['answer']
    if language in {'ar-EG', 'ar-MSA'}:
        register = 'بالمصري الطبيعي' if language == 'ar-EG' else 'بالعربية الفصحى'
        messages = [{'role': 'system', 'content': SYSTEM_AR.format(register=register)},
                    {'role': 'user', 'content': 'السؤال: ' + question + '\n\nالإجابة المرجعية المعتمدة:\n' + approved}]
    else:
        messages = [{'role': 'system', 'content': SYSTEM + '\nReply language: ' + LANGUAGES[language] + '.'},
                    {'role': 'user', 'content': 'APPROVED RESPONSE:\n' + approved + '\n\nQUESTION:\n' + question}]
    try:
        candidate = client.chat(messages, model)
        reason = rejection(candidate, approved, language)
    except (RuntimeError, ValueError, OSError) as exc:
        reason = 'model_unavailable_' + type(exc).__name__
        candidate = None
    updated = dict(result)
    if reason:
        updated['reason'] = 'provisional_fallback:' + reason
        return updated, reason
    updated.update(answer=candidate.strip(), reason='provisional_model_answer')
    return updated, 'accepted'
