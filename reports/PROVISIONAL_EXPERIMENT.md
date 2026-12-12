# Preliminary model experiment — project notes

The user authorized a preliminary application version before final model-quality approval, to allow project study and paper preparation. This is an experimental integration, not a claim of production readiness. The queued policy correction and its scheduled follow-up remain active.

## What was actually trained

Source bucket: `hf://buckets/nadermohamed7/Bitext-customer-support-llm-chatbot-training-dataset-bucket`. Its inspected size was 120,069,742 bytes in 42 files, not 3 GB. Raw corpus files stayed on Kaggle.

The completed run used 45,376 training examples: 23,472 contextual QA, 17,729 Bitext support examples, 3,105 Egyptian translation pairs, and 1,070 authored policy examples. Validation: 3,611; test pool: 4,443. Images, metadata and non-Egyptian dialect records were not training examples. Filtering and split-preservation details are recorded in the run metadata.

Model: Qwen2.5-3B-Instruct with 4-bit QLoRA, rank/alpha 32, one epoch, learning rate 5e-5, batch size 1, accumulation 16, sequence limit 2048, seed 42. Logs confirm one Tesla T4. Training took 20,636.47 seconds; training loss was 0.5770 and the last logged validation loss was 0.64484. These losses do not establish factual correctness.

The saved adapter is 239,536,272 bytes with SHA-256 `7f50c9f3f7d4cacc4e198a024d717d91a29e61efedf0bf4b7909cb7f0269d370`.

## Same-prompt base/adapted comparison

| Metric | Base | Adapted |
|---|---:|---:|
| Policy mean token F1, 353 items | 0.1979 | 0.5002 |
| Contextual QA mean token F1, 100 items | 0.3781 | 0.6977 |
| Style/translation mean token F1, 100 items | 0.2164 | 0.4259 |
| Literal key-fact matches | 37/353 | 107/353 |
| Phrase-based refusal matches | 4/120 | 63/120 |

Token overlap and phrase matching are not semantic accuracy. Policy testing covers new wording about known policies, not unseen-policy generalization. Do not compare these numbers as a controlled experiment against the earlier 1,070-example-only run, whose prompts/settings differ. The separate deterministic application's 654/654 synthetic acceptance result is not a trained-model accuracy score.

Qualitative review found genuine problems: 59 EGP became $59, cash availability was contradicted, and the model offered nonexistent support handoff. Some literal misses were valid paraphrases. The targeted review is not a representative annotation study and cannot provide a corrected aggregate accuracy rate.

## Preliminary application behavior

The approved policy retriever/fact selector remains responsible for supported scope and evidence. The experimental model phrases supported answers from that evidence. Unsupported actions, clarification and out-of-scope routes remain deterministic. Basic checks reject changed/omitted numbers, dollar substitutions, obvious unsupported action/handoff claims, wrong language and low evidence overlap; rejected/unavailable model responses fall back to approved text. These checks are heuristics, not proof against every semantic error. Report both actual model acceptance and fallback use in any experiment.

The CPU export merges this trained adapter into the canonical FP16 Qwen base and quantizes to Q4_K_M. The training base was NF4; therefore the exported runtime is not bit-identical to training inference. Record the canonical base revision, converter revision, GGUF hash and actual local smoke results from the export/runtime reports before citing deployment details. A converter run alone is not a quality test.

## Local prototype verification — 11 December 2026

The application at `http://localhost:3000` is connected to local Ollama model `kareem-hf-provisional:latest`. The exported GGUF is 1,929,902,624 bytes, SHA-256 `bbbcac5e080a58fd271004bd88b63bfb7ca062d33850ddf3a3fc4895b82ce1f9`; llama.cpp converter commit `7bc939427c7bb76d770e90d944790db5bc3eabfd`. The export did not expose the base revision, so that value remains unknown. Only final model weights and small export metadata were downloaded locally.

Local GPU inference stalled; CPU generation succeeded with `num_gpu=0` while embeddings use GPU. Six real HTTP smoke requests produced three accepted model responses, two approved-text fallbacks and one unsupported-action response without generation. Supported examples took about 11–16 seconds. The subscription response was rejected for low evidence overlap; the refund response omitted/changed numbers and was replaced. The annual-price question returned the documented 30-day price rather than explicitly addressing the absent annual rate; this scope wording remains a limitation. The browser also displayed a generated Arabic delivery-fee answer with its source. Health confirms actual inference. Full records: `reports/provisional_app_smoke.json`. These six cases are convenience integration checks, not a representative evaluation or accuracy estimate.

Backend regression suite: 98 tests successful, one optional test skipped; frontend production build successful. Runtime configuration persists in `backend/data/model_runtime.json`. Reimport with `scripts/import_provisional.py --export-dir train/out/provisional_full_v1/final --activate --cpu` to retain CPU execution. The quality label remains false; tomorrow's correction should improve this working prototype without disabling it.

## Next experiment (pending)

Continue from the same adapter using localized approved evidence, explicit reply language and capability restrictions, evidence-preservation exercises, and a small verified HF training replay. Compare parent/corrected models under the same new prompt protocol, select on validation, retain frozen held-outs, inspect policy answers and check HF regression. Never claim that final correction or quality approval occurred before those results exist.
