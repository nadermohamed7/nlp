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
            found, hashes, source = resolve_inputs({'expected_sha256': expected, 'allow_legacy_kaggle_fallback': True}, None, directory)
            self.assertEqual((found, hashes, source), (folder, expected, 'kaggle'))

    def test_failed_hf_download_stops_without_fallback_or_logging_credentials(self):
        fake = SimpleNamespace(snapshot_download=mock.Mock(side_effect=RuntimeError('sensitive-value')))
        with tempfile.TemporaryDirectory() as directory:
            folder, expected = self.fixture(directory)
            config = dict(expected_sha256=expected, hf_dataset_repo='user/data', hf_dataset_revision='a' * 40)
            with mock.patch.dict(sys.modules, {'huggingface_hub': fake}), contextlib.redirect_stdout(io.StringIO()) as logs:
                with self.assertRaisesRegex(RuntimeError, 'without fallback') as error:
                    resolve_inputs(config, 'sensitive-value', directory)
            self.assertNotIn('sensitive-value', str(error.exception))
            self.assertNotIn('sensitive-value', logs.getvalue())
            self.assertEqual(fake.snapshot_download.call_args.kwargs['revision'], 'a' * 40)

    def test_default_never_uses_legacy_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            _, expected = self.fixture(directory)
            with self.assertRaisesRegex(ValueError, 'fallback is disabled'):
                resolve_inputs({'expected_sha256': expected}, None, directory)

    def test_configured_hf_without_token_never_uses_kaggle(self):
        with tempfile.TemporaryDirectory() as directory:
            _, expected = self.fixture(directory)
            config = dict(expected_sha256=expected, hf_dataset_repo='user/data', hf_dataset_revision='a' * 40)
            with self.assertRaisesRegex(RuntimeError, 'HF_TOKEN'):
                resolve_inputs(config, None, directory)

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
                 mock.patch.dict(os.environ, {'KAGGLE_USERNAME': 'fixture-user'}), \
                 mock.patch.object(recovery, 'kaggle', return_value=(0, 'KernelWorkerStatus.' + status)), \
                 mock.patch.object(recovery, 'fetch_adapter') as fetch, \
                 mock.patch.object(sys, 'argv', ['recover', '--submit']), contextlib.redirect_stdout(io.StringIO()):
                recovery.main()
                fetch.assert_not_called()

    def test_kaggle_logs_redact_user_and_secrets(self):
        spec = importlib.util.spec_from_file_location('run_kaggle', ROOT / 'scripts/run_kaggle.py')
        driver = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(driver)
        credentials = {'KAGGLE_USERNAME': 'fixture-owner', 'KAGGLE_KEY': 'fixture-key',
                       'KAGGLE_API_TOKEN': '', 'HF_TOKEN': ''}
        with tempfile.TemporaryDirectory() as directory, mock.patch.object(driver, 'OUT', Path(directory)), \
             mock.patch.dict(os.environ, credentials), mock.patch.object(Path, 'is_file', return_value=False), \
             mock.patch.object(driver, 'command', return_value=(0, 'fixture-owner/slug fixture-key')):
            _, output = driver.kaggle('kernels', 'status', 'fixture-owner/slug')
            log = (Path(directory) / 'orchestration.log').read_text(encoding='utf-8')
        for secret in ('fixture-owner', 'fixture-key'):
            self.assertNotIn(secret, output)
            self.assertNotIn(secret, log)
        self.assertIn('[REDACTED]', log)
        with mock.patch.dict(os.environ, {'KAGGLE_USERNAME': 're'}), \
             mock.patch.object(Path, 'is_file', return_value=False):
            self.assertEqual(driver.redact('ready re/slug'), 'ready [REDACTED]/slug')

    def test_private_dataset_guard_understands_redacted_cli_output(self):
        spec = importlib.util.spec_from_file_location('run_kaggle', ROOT / 'scripts/run_kaggle.py')
        driver = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(driver)
        calls = []
        def fake_cli(*args, **kwargs):
            calls.append(args[:2])
            if args[:2] == ('datasets', 'metadata'):
                return 1, '403 Forbidden'
            if args[:2] == ('datasets', 'list'):
                return 0, 'ref,title\n[REDACTED]/kareem-data,fixture\n'
            raise AssertionError('An existing inaccessible dataset must not be created or versioned.')
        with mock.patch.dict(os.environ, {'KAGGLE_USERNAME': 'fixture-owner'}), \
             mock.patch.object(driver, 'kaggle', side_effect=fake_cli), \
             mock.patch.object(Path, 'is_file', return_value=False):
            with self.assertRaisesRegex(RuntimeError, 'inaccessible'):
                driver.publish_dataset('fixture-owner')
        self.assertNotIn(('datasets', 'create'), calls)

    def test_export_submission_fails_closed(self):
        sys.path.insert(0, str(ROOT / 'scripts'))
        spec = importlib.util.spec_from_file_location('recover', ROOT / 'scripts/recover_kaggle_export.py')
        recovery = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(recovery)
        for status in ('QUEUED', 'PENDING', 'RUNNING', 'COMPLETE', 'COMPLETED'):
            with self.subTest(status=status):
                self.assertFalse(recovery.should_submit_export(0, 'KernelWorkerStatus.' + status))
        self.assertEqual(recovery.parse_export_status(0, '[REDACTED]/slug/1 has status "KernelWorkerStatus.RUNNING"'), 'RUNNING')
        self.assertEqual(recovery.parse_export_status(0, 'KernelWorkerStatus.ERROR\nFailure message: HTTP 403'), 'ERROR')
        self.assertTrue(recovery.should_submit_export(0, 'KernelWorkerStatus.ERROR', retry_failed=True))
        for code, status in ((1, 'network timeout'), (1, '403 Forbidden'), (1, '404 Not Found'),
                             (0, 'unexpected response'), (0, 'KernelWorkerStatus.ERROR'),
                             (0, 'KernelWorkerStatus.ERROR\nKernelWorkerStatus.COMPLETE')):
            with self.subTest(code=code, status=status), self.assertRaises(RuntimeError):
                recovery.should_submit_export(code, status)
        with self.assertRaises(RuntimeError):
            recovery.should_submit_export(1, '403 Forbidden', retry_failed=True)
        with mock.patch.object(recovery, 'authenticated'), \
             mock.patch.dict(os.environ, {'KAGGLE_USERNAME': 'fixture-owner'}), \
             mock.patch.object(recovery, 'kaggle', return_value=(1, 'network timeout')), \
             mock.patch.object(recovery, 'fetch_adapter') as fetch, \
             mock.patch.object(recovery, 'publish_dataset') as publish, \
             mock.patch.object(sys, 'argv', ['recover', '--submit']):
            with self.assertRaisesRegex(RuntimeError, 'Cannot verify'):
                recovery.main()
            fetch.assert_not_called()
            publish.assert_not_called()

    def test_status_only_checks_requested_version_without_mutations(self):
        sys.path.insert(0, str(ROOT / 'scripts'))
        spec = importlib.util.spec_from_file_location('recover', ROOT / 'scripts/recover_kaggle_export.py')
        recovery = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(recovery)
        with mock.patch.object(recovery, 'authenticated'), \
             mock.patch.dict(os.environ, {'KAGGLE_USERNAME': 'fixture-owner'}), \
             mock.patch.object(recovery, 'kaggle', return_value=(0, 'KernelWorkerStatus.COMPLETE')) as cli, \
             mock.patch.object(recovery, 'fetch_adapter') as fetch, \
             mock.patch.object(recovery, 'fetch_export') as download, \
             mock.patch.object(recovery, 'publish_dataset') as publish, \
             mock.patch.object(sys, 'argv', ['recover', '--status-only', '--export-version', '1']):
            recovery.main()
            cli.assert_called_once_with('kernels', 'status', 'fixture-owner/policy-sft-export-recovery/1', check=False)
            fetch.assert_not_called()
            download.assert_not_called()
            publish.assert_not_called()

    def test_resubmission_checks_v1_and_latest(self):
        sys.path.insert(0, str(ROOT / 'scripts'))
        spec = importlib.util.spec_from_file_location('recover', ROOT / 'scripts/recover_kaggle_export.py')
        recovery = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(recovery)
        with mock.patch.object(recovery, 'authenticated'), \
             mock.patch.dict(os.environ, {'KAGGLE_USERNAME': 'fixture-owner'}), \
             mock.patch.object(recovery, 'kaggle', side_effect=[(0, 'KernelWorkerStatus.ERROR'),
                                                                (0, 'KernelWorkerStatus.RUNNING')]) as cli, \
             mock.patch.object(recovery, 'fetch_adapter') as fetch, \
             mock.patch.object(recovery, 'publish_dataset') as publish, \
             mock.patch.object(sys, 'argv', ['recover', '--submit', '--retry-failed']):
            recovery.main()
            self.assertEqual(cli.call_count, 2)
            self.assertTrue(cli.call_args_list[0].args[-1].endswith('/1'))
            fetch.assert_not_called()
            publish.assert_not_called()

    def test_recovery_workflow_defaults_to_read_only_status(self):
        workflow = (ROOT / '.github/workflows/kaggle_export.yml').read_text(encoding='utf-8')
        self.assertIn('default: status', workflow)
        status = workflow.split('- name: Check existing export version 1 (read-only)', 1)[1].split('- name:', 1)[0]
        submit = workflow.split('- name: Recover adapter and submit export only (never train)', 1)[1].split('- name:', 1)[0]
        self.assertIn("if: inputs.operation == 'status'", status)
        self.assertIn('python scripts/kaggle_status_probe.py', status)
        self.assertNotIn('--submit', status)
        self.assertIn("if: inputs.operation == 'submit' || inputs.operation == 'retry_failed'", submit)

    def test_status_annotations_report_only_safe_values(self):
        spec = importlib.util.spec_from_file_location('probe', ROOT / 'scripts/kaggle_status_probe.py')
        probe = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(probe)
        with mock.patch.dict(os.environ, {'KAGGLE_USERNAME': 'fixture-owner'}, clear=True), \
             mock.patch.object(probe.subprocess, 'run') as cli, contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(probe.main(), 1)
            cli.assert_not_called()
            self.assertIn('KAGGLE_API_TOKEN: not set', output.getvalue())
            self.assertIn('Set KAGGLE_API_TOKEN or legacy KAGGLE_KEY', output.getvalue())
            self.assertNotIn('fixture-owner', output.getvalue())
        result = SimpleNamespace(returncode=0, stdout='Export version 1 status: COMPLETE\nfixture-secret', stderr='')
        with mock.patch.dict(os.environ, {'KAGGLE_USERNAME': 'fixture-owner', 'KAGGLE_KEY': 'fixture-secret'}, clear=True), \
             mock.patch.object(probe.subprocess, 'run', return_value=result) as cli, \
             contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(probe.main(), 0)
            self.assertIn('Status: COMPLETE', output.getvalue())
            self.assertNotIn('fixture-owner', output.getvalue())
            self.assertNotIn('fixture-secret', output.getvalue())
            self.assertIn('--status-only', cli.call_args.args[0])
        self.assertIn('HTTP 403', probe.diagnostic('Cannot verify the existing export status', 'HTTP 403 fixture-secret'))
        self.assertNotIn('fixture-secret', probe.diagnostic('Cannot verify the existing export status', 'HTTP 403 fixture-secret'))

    def test_recovery_pins_adapter_content_not_just_file_shape(self):
        sys.path.insert(0, str(ROOT / 'scripts'))
        spec = importlib.util.spec_from_file_location('recover', ROOT / 'scripts/recover_kaggle_export.py')
        recovery = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(recovery)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'adapter_model.safetensors'
            header = json.dumps({'tensor': {'dtype': 'F32', 'shape': [1], 'data_offsets': [0, 4]}}).encode()
            path.write_bytes(len(header).to_bytes(8, 'little') + header + b'\0\0\0\0')
            expected = hashlib.sha256(path.read_bytes()).hexdigest()
            with mock.patch.object(recovery, 'EXPECTED_ADAPTER_BYTES', path.stat().st_size), \
                 mock.patch.object(recovery, 'EXPECTED_ADAPTER_SHA256', expected):
                self.assertTrue(recovery.valid_trained_adapter(path))
                path.write_bytes(path.read_bytes()[:-1] + b'\1')
                self.assertTrue(recovery.valid_adapter(path))
                self.assertFalse(recovery.valid_trained_adapter(path))

    def test_prompt_and_export_report_are_verified(self):
        sys.path.insert(0, str(ROOT / 'scripts'))
        spec = importlib.util.spec_from_file_location('recover', ROOT / 'scripts/recover_kaggle_export.py')
        recovery = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(recovery)
        with mock.patch.dict(os.environ, {'KAGGLE_USERNAME': 'fixture-owner', 'KAGGLE_KEY': 'fixture-key'}), \
             mock.patch.object(Path, 'is_file', return_value=False):
            sanitized = recovery.sanitize_report({'source': 'fixture-owner/slug', 'nested': ['fixture-key']})
            self.assertNotIn('fixture-owner', json.dumps(sanitized))
            self.assertNotIn('fixture-key', json.dumps(sanitized))
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            prompt = folder / 'system_prompt.txt'
            prompt.write_bytes(b'fixture\r\n')
            metadata = folder / 'metadata.json'
            metadata.write_text(json.dumps({'hash_scheme': 'sha256-crlf-to-lf', 'dataset_sha256': {
                'system_prompt.txt': hashlib.sha256(b'fixture\n').hexdigest()}}))
            recovery.verify_training_system_prompt(prompt, metadata)
            prompt.write_bytes(b'tampered\n')
            with self.assertRaisesRegex(ValueError, 'differs'):
                recovery.verify_training_system_prompt(prompt, metadata)
            gguf = folder / 'model.gguf'
            gguf.write_bytes(b'GGUFfixture')
            checksum = hashlib.sha256(gguf.read_bytes()).hexdigest()
            report = {'adapter_sha256': recovery.EXPECTED_ADAPTER_SHA256, 'status': 'export_complete',
                      'training_rerun': False, 'quantization': 'q4_k_m',
                      'gguf_sha256': checksum, 'gguf_bytes': gguf.stat().st_size}
            report_path = folder / 'report.json'
            report_path.write_text(json.dumps(report))
            self.assertEqual(recovery.validate_export_report(report_path), (checksum, gguf.stat().st_size))
            self.assertTrue(recovery.valid_export_gguf(gguf, checksum, gguf.stat().st_size))
            gguf.write_bytes(b'BAD!fixture')
            self.assertFalse(recovery.valid_export_gguf(gguf, checksum, len(b'BAD!fixture')))
            report['adapter_sha256'] = '0' * 64
            report_path.write_text(json.dumps(report))
            with self.assertRaisesRegex(ValueError, 'trained adapter'):
                recovery.validate_export_report(report_path)

    def test_fetch_export_verifies_download_and_sanitizes_report(self):
        sys.path.insert(0, str(ROOT / 'scripts'))
        spec = importlib.util.spec_from_file_location('recover', ROOT / 'scripts/recover_kaggle_export.py')
        recovery = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(recovery)
        model = b'GGUF-model-fixture'
        report = json.dumps({'source_kernel': 'fixture-owner/policy-sft-qlora/3',
                             'adapter_sha256': recovery.EXPECTED_ADAPTER_SHA256, 'status': 'export_complete',
                             'training_rerun': False, 'quantization': 'q4_k_m', 'gguf_bytes': len(model),
                             'gguf_sha256': hashlib.sha256(model).hexdigest()}).encode()
        payloads = {'report': report, 'prompt': (ROOT / 'data/sft/system_prompt.txt').read_bytes(), 'model': model}
        files = [SimpleNamespace(file_name='final/' + name, url=url) for name, url in
                 [('export_report.json', 'report'), ('system_prompt.txt', 'prompt'),
                  ('kareem-ft.Q4_K_M.gguf', 'model')]]
        response = SimpleNamespace(files=files, next_page_token=None)
        client = SimpleNamespace(kernels=SimpleNamespace(kernels_api_client=SimpleNamespace(
            list_kernel_session_output=mock.Mock(return_value=response))))
        fake_kaggle = SimpleNamespace(api=SimpleNamespace(_kernel_version_label=lambda x: x,
                                       build_kaggle_client=lambda: contextlib.nullcontext(client)))
        class Remote:
            def __init__(self, content):
                self.content = content
                self.headers = {'Content-Length': str(len(content))}
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def raise_for_status(self): pass
            def iter_content(self, size): yield self.content
        fake_requests = SimpleNamespace(get=lambda url, **kwargs: Remote(payloads[url]))
        fake_api = SimpleNamespace(ApiListKernelSessionOutputRequest=SimpleNamespace)
        modules = {'kaggle': fake_kaggle, 'kaggle.api': SimpleNamespace(),
                   'kaggle.api.kaggle_api_extended': fake_api, 'requests': fake_requests}
        with tempfile.TemporaryDirectory() as directory, mock.patch.object(recovery, 'OUT', Path(directory)), \
             mock.patch.dict(sys.modules, modules), mock.patch.dict(os.environ, {'KAGGLE_USERNAME': 'fixture-owner'}), \
             contextlib.redirect_stdout(io.StringIO()):
            recovery.fetch_export('fixture-owner', 1)
            final = Path(directory) / 'final'
            self.assertEqual((final / 'kareem-ft.Q4_K_M.gguf').read_bytes(), model)
            self.assertNotIn('fixture-owner', (final / 'export_report.json').read_text(encoding='utf-8'))
            (final / 'kareem-ft.Q4_K_M.gguf').unlink()
            payloads['model'] = b'GGUF-tampered-data'
            with self.assertRaisesRegex(ValueError, 'integrity check'):
                recovery.fetch_export('fixture-owner', 1)
            self.assertFalse((final / 'kareem-ft.Q4_K_M.gguf').exists())

    def test_recovery_package_keeps_account_metadata_outside_repo(self):
        sys.path.insert(0, str(ROOT / 'scripts'))
        spec = importlib.util.spec_from_file_location('recover', ROOT / 'scripts/recover_kaggle_export.py')
        recovery = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(recovery)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'adapter'
            source.mkdir()
            model = source / 'adapter_model.safetensors'
            header = json.dumps({'tensor': {'dtype': 'F32', 'shape': [1], 'data_offsets': [0, 4]}}).encode()
            model.write_bytes(len(header).to_bytes(8, 'little') + header + b'\0\0\0\0')
            (source / 'adapter_config.json').write_text('{}')
            (source / 'tokenizer_config.json').write_text('{}')
            (source / '.env').write_text('dummy')
            with mock.patch.object(recovery, 'EXPECTED_ADAPTER_BYTES', model.stat().st_size), \
                 mock.patch.object(recovery, 'EXPECTED_ADAPTER_SHA256', hashlib.sha256(model.read_bytes()).hexdigest()):
                data, kernel = recovery.prepare_export_package('fixture-owner', source, root / 'package')
                self.assertTrue((data / 'adapter_model.safetensors').is_file())
                self.assertFalse((data / '.env').exists())
                self.assertTrue((kernel / 'kernel-metadata.json').is_file())
                with self.assertRaisesRegex(ValueError, 'outside the repository'):
                    recovery.prepare_export_package('fixture-owner', source, ROOT / 'scratch-package')


if __name__ == '__main__':
    unittest.main()
