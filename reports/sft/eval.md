# SFT evaluation — GPU training in progress

After the user completed verification for `nadermohamed11`, a new run passed the CUDA and network preflight checks and loaded the model and validated data. Live logs confirm **Tesla T4 (compute capability 7.5), one visible GPU, 1,070 training examples, 3 epochs, 201 optimizer steps planned**, and 59,867,136 trainable parameters. Latest observed API state: RUNNING. Completed optimizer-step counts and epoch losses have not yet appeared in the log stream; final training/evaluation outcomes remain pending.

- Dataset (private, ready): https://www.kaggle.com/datasets/nadermohamed11/kareem-data
- Kernel: https://www.kaggle.com/code/nadermohamed11/policy-sft-qlora
- The earlier pre-verification attempt failed before training; the new run is distinct. No duplicate Actions GPU job was started.
- Runtime logs report Unsloth 2026.12.6, Transformers 5.18.0, Torch 2.11.0+cu130, Triton 3.6.0; bf16 is unavailable on the T4, so training uses fp16. Xformers was unavailable and Unsloth selected PyTorch attention.
- Maximum observed token lengths: train 267, validation 245, below configured limit 1,536.
- No completed-run predictions, evaluation metrics or GGUF are available yet.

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
- The previously observed disabled Internet/phone-verification requirement was resolved by the user. The new remote run successfully passed connectivity and CUDA checks. No further human verification action is currently required.
- Kaggle now wraps downloaded dataset metadata in an `info` object. The runner was updated to unwrap it while retaining strict privacy checks; authenticated listing also confirmed `is_private=True`. The regression test covers private and public cases.
- CLI subprocess output now uses UTF-8, preventing Windows code-page errors from interrupting Unicode training logs. This local logging fix did not stop or restart the remote model.
- The remote notebook still saves its adapter before held-out generation and GGUF export. The runner polls the existing job; it never silently starts another training job on a monitoring failure.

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
