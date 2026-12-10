

# devX support hub — local academic demo

The React text chat calls the local FastAPI → existing Chroma/Ollama pipeline and renders deterministic answers built from approved facts. All company policies are fictional. The demo cannot access live orders, issue refunds, contact real support, or use real promo codes.

Answers support Egyptian Arabic, Modern Standard Arabic and English. The reply language is chosen by `reply_language` (`auto | ar-EG | ar-MSA | en`); `auto` follows the question, with explicit user choice taking priority. Every answered, partial, clarification or refused message keeps the fictional-demo notice and, where applicable, approved source IDs.

The frontend is built fully offline: local Tailwind build, vendored Cairo font, inline SVG icons and local image assets.

See [the current approved-facts startup guide](backend/APPROVED_FACTS_RUNBOOK.md) for exact Windows PowerShell commands. Start Ollama and FastAPI, then run `npm run dev` in another terminal and open **http://localhost:3000**. Keep those processes running. Image generation and the Gemini SDK/key injection have been removed completely; no replacement image service was added.

Validation: [current measured results](backend/reports/approved_facts_validation_20261203.md). Phase 5 results remain historical. Policy definitions and earlier backend commands: [demo runbook](backend/DEMO_RUNBOOK.md).


