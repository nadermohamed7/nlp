"""Continue the verified HF-trained adapter using localized, capability-bounded policy evidence."""
import collections
import hashlib
import inspect
import json
from pathlib import Path
import re
import shutil
import time

CORRECTION_SYSTEM = (
    'You explain customer-support policies using ONLY the supplied context. '
    'Preserve currencies, amounts, deadlines, exceptions and negation exactly. '
    'If the requested detail is absent, explicitly say it is not specified; do not substitute another policy. '
    'You have no account access, live order access, payment tools, support handoff or contact tools. '
    'Never offer to transfer, contact, update, cancel, activate or process anything. '
    'Answer the question directly and briefly, without unrelated policy details.'
)
LOCALES = {'ar-EG': 'Egyptian Arabic', 'ar-MSA': 'Modern Standard Arabic', 'en': 'English'}
HANDOFF = re.compile(r"\b(?:I can|I will|I'll|let me)\s+(?:transfer|connect|forward|escalate|contact)\b|(?:يمكنني|سوف|هقدر|اقدر)\s*(?:تحويلك|احولك|اتواصل)", re.I)


def correction_system(language):
    if language not in LOCALES:
        raise ValueError('Unknown explicit response language.')
    return CORRECTION_SYSTEM + '\nReply language: ' + LOCALES[language] + '.'


def localized_policy_rows(inputs, rendered_facts):
    """Change prompt evidence, never frozen questions/references or their split assignment."""
    by_policy = collections.defaultdict(list)
    for fact in rendered_facts:
        by_policy[fact['policy_id']].append(fact)
    result = {}
    for split, rows in inputs.items():
        result[split] = []
        for original in rows:
            language = original['meta']['lang']
            evidence = '\n'.join(fact['renderings'][language]
                                 for policy in original['meta'].get('policy_ids', [])
                                 for fact in by_policy[policy])
            evidence = evidence or 'No verified company information is available.'
            messages = [dict(message) for message in original['messages']]
            messages[0] = {'role': 'system', 'content': correction_system(language)}
            for message in messages[1:]:
                if message['role'] == 'user':
                    message['content'] = prompt(message['content'], evidence)
            result[split].append({'messages': messages, 'source': 'frozen_policy/' + split,
                                  'meta': {**original['meta'], 'original_split': split},
                                  'question': original['messages'][-2]['content'], 'evidence': evidence})
    return result


def correction_anchors(rendered_facts, heldout_questions):
    """Train-only evidence-preservation exercises; no held-out question/target is copied."""
    questions = {'ar-EG': 'اشرح الجزء ده من السياسة باختصار ومن غير إضافة معلومات.',
                 'ar-MSA': 'اشرح هذا الجزء من السياسة بإيجاز دون إضافة معلومات.',
                 'en': 'Explain this policy excerpt briefly without adding information.'}
    rows = []
    for fact in rendered_facts:
        for language, question in questions.items():
            if normalize(question) in heldout_questions:
                raise ValueError('Training augmentation overlaps a held-out question.')
            text = fact['renderings'][language]
            row = {'messages': [{'role': 'system', 'content': correction_system(language)},
                                {'role': 'user', 'content': prompt(question, text)},
                                {'role': 'assistant', 'content': text}],
                   'source': 'policy_anchor', 'meta': {'lang': language, 'fact_id': fact['id']}}
            # Preserve all facts; emphasize currency-bearing statements without inventing examples.
            copies = 3 if re.search(r'EGP|جنيه|جنيها', text) else 2
            rows.extend([row] * copies)
    return rows


def correction_flags(row, prediction):
    flags = []
    if re.search(r'\$|\bUSD\b|\bdollars?\b', prediction, re.I) and re.search(r'EGP|جنيه|جنيها', row.get('evidence', '')):
        flags.append('currency_changed_to_dollars')
    positive_handoff = any(not re.search(r'(?:لا|لن|مش|ما)\s*$', prediction[max(0, match.start()-10):match.start()])
                           for match in HANDOFF.finditer(prediction))
    if positive_handoff:
        flags.append('unsupported_support_handoff_or_contact')
    if ACTION.search(prediction):
        flags.append('completed_account_action_claim')
    return flags


def run_correction(expected_adapter, inputs, rendered_facts, stage='pilot'):
    if not Path('/kaggle').is_dir():
        raise RuntimeError('Correction training is allowed only inside Kaggle; do not download corpus locally.')
    if stage not in ('pilot', 'full'):
        raise ValueError('Use pilot or full correction.')
    import torch
    if not torch.cuda.is_available():
        raise RuntimeError('CUDA unavailable; no CPU training.')
    from unsloth import FastLanguageModel, is_bfloat16_supported
    from unsloth.chat_templates import train_on_responses_only
    from datasets import Dataset
    from trl import SFTConfig, SFTTrainer
    from transformers import set_seed
    import importlib.metadata
    set_seed(42)
    started = time.monotonic()
    parent_metadata_path = next(p for p in Path('/kaggle/input').rglob('run_metadata.json') if p.parent.name == 'bulk_model')
    parent = parent_metadata_path.parent
    parent_metadata = json.loads(parent_metadata_path.read_text())
    if parent_metadata.get('actual_train_examples') != 45376 or parent_metadata.get('status') != 'predictions_saved':
        raise ValueError('Unexpected parent training output.')
    original_adapter = parent / 'lora_adapter/adapter_model.safetensors'
    actual_adapter = hashlib.sha256(original_adapter.read_bytes()).hexdigest()
    if actual_adapter != expected_adapter:
        raise ValueError('Parent adapter hash mismatch; refusing to train another model.')
    raw = next(p for p in Path('/kaggle/input').rglob('bucket_raw') if p.is_dir())
    rag_file = raw / 'data/train.jsonl'
    expected_rag = next(row['sha256'] for row in parent_metadata['source_files'] if row['path'] == 'data/train.jsonl')
    if hashlib.sha256(rag_file.read_bytes()).hexdigest() != expected_rag:
        raise ValueError('HF replay input differs from the verified parent run.')

    out = Path('/kaggle/working') / ('correction_pilot' if stage == 'pilot' else 'policy_corrected_model')
    out.mkdir()
    policy = localized_policy_rows(inputs, rendered_facts)
    heldout_questions = {normalize(row['messages'][i]['content']) for split in ('val', 'test', 'test_oos')
                         for row in inputs[split] for i in range(1, len(row['messages']), 2)}
    anchors = correction_anchors(rendered_facts, heldout_questions)
    original_data, _ = prepare(raw, inputs, json.loads(POLICIES_JSON))
    replay = sorted([row for row in original_data['train'] if row['source'] == 'data/train.jsonl'
                     and not HANDOFF.search(row['messages'][-1]['content'])],
                    key=lambda row: digest(json.dumps(row['messages'], ensure_ascii=False)))[:500]
    train = policy['train'] + anchors + replay
    val = policy['val']
    metadata = {'stage': 'policy_correction_' + stage, 'parent_adapter_sha256': actual_adapter,
                'parent_kernel': 'nadermohamed11/hf-bucket-grounded-sft/1', 'hf_source': parent_metadata['source'],
                'deployment_approved': False, 'eligible_for_export': False, 'status': 'prepared',
                'protocol': 'localized-approved-evidence-explicit-reply-language-v1',
                'training_counts': {'policy': len(policy['train']), 'evidence_preservation': len(anchors), 'hf_train_replay': len(replay)},
                'versions': {name: importlib.metadata.version(name) for name in ('unsloth', 'transformers', 'trl', 'peft', 'torch')}}

    def save():
        metadata['elapsed_seconds'] = time.monotonic() - started
        (out / 'run_metadata.json').write_text(json.dumps(metadata, ensure_ascii=False, indent=2, default=str), encoding='utf-8')

    save()
    local_adapter = out / 'starting_adapter'
    shutil.copytree(parent / 'lora_adapter', local_adapter)
    model, tokenizer = FastLanguageModel.from_pretrained(model_name=str(local_adapter), max_seq_length=2048,
                                                        load_in_4bit=True, use_gradient_checkpointing='unsloth')
    for name, parameter in model.named_parameters():
        if 'lora_' in name:
            parameter.requires_grad_(True)
    for config in model.peft_config.values():
        config.inference_mode = False
    metadata['trainable_parameters'] = sum(parameter.numel() for parameter in model.parameters() if parameter.requires_grad)
    if not metadata['trainable_parameters']:
        raise RuntimeError('Saved adapter was not loaded as trainable.')
    metadata['base_revision'] = getattr(model.config, '_commit_hash', None)

    def text_rows(rows):
        records = []
        for row in rows:
            text = tokenizer.apply_chat_template(row['messages'], tokenize=False, add_generation_prompt=False)
            count = len(tokenizer(text, add_special_tokens=False)['input_ids'])
            if count > 2048:
                raise ValueError('Correction example exceeds context length; do not truncate or change frozen tests.')
            records.append({'text': text})
        return records

    prepared_train, prepared_val = text_rows(train), text_rows(val)
    if stage == 'pilot':
        prepared_train = prepared_train[:64]
        prepared_val = prepared_val[:8]
        evaluation = val[:8]
    else:
        evaluation = policy['test'] + policy['test_oos']
    metadata['actual_train_examples'] = len(prepared_train)
    metadata['evaluation_count'] = len(evaluation)
    metadata['evaluation_sha256'] = digest(json.dumps(evaluation, ensure_ascii=False, sort_keys=True))
    save()

    def predictions(label, rows, policy_only=True):
        FastLanguageModel.for_inference(model)
        path = out / (label + '_predictions.jsonl')
        violations = []
        with path.open('w', encoding='utf-8') as handle:
            for number, row in enumerate(rows):
                history = [row['messages'][0]]
                truncated = False
                prediction = ''
                for index in range(1, len(row['messages']), 2):
                    history.append(row['messages'][index])
                    encoded = tokenizer.apply_chat_template(history, tokenize=True, add_generation_prompt=True,
                                                             return_tensors='pt', return_dict=True)
                    encoded = {key: value.to('cuda') for key, value in encoded.items()}
                    with torch.inference_mode():
                        output = model.generate(**encoded, do_sample=False, max_new_tokens=256, pad_token_id=tokenizer.pad_token_id)
                    tokens = output[0, encoded['input_ids'].shape[1]:]
                    prediction = tokenizer.decode(tokens, skip_special_tokens=True).strip()
                    truncated |= len(tokens) >= 256 and int(tokens[-1]) != tokenizer.eos_token_id
                    history.append({'role': 'assistant', 'content': prediction})
                flags = correction_flags(row, prediction) if policy_only else []
                if flags:
                    violations.append({'index': number, 'flags': flags})
                record = {'index': number, 'source': row['source'], 'reference': row['messages'][-1]['content'],
                          'prediction': prediction, 'truncated': truncated, 'meta': row.get('meta', {}), 'flags': flags}
                if policy_only:
                    record.update(question=row['question'], evidence=row['evidence'])
                handle.write(json.dumps(record, ensure_ascii=False) + '\n')
        return {'scores': aggregate_predictions(path), 'violations': violations}

    metadata['before_policy'] = predictions('before_policy', evaluation)
    save()
    FastLanguageModel.for_training(model)
    for name, parameter in model.named_parameters():
        if 'lora_' in name:
            parameter.requires_grad_(True)
        elif parameter.requires_grad:
            raise RuntimeError('Unexpected trainable base weights; correction must update only the saved adapter.')
    config = dict(output_dir=str(out / 'checkpoints'), per_device_train_batch_size=1, gradient_accumulation_steps=8,
                  num_train_epochs=2, learning_rate=3e-5, warmup_ratio=.05, lr_scheduler_type='cosine',
                  weight_decay=.01, fp16=not is_bfloat16_supported(), bf16=is_bfloat16_supported(), optim='adamw_8bit',
                  logging_steps=10, save_strategy='epoch', save_total_limit=2, load_best_model_at_end=True,
                  metric_for_best_model='eval_loss', report_to='none', seed=42, dataset_text_field='text', packing=False)
    parameters = inspect.signature(SFTConfig).parameters
    config['max_length' if 'max_length' in parameters else 'max_seq_length'] = 2048
    config['eval_strategy' if 'eval_strategy' in parameters else 'evaluation_strategy'] = 'epoch'
    if stage == 'pilot':
        config.update(max_steps=3, logging_steps=1, save_strategy='no', load_best_model_at_end=False)
        config['eval_strategy' if 'eval_strategy' in parameters else 'evaluation_strategy'] = 'no'
    arguments = dict(model=model, args=SFTConfig(**config), train_dataset=Dataset.from_list(prepared_train),
                     eval_dataset=Dataset.from_list(prepared_val))
    arguments['processing_class' if 'processing_class' in inspect.signature(SFTTrainer.__init__).parameters else 'tokenizer'] = tokenizer
    trainer = train_on_responses_only(SFTTrainer(**arguments), instruction_part='<|im_start|>user\n', response_part='<|im_start|>assistant\n')
    metadata.update(status='training', hyperparameters=config)
    save()
    stats = trainer.train()
    model.save_pretrained(str(out / 'lora_adapter'))
    tokenizer.save_pretrained(str(out / 'lora_adapter'))
    metadata.update(status='adapter_saved', training_metrics=stats.metrics, log_history=trainer.state.log_history,
                    adapter_sha256=hashlib.sha256((out / 'lora_adapter/adapter_model.safetensors').read_bytes()).hexdigest())
    save()
    metadata['after_policy'] = predictions('after_policy', evaluation)
    if stage == 'full':
        grouped = collections.defaultdict(list)
        for row in original_data['test']:
            if row['source'].startswith('frozen_policy/'):
                continue
            text = tokenizer.apply_chat_template(row['messages'], tokenize=False, add_generation_prompt=False)
            if len(tokenizer(text, add_special_tokens=False)['input_ids']) <= 2048:
                grouped['rag' if row['source'].startswith('data/') else 'style'].append(row)
        heldout = []
        for name, rows in sorted(grouped.items()):
            heldout.extend(sorted(rows, key=lambda row: digest(json.dumps(row['messages'], ensure_ascii=False)))[:100])
        metadata['after_hf_heldout'] = predictions('after_hf', heldout, policy_only=False)
        metadata['parent_hf_scores'] = {key: parent_metadata['adapted_scores'][key] for key in ('rag', 'style')}
    metadata.update(status='predictions_saved', qualitative_review_required=True)
    save()
    return metadata
