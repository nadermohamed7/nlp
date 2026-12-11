# Return-cost and presentation changes

## Current release and boundaries

The running app remains the deterministic approved-fact RAG release using the **original 10 policies / 32 facts**. The frozen SFT policy file, training data and model artifacts were not changed; the fine-tuned model has not been integrated. The frontend reads the company name from `data/sft/policies_frozen.json`, and the API verifies the active corpus uses the same name.

The active policies do not specify a general fee for returning an item. An ambiguous question such as “what is the return cost?” now asks whether the user means a return fee or the amount refunded, and asks for the relevant scenario. It does not call the embedding service or state an amount. Specific refund scenarios continue through candidate retrieval and the approved-fact selector. A mixed return-cost and delivery-fee question can return a partial, sourced delivery-fee answer plus the clarification; the delivery fee is not described as a return fee.

The original policy and fact text, source hashes and eligibility rules remain intact. `backend/rag/presentation.py` projects the existing reviewed renderings into customer-facing text using narrowly checked phrase replacements. It preserves amounts, conditions and important non-operational limits; one renewal paraphrase is bound to the full original rendering hash. A changed expected phrase or an unreviewed fictional/demo label fails closed as `unavailable`. The current 32 facts are covered in all three languages. The inactive expanded candidate has additional renderings that have **not** been presentation-reviewed; those fail closed and must be reviewed before that candidate is activated.

The API still returns `mock`, `data_kind`, localized `notice`, original source IDs and source metadata. These are provenance for API consumers, not a claim that orders, payments, support or refunds are live. The UI presents readable policy references, omits the repeated notice and makes the assistant's inability to perform those operations explicit. The substantive “no free trial” subscription condition remains in the answer.

## Local routing and source integrity

The browser posts to same-origin `/api/chat`; Vite dev/preview proxies `/api` to FastAPI at `127.0.0.1:8000`. Other production servers need an equivalent reverse proxy. This also permits the browser to work through a remote preview rather than attempting to reach its own loopback address.

The source SHA-256 values in the active, expanded and frozen metadata were calculated from CRLF bytes. Git had normalized the source files to LF in new non-Windows checkouts, causing every active policy to fail its raw hash check. `.gitattributes` now requests CRLF on checkout for just those source files, without changing their normalized Git content or changing any recorded hash. If an older checkout still has LF files, back up any local edits and restore them using the command in `README.md`. Hash validation has not been relaxed.

## Validation

- `python -m unittest discover -s backend/tests -v` exercises routing, provenance, localized presentations, all active fact renderings, exact source hashes and the current evidence gates. The opt-in live Ollama test requires a running local model and is skipped by default.
- `node --test tests/chatApi.test.ts tests/chatUi.test.mjs` checks the API contract and server-rendered chat/landing views. `npm run build` and `tsc --noEmit` check the frontend build.
- `backend/scripts/check_demo_scope.py` checks cold scope refusals and structured provenance. `backend/scripts/check_built_offline.py` is the separate Windows Edge/CDP check requiring a local embedding model; its static server proxies the chat route.
- These checks are software regressions, not a new model-quality score or a live-model benchmark.
