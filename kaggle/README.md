# Kaggle SFT: completed training and export-only recovery

## Bulk Hugging Face correction (2026-12-11)

The user has authorized a new run on their actual approximately 3 GB Hugging Face source, quality evaluation, and application integration only after quality passes. The source is `hf://buckets/nadermohamed7/Bitext-customer-support-llm-chatbot-training-dataset-bucket`. Its public metadata reports 42 files / 120,069,742 bytes, not 3 GB. The Kaggle API credential was recovered from the existing local access-token file without exposing it; modern Kaggle 2.2.5 can access the account. No new training has been submitted. A private CPU-only `nadermohamed11/hf-bucket-data-preflight` version 1 was submitted to inspect records inside Kaggle only. The user explicitly prohibits local corpus downloads; only metadata and small reports may return to this workspace. Historical instructions below describe the previous policy experiment, not this newly authorized corpus.

`scripts/run_kaggle.py` now refuses a new submission by default before authentication, uploads or config changes: its existing pipeline packages only 1,070 authored policy examples. `--collect-only` still works. The explicit `--legacy-policy-training` option is only for reproducing that old experiment and must not be used for the requested bulk run. When an HF dataset is configured, notebook loading requires a pinned commit and token and stops on failure; it never substitutes the attached Kaggle dataset. The separate historical Kaggle-only mode requires `allow_legacy_kaggle_fallback: true`.

First inventory the actual source using an authenticated environment with `kaggle/requirements-api.txt` installed:

```powershell
python scripts/inspect_hf_source.py https://huggingface.co/buckets/OWNER/NAME --output reports/hf_source_inventory.json
# For a dataset repository, use https://huggingface.co/datasets/OWNER/NAME instead.
```

This command only lists files and sizes. It does not download data, train, or prove file contents; bucket listings are mutable. Next, download and hash selected files, inspect their format, record retained/rejected examples and excluded files, and split by document/conversation before building training inputs. Raw text needs a different objective/preparation from instruction conversations; model weights are not training examples. Preserve the existing policy holdout and add an independent corpus holdout. Compare the base and adapted models using identical prompts and decoding, review correctness/unsupported claims/refusals/language, then repeat validation on the exported artifact before deployment. Do not claim that the bulk loader, new training or model integration is complete yet.

**Current state:** the Qwen2.5-3B QLoRA training run completed. Do **not** run `train_kareem_kaggle.ipynb`, dispatch the training workflow, retrain, or modify held-out tests. The trained adapter was recovered and a separate export-only Kaggle kernel was submitted, but its present status and the final GGUF are **not verified** in this workspace. See `reports/sft/ARENA_HANDOFF.md` for the historical handoff and `reports/sft/manual_quality_audit.md` for the current quality warning.

## Check existing export before doing anything else

1. In Kaggle, inspect the existing `policy-sft-export-recovery` kernel, starting with version 1. A missing GitHub Actions run does **not** mean the Kaggle kernel was never submitted. Check its status and logs without publishing a new version.
2. If it is running or queued, wait. If it completed, inspect its `final/` output and download it. If it failed, capture the error without secrets, diagnose it, and only then decide whether a retry is warranted. Do not repeat a failing step indefinitely.
3. The private dataset `kareem-trained-adapter` was already published. The original training-output adapter is 239,536,272 bytes, SHA-256 `6be4522739d09521ca8b7fd7b2f5b4d63574139ad9d6431616510222bcb33f41`. Never put it, a GGUF, Kaggle credentials, or access tokens in Git.

With authorized Kaggle access, install the API dependencies in an isolated Python environment using `pip install -r kaggle/requirements-api.txt`. Configure `KAGGLE_USERNAME` with `KAGGLE_API_TOKEN`, or with the legacy `KAGGLE_KEY`. The local sandbox has no direct Kaggle access; GitHub Actions needs its **own** secrets and cannot reuse Kaggle Secrets automatically. In the latest read-only Actions probe, all three Kaggle variables were **not set in the runner**, so it stopped before reaching Kaggle. Repo-level secret availability could not be listed (HTTP 403); they may be absent or unavailable to that workflow. Stop retrying until the configuration is fixed. Never send credential values in chat or logs.

Status is read-only and checks the explicit version. The Actions workflow defaults to the same status check; it can be dispatched on this branch with operation `status` without publishing data or launching a kernel:

```bash
python scripts/recover_kaggle_export.py --status-only --export-version 1
```

The following only downloads an already completed export; the version must be the actual completed version (1 is shown):

```bash
python scripts/recover_kaggle_export.py --download-export --export-version 1
```

It downloads to ignored `kaggle/out/final/`, checks the report's training adapter hash and export status, verifies that the prompt matches the recorded training prompt, and checks GGUF size, magic bytes and SHA-256 against the report. This establishes consistency with the report, **not** independent model quality or authenticity. A successful export must contain `kareem-ft.Q4_K_M.gguf`, `export_report.json`, and `system_prompt.txt`.

Only after checking status and logs should an operator consider resubmission with `python scripts/recover_kaggle_export.py --submit --retry-failed`. The guard checks version 1 and the latest version, stops on active/completed jobs, unknown status or auth/network failure, and requires an explicit retry for a known failure **after reviewing the logs and confirming no other version is active or already usable**. Even a 404 is not treated as proof of absence: the kernel is private and version 1 was already submitted. Account-specific package metadata is created in a temporary directory outside the repository. `kaggle_export.yml` offers `status`, `submit`, and the explicitly reviewed `retry_failed` operation; its default is read-only `status`. It uploads small sanitized reports/logs, not weights.

## Local Ollama and model limitations

After a verified download, Windows steps and four smoke-test questions are in `HUMAN_TODO.md`. Load the recorded system prompt and create `kareem-ft`; inference is local, without retrieval. Local smoke testing does not imply that a 4 GB GPU can fully offload this model. Do **not** wire it into the backend until the known policy errors and refusal problems are addressed and re-evaluated.

## Historical training/package context

`train_kareem_kaggle.ipynb`, `kernel/`, `dataset/`, `prepare_kaggle.py`, and the transport helpers document the completed training inputs and reproducibility setup. They are retained as historical artifacts, not instructions to launch another run. The earlier training notebook completed training/evaluation but had an export path mismatch (`gguf` versus `gguf_gguf`); the separate notebook `export_adapter_kaggle.ipynb` only reloads the verified adapter and exports Q4_K_M.
