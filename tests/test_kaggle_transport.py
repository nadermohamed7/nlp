"""Exercise data integrity, fallback and upload privacy without network or a GPU."""
import contextlib
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'kaggle'))
from notebook_support import INPUT_FILES, input_hash, resolve_inputs, upload_results, verify_inputs, find_q4_ggufs


class TransportTests(unittest.TestCase):
    def test_q4_export_is_found_in_unsloth_suffixed_folder(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            folder = root / 'gguf_gguf'
            folder.mkdir()
            quantized = folder / 'model.Q4_K_M.gguf'
            quantized.write_bytes(b'GGUF')
            (folder / 'model.F16.gguf').write_bytes(b'GGUF')
            self.assertEqual(find_q4_ggufs(root), [quantized])

    def test_output_filters_skip_intermediate_fp16_weights(self):
        spec = importlib.util.spec_from_file_location('run_kaggle', ROOT / 'scripts/run_kaggle.py')
        driver = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(driver)
        import re
        model = re.compile(driver.MODEL_OUTPUT_PATTERN)
        small = re.compile(driver.SMALL_OUTPUT_PATTERN)
        for path in ('kareem_out/gguf_gguf/model.Q4_K_M.gguf', 'kareem_out/lora_adapter/adapter_model.safetensors'):
            self.assertIsNotNone(model.search(path))
        for path in ('kareem_out/gguf/model-00001.safetensors', 'kareem_out/gguf_gguf/model.F16.gguf'):
            self.assertIsNone(model.search(path))
        self.assertIsNotNone(small.search('kareem_out/test_oos_predictions.jsonl'))

    def fixture(self, directory):
        folder = Path(directory) / 'kareem-data'
        folder.mkdir()
        for name in INPUT_FILES:
            (folder / name).write_bytes(b'fixture\r\n')
        expected = {name: hashlib.sha256(b'fixture\n').hexdigest() for name in INPUT_FILES}
        (folder / 'manifest.json').write_text(json.dumps({'file_sha256': expected}))
        return folder, expected

    def test_windows_and_linux_inputs_hash_identically(self):
        with tempfile.TemporaryDirectory() as directory:
            folder, expected = self.fixture(directory)
            self.assertEqual(verify_inputs(folder, expected), expected)
            (folder / 'train.jsonl').write_bytes(b'fixture\n')
            self.assertEqual(input_hash(folder / 'train.jsonl'), expected['train.jsonl'])
            (folder / 'train.jsonl').write_bytes(b'tampered\n')
            with self.assertRaisesRegex(ValueError, 'differ'):
                verify_inputs(folder, expected)

    def test_no_secret_uses_verified_kaggle_data(self):
        with tempfile.TemporaryDirectory() as directory:
            folder, expected = self.fixture(directory)
            found, hashes, source = resolve_inputs({'expected_sha256': expected}, None, directory)
            self.assertEqual((found, hashes, source), (folder, expected, 'kaggle'))

    def test_failed_hf_download_falls_back_without_logging_credentials(self):
        fake = SimpleNamespace(snapshot_download=mock.Mock(side_effect=RuntimeError('sensitive-value')))
        with tempfile.TemporaryDirectory() as directory:
            folder, expected = self.fixture(directory)
            config = dict(expected_sha256=expected, hf_dataset_repo='user/data', hf_dataset_revision='abc')
            with mock.patch.dict(sys.modules, {'huggingface_hub': fake}), contextlib.redirect_stdout(io.StringIO()) as logs:
                found, _, source = resolve_inputs(config, 'sensitive-value', directory)
            self.assertEqual((found, source), (folder, 'kaggle'))
            self.assertNotIn('sensitive-value', logs.getvalue())
            self.assertEqual(fake.snapshot_download.call_args.kwargs['revision'], 'abc')

    def test_missing_trusted_hashes_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            folder, _ = self.fixture(directory)
            with self.assertRaisesRegex(ValueError, 'trusted expected'):
                verify_inputs(folder, {})

    def test_public_model_repo_never_receives_upload(self):
        api = mock.Mock()
        api.repo_info.return_value.private = False
        with mock.patch.dict(sys.modules, {'huggingface_hub': SimpleNamespace(HfApi=mock.Mock(return_value=api))}):
            self.assertFalse(upload_results({'hf_model_repo': 'user/model'}, 'sensitive-value', '/unused'))
        api.upload_folder.assert_not_called()

    def test_notebook_helpers_match_the_tested_module(self):
        notebook = json.loads((ROOT / 'kaggle/train_kareem_kaggle.ipynb').read_text(encoding='utf-8'))
        helper = next(''.join(c['source']) for c in notebook['cells']
                      if ''.join(c['source']).startswith('"""Standalone helpers'))
        self.assertEqual(helper, (ROOT / 'kaggle/notebook_support.py').read_text(encoding='utf-8'))

    def test_driver_redacts_credentials_and_missing_auth_submits_nothing(self):
        spec = importlib.util.spec_from_file_location('run_kaggle', ROOT / 'scripts/run_kaggle.py')
        driver = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(driver)
        with mock.patch.dict(os.environ, {'HF_TOKEN': 'sensitive-value', 'KAGGLE_USERNAME': '',
                                          'KAGGLE_KEY': '', 'KAGGLE_API_TOKEN': ''}):
            self.assertEqual(driver.redact('oops sensitive-value'), 'oops [REDACTED]')
            signed = driver.redact('download failed https://storage.example/model?signature=temporary-secret')
            self.assertNotIn('temporary-secret', signed)
            self.assertIn('storage.example/model', signed)
            with mock.patch.object(driver, 'kaggle') as cli, mock.patch.object(Path, 'is_file', return_value=False):
                with self.assertRaisesRegex(ValueError, 'KAGGLE_API_TOKEN'):
                    driver.authenticated()
                cli.assert_not_called()

    def test_zero_exit_code_does_not_hide_kaggle_api_failure(self):
        spec = importlib.util.spec_from_file_location('run_kaggle', ROOT / 'scripts/run_kaggle.py')
        driver = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(driver)
        with tempfile.TemporaryDirectory() as directory, mock.patch.object(driver, 'OUT', Path(directory)), \
             mock.patch.object(driver, 'command', return_value=(0, 'Dataset creation error: account verification required')):
            with self.assertRaisesRegex(RuntimeError, 'rejected'):
                driver.kaggle('datasets', 'create')

    def test_startup_never_installs_on_cpu_or_without_network(self):
        notebook = json.loads((ROOT / 'kaggle/train_kareem_kaggle.ipynb').read_text(encoding='utf-8'))
        startup = compile(''.join(notebook['cells'][1]['source']), '<startup>', 'exec')
        for cuda, network_error, message in ((False, None, 'did not allocate'),
                                              (True, OSError('DNS unavailable'), 'cannot reach')):
            with self.subTest(cuda=cuda), mock.patch.dict(os.environ), \
                 mock.patch.dict(sys.modules, {'torch': SimpleNamespace(cuda=SimpleNamespace(is_available=lambda: cuda))}), \
                 mock.patch('socket.create_connection', side_effect=network_error) as network, \
                 mock.patch('subprocess.run') as install:
                with self.assertRaisesRegex(RuntimeError, message):
                    exec(startup, {})
                install.assert_not_called()
                if not cuda:
                    network.assert_not_called()

    def test_wrapped_kaggle_metadata_preserves_private_upload_guard(self):
        spec = importlib.util.spec_from_file_location('run_kaggle', ROOT / 'scripts/run_kaggle.py')
        driver = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(driver)
        for private in (True, False):
            calls = []
            def fake_cli(*args, **kwargs):
                calls.append(args[:2])
                if args[:2] == ('datasets', 'metadata'):
                    (Path(args[-1]) / 'dataset-metadata.json').write_text(json.dumps({'info': {'isPrivate': private}}))
                return 0, 'ready'
            with self.subTest(private=private), mock.patch.object(driver, 'kaggle', side_effect=fake_cli):
                if private:
                    driver.publish_dataset('fixture-user')
                    self.assertIn(('datasets', 'version'), calls)
                else:
                    with self.assertRaisesRegex(ValueError, 'not confirmed private'):
                        driver.publish_dataset('fixture-user')
                    self.assertNotIn(('datasets', 'version'), calls)

    def test_recovery_rejects_truncated_adapter(self):
        sys.path.insert(0, str(ROOT / 'scripts'))
        spec = importlib.util.spec_from_file_location('recover', ROOT / 'scripts/recover_kaggle_export.py')
        recovery = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(recovery)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'adapter_model.safetensors'
            header = json.dumps({'tensor': {'dtype': 'F32', 'shape': [1], 'data_offsets': [0, 4]}}).encode()
            prefix = len(header).to_bytes(8, 'little') + header
            path.write_bytes(prefix + b'\0\0\0\0')
            self.assertTrue(recovery.valid_adapter(path))
            path.write_bytes(prefix + b'\0')
            self.assertFalse(recovery.valid_adapter(path))

    def test_recovery_notebook_parses_and_does_not_train(self):
        import ast
        notebook = json.loads((ROOT / 'kaggle/export_adapter_kaggle.ipynb').read_text(encoding='utf-8'))
        code = '\n'.join(''.join(c['source']) for c in notebook['cells'] if c['cell_type'] == 'code')
        ast.parse(code)
        self.assertNotIn('.train(', code)
        self.assertIn('EXPECTED_ADAPTER_SHA256', code)
        self.assertIn('shutil.copyfile(exports[0], destination)', code)

    def test_handoff_does_not_resubmit_active_or_completed_export(self):
        sys.path.insert(0, str(ROOT / 'scripts'))
        spec = importlib.util.spec_from_file_location('recover', ROOT / 'scripts/recover_kaggle_export.py')
        recovery = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(recovery)
        for status in ('RUNNING', 'QUEUED', 'COMPLETE'):
            with self.subTest(status=status), mock.patch.object(recovery, 'authenticated'), \
                 mock.patch.dict(os.environ, {'KAGGLE_USERNAME': 'nadermohamed11'}), \
                 mock.patch.object(recovery, 'kaggle', return_value=(0, 'KernelWorkerStatus.' + status)), \
                 mock.patch.object(recovery, 'fetch_adapter') as fetch, \
                 mock.patch.object(sys, 'argv', ['recover', '--submit']), contextlib.redirect_stdout(io.StringIO()):
                recovery.main()
                fetch.assert_not_called()


if __name__ == '__main__':
    unittest.main()
