import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


bulk = load('bulk_correction_test', ROOT / 'kaggle/bulk_sft.py')
correction = load('correction_test', ROOT / 'kaggle/policy_correction.py')
correction.prompt, correction.normalize, correction.ACTION = bulk.prompt, bulk.normalize, bulk.ACTION
driver = load('correction_driver_test', ROOT / 'scripts/run_policy_correction.py')


class PolicyCorrectionTests(unittest.TestCase):
    def test_full_correction_requires_completed_verified_pilot(self):
        with self.assertRaisesRegex(ValueError, 'completed correction pilot'):
            driver.validate_pilot({'status': 'queued'})
        fixture = {'stage': 'policy_correction_pilot', 'status': 'predictions_saved',
                   'parent_adapter_sha256': driver.EXPECTED_PARENT, 'training_metrics': {'train_loss': 1.0},
                   'trainable_parameters': 10, 'after_policy': {'scores': {}}}
        driver.validate_pilot(fixture)
        fixture['training_metrics']['train_loss'] = float('nan')
        with self.assertRaisesRegex(ValueError, 'non-finite'):
            driver.validate_pilot(fixture)

    def test_localized_context_keeps_frozen_question_target_and_split(self):
        original = {'messages': [{'role': 'system', 'content': 'old'}, {'role': 'user', 'content': 'What is the price?'},
                                 {'role': 'assistant', 'content': '59 EGP.'}], 'meta': {'lang': 'en', 'policy_ids': ['p1']}}
        snapshot = json.dumps(original)
        facts = [{'id': 'f1', 'policy_id': 'p1', 'renderings': {'en': 'The price is 59 EGP.'}}]
        result = correction.localized_policy_rows({'test': [original]}, facts)['test'][0]
        self.assertIn('The price is 59 EGP.', result['messages'][1]['content'])
        self.assertIn('Reply language: English', result['messages'][0]['content'])
        self.assertEqual(result['messages'][-1]['content'], '59 EGP.')
        self.assertEqual(result['question'], 'What is the price?')
        self.assertEqual(result['meta']['original_split'], 'test')
        self.assertEqual(json.dumps(original), snapshot)

    def test_empty_evidence_does_not_copy_the_answer_into_the_prompt(self):
        row = {'messages': [{'role': 'system', 'content': ''}, {'role': 'user', 'content': 'Unknown?'},
                            {'role': 'assistant', 'content': 'unique_reference'}], 'meta': {'lang': 'en', 'policy_ids': []}}
        result = correction.localized_policy_rows({'test_oos': [row]}, [])['test_oos'][0]
        self.assertIn('No verified company information', result['messages'][1]['content'])
        self.assertNotIn('unique_reference', result['messages'][1]['content'])

    def test_currency_and_handoff_failures_are_flagged_but_negated_handoff_is_not(self):
        row = {'evidence': '59 EGP.'}
        self.assertIn('currency_changed_to_dollars', correction.correction_flags(row, 'The price is $59.'))
        self.assertIn('unsupported_support_handoff_or_contact', correction.correction_flags(row, 'I can transfer you.'))
        self.assertEqual(correction.correction_flags(row, 'لا يمكنني تحويلك إلى موظف.'), [])
        self.assertEqual(correction.correction_flags(row, "I can't transfer you. The price is 59 EGP."), [])

    def test_correction_refuses_local_corpus_access(self):
        with patch.object(Path, 'is_dir', return_value=False), self.assertRaisesRegex(RuntimeError, 'only inside Kaggle'):
            correction.run_correction('', {}, [])


if __name__ == '__main__':
    unittest.main()
