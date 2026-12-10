"""Release-path integration contracts; no model transport is simulated as a refusal."""
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from backend.api_runtime import RagRuntime
from backend.rag.config import Config, BACKEND
from backend.rag.evaluation import evaluate
from backend.tests.test_api import FakeClients, FakeRetriever

class ApprovedRuntimeTests(unittest.TestCase):
    def runtime(self, **overrides):
        factory = FakeClients()
        factory.missing = {"", "qwen2.5:1.5b"}
        runtime = RagRuntime(replace(Config(), chat_model="", **overrides),
                             client_factory=factory, retriever_factory=FakeRetriever)
        runtime.client.chat = lambda *a, **k: self.fail("Release must never call chat")
        return runtime, factory

    def test_missing_chat_and_disabled_generation_allow_templates_and_readiness(self):
        runtime, _ = self.runtime()
        runtime.initialize()
        self.assertFalse(runtime.health()["rag_ready"])
        runtime.chat("التوصيل بكام؟")
        self.assertTrue(runtime.health()["rag_ready"])
        self.assertFalse(runtime.health()["chat_model_required"])
        result = runtime.chat("التوصيل بكام؟")
        self.assertEqual(result["reason"], "approved_facts_only")
        self.assertIn("fact-delivery-fee", result["fact_ids"])

    def test_whole_service_switch_stops_templates_without_embedding(self):
        runtime, _ = self.runtime(service_enabled=False)
        runtime.initialize()
        self.assertEqual(runtime.chat("التوصيل بكام؟")["status"], "unavailable")
        self.assertEqual(runtime.retriever.build_calls, 0)

    def test_evaluation_uses_runtime_and_catalog_and_no_chat(self):
        runtime, _ = self.runtime()
        from dataclasses import asdict
        runtime.retriever.candidates = lambda question: [{**asdict(p), "score": .9} for p in runtime.corpus.passages]
        with patch.object(runtime, "chat", wraps=runtime.chat) as call:
            report = evaluate(BACKEND / "data/calibration_facts.json", runtime.retriever,
                              runtime.config, runtime.client, runtime=runtime)
        self.assertEqual(call.call_count, 10)
        self.assertEqual(report["answering_mode"], "approved_facts")
        for row in report["results"][:8]:
            self.assertEqual(row["answer_review"]["actual"]["reason"], "approved_facts_only")
            self.assertFalse(row["answer_review"]["actual"]["abstained"])
        e6 = report["results"][5]["answer_review"]["actual"]
        self.assertEqual(e6["status"], "answered")
        self.assertEqual(e6["fact_ids"], ["fact-refund-missing"])

    def test_embedding_outage_is_not_correct_unsupported_and_recovers(self):
        runtime, factory = self.runtime()
        factory.down = True
        report = evaluate(BACKEND / "data/calibration_facts.json", runtime.retriever,
                          runtime.config, runtime.client, runtime=runtime)
        self.assertEqual(report["execution_errors"], 8)
        self.assertEqual(report["metrics"]["correct_unsupported"], 2)
        self.assertEqual(report["metrics"]["passed"], 2)
        self.assertEqual(report["results"][8]["answer_review"]["actual"]["status"], "unsupported")
        factory.down = False
        self.assertEqual(runtime.chat("التوصيل بكام؟")["reason"], "approved_facts_only")

    def test_invalid_catalog_fails_closed_without_legacy_selector(self):
        from backend.rag.answering import answer
        runtime, _ = self.runtime()
        config = replace(runtime.config, kb_path=Path("missing-catalog.json"))
        result = answer("التوصيل بكام؟", runtime.retriever, config, runtime.client)
        self.assertEqual(result["status"], "unavailable")

    def test_direct_evaluator_uses_runtime_and_outages_fail_refusals(self):
        runtime, factory = self.runtime()
        factory.down = True
        report = evaluate(BACKEND / "data/calibration_facts.json", runtime.retriever,
                          runtime.config, runtime.client)
        self.assertEqual(report["execution_errors"], 8)
        self.assertEqual(report["metrics"]["correct_unsupported"], 2)

    def test_automatic_english_is_preserved_on_initialization_outage(self):
        runtime, factory = self.runtime()
        factory.down = True
        result = runtime.chat("What is the delivery fee?")
        self.assertEqual(result["status"], "unavailable")
        self.assertEqual(result["language"], "en")
        self.assertEqual(result["dir"], "ltr")

    def test_cli_ask_and_evaluate_use_the_runtime(self):
        from backend.rag.cli import main
        runtime, _ = self.runtime()
        with patch("backend.rag.cli.RagRuntime", return_value=runtime), patch("builtins.print"):
            self.assertEqual(main(["ask", "التوصيل بكام؟"]), 0)
            self.assertEqual(main(["evaluate", "--eval", str(BACKEND / "data/calibration_facts.json")]), 0)

if __name__ == "__main__":
    unittest.main()
