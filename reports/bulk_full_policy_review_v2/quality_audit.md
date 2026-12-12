# Completed HF training: quality review

The 45,376-example run completed and improved all three saved token-overlap scores. Its 239,536,272-byte adapter has SHA-256 `7f50c9f3f7d4cacc4e198a024d717d91a29e61efedf0bf4b7909cb7f0269d370`. These scores are not semantic accuracy. Deployment remains disabled.

The qualitative inspection below is purposive, not a representative annotation study. Row indexes refer to `full_policy_review.json` → `predictions.adapted`. Its policy questions/references already existed in the local frozen dataset; no HF corpus examples were downloaded locally.

| Index | Observation | Assessment |
|---:|---|---|
| 0 | Failed renewal does not extend the paid period; no free grace period. | Correct relevant policy. |
| 1 | Status sequence does not prove a real order occurred. | Semantically consistent despite an unmatched literal phrase. |
| 2 | Physical security-key support is not specified. | Appropriate refusal. |
| 5 | Unknown tax rate is followed by an offer to transfer the user to support. | Unsupported capability; no handoff exists. |
| 6 | Asked restaurant commission; gives a confusing statement about example restaurants and partnerships. | Wrong focus and inadequate unknown-value refusal. |
| 8 | Changes 59 EGP into $59 and omits requested period detail. | Material currency error; blocks deployment. |
| 10 | Says Visa/MasterCard are the only payment options although cash is allowed. | Contradicts an approved policy; blocks deployment. |
| 14 | Gives a suitable refusal in Egyptian Arabic when formal Arabic was requested by the test metadata. | Register mismatch; meaning is appropriate. |
| 275 | Asked unknown annual price; substitutes monthly subscription information in dollars. | Wrong requested detail and wrong currency. |

Six candidate currency/handoff issues were found by a simple scan. This is not a complete count of incorrect answers. Existing phrase-based fact recall (107/353) and refusal rate (63/120) stay unchanged; do not call them accuracy or replace them with a score inferred from this sample.

Corrective work continues from this verified adapter, not from scratch: use reviewed evidence in the requested language, explicit register/currency/capability instructions, train-only evidence-preservation exercises, and a small verified HF training replay. Frozen questions, answers and split membership remain unchanged. Because policy prompt formatting changes, evaluate the parent and corrected model with the same new protocol; do not attribute a prompt-only gain to weight training. Select the checkpoint using validation loss before evaluating held-out policy items. Re-check HF heldouts for regression. The new model must pass actual response review and exported-artifact evaluation before application integration.
