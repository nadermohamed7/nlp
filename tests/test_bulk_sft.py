import importlib.util
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location('bulk_sft', Path(__file__).resolve().parents[1] / 'kaggle/bulk_sft.py')
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)


class BulkPreparationTests(unittest.TestCase):
    def prepare_fixture(self, train, test):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            folder = root / 'data'
            folder.mkdir()
            for name, rows in [('train', train), ('test', test)]:
                (folder / (name + '.jsonl')).write_text(''.join(json.dumps(r) + '\n' for r in rows))
            fake = SimpleNamespace()
            with patch.dict(sys.modules, {'pyarrow': SimpleNamespace(parquet=fake), 'pyarrow.parquet': fake}):
                return module.prepare(root, {}, {'entries': []})

    def row(self, identity, question='How much?', answer='Twenty pounds.'):
        return {'id': identity, 'question': question, 'answer': answer, 'chunks': ['Verified fee is twenty pounds.'],
                'company_id': 1, 'answerable': True}

    def test_evidence_comes_from_chunks_not_reference_answer(self):
        identity = next(str(i) for i in range(100) if module.split_for('rag:' + str(i)) == 'train')
        data, report = self.prepare_fixture([self.row(identity, answer='unique_reference_text')], [])
        example = data['train'][0]
        self.assertIn('Verified fee', example['messages'][1]['content'])
        self.assertNotIn('unique_reference_text', example['messages'][1]['content'])
        self.assertTrue(any(r['reason'] == 'retained_train' for r in report))

    def test_official_test_question_is_removed_from_training(self):
        data, report = self.prepare_fixture([self.row('train-row')], [self.row('test-row')])
        self.assertEqual(data['train'], [])
        self.assertEqual(len(data['test']), 1)
        self.assertTrue(any(r['reason'] == 'holdout_overlap_or_duplicate' for r in report))

    def test_completed_account_action_is_not_used_as_a_training_target(self):
        data, report = self.prepare_fixture([self.row('a', answer='I have cancelled your order.')], [])
        self.assertFalse(any(data.values()))
        self.assertEqual(report[0]['reason'], 'completed_action_claim')

    def test_unknown_context_schema_stops_preparation(self):
        with self.assertRaisesRegex(ValueError, 'chunk schema'):
            module.context_text([{'unexpected': 'do not stringify'}])

    def test_training_refuses_to_download_or_load_gpu_outside_kaggle(self):
        with patch.object(Path, 'is_dir', return_value=False), self.assertRaisesRegex(RuntimeError, 'only inside Kaggle'):
            module.run({}, {}, {})


if __name__ == '__main__':
    unittest.main()
