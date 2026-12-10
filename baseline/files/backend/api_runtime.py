"""One serialized adapter around the existing RAG pipeline; no retrieval logic here."""
from datetime import datetime, timezone
import logging
from threading import Lock

from .rag.answering import abstain, answer
from .rag.ingestion import load_corpus
from .rag.ollama import Ollama
from .rag.retrieval import Retriever

logger = logging.getLogger(__name__)


def timestamp():
    return datetime.now(timezone.utc).isoformat()


class RagRuntime:
    def __init__(self, config, *, client_factory=Ollama, retriever_factory=Retriever):
        if config.embedding_model not in {"bge-m3", "bge-m3:latest"} or config.chat_model != "qwen2.5:1.5b":
            raise ValueError("Phase 4 requires bge-m3 and qwen2.5:1.5b; model switching is disabled")
        if config.provider not in {"disabled", "ollama"}:
            raise ValueError("Phase 4 provider must be disabled or ollama")
        self.config = config
        self.corpus = load_corpus(config.kb_path)
        if not self.corpus.is_mock or not self.corpus.passages or self.corpus.excluded:
            raise ValueError("API requires a complete approved fictional demo corpus")
        self.client_factory = client_factory
        self.client = client_factory(config.ollama_url, config.timeout)
        self.retriever = retriever_factory(self.corpus, config, self.client)
        self.lock = Lock()
        self.index_report = None
        self.index_validated_at = None
        self.initialization_error = None

    def _ensure_index(self):
        # Caller holds the same lock for initialization, retrieval, model calls and caches.
        if self.retriever.collection is None:
            for model in (self.config.embedding_model, self.config.chat_model):
                self.client.model_identity(model)
            self.index_report = self.retriever.build()
            self.index_validated_at = timestamp()
        self.initialization_error = None

    def initialize(self):
        with self.lock:
            if self.config.provider == "ollama":
                try:
                    self._ensure_index()
                except Exception as exc:
                    # Missing local services must not hide that the API itself is alive.
                    self.initialization_error = type(exc).__name__
                    logger.warning("RAG startup is degraded (%s)", self.initialization_error)

    def chat(self, question):
        with self.lock:
            try:
                if self.config.provider == "ollama":
                    self._ensure_index()  # Retries only when startup could not initialize it.
                result = answer(question, self.retriever, self.config, self.client)
                return {**result, "notice": self.corpus.disclaimer}
            except (RuntimeError, ValueError, OSError, ImportError) as exc:
                self.initialization_error = type(exc).__name__
                return {**abstain("pipeline_unavailable:" + type(exc).__name__, self.corpus),
                        "notice": self.corpus.disclaimer}
            finally:
                # The CLI's caches become long-lived in a server; bound them without altering RAG semantics.
                while len(self.retriever.query_cache) > 128:
                    self.retriever.query_cache.pop(next(iter(self.retriever.query_cache)))
                del self.client.metrics[:-128]

    def health(self):
        result = {"api_running": True, "rag_ready": False, "mock": True, "data_kind": "fictional_demo",
                  "company_name": self.corpus.company_name, "notice": self.corpus.disclaimer,
                  "provider": self.config.provider, "checked_at": timestamp(),
                  "corpus_fingerprint": self.corpus.fingerprint,
                  "readiness_scope": "dependency_and_index_checks", "inference_checked": False}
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
                for name in (self.config.embedding_model, self.config.chat_model):
                    try:
                        available[name] = {"available": True, "digest": probe.model_identity(name)}
                    except Exception as exc:
                        available[name] = {"available": False, "error": type(exc).__name__}
                result["models"] = {"checked": True, "items": available}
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
            result["rag_ready"] = (self.config.provider == "ollama" and index["ready"]
                                   and len(available) == 2 and all(v["available"] for v in available.values()))
            result["reason"] = "ready" if result["rag_ready"] else "pipeline_not_ready"
            return result
        finally:
            self.lock.release()
