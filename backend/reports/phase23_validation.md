# Phase 2/3 validation — 2026-11-29

## Completion boundary

Offline tooling and safeguards are implemented. Full phase acceptance remains blocked by zero approved Talabat passages, unapproved evaluation labels, missing recommended models, and the missing reusable notebook. No Talabat accuracy or recommended-model performance result is claimed.

The recovered plan calls Phase 2 retrieval and Phase 3 local model setup. FastAPI and frontend changes belong to later phases. The later model report's BGE/Qwen recommendations are configuration defaults rather than a claim that those models are installed. See `phase23_inspection.md` for report provenance and mapping.

## Checks actually executed

| Check | Observed result |
| --- | --- |
| `Get-Location` | Correct requested workspace |
| `git status`; `git remote -v` | Both failed: directory is not a Git repository; none initialized |
| Direct official Egypt FAQ browsing, English and Arabic paths | Both HTTP 403; no claims promoted |
| `python -m pip install 'chromadb>=1.0,<2'` in existing backend venv | Sandbox DNS failed first; approved network retry installed ChromaDB 1.5.9 successfully |
| `python -m pip check` in backend venv | `No broken requirements found.` |
| `python -m unittest discover -s backend/tests -v` (final offline run) | 20 discovered: 19 passed, one opt-in live test skipped; `OK (skipped=1)` |
| Explicit opt-in `test_local_embedding_chroma_round_trip` | One passed in 19.627 seconds using existing tiny embedding model and real Chroma |
| `python -m compileall -q backend/rag backend/tests` | Passed; final Python changes also imported by the final offline suite |
| JSON and original-reference validation | Six project/report JSON files parsed; both original files retain ten unique IDs, valid KB references, and false evaluation-readiness flags |
| CLI `audit` | Zero approved passages; all ten original records excluded |
| CLI `index` | Zero indexed; reason `no_verified_entries`; no production embedding/index generated |
| CLI `retrieve` with refund question | Empty passage list |
| CLI `ask` with Pro question, default provider | Abstained; reason `provider_disabled`; no sources or retrieved IDs |
| CLI `evaluate` with extractive diagnostics | Ten drafts skipped; zero scored; ten abstentions; retrieval metrics null; artifact `draft_evaluation.json` |
| CLI `doctor` | Readiness false/nonzero exit: Chroma present; `bge-m3` and `qwen3:4b` absent; zero verified passages; provider disabled |
| CLI `smoke` with installed tiny models | 768-dimensional embedding and nonempty chat reply; artifact `local_transport_smoke.json` |
| `npm run build` | Failed because `vite` is not installed/node_modules is absent; no frontend build result available |
| Final file comparison | Only three pre-existing project files changed; 26 baseline project files unchanged; none missing. Reconstructed before-text for all three modified files matched recorded pre-edit SHA-256 hashes before unified diffs were inspected. |

The expected CLI overwrite-refusal error appearing within the offline test log is a passing negative test. The live model test uses an artificial identity lookup and unrelated-text rejection at similarity 0.99, not an Egyptian support-question benchmark. Offline retrieval tests use deterministic artificial vectors. The tiny chat reply is not proof of Egyptian dialect quality. No GPU utilization measurement was taken in this run.

## Every changed or created project file

Modified:

- `.gitignore`: exclude local Chroma/index-test directories and Python bytecode.
- `backend/requirements.txt`: add ChromaDB dependency.
- `backend/README.md`: add current status and links; retain earlier Phase 1/import text as historical documentation.

Created:

- `backend/__init__.py`: backend Python package marker.
- `backend/rag/__init__.py`: retrieval package marker.
- `backend/rag/config.py`: validated environment configuration with disabled default.
- `backend/rag/ingestion.py`: source/approval validation and exclusion audit.
- `backend/rag/normalization.py`: normalization of retrieval copies only.
- `backend/rag/ollama.py`: local native API, model checks, embedding/chat adapters.
- `backend/rag/retrieval.py`: persistent cosine index, stable IDs, sources, thresholds, corpus/model fingerprint.
- `backend/rag/answering.py`: safe abstention, approved support direction when available, evidence-only answer selection.
- `backend/rag/evaluation.py`: draft exclusion, reviewed answerable/unanswerable metrics, separate human answer review.
- `backend/rag/cli.py`: audit/index/retrieve/ask/evaluate/doctor/smoke commands and non-overwriting JSON output.
- `backend/tests/test_rag.py`: offline behavior checks and opt-in live vector round-trip test.
- `backend/PHASE23.md`: operation, schemas, phase mapping, constraints, and remaining gates.
- `backend/reports/phase23_inspection.md`: findings and prior report provenance.
- `backend/reports/draft_evaluation.json`: executed draft diagnostics; no accuracy scores.
- `backend/reports/local_model_readiness.json`: observed dependency/model/corpus readiness.
- `backend/reports/local_transport_smoke.json`: observed tiny-model embedding/chat transport result.
- `backend/reports/phase23_validation.md`: this validation and change inventory.

The existing venv gained ChromaDB and its dependencies. Unique ignored `backend/.test-chroma-*` directories hold generated synthetic test artifacts; existing collections/caches were not deleted. Python generated ignored `__pycache__` files. No production `.chroma` collection was populated.

The original KB/eval files, dataset import script/report, downloaded data, React files, Vite configuration, Gemini service, and three prior reports were preserved. No models were pulled. No commit, push, PR, deployment, or publishing was performed.

## Unresolved gates

- Approved Egypt evidence for current KB claims and a support channel; refund and Pro details remain unknown. The inaccessible FAQ does not count as verification.
- Reviewed evaluation labels and an agreed answerable/unanswerable scope, followed by real Top-3 semantic retrieval measurements and threshold calibration.
- A decision to install the recommended larger local models (or approve another local stack), followed by tests with those actual models.
- Missing original Plan 1/notebook if exact reuse or E5 compatibility is required.
- Existing Vite credential-substitution design and invented-promo instruction need correction before later frontend integration; current React behavior is unchanged.
