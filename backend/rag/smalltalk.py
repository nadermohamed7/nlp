"""Conservative whole-message conversational matching; no model or index access."""
import json
from pathlib import Path
import re

from .normalization import normalize

TEMPLATES = json.loads((Path(__file__).parents[1] / 'data/smalltalk.json').read_text(encoding='utf-8'))
PHRASES = {
    'greeting': ('اهلا', 'اهلا بيك', 'اهلا وسهلا', 'هلا', 'السلام عليكم', 'صباح الخير', 'صباح الفل', 'مساء الخير', 'hello', 'hi', 'hey', 'helo', 'مرحبا'),
    'thanks': ('شكرا', 'شكرا ليك', 'متشكر', 'تسلم', 'تسلمي', 'thanks', 'thank you', 'thank u', 'thx'),
    'goodbye': ('مع السلامه', 'الي اللقاء', 'سلام', 'باي', 'bye', 'goodbye', 'see you'),
    'wellbeing': ('عامل ايه', 'ازيك', 'ازيكك', 'اخبارك ايه', 'كيف حالك', 'how are you', 'how are u', 'how r u'),
    'identity': ('مين انت', 'انت مين', 'من انت', 'who are you', 'what is your name', 'اسمك ايه', 'ما اسمك'),
    'capabilities': ('بتعمل ايه', 'بتعرف تعمل ايه', 'تقدر تساعدني في ايه', 'ما هي قدراتك', 'ماذا تستطيع ان تفعل', 'what can you do', 'how can you help'),
}


def clean(text):
    text = re.sub(r'[^\w\s]', ' ', normalize(text))
    text = re.sub(r'(.)\1{2,}', r'\1', text)
    text = re.sub(r'\b(?:يا\s+)?(?:اسامه|باشا|osama|usama|كريم|kareem|karim)\b', ' ', text)
    return ' '.join(text.split())


def match(text):
    normalized = clean(text)
    for intent, phrases in PHRASES.items():
        if normalized in phrases:
            return intent
    # Common bilingual greetings, still bounded to complete greeting tokens.
    if normalized and all(word in {'hi', 'hello', 'hey', 'اهلا', 'مرحبا'} for word in normalized.split()):
        return 'greeting'
    return None


def substantive(text):
    """Remove a leading conversational clause only; preserve the entire request."""
    pieces = re.split(r'[,،;؛!?؟]+', text, maxsplit=1)
    if len(pieces) == 2 and match(pieces[0]) and pieces[1].strip():
        return pieces[1].strip()
    return text
