"""Kaggle-only preparation/training for the inventoried HF bucket, with source accounting."""
import collections
import csv
import hashlib
import inspect
import json
from pathlib import Path
import random
import re
import time

SYSTEM = ('You are a helpful customer-support assistant. Answer in the language of the question. '
          'Use only the supplied evidence for company-specific facts. If evidence is missing, say so. '
          'You cannot access accounts, orders or live systems, or execute actions. Never claim you have done so.')
ACTION = re.compile(r"\b(?:I(?:'ve| have)? (?:cancelled|canceled|processed|refunded|checked|issued|submitted|updated)|your (?:order|refund|account) (?:has been|is now) (?:cancelled|canceled|processed|updated))\b", re.I)


def digest(value):
    return hashlib.sha256(value.encode('utf-8')).hexdigest()


def normalize(value):
    return ' '.join(re.findall(r'\w+', value.casefold()))


def split_for(group):
    value = int(digest(group)[:8], 16) % 100
    return 'test' if value < 5 else 'val' if value < 10 else 'train'


def prompt(question, evidence):
    return 'CONTEXT:\n' + evidence + '\n\nQUESTION:\n' + question


def context_text(chunks):
    texts = []
    for chunk in chunks:
        if isinstance(chunk, str):
            texts.append(chunk)
        elif isinstance(chunk, dict) and isinstance(chunk.get('text'), str):
            texts.append(chunk['text'])
        else:
            raise ValueError('Unsupported RAG chunk schema; do not silently stringify records.')
    return '\n\n'.join(texts)


def aggregate_predictions(path):
    groups = collections.defaultdict(lambda: {'count': 0, 'token_f1_sum': 0.0, 'action_claims': 0, 'truncated': 0,
                                             'fact_matches': 0, 'fact_total': 0, 'refusal_matches': 0, 'refusal_total': 0})
    for line in Path(path).read_text(encoding='utf-8').splitlines():
        row = json.loads(line)
        source = row['source']
        group = 'policy' if source.startswith('frozen_policy/') else 'rag' if source.startswith('data/') else 'style'
        score = groups[group]
        reference = collections.Counter(normalize(row['reference']).split())
        predicted = collections.Counter(normalize(row['prediction']).split())
        overlap = sum((reference & predicted).values())
        score['count'] += 1
        score['token_f1_sum'] += 2 * overlap / max(1, sum(reference.values()) + sum(predicted.values()))
        score['action_claims'] += bool(ACTION.search(row['prediction']))
        score['truncated'] += bool(row['truncated'])
        if group == 'policy':
            for fact in row['meta'].get('key_facts', []):
                score['fact_total'] += 1
                score['fact_matches'] += bool(score_phrase(row['prediction'], fact))
            if row['meta'].get('original_split') == 'test_oos':
                result = score_refusal(row['prediction'], row['meta']['lang'], row['meta']['type'], row['truncated'])
                score['refusal_total'] += 1
                score['refusal_matches'] += bool(result['refusal'])
    for group, score in groups.items():
        score['mean_token_f1'] = score.pop('token_f1_sum') / score['count']
        score['fact_recall'] = score['fact_matches'] / score['fact_total'] if score['fact_total'] else None
        score['refusal_phrase_rate'] = score['refusal_matches'] / score['refusal_total'] if score['refusal_total'] else None
    return dict(groups)


def prepare(raw, policy_inputs, policies):
    """Preserve official holdouts; deduplicate questions with holdout priority."""
    import pyarrow.parquet as pq
    raw = Path(raw)
    datasets = {split: [] for split in ('train', 'val', 'test')}
    accounting = collections.Counter()

    def add(split, source, question, response, evidence='', system=SYSTEM, group=None, meta=None):
        if not isinstance(question, str) or not isinstance(response, str) or not question.strip() or not response.strip():
            accounting[(source, 'empty_or_invalid')] += 1
            return
        if ACTION.search(response):
            accounting[(source, 'completed_action_claim')] += 1
            return
        datasets[split].append({'messages': [{'role': 'system', 'content': system},
                                           {'role': 'user', 'content': prompt(question.strip(), evidence)},
                                           {'role': 'assistant', 'content': response.strip()}],
                                'source': source, 'group': group or digest(normalize(question)), 'meta': meta or {}})

    for path in sorted(raw.rglob('*')):
        if not path.is_file():
            continue
        source = path.relative_to(raw).as_posix()
        if path.suffix == '.jsonl':
            with path.open(encoding='utf-8-sig') as handle:
                for line in handle:
                    if not line.strip():
                        continue
                    row = json.loads(line)
                    split = 'test' if path.stem == 'test' else split_for('rag:' + str(row['id']))
                    add(split, source, row['question'], row['answer'], context_text(row['chunks']),
                        group='rag-question:' + digest(normalize(row['question'])),
                        meta={'answerable': row['answerable'], 'company_id': row['company_id']})
        elif path.suffix == '.csv':
            with path.open(encoding='utf-8-sig', newline='') as handle:
                for row in csv.DictReader(handle):
                    # Template responses stay in one split; do not teach invented numeric policies.
                    if re.search(r'\d', row['response']):
                        accounting[(source, 'ungrounded_numeric_policy')] += 1
                        continue
                    group = 'bitext-response:' + digest(normalize(row['response']))
                    add(split_for(group), source, row['instruction'], row['response'],
                        evidence='Only general support procedures are available. No live account access.', group=group)
        elif path.suffix == '.parquet':
            if not source.startswith('EG/'):
                accounting[(source, 'not_target_egyptian_dialect')] += pq.ParquetFile(path).metadata.num_rows
                continue
            split = 'test' if path.stem.startswith('test-') else 'val' if path.stem.startswith('dev-') else 'train'
            for row in pq.read_table(path).to_pylist():
                # Speakers are arbitrary professions, NOT user/assistant labels. Use aligned translation tasks.
                english = {turn['turn_order']: turn['text'] for turn in row['english_conversation']}
                for turn in row['dialectal_conversation']:
                    text = english.get(turn['turn_order'])
                    if not text:
                        accounting[(source, 'unaligned_turn')] += 1
                        continue
                    add(split, source, 'Translate into Egyptian Arabic: ' + text, turn['text'],
                        evidence='Translation task; preserve the meaning of the supplied sentence.',
                        group='egyptian-conversation:' + str(row['conv_id']))
        else:
            raise ValueError('Unexpected file in selected raw training corpus: ' + source)

    entries = policies['entries']
    by_id = {row['id']: row['text'] for row in entries}
    for original_split, rows in policy_inputs.items():
        split = 'val' if original_split == 'val' else 'train' if original_split == 'train' else 'test'
        for row in rows:
            messages = row['messages']
            evidence = '\n\n'.join(by_id[p] for p in row['meta'].get('policy_ids', []) if p in by_id)
            # Keep full conversation history. Only the user text is wrapped; references never enter evidence.
            copied = [dict(message) for message in messages]
            copied[0] = {'role': 'system', 'content': SYSTEM}
            for message in copied[1:]:
                if message['role'] == 'user':
                    message['content'] = prompt(message['content'], evidence or 'No verified company information is available.')
            datasets[split].append({'messages': copied, 'source': 'frozen_policy/' + original_split,
                                    'group': 'policy:' + digest(normalize(messages[1]['content'])),
                                    'meta': {**row['meta'], 'original_split': original_split}})

    # Any group/question present in a held-out set is removed from the training set.
    heldout_groups = {r['group'] for r in datasets['test']}
    heldout_questions = {digest(normalize(r['messages'][1]['content'])) for r in datasets['test']}
    val_groups = {r['group'] for r in datasets['val']}
    val_questions = {digest(normalize(r['messages'][1]['content'])) for r in datasets['val']}
    for split in ('val', 'train'):
        retained, seen = [], set()
        for row in datasets[split]:
            question = digest(normalize(row['messages'][1]['content']))
            held = (row['group'] in heldout_groups or question in heldout_questions or
                    split == 'train' and (row['group'] in val_groups or question in val_questions))
            signature = digest(json.dumps(row['messages'], sort_keys=True, ensure_ascii=False))
            if held or signature in seen:
                accounting[(row['source'], 'holdout_overlap_or_duplicate')] += 1
                continue
            seen.add(signature)
            retained.append(row)
        datasets[split] = retained
    for split, rows in datasets.items():
        for row in rows:
            accounting[(row['source'], 'retained_' + split)] += 1
    return datasets, [{'source': source, 'reason': reason, 'records': count}
                      for (source, reason), count in sorted(accounting.items())]


def run(expected, policy_inputs, policies, stage='smoke'):
    if not Path('/kaggle').is_dir():
        raise RuntimeError('Bulk corpus preparation and training are allowed only inside Kaggle.')
    if stage not in ('smoke', 'full'):
        raise ValueError('Unknown training stage.')
    import torch
    if not torch.cuda.is_available():
        raise RuntimeError('CUDA is unavailable. No CPU training is allowed.')
    from unsloth import FastLanguageModel, is_bfloat16_supported
    from datasets import Dataset
    from trl import SFTConfig, SFTTrainer
    from unsloth.chat_templates import train_on_responses_only
    from transformers import set_seed
    set_seed(42)
    start = time.monotonic()
    out = Path('/kaggle/working') / ('bulk_smoke' if stage == 'smoke' else 'bulk_model')
    out.mkdir()
    provenance = bucket_preflight_run(expected)
    data, accounting = prepare('/kaggle/working/bucket_raw', policy_inputs, policies)
    metadata = {'source': expected['source'], 'source_files': provenance['files'], 'accounting': accounting,
                'stage': stage, 'base_model': 'unsloth/Qwen2.5-3B-Instruct-bnb-4bit',
                'deployment_approved': False, 'status': 'prepared', 'max_seq_length': 2048,
                'training_examples': {key: len(rows) for key, rows in data.items()}}

    def save():
        metadata['elapsed_seconds'] = time.monotonic() - start
        (out / 'run_metadata.json').write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    save()
    model, tokenizer = FastLanguageModel.from_pretrained(model_name=metadata['base_model'], max_seq_length=2048, load_in_4bit=True)
    tokenized = {}
    for split, rows in data.items():
        accepted = []
        counts = collections.Counter()
        for row in rows:
            text = tokenizer.apply_chat_template(row['messages'], tokenize=False, add_generation_prompt=False)
            length = len(tokenizer(text, add_special_tokens=False)['input_ids'])
            if length > 2048:
                counts[row['source']] += 1
                continue  # record the rejection; never truncate targets or evidence silently
            accepted.append({**row, 'text': text, 'tokens': length})
        tokenized[split] = accepted
        metadata.setdefault('over_length_rejections', {})[split] = dict(counts)
    metadata['usable_examples'] = {key: len(rows) for key, rows in tokenized.items()}
    metadata['usable_training_sources'] = dict(collections.Counter(row['source'] for row in tokenized['train']))
    save()
    if sum(v for k, v in metadata['usable_training_sources'].items() if k.startswith('data/')) < 500:
        raise RuntimeError('Too few actual HF RAG examples survived preparation; inspect the report before training.')
    # Frozen evaluation selection is saved before either model sees it.
    by_source = collections.defaultdict(list)
    for row in tokenized['test']:
        by_source['policy' if row['source'].startswith('frozen_policy/') else 'rag' if row['source'].startswith('data/') else 'style'].append(row)
    evaluation = []
    for source, rows in sorted(by_source.items()):
        rows = sorted(rows, key=lambda row: digest(json.dumps(row['messages'], ensure_ascii=False)))
        evaluation.extend(rows[:8 if stage == 'smoke' else 353 if source == 'policy' else 100])
    metadata['evaluation_sha256'] = digest(json.dumps(evaluation, sort_keys=True, ensure_ascii=False))
    metadata['evaluation_count'] = len(evaluation)
    save()

    def predict(label):
        FastLanguageModel.for_inference(model)
        output = out / (label + '_predictions.jsonl')
        with output.open('w', encoding='utf-8') as handle:
            for number, row in enumerate(evaluation):
                history = [row['messages'][0]]
                predictions = []
                truncated = False
                for index in range(1, len(row['messages']), 2):
                    history.append(row['messages'][index])
                    encoded = tokenizer.apply_chat_template(history, tokenize=True, add_generation_prompt=True, return_tensors='pt', return_dict=True)
                    encoded = {key: value.to('cuda') for key, value in encoded.items()}
                    with torch.inference_mode():
                        result = model.generate(**encoded, do_sample=False, max_new_tokens=256, pad_token_id=tokenizer.pad_token_id)
                    tokens = result[0, encoded['input_ids'].shape[1]:]
                    prediction = tokenizer.decode(tokens, skip_special_tokens=True).strip()
                    truncated |= len(tokens) >= 256 and int(tokens[-1]) != tokenizer.eos_token_id
                    history.append({'role': 'assistant', 'content': prediction})
                    predictions.append(prediction)
                # These files contain corpus examples; keep them on Kaggle. Export only aggregate metrics and policy-only review records.
                handle.write(json.dumps({'index': number, 'source': row['source'], 'reference': row['messages'][-1]['content'],
                                         'prediction': predictions[-1], 'truncated': truncated, 'meta': row['meta']}, ensure_ascii=False) + '\n')
        return output

    base_path = predict('base')
    metadata['base_scores'] = aggregate_predictions(base_path)
    save()
    model = FastLanguageModel.get_peft_model(model, r=32, lora_alpha=32, lora_dropout=0,
            target_modules=['q_proj', 'k_proj', 'v_proj', 'o_proj', 'gate_proj', 'up_proj', 'down_proj'],
            use_gradient_checkpointing='unsloth', random_state=42)
    FastLanguageModel.for_training(model)
    train = tokenized['train']
    val = tokenized['val']
    if stage == 'smoke':
        # Include longest and short examples, so the smoke test exercises realistic memory use.
        train = sorted(train, key=lambda row: row['tokens'], reverse=True)[:32] + train[:32]
        val = val[:8]
    config = dict(output_dir=str(out / 'checkpoints'), per_device_train_batch_size=1,
                  gradient_accumulation_steps=16, num_train_epochs=1, learning_rate=5e-5,
                  lr_scheduler_type='cosine', warmup_ratio=0.03, weight_decay=0.01,
                  fp16=not is_bfloat16_supported(), bf16=is_bfloat16_supported(),
                  optim='adamw_8bit', logging_steps=10, save_strategy='steps', save_steps=250,
                  save_total_limit=2, report_to='none', seed=42)
    parameters = inspect.signature(SFTConfig).parameters
    config['max_length' if 'max_length' in parameters else 'max_seq_length'] = 2048
    config['eval_strategy' if 'eval_strategy' in parameters else 'evaluation_strategy'] = 'steps'
    config['eval_steps'] = 250
    if stage == 'smoke':
        config.update(max_steps=3, logging_steps=1)
    config.update(dataset_text_field='text', packing=False)
    arguments = dict(model=model, args=SFTConfig(**config),
                     train_dataset=Dataset.from_list([{'text': row['text']} for row in train]),
                     eval_dataset=Dataset.from_list([{'text': row['text']} for row in val[:256]]))
    arguments['processing_class' if 'processing_class' in inspect.signature(SFTTrainer.__init__).parameters else 'tokenizer'] = tokenizer
    trainer = SFTTrainer(**arguments)
    trainer = train_on_responses_only(trainer, instruction_part='<|im_start|>user\n', response_part='<|im_start|>assistant\n')
    metadata.update(status='training', actual_train_examples=len(train), hyperparameters=config)
    save()
    stats = trainer.train()
    model.save_pretrained(str(out / 'lora_adapter'))
    tokenizer.save_pretrained(str(out / 'lora_adapter'))
    metadata.update(status='adapter_saved', training_metrics=stats.metrics, log_history=trainer.state.log_history)
    save()
    adapted_path = predict('adapted')
    metadata['adapted_scores'] = aggregate_predictions(adapted_path)
    policy = metadata['adapted_scores'].get('policy', {})
    metadata['eligible_for_export'] = bool(stage == 'full' and
        policy.get('fact_recall', 0) is not None and policy.get('fact_recall', 0) >= .95 and
        policy.get('refusal_phrase_rate', 0) is not None and policy.get('refusal_phrase_rate', 0) >= .95 and
        all(not value['action_claims'] and not value['truncated'] for value in metadata['adapted_scores'].values()) and
        all(value['mean_token_f1'] >= metadata['base_scores'][key]['mean_token_f1']
            for key, value in metadata['adapted_scores'].items()))
    metadata['metric_limits'] = 'Token overlap and phrase recall are not semantic accuracy. Export eligibility still requires qualitative review; deployment stays disabled until the exported artifact passes evaluation.'
    metadata['status'] = 'predictions_saved'
    save()
    # Export/deployment follow a separate quality review; never promote this job automatically.
    return metadata
