"""Evidence eligibility, no-policy-dump and failure recovery regressions."""
from dataclasses import asdict, replace
from unittest.mock import patch
import unittest

from backend.api_runtime import RagRuntime
from backend.rag.config import Config
from backend.rag.answering import answer
from backend.rag.ollama import Ollama
from backend.rag.retrieval import Retriever


class EvidenceTests(unittest.TestCase):
    def test_no_candidate_or_wrong_policy_cannot_produce_fee(self):
        runtime=RagRuntime(Config())
        for ids in ([], ['demo-kb-001']):
            runtime._ensure_index=lambda:None
            runtime.retriever.candidates=lambda q:[{**asdict(p),'score':.9} for p in runtime.corpus.passages if p.id in ids]
            result=runtime.chat('التوصيل بكام؟')
            self.assertTrue(result['abstained'])
            self.assertEqual(result['fact_ids'],[])
            self.assertNotIn('20', result['answer'])

    def test_focused_fee_and_multifacet_selection(self):
        runtime=RagRuntime(Config())
        runtime._ensure_index=lambda:None
        runtime.retriever.candidates=lambda q:[{**asdict(p),'score':.9} for p in runtime.corpus.passages]
        for q,ids in [('التوصيل بكام؟',['fact-delivery-fee']),('الاشتراك بكام؟',['fact-pro-price']),
                      ('How much is delivery and how long does it take?',['fact-delivery-fee','fact-delivery-time'])]:
            result=runtime.chat(q)
            self.assertEqual(result['fact_ids'],ids)
            self.assertEqual(result['status'],'answered')
        context=[{'policy_ids':['demo-kb-004'],'fact_ids':['fact-delivery-fee']}]
        runtime.chat('شكرا')
        self.assertEqual(runtime.chat('طب وبياخد وقت قد إيه؟',context=context)['fact_ids'],['fact-delivery-time'])

    def test_runtime_outages_then_recovery_and_no_chat(self):
        runtime=RagRuntime(Config())
        for error in (RuntimeError('Ollama unavailable'),ImportError('Chroma unavailable'),ValueError('invalid index')):
            with patch.object(runtime,'_ensure_index',side_effect=error), patch.object(Ollama,'chat',side_effect=AssertionError('chat')):
                self.assertEqual(runtime.chat('Hi')['status'],'smalltalk')
                self.assertEqual(runtime.chat('Access my account')['status'],'unsupported')
                self.assertEqual(runtime.chat('What is the delivery fee?')['status'],'unavailable')
        runtime._ensure_index=lambda:None
        runtime.retriever.candidates=lambda q:[{**asdict(runtime.corpus.passages[3]),'score':.9}]
        self.assertEqual(runtime.chat('What is the delivery fee?')['status'],'answered')

    def test_arabic_near_miss_does_not_match_restaurant_as_taste(self):
        from backend.rag.language import contains
        self.assertFalse(contains('المطعم','طعم'))
        self.assertTrue(contains('التوصيل','توصيل'))


if __name__=='__main__': unittest.main()
