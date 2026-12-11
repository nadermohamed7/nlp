

# Policy assistant — local academic project

The React text chat calls the local FastAPI → existing Chroma/Ollama pipeline and renders deterministic answers built from approved facts. All company policies are fictional. The demo cannot access live orders, issue refunds, contact real support, or use real promo codes.

Answers support Egyptian Arabic, Modern Standard Arabic and English. The reply language is chosen by `reply_language` (`auto | ar-EG | ar-MSA | en`); `auto` follows the question, with explicit user choice taking priority. The API retains the fictional-data notice and source IDs as structured provenance; the chat no longer repeats them as a banner or in answer text. Customer-facing capability limits remain explicit. Ambiguous return-cost questions ask whether the user means a return fee or a refund amount, without inventing a fee.

The frontend is built fully offline: local Tailwind build, vendored Cairo font, inline SVG icons and local image assets. The byte hashes in the original and expanded policy metadata require CRLF line endings for their `demo_company.json` source files; `.gitattributes` ensures this on new checkouts. In an existing checkout that reports `stale_demo_source_hash`, first back up any local edits, then restore those two source files with `git restore --worktree -- backend/data/demo_company.json backend/data/releases/expanded_v1/demo_company.json`.

See [the current approved-facts startup guide](backend/APPROVED_FACTS_RUNBOOK.md) for exact Windows PowerShell commands. Start Ollama and FastAPI, then run `npm run dev` in another terminal and open **http://localhost:3000**. Keep those processes running. The browser uses same-origin `/api/chat`; Vite proxies `/api` to the local backend. A different production server must provide the equivalent reverse proxy. The current app still uses the original 10-policy RAG corpus, not the frozen 60-policy SFT model. See [implementation notes](backend/RETURN_PRESENTATION_NOTES.md).

Validation: [current measured results](backend/reports/approved_facts_validation_20261203.md). Phase 5 results remain historical. Policy definitions and earlier backend commands: [demo runbook](backend/DEMO_RUNBOOK.md).


