# SFT evaluation — runtime blocked before training

The private dataset was created and became ready. Kaggle accepted version 1 of the notebook, but the run **failed before training**. Live logs showed DNS failures resolving `pypi.org`, an unsuccessful Unsloth install, and `AssertionError: CUDA GPU unavailable`. No optimizer steps, trained adapter, predictions, evaluation metrics or GGUF were produced.

- Dataset (ready): https://www.kaggle.com/datasets/nadermohamed11/kareem-data
- Kernel: https://www.kaggle.com/code/nadermohamed11/policy-sft-qlora
- Version 1: failed before training; version 2: updated startup checks, saved with `--no-run` so no duplicate job or CPU training was launched.
- GitHub main received preparation commit `66dcc2d` and license-fix commit `b5eb859`.

## Data and validation

| Split | Records | ar-EG | ar-MSA | English |
|---|---:|---:|---:|---:|
| Train | 1,070 | 470 | 172 | 428 |
| Validation | 172 | 73 | 7 | 92 |
| Test | 233 | 73 | 67 | 93 |
| Test OOS | 120 | 54 | 12 | 54 |

All 233 test records have 1–3 authored `meta.key_facts`. Test OOS includes 60 additional concrete-value questions (30 Egyptian Arabic and 30 English) that are excluded from training. `scripts/validate_sft.py` reports **0 errors**; its complete type × language × split table and five review warnings are in `data/sft/validation_report.json`. `data/sft/review_20.jsonl` contains a fresh random selection of five items from each split (seed recorded in `review_20_index.json`). The 20 records were inspected against their questions and the relevant written policies; no further material mismatch was found in that sample. This is a spot-check, not an audit of every record.

The test set shares policy knowledge with training: it measures generalization to held-out wording, **not** performance on unseen policies. Lexical validation cannot establish dialect naturalness, numeric conditions, or semantic correctness; these require human review.

## Existing extractive baseline — different evaluation

- `backend/reports/revision_heldout_v1.json`: **11/17** passed, with a retrieval false-positive rate of **0.2857 (2/7 unsupported queries)**.
- `backend/reports/revision_regression_verified.json`: **17/17** on the later regression of those cases, with retrieval false positives **0/7**. This is regression after revisions, not a fresh unseen holdout.
- `backend/reports/expanded_v1/acceptance_final/holdout.json`: **196/196** acceptance cases passed; retrieval hit@3 was **143/144** for answerable cases, and retrieval false positives were **0/52** for unsupported cases.

These reports use different items, routing and metrics from the planned SFT test, so their numbers are context rather than a controlled head-to-head comparison.

## Current preparation and remote checks

- Planned base: `unsloth/Qwen2.5-3B-Instruct-bnb-4bit`; single-GPU QLoRA, rank/alpha 32, 3 epochs, learning rate 0.0002, maximum length 1,536, batch 1 and gradient accumulation 16.
- Authenticated account: `nadermohamed11`, using the authorized access-token file outside Git. No credential value is present in the repository.
- **Root cause of the earlier 403 is resolved.** Capturing the dataset-create response exposed `Dataset creation error: Please select a valid license`. Kaggle rejected the template's `copyright-authors` value even though it appears in its documentation. The template now uses `other` and explicitly retains original-author copyright/all rights reserved. Privacy remains enabled. After this change, creation succeeded, status was `ready`, notebook push succeeded, and its status became `KernelWorkerStatus.RUNNING`. The earlier status/metadata 403 referred to a dataset that had never been created; account verification was not the cause.
- The modern Kaggle CLI needs `six` installed explicitly in this environment. CPU API requirements are separate from the notebook training stack. Absolute native paths avoid a Windows upload-state path issue.
- No `HF_TOKEN` is available to this local process. The user reports it is saved in Kaggle Secrets; access from the new notebook has not been confirmed. The current submitted configuration uses the attached verified private Kaggle dataset, so lack of HF access cannot block training. HF upload remains optional; no HF repository has been created by this session.
- GitHub main received commit `66dcc2d`; the manually triggered workflow does not run automatically on push. A second Actions training job was not triggered, to avoid duplicate GPU work.
- **Verified runtime blocker:** opening this exact account's notebook editor showed a disabled checkbox labelled `Internet off`, a `Get phone verified` link, and text offering GPU/TPU or internet after phone verification. These observations are inconsistent with the requested metadata but match the DNS/CUDA errors. The user may have verified a different account or verification may not yet be effective; this has not been inferred to be a credential error. The account in both the API and editor is `nadermohamed11`.
- Human action required: complete/check phone verification for `nadermohamed11` and confirm GPU plus Internet are enabled in this editor. No verification code or phone number should be sent through the repository/chat.
- Version 2 checks CUDA and connectivity before pip, uses a checked pip subprocess with bounded retries, and stops immediately when the runtime requirements are absent. Notebook cell IDs remove the nbformat missing-ID warning. All changes are static/CPU tested; GPU training is still unverified.
- The notebook is prepared to save its adapter before held-out generation and GGUF export, once a GPU run actually starts. No training outcome is claimed from metadata or RUNNING status alone.

## Validation warnings reviewed

1. Script-based language labels cannot distinguish natural Egyptian from MSA: retain as a manual dialect-review limitation.
2. Numeric source membership does not verify the condition associated with a number: retain semantic/manual review.
3. Lexical duplicate checks cannot rule out semantic overlap: expected for shared policy knowledge; held-out wording still requires review.
4. The split measures paraphrase generalization, not unseen-policy learning: explicitly reported as the evaluation scope.
5. No cached general-style samples were used: intentional, to avoid importing unrelated business-policy claims.

The frozen policy file and runtime code are unchanged. CRLF/LF differences are normalized for SHA-256 checks only; all other content differences still fail integrity checks. The notebook checks hashes embedded from validation as well as the downloaded manifest.

## Pending evaluation

Once real predictions exist, `scripts/evaluate_sft.py` calculates micro and mean-per-item key-fact recall, phrase-based OOS refusal rates, and the 15 lowest-recall test cases. It writes ambiguous, contradictory, numeric-unknown and potentially truncated cases to `manual_review.jsonl`. Phrase matching is only a proxy: plausible paraphrases can miss and unsupported extra claims can coexist with recalled facts.

Manual checks to prioritize: (1) the 20 sampled records for grounding and Egyptian phrasing, (2) the new unknown-value questions and the test key facts against the frozen source, and (3) the eventual 15 lowest-scoring predictions and flagged refusal cases.
