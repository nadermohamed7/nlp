"""Kaggle CPU-only export of the existing HF-trained adapter; no training or corpus reads."""
import gc
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import subprocess
import sys
import time

EXPECTED_ADAPTER = '7f50c9f3f7d4cacc4e198a024d717d91a29e61efedf0bf4b7909cb7f0269d370'
BASE = 'Qwen/Qwen2.5-3B-Instruct'


def file_sha256(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def run(system_prompt):
    if not Path('/kaggle').is_dir():
        raise RuntimeError('Run CPU export on Kaggle; never download corpus files locally.')
    os.environ['CUDA_VISIBLE_DEVICES'] = ''
    os.environ['TOKENIZERS_PARALLELISM'] = 'false'
    started = time.monotonic()
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '--upgrade',
                    'transformers', 'peft', 'accelerate', 'safetensors', 'sentencepiece', 'gguf'], check=True)
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from peft import PeftModel
    torch.set_num_threads(max(1, min(4, os.cpu_count() or 2)))
    metadata_path = next(p for p in Path('/kaggle/input').rglob('run_metadata.json') if p.parent.name == 'bulk_model')
    parent = metadata_path.parent
    metadata = json.loads(metadata_path.read_text())
    if metadata.get('actual_train_examples') != 45376:
        raise ValueError('Wrong parent training run.')
    adapter = parent / 'lora_adapter'
    if file_sha256(adapter / 'adapter_model.safetensors') != EXPECTED_ADAPTER:
        raise ValueError('Wrong adapter; export stopped.')
    config = json.loads((adapter / 'adapter_config.json').read_text())
    if config['base_model_name_or_path'] != 'unsloth/Qwen2.5-3B-Instruct-bnb-4bit':
        raise ValueError('Unexpected trained base.')

    scratch = Path('/kaggle/temp/provisional_cpu_export')
    scratch.mkdir(parents=True, exist_ok=True)
    final = Path('/kaggle/working/final')
    final.mkdir()
    report = {'status': 'merging', 'release_tier': 'provisional', 'quality_approved': False,
              'user_authorized_provisional': True, 'source_kernel': 'nadermohamed11/hf-bucket-grounded-sft/1',
              'adapter_sha256': EXPECTED_ADAPTER, 'training_examples': 45376,
              'training_base': config['base_model_name_or_path'], 'merge_base': BASE,
              'merge_note': 'CPU export merges the trained LoRA into canonical FP16 base weights; the training base was NF4. This is an evaluation/provisional artifact, not a bit-identical training runtime.',
              'training_rerun': False, 'gpu_required': False, 'quantization': 'Q4_K_M'}

    def save():
        report['elapsed_seconds'] = time.monotonic() - started
        (final / 'export_report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')

    save()
    print('Loading canonical FP16 base on Kaggle CPU; original adapter is verified.', flush=True)
    tokenizer = AutoTokenizer.from_pretrained(BASE)
    model = AutoModelForCausalLM.from_pretrained(BASE, torch_dtype=torch.float16,
                                                device_map={'': 'cpu'}, low_cpu_mem_usage=True)
    report['base_revision'] = getattr(model.config, '_commit_hash', None)
    model = PeftModel.from_pretrained(model, str(adapter), is_trainable=False)
    merged = model.merge_and_unload(safe_merge=True)
    merged_dir = scratch / 'merged'
    merged.save_pretrained(str(merged_dir), safe_serialization=True, max_shard_size='2GB')
    tokenizer.save_pretrained(str(merged_dir))
    del merged, model
    gc.collect()
    report['status'] = 'merged'
    save()

    llama = scratch / 'llama.cpp'
    subprocess.run(['git', 'clone', '--depth', '1', 'https://github.com/ggml-org/llama.cpp.git', str(llama)], check=True)
    report['llama_cpp_commit'] = subprocess.check_output(['git', '-C', str(llama), 'rev-parse', 'HEAD'], text=True).strip()
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', str(llama / 'gguf-py')], check=True)
    build = llama / 'build'
    subprocess.run(['cmake', '-S', str(llama), '-B', str(build), '-DGGML_CUDA=OFF',
                    '-DLLAMA_CURL=OFF', '-DLLAMA_BUILD_TESTS=OFF', '-DCMAKE_BUILD_TYPE=Release'], check=True)
    subprocess.run(['cmake', '--build', str(build), '--target', 'llama-quantize', '-j', '2'], check=True)
    f16 = scratch / 'kareem-hf-f16.gguf'
    subprocess.run([sys.executable, str(llama / 'convert_hf_to_gguf.py'), str(merged_dir),
                    '--outfile', str(f16), '--outtype', 'f16'], check=True)
    target = final / 'kareem-hf-provisional.Q4_K_M.gguf'
    subprocess.run([str(build / 'bin/llama-quantize'), str(f16), str(target), 'Q4_K_M'], check=True)
    with target.open('rb') as handle:
        if handle.read(4) != b'GGUF':
            raise ValueError('Invalid GGUF artifact.')
    report.update(status='export_complete', gguf_sha256=file_sha256(target), gguf_bytes=target.stat().st_size,
                  versions={name: importlib.metadata.version(name) for name in ('torch', 'transformers', 'peft', 'gguf')})
    (final / 'system_prompt.txt').write_text(system_prompt, encoding='utf-8')
    save()
    print('Provisional CPU export complete:', json.dumps(report), flush=True)
    return report
