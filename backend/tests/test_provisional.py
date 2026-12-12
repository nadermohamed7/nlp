from dataclasses import replace
import unittest
from unittest.mock import Mock

from backend.api_runtime import RagRuntime
from backend.rag.config import Config
from backend.rag.provisional import rejection, rewrite
from backend.tests.test_api import FakeClients, FakeRetriever


class ProvisionalTests(unittest.TestCase):
    def result(self):
        return {'answer': 'The standard delivery fee is 20 EGP per order.', 'status': 'answered',
                'abstained': False, 'language': 'en', 'reason': 'approved_facts_only',
                'fact_ids': ['fee'], 'sources': [{'id': 'policy'}]}

    def test_valid_model_reply_retains_source_metadata(self):
        original = self.result()
        client = Mock()
        client.chat.return_value = original['answer']
        result, outcome = rewrite('Delivery fee?', original, client, 'kareem-hf-provisional')
        self.assertEqual(outcome, 'accepted')
        prompt = client.chat.call_args.args[0][0]['content']
        self.assertIn('Osama', prompt)
        self.assertIn('separate chat banner', prompt)
        self.assertEqual(result['reason'], 'provisional_model_answer')
        self.assertEqual(result['fact_ids'], original['fact_ids'])
        self.assertEqual(original['reason'], 'approved_facts_only')

    def test_bad_currency_or_number_returns_the_approved_answer(self):
        for candidate in ('The standard delivery fee is $20 per order.',
                          'The standard delivery fee is 59 EGP per order.'):
            client = Mock()
            client.chat.return_value = candidate
            result, outcome = rewrite('Delivery fee?', self.result(), client, 'model')
            self.assertEqual(result['answer'], self.result()['answer'])
            self.assertNotEqual(outcome, 'accepted')
            self.assertTrue(result['reason'].startswith('provisional_fallback:'))

    def test_localized_arabic_generation_preserves_evidence_and_validates_amounts(self):
        for language in ('ar-EG', 'ar-MSA'):
            original = {**self.result(), 'language': language, 'answer': 'رسوم التوصيل 20 جنيه.'}
            client = Mock()
            client.chat.return_value = original['answer']
            result, outcome = rewrite('ما رسوم التوصيل؟', original, client, 'model')
            self.assertEqual(outcome, 'accepted')
            self.assertEqual(result['answer'], original['answer'])
            self.assertEqual(result['fact_ids'], original['fact_ids'])
            self.assertEqual(result['sources'], original['sources'])
            client.chat.return_value = 'رسوم التوصيل 59 جنيه.'
            result, outcome = rewrite('ما رسوم التوصيل؟', original, client, 'model')
            self.assertEqual(outcome, 'numbers_changed_or_omitted')
            self.assertEqual(result['answer'], original['answer'])

    def test_no_handoff_and_correctly_negated_capability_limit(self):
        source = 'I cannot transfer you to a support agent.'
        self.assertEqual(rejection(source, source, 'en'), None)
        self.assertEqual(rejection('السعر 59 دولار.', 'السعر 59 جنيه.', 'ar-EG'), 'currency_changed')
        self.assertEqual(rejection('I can transfer you to a support agent.', source, 'en'), 'unsupported_action_or_handoff')

    def test_unsupported_route_never_calls_generation(self):
        original = {**self.result(), 'status': 'unsupported', 'abstained': True}
        client = Mock()
        result, outcome = rewrite('Cancel my order', original, client, 'model')
        self.assertIs(result, original)
        self.assertEqual(outcome, 'not_attempted')
        client.chat.assert_not_called()

    def test_missing_model_keeps_factual_service_available(self):
        client = Mock()
        client.chat.side_effect = RuntimeError('Model missing')
        result, outcome = rewrite('Delivery fee?', self.result(), client, 'model')
        self.assertEqual(result['answer'], self.result()['answer'])
        self.assertEqual(outcome, 'model_unavailable_RuntimeError')

    def test_checked_in_runtime_uses_the_requested_model_and_expanded_corpus(self):
        from unittest.mock import patch
        from backend.rag.ingestion import load_corpus
        from backend.rag.facts import load_catalog
        with patch.dict('os.environ', {}, clear=True):
            config = Config.from_env()
        self.assertEqual(config.chat_model, 'kareem-hf-provisional:latest')
        self.assertEqual(config.chat_generation, 'provisional')
        corpus = load_corpus(config.kb_path)
        self.assertEqual(len(corpus.passages), 60)
        self.assertEqual(len(load_catalog(config.kb_path, corpus).facts), 132)

    def test_config_requires_a_named_model_for_the_provisional_mode(self):
        with self.assertRaises(ValueError):
            Config(chat_generation='provisional')

    def test_runtime_tracks_actual_generation_and_keeps_no_action_routes(self):
        factory = FakeClients()
        runtime = RagRuntime(replace(Config(), chat_generation='provisional', chat_model='kareem-hf-provisional'),
                             client_factory=factory, retriever_factory=FakeRetriever)
        runtime.client.chat = Mock(return_value=self.result()['answer'])
        response = runtime.chat('What is the delivery fee?', 'en')
        self.assertEqual(response['reason'], 'provisional_model_answer')
        self.assertEqual(runtime.generation_stats['accepted'], 1)
        self.assertTrue(runtime.generation_inference_checked)
        runtime.client.chat.reset_mock()
        runtime.chat('Cancel my order', 'en')
        runtime.client.chat.assert_not_called()


if __name__ == '__main__':
    unittest.main()
