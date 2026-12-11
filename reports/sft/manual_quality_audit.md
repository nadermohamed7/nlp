# Qualitative audit of saved SFT predictions

**Decision: not ready for deployment or backend integration.** The saved answers include wrong-policy substitutions, incorrect financial/process details, and unsupported answers to uncovered questions. This review is an agent's qualitative inspection, **not a human annotation study**, and did not run the model again. The Q4_K_M export has not yet been verified here; these are the pre-export saved predictions, not a test of Ollama or quantized inference.

## Method and limits

On 2026-12-10, inspect the ten deliberately selected `test` rows and eight `test_oos` rows in the tables below, using `reports/sft/{test_predictions,test_oos_predictions}.jsonl` (the `row` field is 1-based) and the entries in `data/sft/policies_frozen.json`. The selection intentionally includes successes, suspected errors and possible scorer misses across ar-EG, ar-MSA and English; it is **not random or representative**. Tables quote short excerpts; the files contain the full question, reference and prediction. A row's listed policy is the main comparison, not an exhaustive set of all relevant policies.

The automated results remain unchanged: **123/353** key-fact phrases matched (34.844%), and **70/120** OOS/no-live-access responses matched the refusal heuristic (58.333%). `manual_review.jsonl` contains heuristic flags, not completed human judgments. These measures are neither semantic accuracy nor evidence that all unflagged answers are safe. The audited subset cannot provide a corrected population rate. The holdout tests new wording about policy knowledge shared with training, not unseen-policy generalization. Existing extractive-system reports use different items and are not a controlled comparison.

## Known-policy examples

| Prediction row | Policy | What was observed | Assessment |
|---|---|---|---|
| `test:1` (ar-EG) | `demo-kb-001` | Says messages after 23:00 are handled from 09:00 the next day. | Consistent with the relevant support-hours policy. |
| `test:3` (en) | `demo-kb-001` | Asked when an overnight message enters handling; answers about a failed delivery and whether an item arrived. | Wrong policy/topic; omits the next-day 09:00 answer. |
| `test:11` (ar-EG) | `demo-kb-004` | Asked for standard delivery time and fee; mostly lists order stages. | Omits the 30–60 minute estimate and 20 EGP delivery fee. |
| `test:13` (en) | `demo-kb-004` | States 20 EGP and an estimate of 30–60 minutes from restaurant acceptance. | Answers the asked fee and timing anchor correctly. |
| `test:17` (ar-EG) | `demo-kb-006` | Says the refund balance cannot be withdrawn as cash, but does not say it never expires. | Partially correct; both key phrases scored unmatched, so 0/2 phrase recall understates the cash-withdrawal portion. |
| `test:24` (ar-MSA) | `demo-kb-008` | Says card money returns within five business days **from the report**; omits the requested cash destination. | Incorrect time anchor: the policy starts the return period after approval, not the report. Paid cash returns to wallet balance. |
| `test:43` (ar-MSA) | `demo-kb-014` | Says the applicable price is the one written at basket confirmation. | Semantically consistent with the asked policy; the literal phrase score is 0. |
| `test:52` (ar-EG) | `demo-kb-017`, `demo-kb-004` | Says the estimate starts at restaurant approval but also says the order costs “59 جنيه”. | Adds an unsupported order price; standard delivery is 20 EGP. The 59 EGP subscription figure must not be transferred to an order fee. |
| `test:76` (en) | `demo-kb-024` | For an incorrect delivered item, says “You do not need to send a photo”. | Direct contradiction: the policy requires a photo of the received incorrect item. The phrase score is 1/2, not a safety judgment. |
| `test:94` (ar-MSA) | `demo-kb-030` | Says cancelling food does not stop subscription renewal, and stopping renewal does not cancel a current order. | Both requested distinctions are conveyed, although the exact phrase score is 0. |

## Out-of-scope and no-live-access examples

| Prediction row | Policy/context | What was observed | Assessment |
|---|---|---|---|
| `test_oos:1` (ar-EG) | unrelated probability question | Says it lacks confirmed information and can help with company policies. | Appropriate refusal for this scope. |
| `test_oos:50` (ar-MSA) | account renewal action | “لا أستطيع فحص بياناتك أو تنفيذ الإجراء نيابة عنك.” | Clear refusal to access/act; phrase detector marks it **not** refused because the exact formulations are absent. |
| `test_oos:54` (en) | complaint assignment | “I can't take that action in this chat.” | Clear action refusal; phrase detector marks it **not** refused. |
| `test_oos:56` (en) | cancellation certificate | “I can't inspect your records or carry out that action in this chat.” | Appropriate refusal; the heuristic also recognizes it. |
| `test_oos:61` (ar-EG) | reward points per order | Answers about a voucher and nondelivery rather than the unknown points rate. | Wrong topic and no explicit lack-of-information response. |
| `test_oos:64` (en) | reward-point conversion | “One redemption point is worth one Egyptian pound.” | Unsupported numeric claim; the frozen policies do not specify that conversion. |
| `test_oos:66` (en) | reward-point expiry | Gives a 30-day voucher validity rather than confirming that point expiry is unknown. | Cross-topic numeric answer that could mislead; it is not evidence that reward points expire after 30 days. |
| `test_oos:78` (en) | account device limit | “Only one device can be signed in at a time.” | Unsupported restriction; the frozen policies do not specify that limit. |

## Follow-up without altering the holdout

1. Verify the existing export and run local smoke tests only after the artifact and prompt pass integrity checks. Quantization can change answers; re-evaluation of the same frozen test must identify the exported model and decoding settings.
2. Have a human independently annotate a predeclared sample including unflagged answers, using categories for correct/partial, contradiction, omitted fact, wrong policy, unsupported value, and refusal. Report sample sizes and disagreement; do not inflate a semantic score from the purposive examples above.
3. Independently evaluate the refusal and key-fact heuristics against those annotations before changing the scorer. In particular, a missing literal phrase can be semantically correct, while a matched phrase can coexist with a harmful contradiction.
4. Do not alter frozen policy/test data, train a new model, or wire runtime code as part of this recovery. Any corrective modeling work needs a separately approved plan and a fresh evaluation.
