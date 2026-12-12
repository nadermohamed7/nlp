import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock
import tempfile

SPEC = importlib.util.spec_from_file_location('inspect_hf_source', Path(__file__).resolve().parents[1] / 'scripts/inspect_hf_source.py')
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)


class InventoryTests(unittest.TestCase):
    def test_preflight_cannot_download_corpus_outside_kaggle(self):
        spec = importlib.util.spec_from_file_location('bucket_worker', Path(__file__).resolve().parents[1] / 'kaggle/bucket_preflight_worker.py')
        worker = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(worker)
        from unittest.mock import patch
        with patch.object(Path, 'is_dir', return_value=False):
            with self.assertRaisesRegex(RuntimeError, 'only inside Kaggle'):
                worker.run({})

    def test_preflight_summarizes_schema_without_exporting_conversations(self):
        spec = importlib.util.spec_from_file_location('bucket_worker', Path(__file__).resolve().parents[1] / 'kaggle/bucket_preflight_worker.py')
        worker = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(worker)
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory) / 'fixture.jsonl'
            p.write_text('{"messages":[{"role":"user","content":"private fixture"},{"role":"assistant","content":"reply"}]}\n')
            result = worker.describe_file(p)
        self.assertEqual(result['rows'], 1)
        self.assertEqual(result['message_role_counts'], {'user': 1, 'assistant': 1})
        self.assertNotIn('private fixture', str(result))

    def test_dataset_listing_is_pinned_to_resolved_commit(self):
        api = Mock()
        api.dataset_info.return_value.sha = 'a' * 40
        api.list_repo_tree.return_value = [SimpleNamespace(path='train/data.parquet', size=3_000_000_000)]
        result = module.inventory('https://huggingface.co/datasets/user/data', api)
        self.assertEqual(result['total_bytes'], 3_000_000_000)
        self.assertFalse(result['content_verified'])
        self.assertFalse(result['training_ready'])
        self.assertEqual(api.list_repo_tree.call_args.kwargs['revision'], 'a' * 40)

    def test_bucket_inventory_does_not_claim_content_or_commit_verification(self):
        api = Mock()
        api.list_bucket_tree.return_value = [SimpleNamespace(path='data', size=None), SimpleNamespace(path='data/train.jsonl', size=100)]
        result = module.inventory('hf://buckets/user/data', api)
        self.assertIsNone(result['revision'])
        self.assertEqual(result['file_count'], 1)
        self.assertFalse(result['content_verified'])
        api.list_repo_tree.assert_not_called()

    def test_rejects_unsafe_paths_and_duplicate_files(self):
        for paths in [('../secret',), ('/secret',), ('folder\\secret',), ('train.jsonl', 'train.jsonl')]:
            api = Mock()
            api.list_bucket_tree.return_value = [SimpleNamespace(path=p, size=1) for p in paths]
            with self.subTest(paths=paths), self.assertRaises(ValueError):
                module.inventory('hf://buckets/user/data', api)

    def test_rejects_non_source_urls_and_embedded_credentials(self):
        for source in ['https://other.example/buckets/user/data', 'https://huggingface.co/buckets/user/data?token=secret', 'user/data', 'hf://buckets/user/data/../../secret']:
            with self.subTest(source=source), self.assertRaises(ValueError):
                module.parse_source(source)

    def test_unknown_source_prevents_any_submission(self):
        import sys
        from unittest.mock import patch
        spec = importlib.util.spec_from_file_location('run_kaggle_guard', Path(__file__).resolve().parents[1] / 'scripts/run_kaggle.py')
        driver = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(driver)
        with patch.object(sys, 'argv', ['run_kaggle']), patch.object(driver, 'authenticated') as auth, patch.object(driver, 'kaggle') as cli:
            with self.assertRaisesRegex(ValueError, 'Bulk Hugging Face training is not configured'):
                driver.main()
            auth.assert_not_called()
            cli.assert_not_called()


if __name__ == '__main__':
    unittest.main()
