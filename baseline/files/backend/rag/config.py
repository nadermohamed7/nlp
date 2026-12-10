from dataclasses import dataclass
import math
import os
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Config:
    kb_path: Path = BACKEND / "data" / "talabat_kb.json"
    index_path: Path = BACKEND / ".chroma"
    ollama_url: str = "http://127.0.0.1:11434"
    embedding_model: str = "bge-m3"
    chat_model: str = "qwen2.5:1.5b"
    provider: str = "disabled"
    top_k: int = 3
    min_similarity: float = 0.45
    timeout: float = 120

    def __post_init__(self):
        if self.provider not in {"disabled", "extractive", "ollama"}:
            raise ValueError("RAG_PROVIDER must be disabled, extractive, or ollama")
        if type(self.top_k) is not int or not 1 <= self.top_k <= 20:
            raise ValueError("RAG_TOP_K must be between 1 and 20")
        if not math.isfinite(self.min_similarity) or not 0 < self.min_similarity <= 1:
            raise ValueError("RAG_MIN_SIMILARITY must be in (0, 1]")
        if not math.isfinite(self.timeout) or self.timeout <= 0:
            raise ValueError("RAG_TIMEOUT must be positive")

    @classmethod
    def from_env(cls):
        return cls(
            kb_path=Path(os.getenv("RAG_KB_PATH", str(BACKEND / "data/talabat_kb.json"))),
            index_path=Path(os.getenv("RAG_INDEX_PATH", str(BACKEND / ".chroma"))),
            ollama_url=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434"),
            embedding_model=os.getenv("RAG_EMBEDDING_MODEL", "bge-m3"),
            chat_model=os.getenv("RAG_CHAT_MODEL", "qwen2.5:1.5b"),
            provider=os.getenv("RAG_PROVIDER", "disabled"),
            top_k=int(os.getenv("RAG_TOP_K", "3")),
            min_similarity=float(os.getenv("RAG_MIN_SIMILARITY", "0.45")),
            timeout=float(os.getenv("RAG_TIMEOUT", "120")),
        )
