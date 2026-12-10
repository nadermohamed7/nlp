"""Software behavior with artificial documents, never Talabat policy ground truth."""
from dataclasses import asdict, replace
import json
import os
from pathlib import Path
import tempfile
import unittest

from backend.rag.answering import answer
from backend.rag.cli import main
from backend.rag.config import BACKEND, Config
from backend.rag.evaluation import evaluate
from backend.rag.ingestion import Corpus, Passage, load_corpus
from backend.rag.normalization import normalize
from backend.rag.ollama import Ollama, ProviderError
from backend.rag.retrieval import Retriever

DRAFT_KB = BACKEND / "data/archive/phase1_drafts/talabat_kb.json"
DRAFT_EVAL = BACKEND / "data/archive/phase1_drafts/eval.json"


def fixture(identifier="fixture-alpha", text="مستند تجريبي: كلمة ألفا.", topic="fixture"):
    return Passage(identifier, topic, "مستند تجريبي", text,
                   {"url": None, "section": "synthetic fixture", "evidence_type": "approved_project_document",
                    "document_ref": "test-only://artificial-document", "reviewed_by": "automated fixture",
                    "accessed_on": "2026-01-01"}, "2026-01-01")


class FakeOllama:
    def __init__(self, selection='{"selected_ids": ["fixture-alpha"]}'):
        self.selection, self.calls = selection, []

    def model_identity(self, model):
        return "synthetic-model-digest"

    def embed(self, texts, model):
        self.calls.append(("embed", texts))
        return [[1.0, 0.0] if "الفا" in text else [0.0, 1.0] for text in texts]

    def chat(self, messages, model, structured=False):
        self.calls.append(("chat", messages))
        return self.selection


class RagTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Keep generated index fixtures in an ignored, unique workspace directory.
        # No user artifacts or existing collections are deleted.
        cls.work = Path(tempfile.mkdtemp(prefix=".test-chroma-", dir=BACKEND))

    def setUp(self):
        self.config = Config(index_path=self.work / self._testMethodName, provider="extractive")

    def write_json(self, name, data):
        path = self.work / (self._testMethodName + name + ".json")
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return path

    def kb(self, rows):
        return self.write_json("kb", {"market": "EG", "language": "ar-EG", "entries": rows})

    def test_current_drafts_excluded_and_no_model_call(self):
        corpus = load_corpus(DRAFT_KB)
        self.assertEqual(len(corpus.passages), 0)
        self.assertEqual(len(corpus.excluded), 10)
        model = FakeOllama()
        retriever = Retriever(corpus, self.config, model)
        for question in ("فلوسي هترجع إمتى؟", "برو بكام؟", "أوردر 123 وصل فين؟", "اديني كود خصم", "الطقس عامل إيه؟"):
            result = answer(question, retriever, self.config, model)
            self.assertTrue(result["abstained"])
            self.assertEqual(result["sources"], [])
            self.assertEqual(result["retrieved_ids"], [])
        self.assertEqual(model.calls, [])
        self.assertFalse(self.config.index_path.exists())

    def test_approval_status_alone_cannot_promote_excerpt(self):
        row = json.loads(DRAFT_KB.read_text(encoding="utf-8"))["entries"][0]
        row["status"] = "reviewed_approved"
        corpus = load_corpus(self.kb([row]))
        self.assertEqual(corpus.passages, [])
        self.assertEqual(corpus.excluded[0]["reason"], "unverified_source_type")

    def test_approved_document_gate_and_placeholder_gate(self):
        row = {**asdict(fixture()), "status": "reviewed_approved"}
        self.assertEqual(len(load_corpus(self.kb([row])).passages), 1)
        row["title"] = "PLACEHOLDER needs approval"
        self.assertEqual(load_corpus(self.kb([row])).passages, [])

    def test_official_source_requires_egypt_and_review_metadata(self):
        row = {**asdict(fixture()), "status": "reviewed_approved"}
        row["source"].update(url="https://www.talabat.com/uae/faq", evidence_type="official_full_page")
        self.assertEqual(load_corpus(self.kb([row])).passages, [])
        row["source"]["url"] = "https://www.talabat.com/egypt/faq"
        self.assertEqual(len(load_corpus(self.kb([row])).passages), 1)
        del row["source"]["reviewed_by"]
        self.assertEqual(load_corpus(self.kb([row])).passages, [])

    def test_duplicate_ids_fail(self):
        row = {**asdict(fixture()), "status": "reviewed_approved"}
        with self.assertRaises(ValueError):
            load_corpus(self.kb([row, row]))

    def test_normalization_is_local_and_idempotent(self):
        original = "  إزَّاي أَلْفَاـ  في\nمَصر؟  "
        self.assertEqual(normalize(original), "ازاي الفا في مصر؟")
        self.assertEqual(normalize(normalize(original)), normalize(original))
        self.assertIn("إ", original)

    def test_chroma_matching_threshold_sources_and_stable_ids(self):
        model = FakeOllama()
        corpus = Corpus([fixture(), fixture("fixture-beta", "مستند تجريبي: كلمة بيتا.")], [])
        retriever = Retriever(corpus, self.config, model)
        hits = retriever.retrieve("ألفا")
        self.assertEqual([h["id"] for h in hits], ["fixture-alpha"])
        self.assertEqual(hits[0]["source"], corpus.passages[0].source)
        self.assertEqual(retriever.build()["indexed"], 2)
        self.assertEqual(retriever.collection.count(), 2)
        only_alpha = Retriever(Corpus([fixture()], []), self.config, model)
        self.assertEqual(only_alpha.retrieve("سؤال غير متعلق"), [])

    @unittest.skipUnless(os.getenv("RUN_LOCAL_OLLAMA_TESTS") == "1", "explicit local model test is opt-in")
    def test_local_embedding_chroma_round_trip(self):
        # Identity lookup and unrelated-text rejection with a real local embedding.
        # This artificial one-document check is not a semantic retrieval benchmark.
        config = replace(self.config, embedding_model="embeddinggemma:300m-qat-q4_0", min_similarity=0.99)
        model = Ollama(config.ollama_url, config.timeout)
        passage = fixture()
        retriever = Retriever(Corpus([passage], []), config, model)
        hits = retriever.retrieve(passage.title + " " + passage.text)
        self.assertEqual([h["id"] for h in hits], [passage.id])
        self.assertEqual(retriever.retrieve("Quantum mechanics and interstellar spectroscopy"), [])

    def test_changed_approval_uses_new_index(self):
        model = FakeOllama()
        first = Retriever(Corpus([fixture()], []), self.config, model)
        first.build()
        other = Retriever(Corpus([fixture("replacement")], []), self.config, model)
        other.build()
        self.assertNotEqual(first.collection.name, other.collection.name)
        self.assertEqual(other.collection.get(include=[])["ids"], ["replacement"])
        revoked = Retriever(Corpus([], [{"id": "fixture-alpha", "reason": "revoked"}]), self.config, model)
        self.assertEqual(revoked.retrieve("ألفا"), [])

    def test_corrupted_index_source_is_refused(self):
        model = FakeOllama()
        corpus = Corpus([fixture()], [])
        retriever = Retriever(corpus, self.config, model)
        retriever.build()
        retriever.collection.update(ids=[fixture().id], metadatas=[{"source": "{}"}])
        with self.assertRaises(ValueError):
            Retriever(corpus, self.config, model).build()

    def test_provider_disabled_does_not_retrieve(self):
        model = FakeOllama()
        config = replace(self.config, provider="disabled")
        result = answer("ألفا", Retriever(Corpus([fixture()], []), config, model), config, model)
        self.assertEqual(result["reason"], "provider_disabled")
        self.assertEqual(model.calls, [])

    def test_model_only_selects_approved_text(self):
        model = FakeOllama('{"selected_ids": ["fixture-alpha"], "answer": "INVENTED POLICY"}')
        config = replace(self.config, provider="ollama")
        retriever = Retriever(Corpus([fixture()], []), config, model)
        result = answer("ألفا", retriever, config, model)
        self.assertEqual(result["answer"], fixture().text)
        self.assertNotIn("INVENTED", result["answer"])

    def test_bad_model_output_abstains(self):
        config = replace(self.config, provider="ollama")
        for selection in ('{"selected_ids": ["kb-009"]}', 'not JSON', '{"selected_ids": []}', 'null'):
            model = FakeOllama(selection)
            retriever = Retriever(Corpus([fixture()], []), config, model)
            self.assertTrue(answer("ألفا", retriever, config, model)["abstained"])

    def test_provider_failure_abstains(self):
        class Broken(FakeOllama):
            def embed(self, texts, model):
                raise ProviderError("server unavailable")
        model = Broken()
        result = answer("ألفا", Retriever(Corpus([fixture()], []), self.config, model), self.config, model)
        self.assertTrue(result["abstained"])
        self.assertEqual(result["sources"], [])

    def test_support_direction_requires_approved_passage(self):
        support = fixture("support-fixture", "قناة تجريبية وهمية للاختبار فقط.", "support")
        config = replace(self.config, provider="disabled")
        result = answer("?", Retriever(Corpus([support], []), config, FakeOllama()), config, FakeOllama())
        self.assertIn(support.text, result["answer"])
        self.assertEqual(result["sources"][0]["id"], support.id)

    def test_draft_evaluation_never_scored(self):
        model = FakeOllama()
        retriever = Retriever(load_corpus(DRAFT_KB), self.config, model)
        report = evaluate(DRAFT_EVAL, retriever, self.config, model)
        self.assertEqual(report["scored"], 0)
        self.assertEqual(report["skipped"], 10)
        self.assertIsNone(report["retrieval_metrics"]["hit_at_k"])
        self.assertTrue(all(r["diagnostic"]["abstained"] for r in report["results"]))

    def test_fixture_evaluation_separates_answerable_and_unanswerable(self):
        model = FakeOllama()
        corpus = Corpus([fixture()], [])
        retriever = Retriever(corpus, self.config, model)
        data = {"accuracy_evaluation_ready": True, "status": "reviewed_approved",
                "corpus_fingerprint": corpus.fingerprint, "items": [
                    {"id": "a", "question": "ألفا", "expected_answer": fixture().text,
                     "relevant_kb_ids": [fixture().id], "answerable": True, "status": "reviewed_approved"},
                    {"id": "u", "question": "سؤال تاني", "expected_answer": "امتناع تجريبي",
                     "relevant_kb_ids": [], "answerable": False, "status": "reviewed_approved"}]}
        report = evaluate(self.write_json("eval", data), retriever, self.config, model)
        self.assertEqual(report["scored"], 2)
        self.assertEqual(report["retrieval_metrics"]["answerable_count"], 1)
        self.assertEqual(report["retrieval_metrics"]["unanswerable_count"], 1)
        self.assertEqual(report["retrieval_metrics"]["hit_at_k"], 1)
        self.assertEqual(report["retrieval_metrics"]["false_positive_rate"], 0)
        data["corpus_fingerprint"] = "outdated"
        self.assertEqual(evaluate(self.write_json("stale", data), retriever, self.config, model)["scored"], 0)

    def test_no_cloud_origins_or_cloud_models(self):
        for url in ("https://ollama.com", "http://example.com", "http://user:secret@localhost:11434", "http://localhost:11434/path"):
            with self.assertRaises(ValueError):
                Ollama(url)
        with self.assertRaises(ProviderError):
            Ollama().model_identity("example:cloud")

    def test_invalid_config_rejected(self):
        for kwargs in ({"top_k": 0}, {"min_similarity": float("nan")}, {"provider": "cloud"}):
            with self.assertRaises(ValueError):
                Config(**kwargs)

    def test_demo_source_integrity_and_labels(self):
        corpus = load_corpus(Config().kb_path)
        self.assertTrue(corpus.is_mock)
        self.assertEqual(len(corpus.passages), 10)
        self.assertFalse(corpus.excluded)
        self.assertTrue(all(p.mock and p.source["evidence_type"] == "mock_demo_policy" for p in corpus.passages))
        data = json.loads(Config().kb_path.read_text(encoding="utf-8"))
        data["entries"][0]["text"] = "made up after approval"
        invalid = load_corpus(self.write_json("tampered", data))
        self.assertEqual(len(invalid.passages), 9)
        self.assertEqual(invalid.excluded[0]["reason"], "demo_policy_content_mismatch")
        data["entries"][1]["source"]["sha256"] = "outdated"
        self.assertEqual(len(load_corpus(self.write_json("stale", data)).passages), 8)

    def test_demo_cannot_masquerade_as_real_data(self):
        data = json.loads(Config().kb_path.read_text(encoding="utf-8"))
        del data["data_kind"]
        self.assertEqual(load_corpus(self.write_json("fake_real", data)).passages, [])

    def test_all_mock_answers_include_fictional_notice(self):
        corpus = load_corpus(Config().kb_path)
        config = replace(self.config, provider="disabled")
        result = answer("سؤال", Retriever(corpus, config, FakeOllama()), config, FakeOllama())
        self.assertTrue(result["mock"])
        self.assertIn(corpus.disclaimer, result["answer"])
        self.assertIn("مش سياسات طلبات", result["answer"])

    def test_real_talabat_question_declined_in_demo(self):
        corpus = load_corpus(Config().kb_path)
        model = FakeOllama()
        result = answer("سياسة Talabat الحقيقية إيه؟", Retriever(corpus, self.config, model), self.config, model)
        self.assertTrue(result["abstained"])
        self.assertEqual(result["reason"], "fictional_company_only")
        self.assertEqual(model.calls, [])

    def test_bank_authentication_is_not_inferred_from_card_policy(self):
        corpus = load_corpus(Config().kb_path)
        model = FakeOllama()
        for question in ("What does my 3DS challenge require?", "رمز التحقق البنكي بيتحدد إزاي؟", "طول OTP كام؟"):
            result = answer(question, Retriever(corpus, self.config, model), self.config, model)
            self.assertTrue(result["abstained"])
            self.assertEqual(result["reason"], "bank_authentication_not_in_demo_policies")
        self.assertEqual(model.calls, [])

    def test_mock_unknown_question_requires_explicit_answerability(self):
        corpus = load_corpus(Config().kb_path)
        model = FakeOllama('{"answerable": false, "selected_ids": ["demo-kb-003"]}')
        config = replace(self.config, provider="ollama")
        class Retrieved:
            def __init__(self):
                self.corpus = corpus
            def retrieve(self, question):
                return [{**asdict(corpus.passages[2]), "score": 0.99}]
        result = answer("مكان المندوب دلوقتي؟", Retrieved(), config, model)
        self.assertTrue(result["abstained"])
        self.assertEqual(result["reason"], "unsupported_by_demo_policies")

    def test_mock_supported_answer_uses_approved_text_and_disclaimer(self):
        corpus = load_corpus(Config().kb_path)
        model = FakeOllama('{"answerable": true, "selected_ids": ["demo-kb-001"]}')
        config = replace(self.config, provider="ollama")
        class Retrieved:
            def __init__(self):
                self.corpus = corpus
            def retrieve(self, question):
                return [{**asdict(corpus.passages[0]), "score": 0.99}]
        result = answer("الدعم منين؟", Retrieved(), config, model)
        self.assertFalse(result["abstained"])
        self.assertEqual(result["answer"], corpus.disclaimer + "\n" + corpus.passages[0].text)

    def test_adapter_rejects_nonfinite_vectors_and_incomplete_chat(self):
        class Stub(Ollama):
            def model_identity(self, model):
                return "test"

            def request(self, endpoint, payload=None):
                if endpoint == "/api/embed":
                    return {"embeddings": [[float("nan"), 0]]}
                return {"done": False, "message": {"content": "partial"}}
        with self.assertRaises(ProviderError):
            Stub().embed(["test"], "test")
        with self.assertRaises(ProviderError):
            Stub().chat([{"role": "user", "content": "test"}], "test")

    def test_qwen_non_thinking_control_preserves_user_text(self):
        class Stub(Ollama):
            def model_identity(self, model):
                return "test"
            def request(self, endpoint, payload=None):
                self.payload = payload
                return {"done": True, "done_reason": "stop", "message": {"content": "أهلاً"}}
        original = [{"role": "user", "content": "النص الأصلي"}]
        model = Stub()
        self.assertEqual(model.chat(original, "qwen3:4b"), "أهلاً")
        self.assertEqual(original, [{"role": "user", "content": "النص الأصلي"}])
        self.assertEqual(model.payload["messages"][-1], original[0])
        self.assertIn("/no_think", model.payload["messages"][0]["content"])
        self.assertFalse(model.payload["think"])

    def test_token_limit_output_is_not_accepted_as_complete(self):
        class Stub(Ollama):
            def model_identity(self, model):
                return "test"
            def request(self, endpoint, payload=None):
                return {"done": True, "done_reason": "length", "message": {"content": "truncated"}}
        with self.assertRaises(ProviderError):
            Stub().chat([{"role": "user", "content": "test"}], "test")

    def test_cli_refuses_to_overwrite(self):
        path = self.write_json("output", {"existing": True})
        with self.assertRaises(SystemExit):
            main(["--output", str(path), "audit"])
        self.assertEqual(json.loads(path.read_text()), {"existing": True})


if __name__ == "__main__":
    unittest.main()
