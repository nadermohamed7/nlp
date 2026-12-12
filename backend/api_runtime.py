"""One serialized adapter around the existing RAG pipeline; no retrieval logic here."""
from datetime import datetime, timezone
import json
import logging
from pathlib import Path
from threading import Lock

from .rag.answering import abstain, answer
from .rag.language import resolve
from .rag.facts import ensure_complete, load_catalog
from .rag.ingestion import load_corpus
from .rag.ollama import Ollama
from .rag.retrieval import Retriever

logger = logging.getLogger(__name__)


def timestamp():
    return datetime.now(timezone.utc).isoformat()


class RagRuntime:
    def __init__(self, config, *, client_factory=Ollama, retriever_factory=Retriever):
        if config.embedding_model not in {"bge-m3", "bge-m3:latest"}:
            raise ValueError("Release retrieval requires bge-m3")
        self.config = config
        self.corpus = load_corpus(config.kb_path)
        if not self.corpus.is_mock or not self.corpus.passages or self.corpus.excluded:
            raise ValueError("API requires a complete approved fictional demo corpus")
        frozen = Path(__file__).resolve().parents[1] / 'data/sft/policies_frozen.json'
        frozen_company = json.loads(frozen.read_text(encoding='utf-8')).get('company_name')
        if not isinstance(frozen_company, str) or not frozen_company.strip() or self.corpus.company_name != frozen_company:
            raise ValueError("Active corpus company does not match the frozen policy source")
        self.catalog = load_catalog(config.kb_path, self.corpus)
        ensure_complete(self.catalog, self.corpus)
        self.client_factory = client_factory
        self.client = client_factory(config.ollama_url, config.timeout)
        self.retriever = retriever_factory(self.corpus, config, self.client)
        self.lock = Lock()
        self.index_report = None
        self.index_validated_at = None
        self.initialization_error = None
        self.generation_stats = {'accepted': 0, 'fallback': 0, 'not_attempted': 0}
        self.generation_inference_checked = False

    def _ensure_index(self):
        # Caller holds the same lock for initialization, retrieval, model calls and caches.
        if self.retriever.collection is None:
            for model in (self.config.embedding_model,):
                self.client.model_identity(model)
            self.index_report = self.retriever.build()
            self.index_validated_at = timestamp()
        self.initialization_error = None

    def initialize(self):
        # Lazy initialization keeps cold deterministic routes dependency independent.
        return None

    def chat(self, question, reply_language="auto", context=None):
        with self.lock:
            try:
                result = answer(question, self.retriever, self.config, self.client,
                                reply_language=reply_language, catalog=self.catalog,
                                context=context, ensure_index=self._ensure_index)
                if self.config.chat_generation == 'provisional':
                    from .rag.provisional import rewrite
                    result, outcome = rewrite(question, result, self.client, self.config.chat_model)
                    key = outcome if outcome in {'accepted', 'not_attempted'} else 'fallback'
                    self.generation_stats[key] += 1
                    if outcome != 'not_attempted' and not outcome.startswith('model_unavailable_'):
                        self.generation_inference_checked = True
                result.setdefault("language", "ar-EG")
                result["notice"] = self.corpus.notice(result["language"])
                return result
            except (RuntimeError, ValueError, OSError, ImportError) as exc:
                self.initialization_error = type(exc).__name__
                language, detected = resolve(reply_language, question)
                result = abstain("pipeline_unavailable:" + type(exc).__name__, self.corpus,
                                 language, detected, status="unavailable")
                result["notice"] = self.corpus.notice(language)
                return result
            finally:
                # The CLI's caches become long-lived in a server; bound them without altering RAG semantics.
                while len(self.retriever.query_cache) > 128:
                    self.retriever.query_cache.pop(next(iter(self.retriever.query_cache)))
                del self.client.metrics[:-128]

    def health(self):
        result = {"api_running": True, "rag_ready": False, "mock": True, "data_kind": "fictional_demo",
                  "company_name": self.corpus.company_name, "notice": self.corpus.notice("ar-EG"),
                  "notices": self.corpus.notices, "languages": ["ar-EG", "ar-MSA", "en"],
                  "provider": self.config.provider, "service_enabled": self.config.enabled,
                  "answering_mode": ('provisional_grounded_generation' if self.config.chat_generation == 'provisional' else 'approved_facts'),
                  "chat_generation": self.config.chat_generation, "chat_model": self.config.chat_model,
                  "model_quality_approved": False, "generation_stats": dict(self.generation_stats),
                  "chat_model_required": False, "checked_at": timestamp(),
                  "corpus_fingerprint": self.corpus.fingerprint, "fact_count": len(self.catalog.facts),
                  "policy_count": len(self.corpus.passages),
                  "readiness_scope": "dependency_and_index_checks", "inference_checked": self.generation_inference_checked}
        # Health must remain responsive while another request owns the GPU/state lock.
        if not self.lock.acquire(blocking=False):
            return {**result, "busy": True, "reason": "pipeline_busy",
                    "ollama": {"checked": False}, "models": {"checked": False}, "index": {"checked": False}}
        try:
            result["busy"] = False
            probe = self.client_factory(self.config.ollama_url, min(2.0, self.config.timeout))
            available = {}
            try:
                probe.models()
                result["ollama"] = {"checked": True, "reachable": True}
            except Exception as exc:
                result["ollama"] = {"checked": True, "reachable": False, "error": type(exc).__name__}
            if result["ollama"]["reachable"]:
                for name in (self.config.embedding_model,):
                    try:
                        available[name] = {"available": True, "digest": probe.model_identity(name)}
                    except Exception as exc:
                        available[name] = {"available": False, "error": type(exc).__name__}
                result["models"] = {"checked": True, "items": available}
                if self.config.chat_generation == 'provisional':
                    try:
                        result['generation_model'] = {'name': self.config.chat_model, 'available': True,
                                                      'digest': probe.model_identity(self.config.chat_model)}
                    except Exception as exc:
                        result['generation_model'] = {'name': self.config.chat_model, 'available': False,
                                                      'error': type(exc).__name__}
            else:
                result["models"] = {"checked": False, "reason": "ollama_unreachable"}
            index = {"checked": True, "ready": False, "fully_validated_at": self.index_validated_at}
            if self.retriever.collection is not None:
                try:
                    ids = set(self.retriever.collection.get(include=[])["ids"])
                    index.update(ready=ids == {p.id for p in self.corpus.passages}, count=len(ids),
                                 collection=self.retriever.collection.name, check="current_ids_and_startup_full_validation")
                except Exception as exc:
                    index["error"] = type(exc).__name__
            else:
                index.update(reason="not_initialized", last_error=self.initialization_error)
            result["index"] = index
            result["rag_ready"] = (self.config.enabled and index["ready"]
                                   and len(available) == 1 and all(v["available"] for v in available.values()))
            result["reason"] = "ready" if result["rag_ready"] else "pipeline_not_ready"
            return result
        finally:
            self.lock.release()
