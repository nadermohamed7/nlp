"""Approved atomic facts with stable IDs and reviewed localized renderings.

Facts are generated from ``backend/data/demo_company.json``. Loading fails if the
generated copy no longer matches the source hash, references an unknown policy,
invents a numeric token that is absent from that policy, or still contains a
previous brand. This protects provenance; it is not a semantic proof.
"""
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re

from .ingestion import NOTICE_LANGUAGES, OLD_BRAND_TOKENS, approved_source_path

SOURCE_DOCUMENT = "backend/data/demo_company.json"
LANGUAGES = NOTICE_LANGUAGES
_NUMBER = re.compile(r"\d+(?:[.,:]\d+)*")


class FactCatalogError(ValueError):
    pass


@dataclass(frozen=True)
class Fact:
    id: str
    policy_id: str
    topic: str
    facets: tuple
    keywords: tuple
    evidence_fragments: tuple
    renderings: dict

    def render(self, language):
        return self.renderings.get(language)


@dataclass(frozen=True)
class FactCatalog:
    facts: tuple
    topic_aliases: dict
    source_sha256: str

    @property
    def topics(self):
        return tuple(self.topic_aliases)

    def by_topic(self, topic):
        return tuple(f for f in self.facts if f.topic == topic)

    def by_policy(self, policy_id):
        return tuple(f for f in self.facts if f.policy_id == policy_id)

    def by_id(self, identifier):
        return next((f for f in self.facts if f.id == identifier), None)

    def facts_for(self, topics):
        wanted = tuple(dict.fromkeys(topics))
        return tuple(f for topic in wanted for f in self.by_topic(topic))


def _number_tokens(text):
    return {token for token in _NUMBER.findall(text)}


def _fail(message):
    raise FactCatalogError(message)


def load_catalog(path, corpus):
    """Validate and load facts embedded in the generated KB."""
    root = Path(__file__).resolve().parents[2]
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    source = data.get("facts_source")
    if not isinstance(source, dict):
        _fail("Facts must reference the approved company definition")
    raw = approved_source_path(source.get('document_ref')).read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if source.get("sha256") != digest:
        _fail("Facts are stale relative to the company definition")
    spec = json.loads(raw)
    if corpus.facts != spec.get('facts') or corpus.topic_aliases != spec.get('topic_aliases'):
        _fail('Generated facts or aliases differ from their authoritative source')

    passages = {p.id: p for p in corpus.passages}
    facts, seen = [], set()
    for row in corpus.facts:
        if not isinstance(row, dict):
            _fail("Fact must be an object")
        identifier = row.get("id")
        if not isinstance(identifier, str) or not identifier.strip() or identifier in seen:
            _fail("Missing or duplicate fact id")
        seen.add(identifier)
        policy_id, topic = row.get("policy_id"), row.get("topic")
        policy = passages.get(policy_id)
        if policy is None or topic not in corpus.topic_aliases:
            _fail(f"Fact {identifier!r} references an unknown policy or topic")
        if topic != policy.topic:
            _fail(f"Fact {identifier!r} topic does not match its policy")
        facets = row.get("facets")
        keywords = row.get("keywords")
        fragments = row.get("evidence_fragments")
        renderings = row.get("renderings")
        if (not isinstance(facets, list) or not facets
                or not isinstance(keywords, list) or not keywords
                or not isinstance(fragments, list) or not fragments
                or not isinstance(renderings, dict)):
            _fail(f"Fact {identifier!r} is incomplete")
        policy_numbers = _number_tokens(policy.text)
        for fragment in fragments:
            if not isinstance(fragment, str) or fragment not in policy.text:
                _fail(f"Fact {identifier!r} evidence fragment is not in its policy")
        for language in LANGUAGES:
            text = renderings.get(language)
            if not isinstance(text, str) or not text.strip():
                _fail(f"Fact {identifier!r} is missing the {language} rendering")
            if _number_tokens(text) - policy_numbers:
                _fail(f"Fact {identifier!r} {language} introduces a number absent from its policy")
            lowered = text.lower()
            if any(token in lowered for token in OLD_BRAND_TOKENS):
                _fail(f"Fact {identifier!r} {language} still references a previous brand")
        facts.append(Fact(identifier, policy_id, topic, tuple(facets), tuple(keywords),
                          tuple(fragments), dict(renderings)))
    if not facts:
        _fail("No approved facts found")
    return FactCatalog(tuple(facts), dict(corpus.topic_aliases), digest)


def ensure_complete(catalog, corpus):
    """Every policy must contribute at least one fact and every language must render."""
    policies = {p.id for p in corpus.passages}
    covered = {f.policy_id for f in catalog.facts}
    if policies - covered:
        _fail("Some approved policies have no atomic facts")
    for fact in catalog.facts:
        for language in LANGUAGES:
            if not fact.render(language):
                _fail(f"Fact {fact.id!r} cannot render {language}")
    return True
