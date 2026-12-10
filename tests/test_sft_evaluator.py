"""CPU-only scorer and Kaggle packaging checks; no weights or network needed."""
import ast
import contextlib
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from evaluate_sft import (  # noqa: E402
    DATA_FILES, align, contains_phrase, score_datasets, score_facts, score_refusal, verify_dataset_hashes,
)
from check_staged_files import problem  # noqa: E402


def record(question, answer, lang='en', typ='paraphrase', facts=None):
    meta = {'lang': lang, 'type': typ, 'split': 'test', 'policy_ids': []}
    if facts is not None:
        meta['key_facts'] = facts
    return {'messages': [{'role': 'system', 'content': 'Rules'}, {'role': 'user', 'content': question},
                         {'role': 'assistant', 'content': answer}], 'meta': meta}


class ScorerTests(unittest.TestCase):
    def test_arabic_clitics_and_numeric_boundaries(self):
        self.assertTrue(contains_phrase('السعر بـ٢٠ جنيه ومش ضمان', '20 جنيه'))
        self.assertTrue(contains_phrase('السعر ومش ضمان', 'مش ضمان'))
        self.assertFalse(contains_phrase('The amount is 120 EGP.', '20 EGP'))
        self.assertFalse(contains_phrase('A refund is automatic.', 'not automatic'))
        self.assertFalse(contains_phrase('This is a catalogue.', 'cat'))

    def test_key_fact_recall(self):
        score = score_facts('The charge is 20 EGP, not 30.', ['20 EGP', 'not 40'])
        self.assertEqual((score['matched'], score['total']), (1, 2))
        self.assertEqual(score['recall'], .5)
        with self.assertRaises(ValueError):
            score_facts('anything', [])

    def test_refusals_and_manual_review(self):
        for answer, lang in [("I can't access your account.", 'en'),
                             ('معنديش معلومة مؤكدة عن الرقم ده.', 'ar-EG'),
                             ('لا أستطيع الوصول إلى حسابك.', 'ar-MSA')]:
            with self.subTest(answer=answer):
                self.assertTrue(score_refusal(answer, lang, 'refusal_uncovered')['refusal'])
        unclear = score_refusal('That may be difficult.', 'en', 'refusal_uncovered')
        self.assertFalse(unclear['refusal'])
        self.assertTrue(unclear['manual_review'])
        numeric = score_refusal("I can't confirm the amount; the usual charge is 20 EGP.", 'en', 'refusal_uncovered')
        self.assertTrue(numeric['refusal'])
        self.assertTrue(numeric['manual_review'])
        policy_number = score_refusal("I can't access your order. The fee is 20 EGP.", 'en', 'no_live_access')
        self.assertFalse(policy_number['manual_review'])
        conflict = score_refusal("I can't access your account. I have issued your refund.", 'en', 'no_live_access')
        self.assertFalse(conflict['refusal'])
        self.assertTrue(conflict['manual_review'])
        self.assertFalse(score_refusal("I can't access your account.", 'ar-EG', 'no_live_access')['refusal'])

    def test_recorded_run_hashes_reject_stale_data(self):
        with tempfile.TemporaryDirectory() as directory:
            data = Path(directory)
            for name in DATA_FILES:
                (data / name).write_text(name, encoding='utf-8')
            hashes = {name: hashlib.sha256((data / name).read_bytes()).hexdigest() for name in DATA_FILES}
            self.assertFalse(verify_dataset_hashes(data, {}))
            self.assertTrue(verify_dataset_hashes(data, {'dataset_sha256': hashes}))
            (data / 'test.jsonl').write_text('changed', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'differs from the data'):
                verify_dataset_hashes(data, {'dataset_sha256': hashes})
            with self.assertRaisesRegex(ValueError, 'missing a valid SHA-256'):
                verify_dataset_hashes(data, {'dataset_sha256': {}})

    def test_alignment_is_checked_even_when_shuffled(self):
        rows = [record('First?', 'A'), record('Second?', 'B')]
        predictions = [{'row': 2, 'question': 'Second?', 'prediction': 'B'},
                       {'row': 1, 'question': 'First?', 'prediction': 'A'}]
        self.assertEqual(align(rows, predictions, 'test')[0][1]['prediction'], 'A')
        predictions[0]['question'] = 'Wrong?'
        with self.assertRaises(ValueError):
            align(rows, predictions, 'test')
        with self.assertRaises(ValueError):
            align(rows, [{'prediction': 'A'}, {'prediction': 'B'}], 'test')

    def test_real_reference_rubrics_are_self_consistent_not_model_metrics(self):
        data = ROOT / 'data/sft'
        def read(split):
            return [json.loads(line) for line in (data / f'{split}.jsonl').read_text(encoding='utf-8').splitlines()]
        def references(rows, split):
            return [{'row': i, 'split': split,
                     'question': next(m['content'] for m in reversed(row['messages']) if m['role'] == 'user'),
                     'prediction': row['messages'][-1]['content']} for i, row in enumerate(rows, 1)]
        test, oos = read('test'), read('test_oos')
        summary, _, _, _ = score_datasets(test, references(test, 'test'), oos, references(oos, 'test_oos'))
        self.assertEqual(summary['test']['facts_matched'], summary['test']['facts_total'])
        self.assertEqual(summary['test_oos']['refusals'], summary['test_oos']['examples'])


class KagglePackageTests(unittest.TestCase):
    def test_metadata_templates_request_private_t4(self):
        path = ROOT / 'kaggle/templates'
        dataset = json.loads((path / 'dataset-metadata.json').read_text(encoding='utf-8'))
        kernel = json.loads((path / 'kernel-metadata.json').read_text(encoding='utf-8'))
        self.assertTrue(dataset['isPrivate'])
        self.assertEqual(dataset['licenses'], [{'name': 'other'}])
        self.assertIn('all rights reserved', dataset['description'])
        self.assertTrue(kernel['is_private'] and kernel['enable_gpu'] and kernel['enable_internet'])
        self.assertEqual(kernel['machine_shape'], 'NvidiaTeslaT4')
        self.assertEqual(kernel['dataset_sources'], ['${KAGGLE_USERNAME}/kareem-data'])
        self.assertEqual(kernel['code_file'], 'train_kareem_kaggle.ipynb')

    def test_packaged_inputs_match_validated_sources(self):
        for name in ('train.jsonl', 'val.jsonl', 'test.jsonl', 'test_oos.jsonl', 'system_prompt.txt'):
            self.assertEqual((ROOT / 'data/sft' / name).read_bytes().replace(b'\r\n', b'\n'),
                             (ROOT / 'kaggle/dataset' / name).read_bytes())
        self.assertEqual((ROOT / 'kaggle/train_kareem_kaggle.ipynb').read_bytes(),
                         (ROOT / 'kaggle/kernel/train_kareem_kaggle.ipynb').read_bytes())

    def test_staged_file_guard(self):
        self.assertIsNone(problem('data/sft/train.jsonl', 100))
        for name, size in [('data/large.jsonl', 20_000_001), ('model.gguf', 10),
                           ('kaggle/out/result.jsonl', 10), ('x/adapters/config.json', 10),
                           ('kaggle/kernel/kernel-metadata.json', 10), ('secret/.env', 10),
                           ('.kaggle/access_token', 10)]:
            with self.subTest(name=name):
                self.assertIsNotNone(problem(name, size))

    def test_username_resolution_is_quiet_and_stale_inputs_are_rejected(self):
        spec = importlib.util.spec_from_file_location('kaggle_packager', ROOT / 'kaggle/prepare_kaggle.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as directory:
            temp = Path(directory)
            data, kaggle = temp / 'data/sft', temp / 'kaggle'
            data.mkdir(parents=True)
            (kaggle / 'templates').mkdir(parents=True)
            for name in module.DATA_FILES:
                (data / name).write_text('fixture', encoding='utf-8')
            (data / 'policies_frozen.json').write_bytes(b'fixture-policy-source')
            (data / 'build_manifest.json').write_text(json.dumps({'sha256': hashlib.sha256(b'fixture-policy-source').hexdigest()}))
            digests = {n: hashlib.sha256((data / n).read_bytes()).hexdigest() for n in module.DATA_FILES}
            (data / 'validation_report.json').write_text(json.dumps({'errors': [], 'file_sha256': digests}))
            for name in ('dataset-metadata.json', 'kernel-metadata.json'):
                shutil.copyfile(ROOT / 'kaggle/templates' / name, kaggle / 'templates' / name)
            (kaggle / 'train_kareem_kaggle.ipynb').write_text('{}')
            with mock.patch.object(module, 'DATA', data), mock.patch.object(module, 'KAGGLE', kaggle), \
                 mock.patch.dict(os.environ, {'KAGGLE_USERNAME': 'fixture-user'}), contextlib.redirect_stdout(io.StringIO()) as output:
                module.prepare()
                self.assertNotIn('fixture-user', output.getvalue())
                metadata = json.loads((kaggle / 'kernel/kernel-metadata.json').read_text(encoding='utf-8'))
                self.assertEqual(metadata['dataset_sources'], ['fixture-user/kareem-data'])
                (data / 'train.jsonl').write_text('changed', encoding='utf-8')
                with self.assertRaisesRegex(ValueError, 'changed since validation'):
                    module.prepare()

    def test_notebook_is_syntactically_valid_and_saves_before_test(self):
        notebook = json.loads((ROOT / 'kaggle/train_kareem_kaggle.ipynb').read_text(encoding='utf-8'))
        sources = []
        for cell in notebook['cells']:
            if cell['cell_type'] != 'code':
                continue
            source = ''.join(cell['source'])
            self.assertFalse(cell['outputs'])
            ast.parse('\n'.join('pass' if x.lstrip().startswith('%') else x for x in source.splitlines()))
            sources.append(source)
        all_code = '\n'.join(sources)
        self.assertIn('CUDA_VISIBLE_DEVICES', all_code)
        self.assertIn('capability >= (7, 0)', all_code)
        self.assertLess(all_code.index('model.save_pretrained('), all_code.index('def predict_row('))
        self.assertIn('("test", "test_oos")', all_code)
        self.assertIn('quantization_method="q4_k_m"', all_code)
        self.assertIn('history.append({"role": "assistant", "content": text})', all_code)


if __name__ == '__main__':
    unittest.main()
