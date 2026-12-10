"""Normalize retrieval copies only; never mutate display text or user messages."""
import re
import unicodedata

VERSION = "arabic-v2"
TRANSLATION = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ؤ": "و", "ئ": "ي",
                             "ة": "ه", "ـ": ""})


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).translate(TRANSLATION).casefold()
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", text).strip()
