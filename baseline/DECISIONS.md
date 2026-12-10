# Implementation decision record

Date: 2026-12-03. Scope: local academic demo only. Supersedes only the
open decision list at the end of `PHASE1_AUDIT.md`; it does not rewrite that
historical audit.

## Binding decisions

| Topic | Decision |
|---|---|
| Display company name | `devX support hub` (exact spelling, lower-case d, capital X) |
| Assistant identity | Kareem / كريم (Arabic replies may say كريم) |
| Arabic subscription name | `devX Plus ديمو` |
| English subscription name | `devX Plus (demo)` |
| MSA subscription rendering | `devX Plus (نسخة تجريبية)` — reviewed wording, same meaning |
| Policies | Fictional. All ten policy values, thresholds, durations, eligibility, exceptions and payment methods stay unchanged. |
| Corpus filename | Keep `backend/data/talabat_kb.json`. Renaming is out of scope. |
| Support contacts | Keep reserved `.example` addresses as non-working examples. |
| Answering approach | Approved atomic facts + deterministic localized templates only. Optional LLM generation stays disabled and outside the release path. |
| Language defaults | Explicit `reply_language` wins; English question → English; clearly formal Arabic → concise MSA; mixed Arabic/English → Egyptian Arabic; short/ambiguous Arabic → Egyptian Arabic. |
| GUI scope | Preserve the current layout and both chat surfaces (page and widget), with focused fixes: offline assets, real navigation targets, no fake authentication in the demo flow, shared message components. |
| Performance | Warm p50 ≤ 8 s, warm p95 ≤ 15 s, cold p95 ≤ 25 s. To be confirmed by measurement, not assumed. |
| Model installation | No downloads. Gemma 3 4B and Qwen2.5 3B remain a later, separately authorized comparison. |
| Offline | The interface must work with external network blocked: local font, local CSS build, inline SVG icons, local image/texture assets. |
| Removed features | Gemini SDK and image generation stay removed. |
| Index policy | The existing `backend/.chroma` store and collections are not deleted. A new collection for the new corpus fingerprint may be created and must be validated before use. |

## Environment note

The pre-change backend test suite has seven errors on this machine that are
environmental, not code defects: ChromaDB 1.5.9's native bindings create a
temporary SQLite database during migration, and this sandbox denies creation of
new files directly under `%TEMP%`. Plain `sqlite3` and existing Chroma stores
work. Running with `TMP`, `TEMP` and `TMPDIR` pointed at a writable directory
inside the project makes the suite pass. This is recorded in
`baseline/TEST_RESULTS.md`; no production behaviour depends on it.
