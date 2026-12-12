"""Reply-language resolution. Applied before retrieval, never to the stored question."""
import re

from .normalization import normalize

LANGUAGES = ("ar-EG", "ar-MSA", "en")
REQUEST_VALUES = ("auto",) + LANGUAGES
ARABIC = re.compile(r"[\u0600-\u06FF]")
LATIN_WORD = re.compile(r"[A-Za-z]+")

# Latin tokens that are ordinary product/technology names in an Arabic question.
PRODUCT_TOKENS = {
    "pro", "plus", "hub", "support", "demo", "visa", "mastercard", "egp",
    "otp", "sms", "app", "id", "cairo", "ai", "ui", "api", "fastapi", "ollama",
}

# Conservative Egyptian markers (normalized forms: alef/ya folded, no diacritics).
EGYPTIAN_MARKERS = (
    "ايه", "ازاي", "فين", "بكام", "امتي", "دلوقتي", "عايز", "عاوز", "مفيش",
    "معلش", "حاجه", "كده", "بتاع", "خلاص", "ينفع", "اقدر", "مش", "لسه",
    "عشان", "زي", "قد ايه", "دقايق", "اوردر", "جوه", "بره", "كمان", "طب",
    "عندك", "عندكم", "علشان", "دلوقت",
)
# Conservative MSA markers. A single shared word is not enough to switch register.
MSA_MARKERS = (
    "هل", "كيف", "متي", "اين", "ما هي", "ما هو", "ما سياسه", "يرجي", "ارغب", "اود",
    "يمكنني", "ذلك", "هذه", "هذا", "التي", "الذي", "بشان", "فيما", "حيث",
    "الي", "مده", "رسوم", "الاسترداد", "سياسه", "المطعم", "الطلب", "خلال",
    "يمكن", "ينبغي", "وفقا", "بالاضافه", "تجديد", "الغاء",
)


def script_counts(text):
    return len(ARABIC.findall(text)), len(LATIN_WORD.findall(text))


def _substantial_latin(text):
    tokens = [token.lower() for token in LATIN_WORD.findall(text)]
    return [token for token in tokens if token not in PRODUCT_TOKENS and len(token) > 1]


def arabic_register(text):
    """Return ar-MSA only when formal markers clearly dominate; otherwise ar-EG."""
    normalized = normalize(text)
    if re.search(r'\b(?:ايه|ازاي|فين|بكام|امتي|عايز|عاوز|اشرحلي|توضحلي|ينفع|بيخدم|بيترد|بيرجع|بترجع|بيشمل|بياخد|اتابع|طب|اقدر|الغي|لغيت|بيوصل|متدفعش|يدي)\b', normalized):
        return 'ar-EG'
    if re.search(r'^(?:ما|كم)\s+(?:هي\s+)?(?:تكلفه|رسوم)\s+(?:ال)?(?:ارجاع|استرداد)\b', normalized):
        return 'ar-MSA'
    if normalized.startswith('كيف حالك'):
        return 'ar-MSA'
    # Shared substrings inside unrelated words are not register evidence:
    # for example هل inside تجاهل must not count as a formal question marker.
    egyptian = sum(bool(contains(normalized, marker)) for marker in EGYPTIAN_MARKERS)
    msa = sum(bool(contains(normalized, marker)) for marker in MSA_MARKERS)
    if msa >= 2 and msa > egyptian:
        return "ar-MSA"
    return "ar-EG"


def detect(question):
    arabic, latin = script_counts(question)
    if arabic == 0 and latin > 0:
        return "en"
    if arabic == 0:
        return "ar-EG"
    # Mixed scripts default to Egyptian Arabic. Latin product names alone never
    # turn an Arabic question into English.
    return arabic_register(question)


def resolve(requested, question):
    """Return (reply_language, detected_language). Explicit preference always wins."""
    detected = detect(question)
    if requested not in REQUEST_VALUES:
        raise ValueError("reply_language must be auto, ar-EG, ar-MSA or en")
    if requested != "auto":
        return requested, detected
    return detected, detected


def direction(language):
    return "ltr" if language == "en" else "rtl"


def split_facets(question):
    """Conservative clause split used only for extra retrieval copies and coverage."""
    pieces = re.split(
        r"[?؟!،;؛\n]+"
        r"|\s+(?:و|أو|and|or)\s+"
        r"|\s+و(?=(?:هل|إيه|ايه|إمتى|امتى|فين|بكام|قد|ينفع|لو|ممكن|كام|أو|او)\b)",
        question,
    )
    facets = []
    for piece in pieces:
        piece = piece.strip()
        if len(piece.split()) >= 2 or len(piece) >= 8:
            facets.append(piece)
    return facets[:6]


def strip_brands(question, corpus):
    """Remove the fictional company phrase so words in the brand cannot dominate
    matching. The product name is kept because 'Plus' is a meaningful alias."""
    text = question
    names = [getattr(corpus, "company_name", "") or ""]
    for name in sorted({name for name in names if name}, key=len, reverse=True):
        text = re.sub(re.escape(name), " ", text, flags=re.IGNORECASE)
    # Bidi isolates can survive around the removed brand.
    return text.replace("\u2066", " ").replace("\u2069", " ")


def contains(text, token):
    """Match a reviewed keyword against normalized text.

    Latin tokens need word boundaries so 'support' does not match 'unsupported'.
    Arabic permits bounded common clitics and possessive suffixes; an arbitrary
    substring (for example طعم inside مطعم) never establishes a facet.
    """
    token = normalize(token)
    if not token:
        return False
    if re.search(r"[a-z]", token):
        return re.search(r"(?<![a-z0-9])" + re.escape(token) + r"(?![a-z0-9])", text) is not None
    prefix = r'(?:و|ف|ب|ل|ك|ال|بال|وال|فال|لل|وبال)?'
    suffix = r'(?:ه|ها|هم|ك|ي|نا|كم)?'
    return re.search(r'(?<![\w])' + prefix + re.escape(token) + suffix + r'(?![\w])', text) is not None
