# Kaggle package

The private dataset folder contains the validated train, validation, test and out-of-scope JSONL files and the exact system prompt. `kernel/train_kareem_kaggle.ipynb` is a copy of the adapted base notebook. Run `python kaggle/prepare_kaggle.py` after setting `KAGGLE_USERNAME` in the process environment to refresh the copies and create account-specific metadata. That metadata is intentionally gitignored; the tracked templates contain placeholders, not account details. `python kaggle/prepare_kaggle.py --template-only` creates **non-runnable placeholder metadata** for inspection without credentials.

The kernel metadata requests `NvidiaTeslaT4`, enables GPU and internet, and sets the notebook private. Kaggle's [kernel metadata documentation](https://github.com/Kaggle/kaggle-api/blob/main/docs/kernels_metadata.md) supports `machine_shape`; [kernel push documentation](https://github.com/Kaggle/kaggle-api/blob/main/docs/kernels.md) also lists `--accelerator NvidiaTeslaT4`. The T4 shape supplies two T4s; the notebook exposes only GPU 0, checks compute capability >= 7.0, and fails clearly otherwise. A newly created dataset is private unless `--public` is supplied ([dataset documentation](https://github.com/Kaggle/kaggle-api/blob/main/docs/datasets.md)); never use `--public` for this package.

For the requested `KAGGLE_USERNAME`/`KAGGLE_KEY` environment-variable authentication, obtain the **legacy API credentials** in Kaggle settings and supply them as secrets, never through chat or committed files. Kaggle's newer single API token uses `KAGGLE_API_TOKEN` instead and cannot be put in `KAGGLE_KEY`; see its [authentication documentation](https://github.com/Kaggle/kaggle-api/blob/main/docs/README.md#authentication). This workflow deliberately uses only the requested legacy environment variables.

After a successful remote run, the output folder contains the adapter, both prediction JSONL files, `run_metadata.json`, and a q4_k_m GGUF. Copy only the two small prediction files to `reports/sft/`; keep weights and `kaggle/out/` out of Git. Run the CPU scorer with:

```bash
python scripts/evaluate_sft.py --pred-dir reports/sft --run-metadata kaggle/out/kareem_out/run_metadata.json --kernel-url '<actual Kaggle kernel URL>'
```

Replace the URL placeholder with the actual kernel URL after creation. The scorer verifies row alignment and, when present, the run's dataset SHA-256 hashes; it computes key-fact recall and phrase-based refusal rates and writes manual-review cases. The notebook has been checked structurally but has **not** been executed on a GPU in this environment; dependency compatibility, export, runtime, and metrics remain unverified.

The two additional datasets supplied in the request were reviewed as potential sources but not merged: [Arabic support dataset](https://huggingface.co/datasets/oddadmix/arabic-rag-support-25K) is Apache-2.0, and [Bitext support dataset](https://huggingface.co/datasets/bitext/Bitext-customer-support-llm-chatbot-training-dataset) is CDLA-Sharing-1.0. Their business-specific answers are not evidence for the frozen policy set; adding them unfiltered would introduce unrelated claims. Direct Hugging Face access from the sandbox is unavailable, so the full datasets were not downloaded.
