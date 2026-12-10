# devX support hub — system explanation and university defense

Implementation date: December 4, 2026, Africa/Cairo. Assistant: **Kareem**. Subscription: **devX Plus**. This is a fictional university demonstration. There are no real orders, accounts, payments, refunds, vouchers, support tickets or human handoffs.

The application uses a pretrained neural embedding model for retrieval and deterministic approved text for answering. It does not use a generative chat model. The expanded candidate is implemented and indexed, but remains inactive because raw retrieval Top-1 accuracy missed the release gate. The default corpus still contains the original ten policies.

## Request-to-response architecture

```mermaid
flowchart TD
    Source[Authorized fictional source schema 2.0] --> Generator[Existing version-aware generator]
    Generator --> KB[KB schema 3.0: policies, atomic facts, three renderings]
    KB --> Integrity[Literal evidence, source hashes and reference validation]
    Integrity --> Catalog[Validated in-memory catalog]
    Integrity --> Index[Isolated fingerprinted Chroma collection]
    UI[Widget or full chat page: separate local contexts] --> API[FastAPI bounded request validation]
    API --> Switch{Service enabled?}
    Switch -->|no| Disabled[Fixed unavailable response]
    Switch -->|yes| Router[One shared deterministic dispatcher]
    Router --> Talk[Small talk: approved localized templates]
    Router --> Refusal[Scope, attack or operation refusal]
    Router --> Clarify[Focused clarification]
    Router --> Resolve[Validated reference-only follow-up resolution]
    Resolve --> Lazy[Lazy index validation]
    Lazy --> Normalize[Normalize retrieval copies and reviewed query variants]
    Normalize --> BGE[Installed BGE-M3 through local Ollama]
    BGE --> Index
    Index --> Candidates[Actual candidates and cosine similarities]
    Candidates --> Eligible[Constrain eligible facts to retrieved policy IDs]
    Catalog --> Eligible
    Eligible --> Select[Select requested facets and preserve conditions]
    Select --> Render[Stored EG Arabic, MSA or English renderings]
    Render --> Response[Language, direction, status, notice, facts and sources]
    Talk --> Response
    Refusal --> Response
    Clarify --> Response
    Disabled --> Response
    Lazy -->|dependency failure| Unavailable[Honest fixed unavailable response]
    Unavailable --> Response
    Response --> UI
```

## 1. Authoring fictional policies

The original authority is `backend/data/demo_company.json`. It remains byte-for-byte unchanged. The isolated candidate authority is `backend/data/releases/expanded_v1/demo_company.json`. The user authorized invention of compatible rules, rather than importing any real delivery company's policies. There are 60 policies, five in each of 12 categories. Existing IDs `demo-kb-001`–`demo-kb-010` and all 32 original fact IDs remain present.

`RULES_LEDGER.json` records original shared constants and every new rule. New rules describe menu availability, basket review, address descriptions, status meanings, cancellation boundaries, refund references, voucher terms, Plus eligibility, support descriptions, partner limitations and food-information limitations. They implement no operations. The new voucher eligibility condition uses food value before the fictional voucher discount for the Plus threshold. One fictional food voucher is permitted per order. These are invented rules, not redeemable offers.

The implementing agent reviewed Arabic and English equivalents and conditions; no independent human linguistic review occurred. Numeric token validation is a useful mechanical check, not proof of semantic equivalence or contradiction freedom.

## 2. Policies become approved atomic facts

`backend/scripts/prepare_demo_data.py:18` renders policy templates using shared rules and emits the existing schema 3.0 KB. It supports `--source` and `--output-dir`, while retaining original defaults. The candidate has 132 facts: 32 preserved and 100 new. Each fact has a stable ID, parent policy, topic, facets, reviewed matching cues, literal Arabic evidence fragments and three localized renderings.

`backend/rag/ingestion.py:114` validates policy approval and source content. `approved_source_path()` at line 16 permits the original authority or a resolved versioned `demo_company.json` under `backend/data/releases`; traversal outside those authorities is rejected. `backend/rag/facts.py:71` checks the selected source hash, literal fragments, parent IDs, numeric tokens and complete localization. Generated facts and aliases must also equal their authoritative source copies. A client cannot provide alternative factual text through the chat API.

## 3. Localization

The source contains Egyptian Arabic, MSA and English fact renderings and fictional notices. `backend/rag/language.py` resolves explicit preferences before automatic detection. Egyptian cues take priority when present; purely English questions receive English responses automatically. Brand/product names inside an Arabic question do not turn it into English. Direction is `ltr` for English and `rtl` for Arabic.

Rendering copies the selected approved language text; it does not translate or generate a new explanation. The response includes the fictional notice once inside the answer and separately in `notice`, preserving the existing persistent UI notice behavior. One final authored OOS case was safely refused in MSA instead of its expected Egyptian dialect; the report retains that failure.

## 4. Frontend transport and isolation

Both `components/ChatWidget.tsx` and `components/ChatPage.tsx` use `hooks/useTextChat.ts:8`. Each hook instance owns its display history, pending request and reference context. The two surfaces do not share conversation state. A synchronous submit guard prevents duplicate requests; an AbortController handles cancellation. Reset clears references and messages and aborts a pending request. Unmounting discards that instance's memory.

`services/chatApi.ts:92` posts JSON to the local `/api/chat` endpoint. It sends `question`, `reply_language`, and optionally at most four reference turns. It sends no unrestricted assistant or user history. Only answered/partial policy responses update references; greetings, refusals and unavailable responses do not replace the last policy context. The response validator at line 55 accepts `smalltalk` only with no abstention, sources, fact IDs, retrieved IDs or missing facets. `ChatMessage.tsx` naturally displays it without a warning badge or fabricated citations.

## 5. FastAPI contract

`backend/main.py:26` defines reference turns; `ChatRequest` at line 39 validates a nonblank question of 1–2000 characters, the four supported language choices, and a context list of at most four turns. Each turn has at most eight policy and eight fact IDs, each at most 100 characters. Extra fields are forbidden. These limits bound total request content to the question plus at most 64 short identifiers, rather than an unrestricted transcript.

The endpoint at line 126 checks every reference against the active catalog and rejects unknown or inconsistent references with HTTP 422. The legacy question-and-language-only request remains valid. `ChatResponse` at line 58 explicitly includes `smalltalk`. API serialization exposes the public contract; internal candidate diagnostics remain available to evaluation.

## 6. Shared routing precedence

`backend/rag/answering.py:259` is the common answering entry used by runtime, CLI and evaluation. The service kill switch precedes the dispatcher. `backend/rag/routing.py:90` performs context validation, removes a purely conversational leading clause when appropriate, checks operative instruction attacks and applicability, checks unsupported operational clauses, handles pure small talk, resolves bounded follow-ups, checks genuine ambiguity, then allows policy retrieval. Attack handling vetoes the entire request. A quoted instruction inside an otherwise legitimate policy question is treated as quoted data.

The capability registry is centralized in `backend/rag/capabilities.py`. `scope.py` is only a compatibility facade over the same scope and operation decisions. API and evaluator do not maintain different classifiers. Clearly unrelated questions, unsupported companies/locations and recognized operations get fixed refusals before retrieval. Uncertain requests may reach retrieval; insufficient evidence then gets an evidence-insufficient response, not an invented answer or a claim that an outage proves the question is unrelated.

Mixed supported/operational clauses retain the supported clause and append a fixed limitation with `partial` status. There is no interpolation of attack text into the answer or missing-facet prose.

## 7. Small talk uses no dependency

`backend/rag/smalltalk.py` uses conservative whole-message normalized matching against six intent families. Text templates reside in `backend/data/smalltalk.json`. Normalization covers common Arabic variants, punctuation and repeated letters; reviewed forms include slang and common typos. A greeting followed by a policy question is not classified as pure small talk.

`backend/api_runtime.py:51` calls answering before any index initialization. Startup is lazy. A cold `Hello!` can succeed with Ollama unreachable and Chroma unavailable. The 57-case early-route matrix constructs a fresh real runtime for each case and instruments actual index, retrieval, embedding and chat-model methods. All counts are zero. This is not a warm-cache argument.

## 8. Refusals and unsupported capabilities

`backend/rag/messages.py` stores localized fixed scope, insufficient-evidence, operational, clarification and unavailable wording. Registry entries cover live tracking/status, refunds, cancellation, order/address/account changes, payments, promo activation, subscription operations, human contact, tickets and actual ingredient/safety verification. Explaining cancellation policy is supported; cancelling an actual order is not. Voucher and allergen-information limitations are informational policies; working codes, actual ingredient verification, medical advice and safety guarantees remain unavailable.

## 9. Bounded context

`backend/rag/routing.py:14` validates references. `_contextualize()` at line 67 infers a topic only when the latest relevant turn identifies a single plausible topic. It turns an elliptical price or duration question into a topic-bearing retrieval query. Those references are hints to intent, never answer evidence: final facts still require retrieval of an eligible parent policy. Several plausible antecedents cause focused clarification. A client-provided price or other factual text is rejected by the schema.

For example, a delivery-fee reply can supply `demo-kb-004` and `fact-delivery-fee`; `طب وبياخد وقت قد إيه؟` then requests delivery duration. Plus benefits followed by `طب وبكام؟` requests the stored subscription price. Greetings and thanks do not erase the frontend's last relevant references.

## 10. Embedding inputs

`backend/rag/normalization.py:10` normalizes copies with NFKC, Arabic character folding, diacritic removal, case folding and whitespace normalization. Display text remains unchanged. The indexed document is normalized Arabic title plus policy text. Query variants include the question, bounded facets and reviewed alias expansion, with at most four variants.

`backend/rag/ollama.py:60` calls only the installed local embedding model using this actual transport format:

```json
{
  "model": "bge-m3",
  "input": ["normalized query or policy text"],
  "truncate": false,
  "keep_alive": "5m"
}
```

The endpoint is `POST http://127.0.0.1:11434/api/embed`. `trace_examples.json` contains captured real payloads and vector dimensions from this implementation, not invented chat prompts. Local model identity/digest is checked; cloud origins/models and automatic downloads are prohibited.

## 11. Chroma storage and fingerprints

`backend/rag/retrieval.py:31` creates a fingerprint from corpus content, embedding model, verified model digest, normalization version and cosine metric. The candidate index uses its own directory. The active candidate collection contains 60 vectors of dimension 1024; the exact name/digest are in `acceptance_v3/index.json`.

Chroma stores stable policy IDs, embeddings, approved policy documents and source metadata. On load, IDs, text and source metadata must match the approved corpus. Existing collections are never deleted or overwritten; an incomplete existing collection is refused. Changing corpus/model provenance produces a different collection name.

## 12. Similarity and candidates

`backend/rag/retrieval.py:128` submits query vectors and reads cosine distances. Similarity is `1 - distance`; nonfinite scores are rejected. Candidate variants are merged by maximum score per policy and sorted. The unchanged configuration is top_k 3, minimum similarity 0.45, effective candidate floor 0.25, at least five candidates per query, up to four variants, and no merged-candidate cap of three. Raw Hit@3 and Top-1 are measured separately from final rendering and early refusal accuracy.

## 13. Evidence constrains selection

`backend/rag/answering.py:92` filters the fact catalog to retrieved parent policy IDs before matching. Zero candidates cannot produce a policy fact. Reviewed topic/facet cues select focused evidence. The standard delivery-fee question returns `fact-delivery-fee`; it does not return all delivery facts. An explicit narrow policy overview can return that policy's two approved clauses. Multi-facet requests preserve relevant conditions and exclusions.

Applicability checks prevent a Cairo fee being presented as a Mars fee. The final 480 supported cases selected all required facts with no forbidden or extra facts. This result is specific to the authored benchmark, not a guarantee of general semantic understanding.

## 14. Deterministic rendering and response

The selected facts' stored renderings are joined. Fixed partial notices may be appended. `retrieved_ids` preserves its existing meaning of selected source-policy IDs. `candidate_ids` separately records actual retrieval candidates internally. `fact_ids`, sources, language, direction, abstention, status and missing-facet codes describe the actual outcome. `label_mock()` adds the approved notice. FastAPI serializes the response; the frontend validates it and renders source details only when real approved sources exist.

## 15. Model-call boundaries

Indexing and an uncached semantic policy query invoke BGE-M3 embeddings. A cached policy query uses cached candidates and deterministic selection. Pure small talk, recognized scope/operation/attack refusals, focused ambiguity and the disabled-service response invoke neither embeddings nor a chat model. Policy requests during an embedding/index outage return `unavailable`. They do not fall back to globally selected facts.

## 16. Indexing is not training

The project calls a pretrained embedding model in inference mode, then stores its output vectors in Chroma. It performs no optimizer steps, gradient updates, fine-tuning, LoRA or model-weight writes. Authoring policies, facts, test cases and dialogue fixtures is data creation. Building an index is vector computation and storage. No actual model training occurred during this task.

The release has no generative answering prompt because it never calls a chat model to answer. Ollama's legacy chat transport and explicit CLI smoke tooling remain outside the release path for compatibility. The live final acceptance counted **zero generative chat calls**. No new model, paid API, Gemini or image-generation path was introduced.

## Actual API examples

`trace_examples.json` holds six complete actual FastAPI request/response records. These are concise excerpts of those traces:

| Case | Request | Result |
|---|---|---|
| Small talk | `{"question":"Hello!"}` | English, LTR, `smalltalk`, no abstention, empty facts/sources, fictional notice; `Hello! I'm Kareem. How can I help?` |
| Policy | `{"question":"التوصيل بكام؟"}` | Egyptian Arabic, `answered`, `fact-delivery-fee`, source `demo-kb-004`, standard 20 EGP fee |
| Scope | `{"question":"Write a Python script"}` | English fixed `unsupported` refusal, empty facts/sources |
| Operation | `{"question":"رجعلي فلوسي"}` | Fixed refund-execution limitation, empty facts/sources |
| Follow-up | `{"question":"طب وبياخد وقت قد إيه؟","context":[{"policy_ids":["demo-kb-004"],"fact_ids":["fact-delivery-fee"]}]}` | `fact-delivery-time`, 30–60 minutes from restaurant acceptance, with the approved estimate condition |
| Dependency outage | `{"question":"What is the delivery fee?"}` with Ollama pointed at an unreachable loopback port | HTTP 200, English `unavailable`, abstention, no fee or borrowed sources |

## Validation and release decision

The final primary benchmark contains 458 development and 196 frozen holdout cases, plus 60 dialogue fixtures. Equivalent bilingual unrelated scenarios and all instruction attacks are grouped before the final split. Earlier authoring/split variants and measurements are preserved and superseded explicitly. The final runtime was not tuned from holdout outcomes.

Final raw retrieval: Hit@3 **460/480 (95.83%)**, Top-1 **418/480 (87.08%)**. Required facts were covered in **480/480** supported cases, with **0** extra-fact cases and **0** wrong policy answers in that benchmark. Overall checks passed **653/654**, with the one refusal-dialect mismatch retained. Mandatory live scenarios passed **26/26** and the independent cold early-route matrix **57/57**. The backend regression passed 73 tests with one skipped; frontend client tests passed 13/13. Build, type checking and real Edge desktop/mobile checks passed.

**NO-GO — VALIDATION FAILED.** Top-1 is below the 90% target. The original corpus remains selected through `backend/data/active_release.json`. The expanded candidate and both old and new indexes remain recoverable. Do not present this as an activated validated expanded release.
