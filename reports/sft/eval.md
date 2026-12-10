# SFT evaluation — training not run

The data and Kaggle package are prepared, but no Kaggle kernel has been created or executed. Consequently there are **no model predictions or trained-model metrics** yet; the 15 worst failures, refusal-rate review cases, per-epoch losses, GPU runtime and GGUF are not available.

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

## Planned run and blockers

- Planned base: `unsloth/Qwen2.5-3B-Instruct-bnb-4bit`; single-GPU QLoRA, rank 32, alpha 32, 3 epochs, learning rate 0.0002, maximum length 1,536, batch size 1 and gradient accumulation 16. These settings have **not** been GPU-tested here.
- Kaggle kernel URL: **not created**. Account-specific metadata is generated only after `KAGGLE_USERNAME` is supplied through the environment; the current local metadata contains non-runnable placeholders.
- `KAGGLE_USERNAME` and/or `KAGGLE_KEY` are missing. No authenticated request was made.
- One unauthenticated network check failed:

  ```text
  curl: (35) OpenSSL SSL_connect: SSL_ERROR_SYSCALL in connection to www.kaggle.com:443
  HTTP 000
  ```

  The likely cause is the sandbox's outbound host restrictions. Direct access to Hugging Face also failed with `curl: (35) OpenSSL SSL_connect: SSL_ERROR_SYSCALL in connection to huggingface.co:443`; the two user-supplied datasets were reviewed by their public cards but were not downloaded or mixed into the policy set.
- The Kaggle API documentation supports `machine_shape: NvidiaTeslaT4` and `--accelerator NvidiaTeslaT4`; the requested shape provides two T4s, while the notebook exposes only one GPU and requires compute capability >= 7.0. See `kaggle/README.md` for the documentation links and package details.
- The notebook saves its adapter before held-out generation, produces both prediction files, and exports `q4_k_m` GGUF. These remote steps and Unsloth/TRL compatibility remain unverified until a Kaggle run succeeds.

## Pending evaluation

Once real predictions exist, `scripts/evaluate_sft.py` calculates micro and mean-per-item key-fact recall, phrase-based OOS refusal rates, and the 15 lowest-recall test cases. It writes ambiguous, contradictory, numeric-unknown and potentially truncated cases to `manual_review.jsonl`. Phrase matching is only a proxy: plausible paraphrases can miss and unsupported extra claims can coexist with recalled facts.

Manual checks to prioritize: (1) the 20 sampled records for grounding and Egyptian phrasing, (2) the new unknown-value questions and the test key facts against the frozen source, and (3) the eventual 15 lowest-scoring predictions and flagged refusal cases.
