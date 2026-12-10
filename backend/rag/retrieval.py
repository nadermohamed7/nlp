from dataclasses import asdict
from copy import deepcopy
import hashlib
import json
import math

from .language import contains, split_facets, strip_brands
from .normalization import VERSION, normalize

# Candidate retrieval is intentionally broader than the final answerability gate.
# 0.45 is a useful strong-signal point, but it is never the sole switch: the
# deterministic fact selector decides whether approved evidence covers a question.
CANDIDATE_MARGIN = 0.20
MAX_QUERIES = 4


class Retriever:
    def __init__(self, corpus, config, ollama):
        self.corpus, self.config, self.ollama = corpus, config, ollama
        self.collection = None
        self.query_cache = {}

    def build(self):
        try:
            return self._build()
        except (ImportError, ValueError):
            raise
        except Exception as exc:
            raise RuntimeError("Embedding/index initialization failed: " + type(exc).__name__) from exc

    def _build(self):
        if not self.corpus.passages:
            return {"indexed": 0, "reason": "no_verified_entries"}
        import chromadb
        from chromadb.config import Settings

        identity = self.ollama.model_identity(self.config.embedding_model)
        fingerprint = hashlib.sha256(json.dumps({
            "corpus": self.corpus.fingerprint, "model": self.config.embedding_model,
            "digest": identity, "normalization": VERSION, "metric": "cosine",
        }, sort_keys=True).encode()).hexdigest()
        # A changed source approval/content/model uses a fresh collection. Never reuse stale passages.
        client = chromadb.PersistentClient(path=str(self.config.index_path),
                                           settings=Settings(anonymized_telemetry=False))
        collection_name = 'kb-' + fingerprint[:40]
        existed = collection_name in {c.name for c in client.list_collections()}
        collection = client.get_or_create_collection(
            name=collection_name, embedding_function=None,
            configuration={"hnsw": {"space": "cosine"}},
            metadata={"fingerprint": fingerprint})
        passages = self.corpus.passages
        stored = set(collection.get(include=[])["ids"])
        expected = {p.id for p in passages}
        if stored - expected:
            raise ValueError("Index contains unexpected IDs; refusing retrieval")
        missing = [p for p in passages if p.id not in stored]
        if existed and missing:
            raise ValueError('Existing collection is incomplete; choose a new isolated index path')
        for offset in range(0, len(missing), 32):
            batch = missing[offset:offset + 32]
            vectors = self.ollama.embed([normalize(p.title + "\n" + p.text) for p in batch],
                                        self.config.embedding_model)
            collection.upsert(ids=[p.id for p in batch], embeddings=vectors,
                                   documents=[p.text for p in batch],
                                   metadatas=[{"source": json.dumps(p.source, ensure_ascii=False),
                                               "topic": p.topic, "last_reviewed": p.last_reviewed} for p in batch])
        indexed = collection.get(include=["documents", "metadatas"])
        approved = {p.id: p for p in passages}
        if set(indexed["ids"]) != expected:
            raise ValueError("Index IDs do not match approved corpus")
        for identifier, text, metadata in zip(indexed["ids"], indexed["documents"], indexed["metadatas"]):
            p = approved[identifier]
            if (text != p.text or json.loads(metadata["source"]) != p.source
                    or metadata["topic"] != p.topic or metadata["last_reviewed"] != p.last_reviewed):
                raise ValueError("Indexed document or source differs from approved corpus")
        self.collection = collection
        sample = collection.get(ids=[passages[0].id], include=['embeddings'])['embeddings']
        return {"indexed": len(passages), "collection": collection.name,
                "embedding_model": self.config.embedding_model, "model_digest": identity,
                "vector_dimension": len(sample[0]), "normalization_version": VERSION,
                "index_path": str(self.config.index_path), "index_fingerprint": fingerprint,
                "validated_ids": sorted(expected), "all_sources_match": True,
                "data_kind": "fictional_demo" if self.corpus.is_mock else "reviewed_sources",
                "corpus_fingerprint": self.corpus.fingerprint}

    def _topic_aliases(self, question):
        """Small alias expansion so short or elliptical questions still reach evidence."""
        text = normalize(strip_brands(question, self.corpus))
        scored = []
        for topic, aliases in (self.corpus.topic_aliases or {}).items():
            words = (aliases.get("ar") or []) + (aliases.get("en") or [])
            hits = sum(1 for word in words if contains(text, word))
            if hits:
                scored.append((hits, topic, words))
        scored.sort(reverse=True)
        if not scored:
            return None
        words = []
        for _, _, topic_words in scored[:2]:
            words.extend(topic_words[:6])
        return " ".join(words)

    def _queries(self, question):
        queries = [question]
        facets = [f for f in split_facets(question) if normalize(f) != normalize(question)]
        # Longest first: they usually carry the requested fact, not a connector.
        facets.sort(key=len, reverse=True)
        queries.extend(facets[:2])
        expanded = self._topic_aliases(question)
        if expanded:
            queries.append(question + " " + expanded)
        deduped, seen = [], set()
        for query in queries:
            key = normalize(query)
            if key and key not in seen:
                seen.add(key)
                deduped.append(query)
        return deduped[:MAX_QUERIES]

    def candidates(self, question):
        try:
            return self._candidates(question)
        except (ImportError, ValueError, RuntimeError, OSError):
            raise
        except Exception as exc:
            raise RuntimeError("Embedding/index query failed: " + type(exc).__name__) from exc

    def _candidates(self, question):
        if not normalize(question) or not self.corpus.passages:
            return []
        key = normalize(question)
        if key in self.query_cache:
            return deepcopy(self.query_cache[key])
        if self.collection is None:
            self.build()
        queries = self._queries(question)
        vectors = self.ollama.embed([normalize(q) for q in queries], self.config.embedding_model)
        n_results = min(max(self.config.top_k, 5), len(self.corpus.passages))
        floor = max(0.20, min(self.config.min_similarity, 0.45) - CANDIDATE_MARGIN)
        allowed = {p.id: p for p in self.corpus.passages}
        merged = {}
        for vector in vectors:
            result = self.collection.query(query_embeddings=[vector], n_results=n_results,
                                           include=["distances"])
            for identifier, distance in zip(result["ids"][0], result["distances"][0]):
                if identifier not in allowed:
                    raise ValueError("Unapproved passage returned by index")
                score = 1.0 - distance
                if not math.isfinite(score):
                    continue
                merged[identifier] = max(merged.get(identifier, -1.0), score)
        hits = []
        for identifier, score in merged.items():
            if score >= floor:
                # Always return the approved source snapshot, never untrusted stored text.
                hits.append({**asdict(allowed[identifier]), "score": round(score, 6)})
        hits.sort(key=lambda hit: hit["score"], reverse=True)
        self.query_cache[key] = deepcopy(hits)
        return hits

    # Backwards-compatible name used by evaluation and the CLI.
    def retrieve(self, question):
        return self.candidates(question)
