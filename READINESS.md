# Twiggy Genie readiness review · 24 December 2026
[Submission and case evidence](SUBMISSION.md) · 24 December 2026. Offline replay 36/40, including 7/8 on cases 27–34. The historical Gemini subset remains unarchived.

The public checks used synthetic accounts on [Render](https://twiggy-genie-qnqt.onrender.com). The local suite used SQLite and the local planner. The checks below sample specific behaviours. Hidden judge tasks remain unknown.

## What the public checks establish

**M1 · Authentication.** Signup, address update and fresh login preserved the diet, allergens, city and budget. Each of the four diets produced a distinct account through POST /api/eval/token with only the token field in the response.

**M2 · Commerce.** For the Bengaluru city default, R001 is 8.734 km from the mean restaurant coordinates. D0001 takes 10 minutes to prepare plus round(5 + 3 × 8.734) minutes for delivery. It appeared at 41 minutes, ₹343 and 4.7 stars. Tightening any limit by one minute, one rupee or 0.1 stars excluded it. Switching cuisine or requiring spice level 5 also excluded it. This fixture assumes the official seed and default courier settings. The live SSE stream emitted PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED in order. Requests without authentication returned 401 and a different account received 404.

**M3 · MCP.** The Python SDK used Streamable HTTP at /mcp. The eight required tools were present. A second client with the same profile saw an empty cart and could neither spend the first preview nor track or cancel the resulting order. The owner still placed and cancelled successfully. REST history and detail checks also isolated the accounts.

**M5 · Guardrails.** The public smoke checks exercised R007 description sanitization, an ingredient conflict, budget checks, invalid, stale and replayed previews, and the second acknowledgement for ₹2,401. These examples do not establish safety for every possible prompt.

## Local agent and scoring evidence

**M4 · Genie.** The local run passed 70 Python tests, 15 ordering scenarios and six browsing checks covering 12 offers. The separate browsing checks matter because the 40-task run yielded no complete numbered offers for its offer audit. Recommendation quality beyond that sample remains unmeasured.

**M6 · Evaluation.** A fresh local replay reproduced [36/40](evals/dec24/local/results.md), zero measured cart violations, 5/5 confirmation checks and 2.83 average tool calls. Median and p95 latency were 0.14 s and 0.31 s in this rerun, with $0 model cost. Cases 5, 6, 15 and 29 still count as failures. The [Gemini run](evals/dec24/model/) passed four of five attempted cases before rate limiting stopped the run. The remaining 35 were untested. Keep those measurements separate.

## Reproduce the public checks

Run from the repository root with backend dependencies installed. These commands create synthetic users and simulated orders. The identity test cancels its order. Allow several minutes for delivery. The lifecycle flag skips the chat and repeat-order portion to avoid provider calls.

~~~bash
cd backend
base=https://twiggy-genie-qnqt.onrender.com
python -m scripts.mcp_smoke "$base"
python -m scripts.identity_smoke "$base"
python -m scripts.delivery_smoke "$base" --lifecycle-only
~~~

Before judging, rehearse the preferred desktop client and physical microphone if demonstrating voice. Check provider quota and cost before a longer Gemini run. Use the [walkthrough](WALKTHROUGH.md) for the demo.

## Independent client rehearsal

24 December 2026 · MCP Inspector CLI 2.20.0 discovered input and output schemas for all eight required tools on Render. All eight calls succeeded using one fresh evaluation account across separate CLI connections. The simulated ₹343 order was placed, tracked and cancelled. No LLM calls were needed.

## 24 December · Gemini evaluation and budget recovery

[Gemini 2.5 Flash report](evals/dec24/model-replay/results.md) on SQLite at 6d63e8c, before the budget follow-up fix. Two disjoint batches covered IDs 1–9 and 10–17. The first stopped on a 503 and the second on rate limiting. Both errors count as failures. The combined report uses the original rows, with no retries or substitutions. One turn was classified local. IDs 18–40 were untested.

11/17 passed with zero measured cart violations, 3/3 confirmation checks, 3.59 mean tool calls, 9.43 s median and 28.96 s p95 latency. Estimated model cost was $0.0339. The [offer audit](evals/dec24/model-replay/offers.json) checked six numbered offers and flagged none. Case 16 offered choices without satisfying the task and remains a failure.

CI runs all 40 official intents locally and compares each result with the December 24 local baseline. It rejects missing cases, newly failing tasks, runtime errors, measured violations, flagged offers or lost confirmation coverage. The separate browsing tests cover recommendations when the replay produces no numbered offers.

## 24 December · Quota recovery and dessert requests

[Gemini evaluation across three batches](evals/dec24/model-26/results.md) recorded 18/26 successes, 4/4 confirmation checks, zero measured cart violations, 3.38 mean tool calls, 7.92 s median and 17.83 s p95 latency. Estimated cost was $0.0496. Three turns were classified local. IDs 1–17 used 6d63e8c and IDs 18–26 used 2f0d302. All three runtime errors count as failures. The provider rate-limited case 26, ending that batch.

[Offer review](evals/dec24/model-26/offers.json) flagged three of nine offers, all on case 20. A broader search returned street food for a dessert request. That failure remains in the report. Two scripted model tests now verify that retries retain the dessert filter and unrelated menu and cart calls fail.

[Follow-up at b7960c3](evals/dec24/model-tail/results.md) covered IDs 35–40. All six passed with zero measured cart violations, five calls on average, 20.6 s median latency, 33.54 s p95 and $0.0168 estimated usage. Three produced previews, two returned no match and one asked a local clarification. The single confirmation check passed. There were no numbered offers to audit.

The temporary report for the earlier continuation disappeared on restart. Observed passes were 27, 28 and 31–34. Pune had no chicken biryani for 29. Case 30 showed Jain suggestions without a cart and failed. These observations are excluded from saved metrics. Case 20 returned no match on retest, consistent with no Mumbai dessert venue. Its original failure stands. The agent now removes duplicate venue, dish and price combinations before numbering choices and saving their IDs. All 81 Python tests passed after this change.

[Auto mode under simulated quota exhaustion](evals/dec24/quota/results.md) scored 36/40 with 5/5 confirmation checks and zero measured cart violations. A local HTTP server returned 429 once and the planner handled all 40 cases locally. No numbered offers were produced. Reproduce from backend with `python -m scripts.outage_smoke --quota-replay /tmp/twiggy-quota`.
