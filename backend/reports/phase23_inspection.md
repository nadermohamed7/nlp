# Inspection and phase mapping — 2026-11-29

## Reports actually located and read

The three agent reports were pasted together in the user message in the Codex-accessible chat **Phase 2 And 3 Prompt**, chat ID `6b0c0e70-3c80-83ea-af1e-e0977404b76a`. They were read in full before implementation:

1. **Phase 1 report:** eight source-backed drafts, two placeholders, ten unapproved evaluation questions; official FAQ direct access blocked; no RAG implementation found.
2. **Dataset import report:** the three public corpora were downloaded, imported, and inspected; project-local Python environment and caches exist. Arabic RAG data has `chunks`, `answerable`, and `gold_chunk_ids`; Egyptian SFT has conversational `messages`; Bitext has English support intents/responses. None establishes Talabat Egypt policy.
3. **Ollama report:** local GPU smoke testing used `gemma3:270m` and `embeddinggemma:300m-qat-q4_0`; recommended `bge-m3` for embeddings and `qwen3:4b` for development chat. It proposed a later frontend adapter but did not report implementing one. Cloud recommendations were not adopted or revalidated.

The earlier architecture/phase plan was found in **تلخيص أركتكتشر وخطوات التنفيذ**, chat ID `6b0c0240-b430-83ea-bcab-4ba26ce17085`. Its six phases are data, RAG, local model, FastAPI, GUI integration, and research evaluation. Phase 2 specifies ChromaDB and Top-3 retrieval checks. It originally recommends multilingual E5 with query/passage prefixes; the later model report recommends Ollama `bge-m3`. The implementation keeps Chroma and uses the later embedding/chat recommendations as configurable defaults. It does not pretend to implement E5, and does not add E5 prefixes to BGE inputs.

The actual Plan 1 document and reusable RAG notebook still could not be located. No applicable AGENTS.md was found in the workspace or checked ancestors. The current pasted request was read from `C:\Users\mnz62\.codex\attachments\f5e59fe2-955d-4860-a14b-cf41a15eedcd\Pasted text.txt`. Attachment text searches found no separate NLP phase reports. An unrelated attachment matching generic phase terminology was inspected and excluded from this task.

## Current files and environment

- Working directory: `C:\Users\mnz62\Documents\academy\nlp\nlp-project`.
- Both `git status` and `git remote -v` report `fatal: not a git repository (or any of the parent directories): .git`. No repository was initialized.
- Root/backend README, requirements, import script/report, KB/evaluation files, sample rows, `.gitignore`, Gemini service, Vite config, message types, and chat UI code were inspected. No existing vector pipeline/model adapter was present.
- Existing Python 3.10 environment has datasets 5.2.0, huggingface_hub 2.5.0, numpy, and pyarrow. ChromaDB was absent and was installed project-locally as 1.5.9. No dataset import or model pull was run.
- The importer's JSONL samples stringify nested lists such as `chunks`, `gold_chunk_ids`, and `messages`; actual Arrow schema in the import report retains list types. The new Talabat pipeline does not ingest these samples or treat generic corpus claims as Talabat facts. Import script and downloaded artifacts remain unchanged.
- `ollama` is absent from this shell's current PATH, but its executable exists at `C:\Users\mnz62\AppData\Local\Programs\Ollama\ollama.exe`. Direct inspection confirmed the two tiny models. `doctor` also checked the running local native API.
- React still sends `{ message: userText }` to the Gemini SDK and accumulates streamed `chunk.text`; message records contain role/text/optional image/timestamp. Image generation remains on Gemini.
- Existing Vite configuration substitutes the Gemini key into browser code. This pre-existing exposure design has not been repaired within offline Phases 2/3. Do not treat the frontend as having server-side credentials; address it before the later backend/GUI integration. New Python adapters accept no cloud keys and permit local HTTP origins only.

## Source verification attempt

On 2026-11-29, direct browsing of both `https://www.talabat.com/egypt/faq` and `https://www.talabat.com/ar/egypt/faq` returned HTTP 403. These failures supplied no new policy evidence. No KB record was promoted. Refunds, Pro terms, live order state, promo codes, and even the draft support navigation path remain unavailable as verified answer context. Until a support record is approved, the application cannot give a specific support channel safely.

## Scope decision

Phase 2 implements source-gated ingestion, Chroma indexing/retrieval, metadata, normalization, and a retrieval evaluation harness. Phase 3 implements a configurable local native Ollama adapter, disabled/extractive alternatives, and smoke/readiness tools. The current request also requires draft-aware evaluation and abstention checks, implemented as safeguards now; full comparative research evaluation remains Phase 6 in the recovered plan. FastAPI and changes to React/Gemini belong to later phases and were not made.

The report provides model recommendations and optional pull commands, rather than requiring these larger replacements before policy review. Existing tiny models are reused only for transport checks; the recommended multi-GB model downloads remain pending under the request's download constraint. No cloud sign-in or credential creation was attempted.
