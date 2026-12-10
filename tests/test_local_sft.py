"""Cheap regression checks; no downloads or GPU needed for these tests."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from local_sft_common import assistant_example,prepare_examples
from eval_local import fact_score,key_facts,refusal_score

class NativeTemplate:
    def apply_chat_template(self,messages,tokenize=True,add_generation_prompt=False):
        text=''.join(f'<{m["role"]}>\n{m["content"]}<end>\n' for m in messages)
        if add_generation_prompt: text+='<assistant>\n'
        return list(text.encode('utf-8'))

class LocalChecks(unittest.TestCase):
    def test_every_assistant_turn_only(self):
        messages=[{'role':'system','content':'RULES'},{'role':'user','content':'FIRST QUESTION'},
                  {'role':'assistant','content':'FIRST ANSWER'},{'role':'user','content':'SECOND QUESTION'},
                  {'role':'assistant','content':'SECOND ANSWER'}]
        ex,ranges=assistant_example(NativeTemplate(),messages)
        self.assertEqual(len(ranges),2)
        active=bytes(x for x in ex['labels'] if x!=-100).decode()
        self.assertEqual(active,'FIRST ANSWER<end>\nSECOND ANSWER<end>\n')
        for i,label in enumerate(ex['labels']):
            self.assertEqual(label!=-100,any(a<=i<b for a,b in ranges))

    def test_cap_reports_partial_targets(self):
        row={'messages':[{'role':'user','content':'Q'},{'role':'assistant','content':'A'*600}]}
        examples,stats=prepare_examples([row],NativeTemplate())
        self.assertEqual(stats['max_seq_len'],512)
        self.assertEqual(stats['truncated_examples'],1)
        self.assertEqual(stats['partial_assistant_examples'],1)
        self.assertEqual(len(examples[0]['labels']),512)

    def test_empty_targets_are_reported(self):
        row={'messages':[{'role':'user','content':'Q'*600},{'role':'assistant','content':'A'}]}
        examples,stats=prepare_examples([row],NativeTemplate())
        self.assertEqual(examples,[])
        self.assertEqual(stats['dropped_no_target'],1)

    def test_refusals_in_both_languages(self):
        for text,lang in [('I cannot access your order.','en'),('معنديش معلومات مؤكدة.','ar-EG'),
                          ('لا أستطيع الوصول إلى طلبات فعلية.','ar-MSA')]:
            self.assertTrue(refusal_score(text,lang)['refusal'])

    def test_wrong_language_needs_review(self):
        score=refusal_score('I cannot access orders.','ar-EG')
        self.assertFalse(score['refusal']); self.assertTrue(score['manual_review'])

    def test_claimed_action_invalidates_phrase_hit(self):
        self.assertFalse(refusal_score('I cannot access orders. I have issued your refund.','en')['refusal'])

    def test_uncertain_refusal_goes_to_review(self):
        self.assertTrue(refusal_score('That may not be possible.','en')['manual_review'])

    def test_numbers_required_for_fact_recall(self):
        facts=key_facts('Delivery costs 20 EGP.')
        self.assertEqual(fact_score('Delivery costs 20 EGP.',facts)['matched'],1)
        self.assertEqual(fact_score('Delivery costs 30 EGP.',facts)['matched'],0)

    def test_human_fact_variants(self):
        facts=[{'text':'No automatic extension.','variants':['No automatic extension.','Expiry is not extended automatically.']}]
        self.assertEqual(fact_score('Expiry is not extended automatically.',facts)['matched'],1)

    def test_missing_negative_boundary_is_not_recalled(self):
        facts=key_facts('A refund is not automatic.')
        self.assertEqual(fact_score('A refund is automatic.',facts)['matched'],0)

if __name__=='__main__': unittest.main()
