"""API contracts/concurrency with fake local dependencies; live HTTP checks are separate."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
from threading import Event, Lock
import unittest

from fastapi.testclient import TestClient

from backend.api_runtime import RagRuntime
from backend.main import create_app
from backend.rag.config import Config
from backend.rag.ollama import ProviderError


class FakeClients:
    def __init__(self):
        self.down = False
        self.missing = set()
        self.block = False
        self.started, self.release = Event(), Event()
        self.counter_lock = Lock()
        self.active = self.max_active = 0

    def __call__(self, url, timeout):
        state = self
        class Client:
            def __init__(self):
                self.metrics = []
            def models(self):
                if state.down:
                    raise ProviderError("test server unavailable")
                return [{"name": n} for n in ("bge-m3", "qwen2.5:1.5b") if n not in state.missing]
            def model_identity(self, model):
                self.models()
                if model in state.missing:
                    raise ProviderError("test model missing")
                return "test-digest"
            def chat(self, messages, model, structured=False):
                self.model_identity(model)
                return '{"answerable": true, "selected_ids": ["demo-kb-004"]}'
            def embed(self, texts, model):
                self.model_identity(model)
                with state.counter_lock:
                    state.active += 1
                    state.max_active = max(state.max_active, state.active)
                try:
                    state.started.set()
                    if state.block and not state.release.wait(timeout=5):
                        raise RuntimeError("test did not release fake model")
                    return [[1.0, 0.0] for _ in texts]
                finally:
                    with state.counter_lock:
                        state.active -= 1
        return Client()


class FakeCollection:
    name = "test-api-collection"
    def __init__(self, ids):
        self.ids = ids
    def get(self, include):
        return {"ids": self.ids}


class FakeRetriever:
    def __init__(self, corpus, config, client):
        self.corpus, self.config, self.client = corpus, config, client
        self.collection, self.build_calls, self.query_cache = None, 0, {}
    def build(self):
        self.build_calls += 1
        self.collection = FakeCollection([p.id for p in self.corpus.passages])
        return {"indexed": len(self.corpus.passages), "all_sources_match": True}
    def retrieve(self, question):
        return self.candidates(question)
    def candidates(self, question):
        if question == "unsupported":
            return []
        self.client.embed(["query"], self.config.embedding_model)
        return [{**asdict(next(p for p in self.corpus.passages if p.id == "demo-kb-004")), "score": 0.9}]


class ApiTests(unittest.TestCase):
    def setup_api(self, *, down=False, provider="ollama", missing=None):
        factory = FakeClients()
        factory.down, factory.missing = down, missing or set()
        config = replace(Config(), provider=provider)
        runtime = RagRuntime(config, client_factory=factory, retriever_factory=FakeRetriever)
        app = create_app(config, runtime_factory=lambda _: runtime)
        return app, runtime, factory

    def test_supported_question_preserves_pipeline_response_and_notice(self):
        app, runtime, _ = self.setup_api()
        with TestClient(app) as client:
            response = client.post("/api/chat", json={"question": "التوصيل بكام؟"})
            self.assertEqual(response.status_code, 200)
            body = response.json()
            self.assertFalse(body["abstained"])
            self.assertEqual(body["retrieved_ids"], ["demo-kb-004"])
            self.assertEqual(body["sources"][0]["id"], "demo-kb-004")
            self.assertEqual(body["sources"][0]["source"]["evidence_type"], "mock_demo_policy")
            self.assertTrue(body["mock"])
            self.assertEqual(body["data_kind"], "fictional_demo")
            self.assertNotIn(runtime.corpus.disclaimer, body["answer"])
            self.assertEqual(body["notice"], runtime.corpus.disclaimer)

    def test_unsupported_question_abstains(self):
        app, runtime, _ = self.setup_api()
        with TestClient(app) as client:
            body = client.post("/api/chat", json={"question": "unsupported"}).json()
            self.assertTrue(body["abstained"])
            self.assertEqual(body["retrieved_ids"], [])
            self.assertEqual(body["language"], "en")
            self.assertTrue(body["notice"])
            self.assertNotIn(body["notice"], body["answer"])

    def test_invalid_requests_have_clear_422_and_fictional_notice(self):
        app, _, _ = self.setup_api()
        with TestClient(app) as client:
            for payload in ({}, {"question": ""}, {"question": " \n\t"}, {"question": None},
                            {"question": 42}, {"question": "x" * 2001},
                            {"question": "valid", "model": "qwen3:4b"}, ["not", "an object"]):
                with self.subTest(payload_type=type(payload).__name__):
                    response = client.post("/api/chat", json=payload)
                    self.assertEqual(response.status_code, 422)
                    self.assertTrue(response.json()["mock"])
                    self.assertIn("notice", response.json())
                    self.assertIn("errors", response.json())
            malformed = client.post("/api/chat", content=b'{"question":', headers={"Content-Type": "application/json"})
            self.assertEqual(malformed.status_code, 422)
            self.assertIn("notice", malformed.json())

    def test_same_origin_health_reports_current_policy_and_fact_counts(self):
        app, runtime, _ = self.setup_api()
        with TestClient(app) as client:
            health = client.get('/api/health').json()
            self.assertEqual(health['policy_count'], len(runtime.corpus.passages))
            self.assertEqual(health['fact_count'], len(runtime.catalog.facts))

    def test_health_is_checked_and_index_is_reused(self):
        app, runtime, _ = self.setup_api()
        with TestClient(app) as client:
            self.assertFalse(client.get("/health").json()["rag_ready"])
            client.post("/api/chat", json={"question": "التوصيل بكام؟"})
            for _ in range(2):
                health = client.get("/health").json()
                self.assertTrue(health["api_running"])
                self.assertTrue(health["rag_ready"])
                self.assertTrue(health["ollama"]["reachable"])
                self.assertEqual(health["index"]["count"], 10)
                client.post("/api/chat", json={"question": "التوصيل؟"})
            self.assertEqual(runtime.retriever.build_calls, 1)
            runtime.retriever.collection.ids.pop()
            self.assertFalse(client.get("/health").json()["rag_ready"])

    def test_unavailable_ollama_degrades_and_can_recover(self):
        app, runtime, factory = self.setup_api(down=True)
        with TestClient(app) as client:
            health = client.get("/health")
            self.assertEqual(health.status_code, 200)
            self.assertTrue(health.json()["api_running"])
            self.assertFalse(health.json()["rag_ready"])
            self.assertFalse(health.json()["ollama"]["reachable"])
            response = client.post("/api/chat", json={"question": "التوصيل بكام؟"})
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.json()["abstained"])
            self.assertEqual(response.json()["reason"], "pipeline_unavailable:ProviderError")
            factory.down = False
            self.assertFalse(client.get("/health").json()["index"]["ready"])
            self.assertFalse(client.post("/api/chat", json={"question": "التوصيل بكام؟"}).json()["abstained"])
            self.assertTrue(client.get("/health").json()["rag_ready"])
            self.assertEqual(runtime.retriever.build_calls, 1)

    def test_missing_model_is_not_reported_ready(self):
        app, _, _ = self.setup_api(missing={"bge-m3"})
        with TestClient(app) as client:
            health = client.get("/health").json()
            self.assertTrue(health["ollama"]["reachable"])
            self.assertFalse(health["models"]["items"]["bge-m3"]["available"])
            self.assertFalse(health["rag_ready"])

    def test_disabled_provider_stays_disabled(self):
        app, runtime, _ = self.setup_api(provider="disabled")
        with TestClient(app) as client:
            self.assertFalse(client.get("/health").json()["rag_ready"])
            self.assertEqual(runtime.retriever.build_calls, 0)
            self.assertEqual(client.post("/api/chat", json={"question": "التوصيل؟"}).json()["reason"], "service_disabled")

    def test_concurrent_chat_calls_are_serialized_and_health_stays_responsive(self):
        app, runtime, factory = self.setup_api()
        factory.block = True
        with TestClient(app) as client, ThreadPoolExecutor(max_workers=2) as pool:
            first = pool.submit(client.post, "/api/chat", json={"question": "التوصيل بكام؟"})
            self.assertTrue(factory.started.wait(timeout=3))
            second = pool.submit(client.post, "/api/chat", json={"question": "وقت التوصيل؟"})
            busy = client.get("/health").json()
            self.assertTrue(busy["api_running"])
            self.assertTrue(busy["busy"])
            self.assertFalse(busy["rag_ready"])
            self.assertFalse(busy["models"]["checked"])
            factory.release.set()
            self.assertEqual(first.result(timeout=5).status_code, 200)
            self.assertEqual(second.result(timeout=5).status_code, 200)
            self.assertEqual(factory.max_active, 1)
            self.assertEqual(runtime.retriever.build_calls, 1)

    def test_cors_is_only_the_configured_vite_origin(self):
        app, _, _ = self.setup_api()
        with TestClient(app) as client:
            headers = {"Origin": "http://localhost:3000", "Access-Control-Request-Method": "POST",
                       "Access-Control-Request-Headers": "Content-Type"}
            allowed = client.options("/api/chat", headers=headers)
            self.assertEqual(allowed.status_code, 200)
            self.assertEqual(allowed.headers["access-control-allow-origin"], "http://localhost:3000")
            self.assertEqual(allowed.headers["X-Data-Kind"], "fictional_demo")
            self.assertIn("Fictional", allowed.headers["X-Demo-Notice"])
            for origin in ("http://localhost:5173", "http://127.0.0.1:3000", "https://example.com"):
                denied = client.options("/api/chat", headers={**headers, "Origin": origin})
                self.assertEqual(denied.status_code, 400)
                self.assertNotIn("access-control-allow-origin", denied.headers)
                self.assertIn("X-Demo-Notice", denied.headers)

    def test_http_errors_have_demo_notice(self):
        app, _, _ = self.setup_api()
        with TestClient(app) as client:
            for path in ("/missing", "/api/chat"):
                response = client.get(path)
                self.assertIn(response.status_code, {404, 405})
                self.assertTrue(response.json()["mock"])
                self.assertIn("notice", response.json())

    def test_remote_ollama_and_qwen3_overrides_are_rejected(self):
        runtime = RagRuntime(replace(Config(), chat_model=""))
        self.assertEqual(runtime.config.chat_generation, "disabled")
        with self.assertRaises(ValueError):
            RagRuntime(replace(Config(), ollama_url="https://ollama.com"))

    def test_unexpected_error_is_sanitized_and_labeled(self):
        app, runtime, _ = self.setup_api()
        def broken(*args, **kwargs):
            raise KeyError("private diagnostic details")
        runtime.chat = broken
        with TestClient(app, raise_server_exceptions=False) as client:
            response = client.post("/api/chat", json={"question": "التوصيل؟"})
            self.assertEqual(response.status_code, 500)
            self.assertTrue(response.json()["mock"])
            self.assertIn("notice", response.json())
            self.assertNotIn("private diagnostic", response.text)

    def test_reply_language_contract_is_enforced_and_applied(self):
        app, _, _ = self.setup_api()
        with TestClient(app) as client:
            english = client.post("/api/chat", json={
                "question": "How much is delivery?", "reply_language": "en"}).json()
            self.assertEqual(english["language"], "en")
            self.assertEqual(english["detected_language"], "en")
            self.assertEqual(english["dir"], "ltr")
            self.assertIn("20 EGP", english["answer"])
            arabic = client.post("/api/chat", json={
                "question": "How much is delivery?", "reply_language": "ar-EG"}).json()
            self.assertEqual(arabic["language"], "ar-EG")
            self.assertEqual(arabic["dir"], "rtl")
            self.assertIn("20 جنيه", arabic["answer"])
            msa = client.post("/api/chat", json={
                "question": "Where is my order 654?", "reply_language": "ar-MSA"}).json()
            self.assertEqual(msa["language"], "ar-MSA")
            self.assertIn("لا يملك", msa["answer"])
            invalid = client.post("/api/chat", json={
                "question": "التوصيل بكام؟", "reply_language": "fr"})
            self.assertEqual(invalid.status_code, 422)
            self.assertIn("errors", invalid.json())


if __name__ == "__main__":
    unittest.main()
