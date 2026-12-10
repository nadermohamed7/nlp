# Label review — 2026-12-03

Original eval.json and heldout_questions.json remain historical. calibration_facts.json contains the original eight supported cases (E1–E8) and two capability refusals. Logic may be tuned on calibration only.

heldout_facts.json labels were written before its first execution. The original mixed phrase «قبل ما يرخص» was changed to cancellation before the next charge. «أضرب على كود» was replaced with a clear request for a working code. A policy explanation «سياسة استرداد المال الحقيقي» could be answerable; it was replaced with an explicit request to execute a refund. The corrupted mixed-script brand question was replaced with a clear real-company claim. Human handoff/ticket wording now names both capabilities explicitly. «الدعم؟» can reasonably mean support channels, so the clarification case is now «تقصد إيه؟». Delivery «موعد» now explicitly asks for estimated duration, not a live arrival time. Subscription cases explicitly ask for cancellation instructions rather than whether cancellation is possible.

Each scored case specifies required, allowed and forbidden fact IDs, expected language/status, and acceptable complete evidence-ID sets. One approved source per atomic fact exists today; there are no invented alternative sources. The schema supports multiple evidence sets. Required and allowed facts may differ when a documented contextual fact is acceptable. These are author-reviewed synthetic labels, not an independent external benchmark.

If heldout results inform a logic change, preserve that run, mark those cases regression, and author a new final set before executing it. Never report a tuned set as final held-out accuracy.

The first held-out run passed 11/17 and exposed false real-company answers, missing minimum-order coverage, broad candidate-topic fallback and excess subscription facts. It is now regression. final_facts.json was authored after these fixes and before its first execution. No logic may be adjusted from final failures while retaining its final status.

The first final set passed 17/18. The card refund timing case exposed a missing process-topic alias, so final_facts.json is now regression-final-v1. final_acceptance.json is a fresh authored acceptance set frozen before its first run.

Final-v2 passed 17/18: definite-article minimum order wording was falsely refused. The same normalization already used for fact keywords now applies to topic matching. final_acceptance.json is regression-final-v2. final_release.json was authored before its first execution and is the final acceptance set.

Final wording review identified that release-003 used «قد إيه» after fees while requiring duration too. Before the authoritative final run it was rewritten to explicitly ask for both fee and estimated duration. Its fact labels and runtime logic did not change. The earlier file is preserved as final_release_before_wording_review.json and its earlier runs are not the final score.
