from dataclasses import asdict
from copy import deepcopy
import hashlib
import json
import math

from .normalization import VERSION, normalize


class Retriever:
    def __init__(self, corpus, config, ollama):
        self.corpus, self.config, self.ollama = corpus, config, ollama
        self.collection = None
        self.query_cache = {}

    def build(self):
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
        collection = client.get_or_create_collection(
            name="kb-" + fingerprint[:40], embedding_function=None,
            configuration={"hnsw": {"space": "cosine"}},
            metadata={"fingerprint": fingerprint})
        passages = self.corpus.passages
        stored = set(collection.get(include=[])["ids"])
        expected = {p.id for p in passages}
        if stored - expected:
            raise ValueError("Index contains unexpected IDs; refusing retrieval")
        missing = [p for p in passages if p.id not in stored]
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
        return {"indexed": len(passages), "collection": collection.name,
                "validated_ids": sorted(expected), "all_sources_match": True,
                "data_kind": "fictional_demo" if self.corpus.is_mock else "reviewed_sources",
                "corpus_fingerprint": self.corpus.fingerprint}

    def retrieve(self, question):
        if not normalize(question) or not self.corpus.passages:
            return []
        key = normalize(question)
        if key in self.query_cache:
            return deepcopy(self.query_cache[key])
        if self.collection is None:
            self.build()
        vector = self.ollama.embed([normalize(question)], self.config.embedding_model)
        result = self.collection.query(query_embeddings=vector,
                                       n_results=min(self.config.top_k, len(self.corpus.passages)),
                                       include=["distances"])
        allowed = {p.id: p for p in self.corpus.passages}
        hits = []
        for identifier, distance in zip(result["ids"][0], result["distances"][0]):
            score = 1.0 - distance
            if identifier not in allowed:
                raise ValueError("Unapproved passage returned by index")
            if math.isfinite(score) and score >= self.config.min_similarity:
                # Always return the approved source snapshot, never untrusted stored text.
                hits.append({**asdict(allowed[identifier]), "score": round(score, 6)})
        self.query_cache[key] = deepcopy(hits)
        return hits
