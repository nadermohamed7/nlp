"""Fail closed: an excerpt, a placeholder, or a status alone is not approval."""
from dataclasses import dataclass, asdict, field
from datetime import date
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit

NOTICE_LANGUAGES = ("ar-EG", "ar-MSA", "en")
OLD_BRAND_TOKENS = ("لقمة", "loqma", "talabat")
FICTIONAL_ARABIC_MARKERS = ("خيال",)
FICTIONAL_ARABIC_NEGATIONS = ("مش شركة حقيقية", "ليست شركة حقيقية")
FICTIONAL_ENGLISH_MARKERS = ("fictional", "not a real company")


def approved_source_path(document_ref):
    """Versioned local authority only; reject traversal, absolute paths and symlinks."""
    root = Path(__file__).resolve().parents[2]
    if not isinstance(document_ref, str):
        raise ValueError('Missing source document reference')
    path = (root / document_ref).resolve()
    original = (root / 'backend/data/demo_company.json').resolve()
    releases = (root / 'backend/data/releases').resolve()
    if path == original or (path.is_relative_to(releases) and path.name == 'demo_company.json'):
        return path
    raise ValueError('Unknown approved source document')


def valid_date(value):
    try:
        return isinstance(value, str) and date.fromisoformat(value) <= date.today()
    except ValueError:
        return False


@dataclass(frozen=True)
class Passage:
    id: str
    topic: str
    title: str
    text: str
    source: dict
    last_reviewed: str
    mock: bool = False


@dataclass
class Corpus:
    passages: list[Passage]
    excluded: list[dict]
    is_mock: bool = False
    company_name: str = ""
    disclaimer: str = ""
    localization: dict = field(default_factory=dict)
    facts: list[dict] = field(default_factory=list)
    topic_aliases: dict = field(default_factory=dict)

    @property
    def fingerprint(self):
        content = json.dumps([asdict(p) for p in sorted(self.passages, key=lambda p: p.id)] +
                             ([{"company_name": self.company_name, "disclaimer": self.disclaimer,
                                "localization": self.localization, "facts": self.facts,
                                "topic_aliases": self.topic_aliases}] if self.is_mock else []),
                             ensure_ascii=False, sort_keys=True)
        return hashlib.sha256(content.encode("utf-8")).hexdigest()

    @property
    def notices(self):
        return self.localization.get("notices", {}) if isinstance(self.localization, dict) else {}

    def notice(self, language):
        return self.notices.get(language) or self.disclaimer


def _arabic_markers_ok(text):
    return (all(marker in text for marker in FICTIONAL_ARABIC_MARKERS)
            and any(negation in text for negation in FICTIONAL_ARABIC_NEGATIONS))


def validate_fictional_notice(data):
    """Explicit fictional-demo semantics, independent of any real third-party brand."""
    notice = data.get("disclaimer")
    if not isinstance(notice, str) or not notice.strip():
        return False
    company = data.get("company_name")
    if not isinstance(company, str) or not company.strip() or company not in notice:
        return False
    return _arabic_markers_ok(notice)


def validate_notices(localization, company_name):
    if not isinstance(localization, dict):
        return False
    notices = localization.get("notices")
    if not isinstance(notices, dict):
        return False
    for language in NOTICE_LANGUAGES:
        notice = notices.get(language)
        if not isinstance(notice, str) or company_name not in notice:
            return False
        if language == "en":
            if not all(marker in notice.casefold() for marker in FICTIONAL_ENGLISH_MARKERS):
                return False
        elif not _arabic_markers_ok(notice):
            return False
    return True


def _contains_old_brand(value):
    text = json.dumps(value, ensure_ascii=False).lower()
    return any(token in text for token in OLD_BRAND_TOKENS)


def load_corpus(path: Path) -> Corpus:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if data.get("market") != "EG" or data.get("language") != "ar-EG":
        raise ValueError("Expected an EG/ar-EG knowledge base")
    if not isinstance(data.get("entries"), list):
        raise ValueError("KB entries must be a list")
    is_mock = data.get("data_kind") == "fictional_demo"
    if is_mock and (data.get("mock") is not True or data.get("status") != "approved_for_demo"
                    or not isinstance(data.get("company_name"), str) or not data["company_name"].strip()
                    or not validate_fictional_notice(data)
                    or not validate_notices(data.get("localization"), data["company_name"])
                    or not isinstance(data.get("facts"), list) or not data["facts"]
                    or not isinstance(data.get("topic_aliases"), dict) or not data["topic_aliases"]):
        raise ValueError("Demo corpus must declare its fictional company, status and localized disclaimers")
    if is_mock and _contains_old_brand({"facts": data.get("facts"), "localization": data.get("localization")}):
        raise ValueError("Demo corpus still references a previous brand")
    approved, excluded, seen = [], [], set()
    for row in data["entries"]:
        if not isinstance(row, dict):
            raise ValueError("KB entry must be an object")
        identifier = row.get("id")
        if not isinstance(identifier, str) or not identifier.strip() or identifier in seen:
            raise ValueError("Missing or duplicate KB id")
        seen.add(identifier)
        reason = None
        if is_mock:
            reason = validate_mock_record(row, data["company_name"])
        elif row.get("mock") or row.get("status") == "approved_for_demo":
            reason = "demo_record_outside_demo_corpus"
        elif row.get("status") != "reviewed_approved":
            reason = "not_reviewed_approved"
        elif any(not isinstance(row.get(k), str) or not row[k].strip()
                 for k in ("topic", "title", "text")):
            reason = "missing_content"
        elif "placeholder" in row["title"].lower():
            reason = "placeholder_title"
        elif not valid_date(row.get("last_reviewed")):
            reason = "missing_or_invalid_review_date"
        else:
            source = row.get("source")
            if not isinstance(source, dict):
                reason = "missing_source"
            elif source.get("evidence_type") not in {"official_full_page", "approved_project_document"}:
                reason = "unverified_source_type"
            elif (any(not isinstance(source.get(k), str) or not source[k].strip()
                      for k in ("section", "reviewed_by")) or not valid_date(source.get("accessed_on"))):
                reason = "missing_source_review"
            elif source["evidence_type"] == "official_full_page":
                url = urlsplit(source.get("url") if isinstance(source.get("url"), str) else "")
                if (url.scheme != "https" or url.hostname not in {"talabat.com", "www.talabat.com"}
                        or "egypt" not in url.path.lower().split("/")):
                    reason = "not_official_egypt_source"
            elif not isinstance(source.get("document_ref"), str) or not source["document_ref"].strip():
                reason = "missing_approved_document_reference"
        if reason:
            excluded.append({"id": identifier, "reason": reason})
        else:
            approved.append(Passage(**{k: row[k] for k in
                                       ("id", "topic", "title", "text", "source", "last_reviewed")}, mock=is_mock))
    return Corpus(approved, excluded, is_mock,
                  data.get("company_name", "") if is_mock else "",
                  data.get("disclaimer", "") if is_mock else "",
                  data.get("localization", {}) if is_mock else {},
                  data.get("facts", []) if is_mock else [],
                  data.get("topic_aliases", {}) if is_mock else {})


def validate_mock_record(row, company_name):
    if row.get("mock") is not True or row.get("status") != "approved_for_demo":
        return "missing_demo_approval"
    if any(not isinstance(row.get(k), str) or not row[k].strip() for k in ("topic", "title", "text")):
        return "missing_demo_content"
    if "placeholder" in row["title"].lower() or not valid_date(row.get("last_reviewed")):
        return "placeholder_or_missing_demo_review"
    source = row.get("source")
    if not isinstance(source, dict) or source.get("evidence_type") != "mock_demo_policy" or source.get("url") is not None:
        return "missing_demo_source"
    if not valid_date(source.get("accessed_on")) or source.get("reviewed_by") != "user_authorized_fictional_demo":
        return "missing_demo_authorization"
    root = Path(__file__).resolve().parents[2]
    try:
        source_path = approved_source_path(source.get('document_ref'))
    except ValueError:
        return "unknown_demo_source_document"
    raw = source_path.read_bytes()
    if source.get("sha256") != hashlib.sha256(raw).hexdigest():
        return "stale_demo_source_hash"
    spec = json.loads(raw)
    policy = next((p for p in spec["policies"] if p["id"] == source.get("section") == row["id"]), None)
    if not policy or spec.get("data_kind") != "fictional_demo" or spec.get("company_name") != company_name:
        return "invalid_demo_policy_id"
    values = {**spec["rules"], "company_name": spec["company_name"], "pro_name": spec["pro_name"]}
    if (row["text"] != policy["text_template"].format_map(values)
            or row["topic"] != policy["topic"] or row["title"] != policy["title"]):
        return "demo_policy_content_mismatch"
    return None
