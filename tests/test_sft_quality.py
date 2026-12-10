"""Offline checks for the policy SFT artifacts; no model or network required."""
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/sft'
sys.path.insert(0, str(ROOT / 'scripts'))
from validate_sft import FORBIDDEN_ANSWER, normalize  # noqa: E402


def read_jsonl(name):
    return [json.loads(line) for line in (DATA / name).read_text(encoding='utf-8').splitlines()]


class SftQuality(unittest.TestCase):
    def test_validator_blocks_source_status_in_both_languages(self):
        for text in ('In an example, the answer is available.', 'The explanation describes this.',
                     'القيمة مذكورة في الأمثلة.', 'القيمة في شرح العرض.', 'A placeholder path is listed.'):
            with self.subTest(text=text):
                self.assertIsNotNone(FORBIDDEN_ANSWER.search(text))
        self.assertIsNone(FORBIDDEN_ANSWER.search('أقدر أشرح سياسة الاسترداد.'))

    def test_frozen_hash_and_system_name(self):
        raw = (DATA / 'policies_frozen.json').read_bytes().replace(b'\r\n', b'\n')
        kb = json.loads(raw)
        manifest = json.loads((DATA / 'build_manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(hashlib.sha256(raw).hexdigest(), manifest['sha256'])
        report = json.loads((DATA / 'validation_report.json').read_text(encoding='utf-8'))
        for name, expected in report['file_sha256'].items():
            self.assertEqual(hashlib.sha256((DATA / name).read_bytes().replace(b'\r\n', b'\n')).hexdigest(), expected)
        first_line = (DATA / 'system_prompt.txt').read_text(encoding='utf-8').splitlines()[0]
        self.assertEqual(first_line, f"أنت مساعد دعم متعاون لشركة {kb['company_name']}.")

    def test_every_test_has_authored_grounded_key_facts(self):
        for i, row in enumerate(read_jsonl('test.jsonl'), 1):
            with self.subTest(row=i):
                facts = row['meta']['key_facts']
                self.assertTrue(1 <= len(facts) <= 3)
                for fact in facts:
                    self.assertTrue(fact.strip())
                    self.assertIn(normalize(fact), normalize(row['messages'][-1]['content']))

    def test_heldout_concrete_value_questions_never_enter_train(self):
        authored = json.loads((DATA / 'authored/extra_07.json').read_text(encoding='utf-8'))
        self.assertEqual(len(authored), 60)
        self.assertEqual(Counter(x['lang'] for x in authored), {'ar-EG': 30, 'en': 30})
        questions = {normalize(x['q']) for x in authored}
        self.assertEqual(len(questions), 60)
        heldout = {normalize(x['messages'][1]['content']) for x in read_jsonl('test_oos.jsonl')}
        other = {normalize(x['messages'][1]['content']) for name in ('train.jsonl', 'val.jsonl', 'test.jsonl')
                 for x in read_jsonl(name)}
        self.assertTrue(questions <= heldout)
        self.assertFalse(questions & other)
        by_question = {row['q']: row for row in authored}
        arrival = by_question['On exactly which day will a card refund arrive after approval?']
        self.assertIn("can't confirm the exact arrival day", arrival['a'])
        self.assertIn('within 5 business days', arrival['a'])
        self.assertEqual(arrival['ids'], ['demo-kb-008'])

    def test_live_access_replies_are_varied(self):
        rows = [x for name in ('train.jsonl', 'val.jsonl', 'test.jsonl', 'test_oos.jsonl')
                for x in read_jsonl(name) if x['meta']['type'] == 'no_live_access']
        for lang in ('ar-EG', 'ar-MSA', 'en'):
            self.assertGreaterEqual(len({x['messages'][2]['content'] for x in rows if x['meta']['lang'] == lang}), 6)

    def test_authored_multihop_regressions(self):
        policies = {}
        for path in sorted((DATA / 'authored').glob('batch_*.json')):
            policies.update((row['n'], row) for row in json.loads(path.read_text(encoding='utf-8')))
        for number in (1, 8, 24, 31):
            with self.subTest(policy=number):
                answer = policies[number]['multi_en_answer'].casefold()
                self.assertIn('after approval', answer)
                self.assertIn('within 5 business days', answer)
        self.assertIn('not when you send the basket', policies[17]['multi_en_answer'])
        self.assertIn('does not automatically approve a refund', policies[60]['multi_en_answer'])
        self.assertIn('I can withdraw', policies[33]['false'][1])
        self.assertGreaterEqual(len({p['false_en_intro'] for p in policies.values()}), 3)

    def test_review_rejects_data_changed_since_validation(self):
        spec = importlib.util.spec_from_file_location('sample_review', DATA / 'authored/sample_review.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as directory:
            data = Path(directory)
            (data / 'validation_report.json').write_text(json.dumps({'errors': [], 'file_sha256': {}}))
            (data / 'train.jsonl').write_text('changed', encoding='utf-8')
            with mock.patch.object(module, 'DATA', data), mock.patch.object(sys, 'argv', ['sample_review']):
                with self.assertRaisesRegex(ValueError, 'changed since validation'):
                    module.main()

    def test_review_has_five_verifiable_rows_per_split(self):
        index = json.loads((DATA / 'review_20_index.json').read_text(encoding='utf-8'))
        samples = read_jsonl('review_20.jsonl')
        self.assertEqual(len(samples), 20)
        self.assertEqual(Counter(x['source_file'] for x in index),
                         {'train.jsonl': 5, 'val.jsonl': 5, 'test.jsonl': 5, 'test_oos.jsonl': 5})
        for sample, item in zip(samples, index):
            self.assertEqual(sample, read_jsonl(item['source_file'])[item['source_line'] - 1])


if __name__ == '__main__':
    unittest.main()
