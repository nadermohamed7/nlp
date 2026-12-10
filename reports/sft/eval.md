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

## Current preparation and remote checks

- Planned base: `unsloth/Qwen2.5-3B-Instruct-bnb-4bit`; single-GPU QLoRA, rank/alpha 32, 3 epochs, learning rate 0.0002, maximum length 1,536, batch 1 and gradient accumulation 16. These settings have not yet been GPU-tested.
- The user authorized the existing local Kaggle access-token file. After installing the modern CPU-only CLI (`kaggle 2.2.5` plus its missing `six` dependency) under Python 3.14, authenticated `datasets list --mine` succeeded for account `nadermohamed11` and returned no datasets. No token value was logged or copied into the repository.
- An existing user notebook is listed at `nadermohamed11/notebook4eb1bc3978`; its code, secret bindings and GPU state have not been inspected. The project kernel `policy-sft-qlora` has **not been confirmed created**; a generated metadata URL is not evidence of a running job.
- The first dataset upload encountered a Windows CLI path bug in upload-state filenames. Switching CLI input paths to absolute native paths corrected that local error. The subsequent attempt stopped with the exact response below; the owned-dataset listing still returned no datasets, so training was not submitted:

  ```text
  403 Client Error: Forbidden for url: https://api.kaggle.com/v1/datasets.DatasetApiService/GetDatasetStatus
  You don't have access to this resource.
  ```

  The cause is not established. Account verification, endpoint permissions or failed dataset creation must be checked; this is not evidence that the token itself is invalid. Submission was not repeatedly retried. The runner now records sanitized orchestration output and catches CLI API failures that return exit status zero.
- No `HF_TOKEN` is available to this process. The user reports it is saved in Kaggle Secrets. That does not establish access from a new notebook or from GitHub Actions. The loader supports a pinned HF dataset plus verified Kaggle fallback, with optional private HF model upload. No HF repo was created by this session.
- The local API credential file is outside Git. Repository credentials are never written into metadata/notebooks; Actions secrets remain separate. The GitHub connector returned 404 for Actions runs and workflow-directory reads, so the reported GitHub integration could not be independently verified. Remote Git HEAD was still `24c0565` during inspection; new workflow files are local changes.
- Both notebook copies parse, the workflow YAML parses, and offline integrity/transport tests pass. Training dependency compatibility, GPU runtime, predictions and GGUF export remain unverified.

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
