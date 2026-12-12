"""Return-cost clarification and customer-facing rendering regressions."""
from dataclasses import asdict, replace
import hashlib
import json
import re
import unittest
from unittest.mock import patch

from backend.api_runtime import RagRuntime
from backend.rag.config import Config
from backend.rag.presentation import PresentationError, render_fact
from backend.rag.routing import _return_cost_ambiguity


class ReturnCostTests(unittest.TestCase):
    def setUp(self):
        self.runtime = RagRuntime(Config())

    def with_all_candidates(self):
        self.runtime._ensure_index = lambda: None
        self.runtime.retriever.candidates = lambda _: [
            {**asdict(passage), 'score': .9} for passage in self.runtime.corpus.passages
        ]

    def test_ambiguous_return_cost_is_localized_and_does_not_invent_a_fee(self):
        cases = (
            ('what is the return cost?', 'auto', 'en', 'return fee'),
            ('بكام الترجيع؟', 'auto', 'ar-EG', 'رسوم إرجاع'),
            ('ما تكلفة الإرجاع؟', 'auto', 'ar-MSA', 'تأكيد رسوم'),
            ('how much is a return?', 'ar-EG', 'ar-EG', 'رسوم إرجاع'),
            ('what is the refund amount?', 'auto', 'en', 'refunded'),
            ('What is the return fee for a damaged item?', 'en', 'en', 'return fee'),
        )
        with patch.object(self.runtime, '_ensure_index', side_effect=AssertionError('must not retrieve')):
            for question, requested, expected, wording in cases:
                with self.subTest(question=question, language=requested):
                    result = self.runtime.chat(question, requested)
                    self.assertEqual(result['status'], 'clarification')
                    self.assertEqual(result['reason'], 'return_cost_clarification')
                    self.assertTrue(result['abstained'])
                    self.assertEqual(result['language'], expected)
                    self.assertEqual(result['dir'], 'ltr' if expected == 'en' else 'rtl')
                    self.assertIn(wording, result['answer'])
                    self.assertNotRegex(result['answer'], r'\d')
                    self.assertNotIn(result['notice'], result['answer'])
                    self.assertEqual(result['data_kind'], 'fictional_demo')
                    self.assertEqual(result['sources'], [])
                    self.assertEqual(result['fact_ids'], [])

    def test_specific_refund_amounts_stay_evidence_grounded(self):
        self.with_all_candidates()
        cases = (
            ('What is the refund amount for a damaged item?', 'fact-refund-missing',
             ('24 hours', 'affected item', 'tax', 'not the delivery fee')),
            ('How much is refunded if the whole order was not delivered?', 'fact-refund-not-delivered',
             ('support confirms', 'full amount paid', 'including delivery', '24 hours')),
            ('How much is refunded when the restaurant cancels my order?', 'fact-cancel-refund',
             ('full amount paid', 'delivery fees actually paid')),
            ('كم المبلغ المسترد إذا كان الصنف تالفاً؟', 'fact-refund-missing',
             ('24 ساعة', 'الصنف المتأثر', 'ضريبته', 'مش رسوم التوصيل')),
        )
        for question, fact_id, fragments in cases:
            with self.subTest(question=question):
                result = self.runtime.chat(question)
                self.assertEqual(result['status'], 'answered')
                self.assertEqual(result['fact_ids'], [fact_id])
                self.assertEqual(len(result['sources']), 1)
                for fragment in fragments:
                    self.assertIn(fragment, result['answer'])
                self.assertNotIn('20 EGP', result['answer'])

    def test_chat_api_returns_the_clarification_and_structured_provenance(self):
        from fastapi.testclient import TestClient
        from backend.main import create_app
        with TestClient(create_app()) as client:
            response = client.post('/api/chat', json={'question': 'what is the return cost?'})
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body['status'], 'clarification')
        self.assertEqual(body['language'], 'en')
        self.assertIn('return fee', body['answer'])
        self.assertTrue(body['mock'])
        self.assertEqual(body['data_kind'], 'fictional_demo')
        self.assertTrue(body['notice'])
        self.assertNotIn(body['notice'], body['answer'])

    def test_mixed_question_does_not_turn_delivery_fee_into_return_fee(self):
        self.with_all_candidates()
        result = self.runtime.chat('What is the return cost and the delivery fee?')
        self.assertEqual(result['status'], 'partial')
        self.assertEqual(result['fact_ids'], ['fact-delivery-fee'])
        self.assertIn('delivery fee is 20 EGP', result['answer'])
        self.assertIn("can't confirm a return fee", result['answer'])
        self.assertIn('clarification_needed', result['missing'])

    def test_mixed_question_keeps_clarification_during_retrieval_outage(self):
        with patch.object(self.runtime, '_ensure_index', side_effect=RuntimeError('unavailable')):
            result = self.runtime.chat('What is the return cost and the delivery fee?')
        self.assertEqual(result['status'], 'unavailable')
        self.assertIn("can't confirm a return fee", result['answer'])
        self.assertNotIn('20', result['answer'])
        self.assertEqual(result['sources'], [])

    def test_operation_limitation_and_service_switch_take_precedence(self):
        result = self.runtime.chat('Refund my order and what is the return cost?')
        self.assertEqual(result['status'], 'clarification')
        self.assertIn('cannot approve, execute or process', result['answer'])
        disabled = RagRuntime(replace(Config(), service_enabled=False))
        self.assertEqual(disabled.chat('what is the return cost?')['status'], 'unavailable')

    def test_other_topics_and_specific_scenarios_do_not_become_return_fees(self):
        for question in ('How much is delivery?', 'How long does a refund take?',
                         'قرار الاسترداد بياخد وقت قد إيه؟',
                         'الاسترداد على الكارت بياخد كام يوم؟',
                         'الاسترداد خلال كم ساعة؟',
                         'How much is a refund for a damaged item?',
                         'How much does the subscription cost?',
                         'لغيت الاشتراك الفلوس هترجع امتى؟'):
            with self.subTest(question=question):
                self.assertFalse(_return_cost_ambiguity(question))


class FactPresentationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runtime = RagRuntime(Config())
        cls.by_id = {fact.id: fact for fact in cls.runtime.catalog.facts}

    def test_every_active_fact_is_rendered_in_each_language_without_losing_numbers(self):
        forbidden = re.compile(r'\b(?:demo|fictional|mock)\b|ديمو|خيال|وهمي|العرض التجريبي|نسخة تجريبية|التجريبية', re.I)
        for fact in self.runtime.catalog.facts:
            for language in ('ar-EG', 'ar-MSA', 'en'):
                with self.subTest(fact=fact.id, language=language):
                    original = fact.render(language)
                    rendered = render_fact(fact, language)
                    self.assertNotRegex(rendered, forbidden)
                    self.assertEqual(set(re.findall(r'\d+', original)), set(re.findall(r'\d+', rendered)))
        # The absence of a free trial is a real policy condition, not a demo notice.
        self.assertIn('no free trial', render_fact(self.by_id['fact-pro-price'], 'en'))
        self.assertIn('فترة تجريبية مجانية', render_fact(self.by_id['fact-pro-price'], 'ar-EG'))

    def test_non_operational_paths_still_disclose_important_limits(self):
        expected = {
            'fact-support-channel': ('not working', 'no support chat is connected'),
            'fact-support-hours': ('no support chat is connected',),
            'fact-order-steps': ('not an implemented screen',),
            'fact-tracking-path': ('cannot access',),
            'fact-delivery-late': ('no support chat is connected',),
            'fact-cancel-before': ('cannot cancel',),
            'fact-payment-methods': ('no payment gateway is connected',),
            'fact-payment-wallet': ('cannot view the balance',),
            'fact-refund-steps': ('no support chat is connected', 'cannot process a refund'),
            'fact-refund-timing': ('5 business days', 'excluding official holidays', 'cannot process a refund'),
            'fact-pro-price': ('59 EGP', 'no free trial', 'cannot activate'),
            'fact-pro-cancel': ('30-day', 'no subscription screen is implemented'),
        }
        for fact_id, fragments in expected.items():
            with self.subTest(fact=fact_id):
                rendered = render_fact(self.by_id[fact_id], 'en').lower()
                for fragment in fragments:
                    self.assertIn(fragment.lower(), rendered)

    def test_changed_or_unreviewed_renderings_fail_closed(self):
        support = self.by_id['fact-support-channel']
        changed = replace(support, renderings={**support.renderings, 'en': 'A changed demo support policy.'})
        with self.assertRaises(PresentationError):
            render_fact(changed, 'en')
        renewal = self.by_id['fact-pro-cancel']
        changed_renewal = replace(renewal, renderings={**renewal.renderings, 'en': renewal.render('en') + ' changed'})
        with self.assertRaises(PresentationError):
            render_fact(changed_renewal, 'en')
        unknown = replace(support, id='new-policy-fact', renderings={**support.renderings, 'en': 'The demo does this.'})
        with self.assertRaises(PresentationError):
            render_fact(unknown, 'en')

    def test_unreviewed_selected_fact_returns_unavailable_without_leaking_text(self):
        runtime = RagRuntime(Config())
        fact = self.by_id['fact-support-channel']
        changed = replace(fact, renderings={**fact.renderings, 'en': 'A changed demo support policy.'})
        runtime.catalog = replace(runtime.catalog, facts=tuple(
            changed if f.id == fact.id else f for f in runtime.catalog.facts
        ))
        runtime._ensure_index = lambda: None
        runtime.retriever.candidates = lambda _: [
            {**asdict(passage), 'score': .9} for passage in runtime.corpus.passages
        ]
        result = runtime.chat('Where can I contact support?', 'en')
        self.assertEqual(result['status'], 'unavailable')
        self.assertEqual(result['reason'], 'pipeline_unavailable:PresentationError')
        self.assertEqual(result['sources'], [])
        self.assertNotIn('demo', result['answer'].lower())
        self.assertTrue(result['notice'])

    def test_active_sources_still_match_frozen_company_and_recorded_byte_hashes(self):
        from pathlib import Path
        root = Path(__file__).resolve().parents[2]
        frozen = json.loads((root / 'data/sft/policies_frozen.json').read_text(encoding='utf-8'))
        self.assertEqual(self.runtime.corpus.company_name, frozen['company_name'])
        for path in (root / 'backend/data/talabat_kb.json', root / 'backend/data/releases/expanded_v1/talabat_kb.json'):
            kb = json.loads(path.read_text(encoding='utf-8'))
            source = root / kb['facts_source']['document_ref']
            self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), kb['facts_source']['sha256'])


if __name__ == '__main__':
    unittest.main()
