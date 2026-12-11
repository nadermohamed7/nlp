# Kaggle package

The private dataset folder contains the validated train, validation, test and out-of-scope JSONL files and the exact system prompt. `kernel/train_kareem_kaggle.ipynb` is a copy of the adapted base notebook. Run `python kaggle/prepare_kaggle.py` after setting `KAGGLE_USERNAME` in the process environment to refresh the copies and create account-specific metadata. That metadata is intentionally gitignored; the tracked templates contain placeholders, not account details. `python kaggle/prepare_kaggle.py --template-only` creates **non-runnable placeholder metadata** for inspection without credentials.

The kernel metadata requests `NvidiaTeslaT4`, enables GPU and internet, and sets the notebook private. Kaggle's [kernel metadata documentation](https://github.com/Kaggle/kaggle-api/blob/main/docs/kernels_metadata.md) supports `machine_shape`; [kernel push documentation](https://github.com/Kaggle/kaggle-api/blob/main/docs/kernels.md) also lists `--accelerator NvidiaTeslaT4`. The T4 shape supplies two T4s; the notebook exposes only GPU 0, checks compute capability >= 7.0, and fails clearly otherwise. A newly created dataset is private unless `--public` is supplied ([dataset documentation](https://github.com/Kaggle/kaggle-api/blob/main/docs/datasets.md)); never use `--public` for this package.

For the requested `KAGGLE_USERNAME`/`KAGGLE_KEY` environment-variable authentication, obtain the **legacy API credentials** in Kaggle settings and supply them as secrets, never through chat or committed files. Kaggle's newer single API token uses `KAGGLE_API_TOKEN` instead and cannot be put in `KAGGLE_KEY`; see its [authentication documentation](https://github.com/Kaggle/kaggle-api/blob/main/docs/README.md#authentication). The new runner supports either environment credential format; KAGGLE_USERNAME resolves ownership; when omitted locally, the modern authenticated CLI can derive it. A modern Kaggle CLI can also use an existing ~/.kaggle/access_token outside Git.

After a successful remote run, the output folder contains the adapter, both prediction JSONL files, `run_metadata.json`, and a q4_k_m GGUF. Copy only the two small prediction files to `reports/sft/`; keep weights and `kaggle/out/` out of Git. Run the CPU scorer with:

```bash
python scripts/evaluate_sft.py --pred-dir reports/sft --run-metadata kaggle/out/kareem_out/run_metadata.json --kernel-url '<actual Kaggle kernel URL>'
```

Replace the URL placeholder with the actual kernel URL after creation. The scorer verifies row alignment and, when present, the run's dataset SHA-256 hashes; it computes key-fact recall and phrase-based refusal rates and writes manual-review cases. The notebook has been checked structurally but has **not** been executed on a GPU in this environment; dependency compatibility, export, runtime, and metrics remain unverified.

The two additional datasets supplied in the request were reviewed as potential sources but not merged: [Arabic support dataset](https://huggingface.co/datasets/oddadmix/arabic-rag-support-25K) is Apache-2.0, and [Bitext support dataset](https://huggingface.co/datasets/bitext/Bitext-customer-support-llm-chatbot-training-dataset) is CDLA-Sharing-1.0. Their business-specific answers are not evidence for the frozen policy set; adding them unfiltered would introduce unrelated claims. Direct Hugging Face access from the sandbox is unavailable, so the full datasets were not downloaded.

## Hugging Face and GitHub Actions

`.github/workflows/kaggle_train.yml` is manually dispatched. It installs API clients on a CPU runner; **training stays on Kaggle**. Required Actions secrets: `KAGGLE_USERNAME` and either `KAGGLE_API_TOKEN` or `KAGGLE_KEY`. Optional `HF_TOKEN` must allow writing the chosen private dataset repository. Optional repository variables `HF_DATASET_REPO` and `HF_MODEL_REPO` select existing private Hub repos. These are dataset/model repositories, not HF Storage Buckets. No pre-existing bucket contents or user identities are assumed.

`python scripts/run_kaggle.py` packages validated inputs, uploads them to HF when available, pins the returned commit in the generated notebook, creates/versions the private Kaggle fallback dataset, waits for dataset readiness, submits the notebook, polls up to 90 minutes and downloads/scores outputs. It refuses existing public upload destinations. It does not automatically resubmit failed training. `--collect-only` downloads the latest run without submitting a new job; avoid running it while the latest job is still in progress. On polling timeout the remote job may still run. Partial logs/output are saved when available. Workflow artifacts expire after seven days.

The notebook reads `HF_TOKEN` only through Kaggle Secrets, never from committed code. Actions secrets do not automatically propagate to Kaggle. Enable the secret on that notebook through its Secrets UI; otherwise the verified attached dataset remains usable. The adapter is optionally uploaded before evaluation, and all completed artifacts after GGUF export. HF upload failure does not invalidate saved Kaggle outputs.

All five data inputs use SHA-256 with CRLF converted to LF before hashing. The expected hashes come from the local validation report and are embedded in the packaged notebook, independently of the downloaded manifest. Only newline bytes are normalized; text, policy values and split contents are unchanged. The immutable frozen policy file is read, never rewritten. `.gitattributes` ensures LF on future checkouts; **do not use git reset --hard or clear the index** to fix existing working files. The notebook verifies the manifest when present and rejects inputs that differ from the trusted hashes. Run metadata records `hash_scheme: sha256-crlf-to-lf`.

Offline checks:

```bash
python scripts/validate_sft.py
python -m unittest discover -s tests -p 'test_sft*.py'
python -m unittest discover -s tests -p 'test_kaggle_transport.py'
python kaggle/prepare_kaggle.py --template-only
```

The Unsloth install still follows its current package release; GPU compatibility has not been verified. Each real run records dependency versions and losses. Do not describe any version combination as tested until the first GPU run succeeds.

For direct CPU-side orchestration on a supported Python (3.11+), install `python -m pip install -r kaggle/requirements-api.txt`. The notebook training dependencies are separate. The runner uses the current interpreter for CLI calls and absolute native paths to avoid old PATH entries and Windows upload-state path bugs. Sanitized API output is retained under the gitignored `kaggle/out/orchestration.log`.

The live Kaggle create endpoint rejected `copyright-authors` with “Please select a valid license”, despite its presence in the documented license list. The template uses `other`, with original-author copyright/all rights reserved explicitly retained in the description. This resolved dataset creation; the fallback data remains private.

A live API-pushed run demonstrated that `enable_gpu=true`, `machine_shape=NvidiaTeslaT4` and `enable_internet=true` do not prove effective runtime access for an unverified account. The editor showed disabled Internet and a Get phone verified link, and the run had neither DNS nor CUDA. Startup now checks CUDA and network connectivity before attempting any package installation. Version 2 was saved without running pending verification on the exact account.

## Resume export without retraining

Read `reports/sft/ARENA_HANDOFF.md`. The trained adapter and predictions belong to kernel version 3, not the earlier quick-save versions. `python scripts/recover_kaggle_export.py --submit` restores and verifies the original adapter, packages a private adapter dataset, and submits **export only** to `policy-sft-export-recovery`. It refuses to restart an active recovery run. After completion use `--download-export --export-version <version>` to stream the exact GGUF and verify its SHA-256. The workflow **Recover trained model export only** offers the same cloud fallback when an agent sandbox has no Kaggle egress; it uploads only small reports as Actions artifacts.

Weights and intermediate FP16 files remain gitignored. The normal collector downloads prediction/metadata files first and selects Q4 plus adapters rather than downloading merged FP16 weights. The direct recovery downloader works around binary artifacts omitted by a CLI download, and checks safetensors offsets plus byte counts. A generated GGUF is copied to a regular final output file before a successful recovery job exits.
