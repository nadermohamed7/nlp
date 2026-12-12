from dataclasses import dataclass
import math
import json
import os
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Config:
    kb_path: Path = BACKEND / "data" / "talabat_kb.json"
    index_path: Path = BACKEND / ".chroma"
    ollama_url: str = "http://127.0.0.1:11434"
    embedding_model: str = "bge-m3"
    chat_model: str = ""
    provider: str = "extractive"
    service_enabled: bool = True
    chat_generation: str = "disabled"
    top_k: int = 3
    min_similarity: float = 0.45
    timeout: float = 120

    def __post_init__(self):
        if self.chat_generation not in {"disabled", "provisional"}:
            raise ValueError("Chat generation must be disabled or provisional")
        if self.chat_generation == 'provisional' and not self.chat_model.strip():
            raise ValueError('Provisional generation requires a local chat model')
        if self.provider not in {"disabled", "extractive", "ollama"}:
            raise ValueError("RAG_PROVIDER must be disabled, extractive, or ollama")
        if type(self.top_k) is not int or not 1 <= self.top_k <= 20:
            raise ValueError("RAG_TOP_K must be between 1 and 20")
        if not math.isfinite(self.min_similarity) or not 0 < self.min_similarity <= 1:
            raise ValueError("RAG_MIN_SIMILARITY must be in (0, 1]")
        if not math.isfinite(self.timeout) or self.timeout <= 0:
            raise ValueError("RAG_TIMEOUT must be positive")

    @property
    def enabled(self):
        """Legacy provider=disabled is an alias for the whole-service kill switch."""
        return self.service_enabled and self.provider != "disabled"

    @classmethod
    def from_env(cls):
        manifest_path = Path(os.getenv('RAG_RELEASE_MANIFEST', str(BACKEND / 'data/active_release.json')))
        release = json.loads(manifest_path.read_text(encoding='utf-8')) if manifest_path.exists() else {}
        if release and (release.get('schema_version') != '1.0' or not isinstance(release.get('kb_path'), str)
                        or not isinstance(release.get('index_path'), str)):
            raise ValueError('Invalid release manifest')
        # Environment overrides remain backward compatible and explicit. A
        # manifest switches only local corpus/index selection, never model type.
        root = BACKEND.parent
        model_config_path = Path(os.getenv('RAG_MODEL_CONFIG', str(BACKEND / 'data/model_runtime.json')))
        model_runtime = json.loads(model_config_path.read_text(encoding='utf-8')) if model_config_path.exists() else {}
        if model_runtime and (model_runtime.get('schema_version') != '1.0' or type(model_runtime.get('enabled')) is not bool):
            raise ValueError('Invalid model runtime configuration')
        model_runtime = model_runtime if model_runtime.get('enabled') else {}
        selected_kb = root / release['kb_path'] if release else BACKEND / 'data/talabat_kb.json'
        selected_index = root / release['index_path'] if release else BACKEND / '.chroma'
        return cls(
            kb_path=Path(os.getenv("RAG_KB_PATH", str(selected_kb))),
            index_path=Path(os.getenv("RAG_INDEX_PATH", str(selected_index))),
            ollama_url=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434"),
            embedding_model=os.getenv("RAG_EMBEDDING_MODEL", "bge-m3"),
            chat_model=os.getenv("RAG_CHAT_MODEL", model_runtime.get('chat_model', '')),
            provider=os.getenv("RAG_PROVIDER", model_runtime.get('provider', 'extractive')),
            service_enabled=os.getenv("RAG_SERVICE_ENABLED", "true").lower() == "true",
            chat_generation=os.getenv("RAG_CHAT_GENERATION", model_runtime.get('chat_generation', 'disabled')),
            top_k=int(os.getenv("RAG_TOP_K", "3")),
            min_similarity=float(os.getenv("RAG_MIN_SIMILARITY", "0.45")),
            timeout=float(os.getenv("RAG_TIMEOUT", "120")),
        )
