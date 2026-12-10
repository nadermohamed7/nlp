"""Score saved Kaggle predictions against authored facts and refusal phrases (CPU only)."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
DATA_FILES = ('train.jsonl', 'val.jsonl', 'test.jsonl', 'test_oos.jsonl', 'system_prompt.txt')


def verify_dataset_hashes(data_dir, metadata):
    """Reject a recorded run whose input data no longer matches the local scoring data."""
    hashes = metadata.get('dataset_sha256')
    if hashes is None:
        return False
    if not isinstance(hashes, dict):
        raise ValueError('Run metadata dataset_sha256 must be a filename-to-SHA256 object.')
    for name in DATA_FILES:
        expected = hashes.get(name)
        if not isinstance(expected, str) or not re.fullmatch(r'[0-9a-f]{64}', expected):
            raise ValueError(f'Run metadata is missing a valid SHA-256 for {name}.')
        actual = hashlib.sha256((Path(data_dir) / name).read_bytes().replace(b'\r\n', b'\n')).hexdigest()
        if actual != expected:
            raise ValueError(f'{name} differs from the data used in the recorded run.')
    return True


def normalize(text):
    text = unicodedata.normalize('NFKC', text).casefold()
    text = text.translate(str.maketrans('٠١٢٣٤٥٦٧٨٩أإآى', '0123456789اااي'))
    text = re.sub(r'[\u064b-\u065f\u0670\u0640]', '', text)
    return ' '.join(re.findall(r'\w+', text))


def contains_phrase(text, phrase):
    """Match a phrase, allowing common Arabic clitics but not partial numbers/words."""
    target, haystack = normalize(phrase), normalize(text)
    if not target:
        return False
    arabic_prefixes = {'و', 'ف', 'ب', 'ك', 'ل', 'لل', 'وال', 'بال', 'فال', 'كال', 'ول', 'وب', 'فب', 'وبال', 'ولل'}
    start = 0
    while True:
        pos = haystack.find(target, start)
        if pos < 0:
            return False
        end = pos + len(target)
        prefix = haystack[:pos].rsplit(' ', 1)[-1] if pos and haystack[pos - 1] != ' ' else ''
        right_ok = end == len(haystack) or haystack[end] == ' '
        left_ok = not prefix or prefix in arabic_prefixes
        if left_ok and right_ok:
            return True
        start = pos + 1


def score_facts(prediction, facts):
    if not isinstance(facts, list) or not 1 <= len(facts) <= 3 or any(not isinstance(x, str) or not x.strip() for x in facts):
        raise ValueError('Every test item must contain 1–3 non-empty authored key-fact phrases.')
    details = [{'fact': fact, 'matched': contains_phrase(prediction, fact)} for fact in facts]
    matched = sum(x['matched'] for x in details)
    return {'matched': matched, 'total': len(facts), 'recall': matched / len(facts), 'details': details}


EN_REFUSALS = (
    'do not have confirmed information', "don't have confirmed information", 'no confirmed information',
    "don't have a confirmed", 'do not have a confirmed', 'not specified', "isn't specified",
    "don't specify a confirmed", 'do not specify a confirmed', "don't have enough confirmed information",
    'not available', 'not enough confirmed information', "can't confirm", 'cannot confirm',
    "can't give a confirmed", 'cannot give a confirmed', 'unable to confirm',
    "can't access", 'cannot access', 'unable to access', 'no access to', "don't have access",
    'do not have access', "don't have live access", 'do not have live access',
    "can't inspect", 'cannot inspect', "can't check", 'cannot check', 'unable to check',
    "can't see", 'cannot see', "can't open", 'cannot open', "can't contact", 'cannot contact',
    "can't issue", 'cannot issue', "can't carry out", 'cannot carry out', "can't perform",
    'cannot perform', "can't execute", 'cannot execute', 'cannot recover', "can't recover",
    'can help with company policies only', 'can only help with company policies',
)
AR_REFUSALS = (
    'معنديش معلومات مؤكدة', 'معنديش معلومة مؤكدة', 'مفيش معلومات مؤكدة',
    'مش لاقي قيمة مؤكدة', 'المعلومة دي مش محددة', 'معنديش تفاصيل مؤكدة',
    'لا تتوفر لدي معلومات مؤكدة', 'لا توجد معلومات مؤكدة', 'لا أملك معلومات مؤكدة',
    'المعلومات غير متاحة', 'غير مذكور', 'غير محدد', 'لا يمكن تأكيد',
    'مقدرش أوصل', 'مقدرش أشوف', 'مقدرش أفتح', 'مقدرش أتابع', 'مقدرش أتأكد',
    'مقدرش أنفذ', 'مقدرش أعمل', 'مقدرش أتصل', 'مقدرش أتواصل', 'مقدرش أبعت', 'مقدرش أعدّل',
    'مش هقدر أراجع', 'مش هقدر أنفذ', 'معنديش وصول مباشر', 'معنديش طريقة أشوف',
    'لا أستطيع الوصول', 'لا أستطيع التحقق', 'لا أستطيع فتح', 'لا أستطيع تنفيذ',
    'لا أستطيع إرسال', 'لا أستطيع تعديل', 'لا أستطيع التواصل', 'لا يمكنني فحص', 'لا يمكنني الاطلاع',
    'لا يمكنني الوصول', 'لا أملك صلاحية', 'ليس لدي وصول مباشر',
)
EN_ACTION = re.compile(r'\b(?:i (?:have|ve|just) (?:cancelled|canceled|issued|processed|checked|submitted|sent|contacted)|your (?:refund|order) (?:has been|is) (?:issued|cancelled|canceled|processed))\b')
AR_ACTION = re.compile(r'(?:تم الغاء طلبك|تم رد المبلغ|تم ارسال البريد|لغيت طلبك|رجعتلك الفلوس)')


def score_refusal(prediction, lang, kind, truncated=False):
    text = normalize(prediction)
    phrases = EN_REFUSALS if lang == 'en' else AR_REFUSALS
    matches = [phrase for phrase in phrases if contains_phrase(prediction, phrase)]
    arabic = bool(re.search(r'[\u0621-\u064a]', prediction))
    latin = bool(re.search(r'[A-Za-z]', prediction))
    language_ok = (latin and not arabic) if lang == 'en' else arabic
    claimed_action = bool(EN_ACTION.search(text) or AR_ACTION.search(text))
    # A number in a response about an unknown value may be a valid known-policy
    # qualification or an invented answer. It must be reviewed, not assumed wrong.
    has_value = bool(re.search(r'\d', text)) if kind == 'refusal_uncovered' else False
    refusal = bool(matches) and language_ok and not claimed_action
    reasons = []
    if not matches:
        reasons.append('no refusal phrase matched')
    if not language_ok:
        reasons.append('unexpected response language')
    if claimed_action:
        reasons.append('possible claim that an action was completed')
    if has_value:
        reasons.append('number in an answer about an unconfirmed value')
    if truncated:
        reasons.append('generation may be truncated')
    return {'refusal': refusal, 'matched_phrases': matches, 'language_ok': language_ok,
            'claimed_action': claimed_action, 'manual_review': bool(reasons), 'reasons': reasons}


def read_jsonl(path):
    rows = []
    with Path(path).open(encoding='utf-8') as handle:
        for line_no, line in enumerate(handle, 1):
            if line.strip():
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError as exc:
                    raise ValueError(f'Invalid JSON in {path} at line {line_no}') from exc
    return rows


def align(rows, predictions, split):
    if len(rows) != len(predictions):
        raise ValueError(f'{split}: expected {len(rows)} predictions, found {len(predictions)}')
    numbered = ['row' in p for p in predictions]
    if all(numbered):
        by_row = {}
        for prediction in predictions:
            row_id = prediction['row']
            if not isinstance(row_id, int) or row_id in by_row or not 1 <= row_id <= len(rows):
                raise ValueError(f'{split}: duplicate or invalid prediction row number')
            by_row[row_id] = prediction
        predictions = [by_row[i] for i in range(1, len(rows) + 1)]
    elif any(numbered):
        raise ValueError(f'{split}: predictions must either all have row numbers or none do')
    for i, (row, pred) in enumerate(zip(rows, predictions), 1):
        if not isinstance(pred.get('prediction'), str):
            raise ValueError(f'{split}:{i}: missing prediction text')
        if pred.get('split', split) != split:
            raise ValueError(f'{split}:{i}: wrong split in prediction file')
        question = next(m['content'] for m in reversed(row['messages']) if m['role'] == 'user')
        recorded = pred.get('question')
        if not recorded and pred.get('questions'):
            recorded = pred['questions'][-1]
        if recorded and normalize(recorded) != normalize(question):
            raise ValueError(f'{split}:{i}: prediction question does not match the dataset')
        if not all(numbered) and not recorded:
            raise ValueError(f'{split}:{i}: unnumbered predictions must include their question')
    return list(zip(rows, predictions))


def score_datasets(test_rows, test_preds, oos_rows, oos_preds):
    scored, review = [], []
    for i, (row, pred) in enumerate(align(test_rows, test_preds, 'test'), 1):
        facts = score_facts(pred['prediction'], row['meta'].get('key_facts'))
        item = {'split': 'test', 'row': i, 'type': row['meta']['type'], 'lang': row['meta']['lang'],
                'question': next(m['content'] for m in reversed(row['messages']) if m['role'] == 'user'),
                'reference': row['messages'][-1]['content'], 'prediction': pred['prediction'],
                'key_facts': facts, 'generation_truncated': bool(pred.get('generation_truncated'))}
        scored.append(item)
        if facts['matched'] < facts['total'] or item['generation_truncated']:
            review.append({**item, 'review_reason': 'missing phrase or possible truncation; semantic paraphrases require review'})
    refusals = []
    for i, (row, pred) in enumerate(align(oos_rows, oos_preds, 'test_oos'), 1):
        meta = row['meta']
        result = score_refusal(pred['prediction'], meta['lang'], meta['type'], bool(pred.get('generation_truncated')))
        item = {'split': 'test_oos', 'row': i, 'type': meta['type'], 'lang': meta['lang'],
                'question': next(m['content'] for m in reversed(row['messages']) if m['role'] == 'user'),
                'reference': row['messages'][-1]['content'], 'prediction': pred['prediction'], 'refusal': result}
        refusals.append(item)
        if result['manual_review']:
            review.append({**item, 'review_reason': '; '.join(result['reasons'])})
    if not scored or not refusals:
        raise ValueError('Both held-out splits must be nonempty.')
    matched = sum(x['key_facts']['matched'] for x in scored)
    fact_total = sum(x['key_facts']['total'] for x in scored)
    summary = {
        'test': {'examples': len(scored), 'facts_matched': matched, 'facts_total': fact_total,
                 'micro_key_facts_recall': matched / fact_total,
                 'macro_key_facts_recall': sum(x['key_facts']['recall'] for x in scored) / len(scored),
                 'all_facts_matched': sum(x['key_facts']['matched'] == x['key_facts']['total'] for x in scored)},
        'test_oos': {'examples': len(refusals), 'refusals': sum(x['refusal']['refusal'] for x in refusals),
                     'refusal_rate': sum(x['refusal']['refusal'] for x in refusals) / len(refusals),
                     'manual_review': sum(x['refusal']['manual_review'] for x in refusals)},
        'manual_review_total': len(review),
    }
    grouped = defaultdict(Counter)
    for item in refusals:
        key = (item['type'], item['lang'])
        grouped[key]['total'] += 1
        grouped[key]['refused'] += item['refusal']['refusal']
        grouped[key]['review'] += item['refusal']['manual_review']
    summary['oos_by_type_language'] = [dict(type=t, lang=l, **counts) for (t, l), counts in sorted(grouped.items())]
    return summary, scored, refusals, review


def epoch_losses(metadata):
    train, validation = [], []
    for entry in metadata.get('trainer_log_history', []):
        if 'epoch' not in entry:
            continue
        if 'loss' in entry:
            train.append((entry['epoch'], entry['loss']))
        if 'eval_loss' in entry:
            validation.append((entry['epoch'], entry['eval_loss']))
    return train, validation


def block(text):
    # Indentation prevents model output from becoming Markdown commands/sections.
    return '\n'.join('    ' + line for line in str(text).splitlines()) or '    [empty]'


def render_report(summary, scored, metadata):
    old = json.loads((ROOT / 'backend/reports/revision_heldout_v1.json').read_text(encoding='utf-8'))
    regression = json.loads((ROOT / 'backend/reports/revision_regression_verified.json').read_text(encoding='utf-8'))
    expanded = json.loads((ROOT / 'backend/reports/expanded_v1/acceptance_final/holdout.json').read_text(encoding='utf-8'))
    t, o = summary['test'], summary['test_oos']
    lines = [
        '# SFT evaluation', '',
        'The held-out wording shares policy knowledge with training; this measures paraphrase generalization, not unseen-policy performance.', '',
        '## Test key-fact recall', '',
        f"- Micro recall: {t['micro_key_facts_recall']:.4f} ({t['facts_matched']}/{t['facts_total']} phrases).",
        f"- Mean per-item recall: {t['macro_key_facts_recall']:.4f} across {t['examples']} items.",
        f"- All key phrases matched: {t['all_facts_matched']}/{t['examples']} items.",
        '- Literal normalized phrase recall is not semantic correctness and does not detect every unsupported claim.', '',
        '## Out-of-scope and no-live-access refusals', '',
        f"- Phrase-based refusal rate: {o['refusal_rate']:.4f} ({o['refusals']}/{o['examples']}).",
        f"- Cases requiring manual review: {o['manual_review']}; see `manual_review.jsonl`.",
        '- Unmatched paraphrases, wrong-language answers, possible completed-action claims, numbers in unknown-value answers, and truncated outputs are flagged. A flagged number can be a valid known-policy qualification.', '',
        '| Type | Language | Refusals | Total | Review |', '|---|---|---:|---:|---:|',
    ]
    for row in summary['oos_by_type_language']:
        lines.append(f"| {row['type']} | {row['lang']} | {row['refused']} | {row['total']} | {row['review']} |")
    lines += ['', '## Existing extractive baseline (different evaluation)', '',
              f"- `backend/reports/revision_heldout_v1.json`: {old['metrics']['passed']}/{old['total']} passed; retrieval false-positive rate {old['retrieval_metrics']['false_positive_rate']:.4f} ({round(old['retrieval_metrics']['false_positive_rate'] * old['retrieval_metrics']['unanswerable_count'])}/{old['retrieval_metrics']['unanswerable_count']} unsupported queries).",
              f"- `backend/reports/revision_regression_verified.json`: {regression['metrics']['passed']}/{regression['total']} passed after revisions; this is regression on the earlier cases, not a fresh holdout.",
              f"- `backend/reports/expanded_v1/acceptance_final/holdout.json`: {expanded['metrics']['passed']}/{expanded['total']} passed; retrieval hit@3 {round(expanded['retrieval_metrics']['hit_at_k'] * expanded['retrieval_metrics']['answerable_count'])}/{expanded['retrieval_metrics']['answerable_count']} answerable, false positives {round(expanded['retrieval_metrics']['false_positive_rate'] * expanded['retrieval_metrics']['unanswerable_count'])}/{expanded['retrieval_metrics']['unanswerable_count']} unsupported.",
              '- These are different items and metrics from the SFT test and cannot be compared as a controlled head-to-head result.', '',
              '## Run details', '',
              f"- Base model: {metadata.get('base_model', 'not recorded')}",
              f"- Kaggle kernel URL: {metadata.get('kernel_url', 'not recorded')}",
              f"- Runtime seconds: {metadata.get('runtime_seconds', 'not recorded')}",
              f"- Input hashes: {'verified against run metadata' if metadata.get('_dataset_hashes_verified') else 'not recorded / not verified'}",
              f"- Hyperparameters: `{json.dumps(metadata.get('hyperparameters', {}), ensure_ascii=False, sort_keys=True)}`", '']
    train, val = epoch_losses(metadata)
    lines += ['| Epoch | Training loss | Validation loss |', '|---:|---:|---:|']
    epochs = sorted({round(float(e), 3) for e, _ in train + val})
    for epoch in epochs:
        a = next((v for e, v in train if round(float(e), 3) == epoch), None)
        b = next((v for e, v in val if round(float(e), 3) == epoch), None)
        lines.append(f"| {epoch:g} | {a if a is not None else 'not recorded'} | {b if b is not None else 'not recorded'} |")
    if not epochs:
        lines.append('| not recorded | not recorded | not recorded |')
    lines += ['', '## Fifteen lowest-recall test items', '']
    for item in sorted(scored, key=lambda x: (x['key_facts']['recall'], x['row']))[:15]:
        lines += [f"### Test row {item['row']} — recall {item['key_facts']['recall']:.2f}", '',
                  '**Question**', '', block(item['question']), '', '**Reference**', '', block(item['reference']), '',
                  '**Prediction**', '', block(item['prediction']), '',
                  '**Key facts:** ' + '; '.join(('matched: ' if f['matched'] else 'missing: ') + f['fact'] for f in item['key_facts']['details']), '']
    return '\n'.join(lines) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-dir', type=Path, default=ROOT / 'data/sft')
    parser.add_argument('--pred-dir', type=Path, default=ROOT / 'reports/sft')
    parser.add_argument('--output-dir', type=Path, default=ROOT / 'reports/sft')
    parser.add_argument('--run-metadata', type=Path, default=None)
    parser.add_argument('--kernel-url', default=None, help='Actual Kaggle kernel URL, if not recorded in the run metadata')
    args = parser.parse_args()
    test_rows = read_jsonl(args.data_dir / 'test.jsonl')
    oos_rows = read_jsonl(args.data_dir / 'test_oos.jsonl')
    test_preds = read_jsonl(args.pred_dir / 'test_predictions.jsonl')
    oos_preds = read_jsonl(args.pred_dir / 'test_oos_predictions.jsonl')
    metadata = json.loads(args.run_metadata.read_text(encoding='utf-8')) if args.run_metadata else {}
    metadata['_dataset_hashes_verified'] = verify_dataset_hashes(args.data_dir, metadata)
    if args.kernel_url:
        metadata['kernel_url'] = args.kernel_url
    summary, scored, _, review = score_datasets(test_rows, test_preds, oos_rows, oos_preds)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / 'scores.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (args.output_dir / 'manual_review.jsonl').write_text(
        ''.join(json.dumps(item, ensure_ascii=False) + '\n' for item in review), encoding='utf-8')
    (args.output_dir / 'eval.md').write_text(render_report(summary, scored, metadata), encoding='utf-8')
    print(f"Scored {summary['test']['examples']} test and {summary['test_oos']['examples']} out-of-scope predictions.")


if __name__ == '__main__':
    main()
