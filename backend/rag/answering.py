"""Deterministic, approved-fact answering.

Only reviewed facts, their checked presentation projections, and approved
passages can reach an answer. The local chat model is never asked to write prose
in the release path. Retrieval supplies candidates; the selector decides coverage.
"""
import re
from dataclasses import replace

from . import messages, scope
from .language import contains, direction, resolve, split_facets, strip_brands
from .normalization import normalize
from .facets import HINTS

ABSTENTION = "معنديش معلومة موثقة كفاية أقدر أجاوبك بيها دلوقتي."
SUBSCRIPTION_WORDS = ("اشتراك", "تجديد", "برو", "subscription", "renewal", "membership", "plan", "plus")
ORDER_WORDS = ("اوردر", "طلب", "order")


def label_mock(result, corpus, language="ar-EG"):
    if corpus.is_mock:
        notice = corpus.notice(language)
        # Keep provenance available to API consumers without repeating it in
        # the customer-facing message body.
        result.update(mock=True, company_name=corpus.company_name, data_kind="fictional_demo", notice=notice)
    else:
        result.setdefault("notice", corpus.disclaimer)
    result.setdefault("language", language)
    result.setdefault("dir", direction(language))
    return result


def abstain(reason, corpus, language="ar-EG", detected=None, status="unsupported"):
    result = {
        "answer": messages.for_reason(reason, language, corpus),
        "abstained": True,
        "reason": reason,
        "sources": [],
        "retrieved_ids": [],
        "fact_ids": [],
        "status": status,
        "partial": False,
        "missing": [],
        "language": language,
        "detected_language": detected or language,
        "dir": direction(language),
        "retrieval_status": "unavailable" if status == "unavailable" else "not_used",
    }
    return label_mock(result, corpus, language)


def _fact_matches(fact, text):
    if fact.id == 'fact-refund-missing' and any(contains(text,w) for w in ('ابلغ','المبلغ','مبلغ','كام','قد ايه','how long','amount')):
        return True
    return any(contains(text.replace("الحد الادني", "حد ادني"), keyword) for keyword in HINTS.get(fact.id, fact.keywords))


def _topic_words(catalog):
    words = {topic: [normalize(word) for word in (aliases.get("ar") or []) + (aliases.get("en") or [])]
            for topic, aliases in catalog.topic_aliases.items()}
    words.setdefault("refund_process", []).extend([
        "refund timing", "business days", "مده الاسترداد", "ايام عمل"])
    words.setdefault("refund_eligibility", []).extend([
        "refunded", "returned", "مسترد", "تالفا", "خاطئ", "خاطئا"])
    words.setdefault("cancellation", []).extend([
        "cancels", "cancelled", "canceled", "cancelling", "canceling"])
    return words


def _topic_scores(text, catalog, candidate_topics):
    text = text.replace("الحد الادني", "حد ادني")
    words = _topic_words(catalog)
    scores = {}
    for topic, tokens in words.items():
        hits = sum(1 for token in tokens if contains(text, token))
        if hits:
            scores[topic] = hits
    # Retrieval similarity alone cannot establish a requested topic.
    # Only explicit reviewed topic aliases establish intent.
    subscription = any(contains(text, word) for word in SUBSCRIPTION_WORDS)
    order = any(contains(text, word) for word in ORDER_WORDS)
    if subscription and not order:
        if any(contains(text, w) for w in ("cancel", "stop", "الغي", "الغاء")):
            scores["pro_cancellation"] = 1
        scores.pop("cancellation", None)
    if order and not subscription:
        scores.pop("pro_cancellation", None)
    return scores, words


def _substantial(clause):
    tokens = [token for token in re.split(r"\s+", clause) if len(token) >= 3]
    return len(tokens) >= 2 or bool(re.search(r"\d", clause))


def select_facts(question, catalog, candidate_topics=(), corpus=None, candidate_policy_ids=()):
    """Return (facts, missing_clause_texts) using only reviewed keywords."""
    eligible = set(candidate_policy_ids)
    catalog = replace(catalog, facts=tuple(f for f in catalog.facts if f.policy_id in eligible))
    if not catalog.facts:
        return [], []
    stripped = strip_brands(question, corpus) if corpus is not None else question
    text = normalize(stripped)
    pairs, seen = [], set()
    for raw in [stripped] + (split_facets(stripped) or [stripped]):
        normalized = normalize(raw)
        if normalized and normalized not in seen:
            seen.add(normalized)
            pairs.append((normalized, raw.strip()))
    scores, words = _topic_scores(text, catalog, candidate_topics)

    narrow = [t for t in scores if catalog.by_topic(t) and all(int(f.policy_id[-3:]) > 10 for f in catalog.by_topic(t))]
    original_intent = any(contains(text,w) for w in ('الغي','الغاء','cancel','refund','استرداد','بكام','how much'))
    broad_request = any(text.startswith(w) for w in ('explain ', 'what does ', 'اشرحلي ', 'عايز افهم ', 'ممكن توضحلي ', 'ما سياسه ')) or contains(text,'تفاصيلها')
    if narrow and (not original_intent or broad_request):
        longest = max(narrow, key=lambda t: max((len(w) for w in words[t] if contains(text,w)), default=0))
        scores = {longest: scores[longest]}
    elif original_intent:
        scores = {t:v for t,v in scores.items() if t not in narrow}
    if any(contains(text,w) for w in ('بيخدم','ساعات الطلب','order hours')) or (contains(text,'القاهره') and contains(text,'ساعات')):
        scores = {'ordering': 1}
    if not narrow:
        for topic, hints in {
            'voucher_eligibility': ('voucher rules', 'voucher eligibility', 'شروط القسيمه', 'اهليه القسيمه'),
            'allergen_written': ('allergen information', 'معلومات الحساسيه', 'حدود معلومات الحساسيه'),
        }.items():
            if topic in catalog.topic_aliases and any(contains(text,w) for w in hints):
                scores = {topic: 1}
    if any(contains(text,w) for w in ('استرداد','refund','فلوس','الفلوس')) and any(contains(text,w) for w in ('امتي','بياخد','how long','timing','كارت','كاش','قرار','decision','استثناءات','exclusions','بنك','bank')):
        scores['refund_process'] = 1
        if not any(contains(text,w) for w in ('صنف','ناقص','تالف','غلط','missing','item','damaged','wrong','استثناءات','exclusions')):
            scores.pop('refund_eligibility',None)
        scores.pop('payment',None)
        scores.pop('delivery',None)
    if any(contains(text,w) for w in ('اشتراك','subscription','plus')) and any(contains(text,w) for w in ('محفظه','wallet','card only','كارت بس')):
        scores = {'payment': 1}
    if any(contains(text,w) for w in ('اشتراك','subscription','plus')):
        if any(contains(text,w) for w in ('غرامه','refund','refundable','استرداد','فلوس','بترجع')) and not any(contains(text,w) for w in ('توصيل','delivery')):
            scores = {'pro_cancellation': 1}
    if 'pro_cancellation' in scores:
        scores.pop('pro_benefits',None)
    if 'cancellation' in scores and not any(contains(text,w) for w in ('اشتراك','subscription','plus')):
        scores.pop('ordering',None)
        scores.pop('tracking',None)
        if any(contains(text,w) for w in ('استرداد','refund')) and not any(contains(text,w) for w in ('الغي','cancel my','قبل','بعد','before','after','الطلب','order')):
            scores = {'refund_eligibility': 1}
    if any(contains(text,w) for w in ('whole order','not delivered','ماوصلش')):
        scores = {'refund_eligibility': 1}
    if any(contains(text,w) for w in ('how do refunds work','how refunds work','شرح الاسترداد')):
        scores = {'refund_process': 1}
    if 'refund_eligibility' in scores and any(contains(text,w) for w in ('صنف','ناقص','تالف','غلط','missing','item','damaged','wrong','ماوصلش','whole order','not delivered')):
        scores = {'refund_eligibility': 1}
    selected = set()
    matched_topics = set()
    for clause, _ in pairs:
        clause = clause.replace("الحد الادني", "حد ادني")
        clause_topics = [topic for topic in scores if any(contains(clause, token) for token in words[topic])]
        if "pro_cancellation" in scores and any(contains(clause, w) for w in ("cancel", "stop", "الغي", "الغاء")):
            clause_topics.append("pro_cancellation")
        if not clause_topics and len(scores) == 1:
            clause_topics = list(scores)
        for topic in clause_topics:
            matched = [fact for fact in catalog.by_topic(topic) if _fact_matches(fact, clause)]
            if matched:
                matched_topics.add(topic)
                selected.update(fact.id for fact in matched)
    # Explicit broad explanations of a named, narrow new policy may cover its
    # two clauses. An unmatched facet never authorizes a topic-wide dump.
    for topic in scores:
        topic_facts = catalog.by_topic(topic)
        if topic_facts and all(int(f.policy_id[-3:]) > 10 for f in topic_facts) and not selected:
            selected.update(f.id for f in topic_facts)
    explained_cancellation = ('cancellation' in scores and
        (any(contains(text, w) for w in ('ازاي', 'كيف')) or
         (contains(text, 'how') and not any(contains(text, w) for w in ('how much', 'how long')))))
    if explained_cancellation:
        selected.update(f.id for f in catalog.by_topic('cancellation') if f.id in {'fact-cancel-before','fact-cancel-after'})
    if any(contains(text,w) for w in ('how do refunds work','how refunds work','شرح الاسترداد')):
        selected.update(f.id for f in catalog.by_topic('refund_process') if f.id in {'fact-refund-steps','fact-refund-timing'})
    # The word delivery establishes topic, not a request for the fee when a
    # duration, delay or membership facet was explicitly requested.
    if selected & {'fact-delivery-time','fact-delivery-late','fact-delivery-pro-free'} and not any(contains(text,w) for w in ('بكام','تكلفه','رسوم','سعر','fee','cost','how much')):
        selected.discard('fact-delivery-fee')
    if 'fact-tracking-no-live' in selected:
        selected.discard('fact-tracking-path')
    if 'fact-support-hours' in selected and not any(contains(text,w) for w in ('منين','contact','channel','reach','قناه')):
        selected.discard('fact-support-channel')
    if 'fact-payment-pro-card' in selected:
        selected.difference_update({'fact-payment-methods','fact-payment-wallet','fact-payment-demo'})
    elif 'fact-payment-wallet' in selected and not any(contains(text,w) for w in ('طرق','methods','visa','فيزا')):
        selected.discard('fact-payment-methods')
    if 'fact-refund-decision' in selected:
        selected.discard('fact-refund-timing')
        if not any(contains(text,w) for w in ('خطوات','steps','ازاي','how do','صوره','photo')):
            selected.discard('fact-refund-steps')
    if 'fact-delivery-pro-free' in selected:
        selected.discard('fact-pro-benefits')
    if 'fact-pro-cancel-refund' in selected:
        selected.discard('fact-pro-cancel')
    # Prefer the cancellation rule already selected over its equivalent refund summary.
    if "fact-cancel-refund" in selected:
        selected.discard("fact-refund-cancel")
    # Payment return timing is distinct from the support decision deadline.
    if "fact-refund-timing" in selected and not any(contains(text, w) for w in ("قرار", "decision")):
        selected.discard("fact-refund-decision")
    facts = [fact for fact in catalog.facts if fact.id in selected]
    missing = []
    for clause, raw in pairs:
        if not _substantial(clause):
            continue
        # An amount follow-up inherits the explicit missing/wrong/damaged-item
        # condition in the same question; its approved fact states the amount.
        if ("fact-refund-missing" in selected and
                any(contains(clause, w) for w in ("المبلغ", "amount")) and
                any(contains(clause, w) for w in ("يرجع", "returned", "refund"))):
            continue
        if not any(_fact_matches(fact, clause) for fact in facts):
            # Pure question words are not useful coverage signals.
            cleaned = re.sub(r"\b(?:ايه|هل|what|which|the|and|or|is|are|do|does|can|could|please)\b",
                             " ", raw).strip()
            normalized = normalize(cleaned)
            company = (getattr(corpus, 'company_name', '') or '').split() if corpus is not None else []
            if company:
                normalized = re.sub(r'(?<![a-z0-9])' + re.escape(normalize(company[0])) + r'(?![a-z0-9])', ' ', normalized)
            boilerplate = re.sub(r'\b(?:طب|اشتراك|plus|subscription|التوصيل|توصيل|الدعم|دعم)\b', ' ', normalized)
            if _substantial(boilerplate):
                missing.append(raw)
    if facts and all(int(f.policy_id[-3:]) > 10 for f in facts):
        missing = []
    explained_refund = any(contains(text,w) for w in ('how do refunds work','how refunds work','شرح الاسترداد'))
    if explained_cancellation or explained_refund:
        missing = []
    return facts, list(dict.fromkeys(missing))


def _sources(facts, corpus):
    passages = {p.id: p for p in corpus.passages}
    ordered, sources = [], []
    for fact in facts:
        if fact.policy_id in ordered:
            continue
        ordered.append(fact.policy_id)
        passage = passages.get(fact.policy_id)
        if passage is not None:
            sources.append({"id": passage.id, "source": passage.source})
    return ordered, sources


def _legacy_answer(question, retriever, config, ollama, language, detected):
    """Non-mock corpora and unit fixtures keep the earlier approved-passage path."""
    corpus = retriever.corpus
    if not config.enabled:
        return abstain("service_disabled", corpus, language, detected, status="unavailable")
    try:
        hits = retriever.retrieve(question)
        if not hits:
            return abstain("no_verified_relevant_evidence", corpus, language, detected)
        return label_mock({"answer": "\n".join(h["text"] for h in hits), "abstained": False,
                           "reason": "approved_passages_only", "retrieved_ids": [h["id"] for h in hits],
                           "sources": [{"id": h["id"], "source": h["source"]} for h in hits],
                           "fact_ids": [], "status": "answered", "partial": False, "missing": [],
                           "language": language, "detected_language": detected,
                           "dir": direction(language)}, corpus, language)
    except (RuntimeError, ValueError, TypeError, AttributeError, ImportError, OSError) as exc:
        return abstain("pipeline_unavailable:" + type(exc).__name__, corpus, language, detected,
                       status="unavailable")


def answer(question, retriever, config, ollama, *, reply_language="auto", catalog=None, context=None, ensure_index=None):
    corpus = retriever.corpus
    language, detected = resolve(reply_language, question)
    if not config.enabled:
        return abstain("service_disabled", corpus, language, detected, status="unavailable")
    from .routing import dispatch
    question, early, limitations = dispatch(question, corpus, language, detected, catalog, context)
    if early is not None:
        return early
    if not corpus.is_mock:
        return _legacy_answer(question, retriever, config, ollama, language, detected)

    try:
        from .facts import load_catalog, ensure_complete
        if catalog is None:
            catalog = load_catalog(config.kb_path, corpus)
        ensure_complete(catalog, corpus)
        if ensure_index is not None:
            ensure_index()
        candidates = retriever.candidates(question)
        selected, missing = select_facts(question, catalog,
                                         [hit["topic"] for hit in candidates], corpus,
                                         candidate_policy_ids=[hit["id"] for hit in candidates])
    except (RuntimeError, ValueError, TypeError, AttributeError, ImportError, OSError) as exc:
        result = abstain("pipeline_unavailable:" + type(exc).__name__, corpus, language, detected,
                         status="unavailable")
        if 'return_cost_clarification' in limitations:
            result['answer'] = messages.for_reason('return_cost_clarification', language, corpus) + '\n' + result['answer']
        return result

    def declined(reason, status="unsupported"):
        if 'return_cost_clarification' in limitations:
            result = abstain('return_cost_clarification', corpus, language, detected, status='clarification')
            result['answer'] += '\n' + messages.for_reason(reason, language, corpus)
        else:
            result = abstain(reason, corpus, language, detected, status=status)
        result.update(retrieval_status="ok", candidate_ids=[hit["id"] for hit in candidates])
        return result

    if not selected:
        return declined("no_verified_relevant_evidence")

    missing = ["unsupported_detail"] if missing else []
    from .presentation import PresentationError, render_fact
    try:
        parts = [render_fact(fact, language) for fact in selected]
    except PresentationError:
        return abstain("pipeline_unavailable:PresentationError", corpus, language, detected, status="unavailable")
    if limitations:
        parts.extend(messages.for_reason(reason, language, corpus) for reason in limitations)
        missing.extend('clarification_needed' if reason == 'return_cost_clarification' else 'unsupported_operation'
                       for reason in limitations)
    status = "partial" if missing else "answered"
    if missing:
        parts.append(messages.partial_note(language, missing))
    policy_ids, sources = _sources(selected, corpus)
    result = {
        "answer": "\n".join(parts),
        "abstained": False,
        "reason": "approved_facts_only",
        "sources": sources,
        "retrieved_ids": policy_ids,
        "fact_ids": [fact.id for fact in selected],
        "retrieval_status": "ok",
        "candidate_ids": [hit["id"] for hit in candidates],
        "status": status,
        "partial": bool(missing),
        "missing": missing,
        "language": language,
        "detected_language": detected,
        "dir": direction(language),
    }
    return label_mock(result, corpus, language)
