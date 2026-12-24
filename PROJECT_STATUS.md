# Twiggy Genie | 23 December 2026 IST
[Submission and case evidence](SUBMISSION.md) · 24 December 2026. Offline replay 36/40, including 7/8 on cases 27–34. The historical Gemini subset remains unarchived.

Public deadline 26 December 23:59 IST. Baseline ec1ef79. Main includes the authenticated chat and benchmark. The swap update adds an atomic replacement operation.

| Area | Verified in the Codespace | Remaining |
|---|---|---|
| M1 | Browser signup, sign-out, login, diet and allergen preferences. All four eval profiles and isolation on SQLite and PostgreSQL 16 | Public signup and profile save passed. Add token revocation before wider use. |
| M2 | Verified 120 restaurant and 3,000 dish IDs. Browser order reached DELIVERED. Cancellation exercised separately | Address text uses city centroid unless coordinates supplied. |
| M3 | Python MCP SDK exercised all eight tools, schemas, auth, rejection, preview, placement and replay on both engines | Remote SDK passed over public HTTPS. Inspector remains optional. |
| M4 | Gemini previewed a ₹272 dosa at 23 min. Browser yes placed exactly one simulated order. Tracking worked. | Hosted swap, cart persistence during redeploy and double yes verified. More free-form edits and Hinglish coverage remain. Local planner has limited vocabulary. |
| M5 | 53 pytest cases passed overall. Eight flagged descriptions, 120,000 dish/profile checks. Two simultaneous ₹2,058 checkouts produced one 201 and one 409 on both engines. | External clients are responsible for collecting human consent. |
| M6 | 36/40 on both hosted PostgreSQL and Codespace SQLite via real chat and MCP. Hosted p50 1.11 s, p95 1.96 s. No recorded violations, 5/5 confirmation flows. Separate Gemini diagnostic 2/2 | HTTP 429 interrupted full Gemini attempt. Do not combine the reports. |

## Release priorities

1. Live at https://twiggy-genie-qnqt.onrender.com. Public HTTPS health, authenticated MCP, browser preview and confirmation, high-value and concurrent placement passed. Render PostgreSQL 18 expires 22 January 2027. The free service can take 50 seconds or more to wake.
2. Before judging open /health to wake the service. Check CI, review the four local failures and rehearse WALKTHROUGH.md. Rerun the model-only benchmark when quota permits.
3. Freeze changes by 26 December and reserve the final day for submission issues. No submission yet.

## December 23 follow-up

53 local tests passed, including mixed-language edits, raw consent checks, mocked HTTP 429 and rolling provider limits. The blueprint now uses auto mode. Without a hosting key it stays local. Model usage was verified after configuration. The earlier 36/40 report measures the local planner only.

Render served 8fc6612. A Bengaluru dosa edit and swap yielded ₹343, ₹686 and ₹572 with zero orders. In a separate cart a ₹600 conversational cap blocked doubling ₹343 chilli paneer. GET /api/cart confirmed one unchanged portion. Hyderabad returned no matching paneer in the hosted search, so use the Bengaluru dosa for the rehearsal.

## Live Gemini check

On 23 December 2026 the Render deployment at a600e8c served a fresh Bengaluru vegetarian test profile with a ₹500 default budget and peanut exclusion. The request was “Order a spicy vegetarian dosa under 300 that arrives within 30 minutes, no peanuts. Show the preview.”

The stream reported planner=model, 4 model calls, 6,397 prompt tokens, 151 completion tokens and 11,232 ms server latency. Client chat time was 12.34 seconds. The agent searched, added and previewed one Mysore Masala Dosa (Regular) from Sweet Corner 85 for ₹272 with a 23-minute ETA. Separate API reads confirmed a ₹272 cart and zero orders. The test stopped before confirmation.

This single smoke test is separate from the earlier 36/40 hosted local run and 2/2 Codespace Gemini sample. No full Gemini success rate is available.

## December 23 benchmark and recovery

The [Gemini-only run](evals/gemini-partial/results.md) stopped on 429 at ID 8. Five of eight attempts passed, with no detected violations and one runtime error. The two-portion cart was present but the preview never arrived. No additional paid calls were made. After the run, automatic recovery was covered with a simulated rate limit. The regression test requires one cart edit, one preview and explicit consent before placement. All 56 tests passed. The [local recheck](evals/local-recheck/results.md) passed 36/40 with zero measured violations, no errors and 5/5 confirmations. A full Gemini-only evaluation is still outstanding.

## December 23 memory and tracking

57 tests passed locally. Added authenticated SSE for the latest order, delivered-order preferences through MCP, and direct handling of common edits in automatic mode. The accelerated integration test observed all five stages, rejected missing and unrelated users, and verified a private suggestion in a fresh chat. Selection and doubling required zero model calls and created no additional order. No paid model benchmark was repeated.

## Voice and language

Responsive sign-in and chat, editable voice drafts, optional spoken replies, and additional Hindi and Hinglish phrases. Browser mocks exercise denied access, missing APIs, late results and speech output. Physical microphone accuracy remains unverified.

## Group orders with host approval

Local checks on 23 December passed all 60 Python tests, voice mocks and the two-account group API check. All 40 official intents ran in local mode. 36 succeeded with zero measured constraint violations, 2.83 average tool calls, 0.13 s median and 0.34 s p95 latency. Confirmation checks passed 5/5. No model charges. Full Gemini results remain unverified after rate limiting. Physical microphone testing remains open.

## Named restaurant searches

The local planner now preserves the dish when the request specifies a restaurant. The API and MCP share the exact venue filter. All 61 Python tests and the local SDK smoke check passed. The unchanged local benchmark scored 36/40 with zero measured violations and 5/5 confirmation checks (median 0.15 s, p95 0.29 s). Cases 5, 6, 15 and 29 remain failures. No paid evaluation was run.

## Supplemental release checks

The initial 14/15 run exposed unsupported cancellation. Explicit commands now use MCP with a verified order ID. All 15 supplemental scenarios and 61 Python tests passed locally. The official local benchmark remains 36/40. Mobile controls received larger tap targets. Pending checks include device speech input and a full model evaluation after rate limiting. No competition submission has been made.

The public MCP check and live simulated cancellation passed on 3b65193. The browser retained an older stylesheet, so the mobile CSS URL now includes its revision.

## Provider recovery and walkthrough rehearsal

Auto mode can present previously returned search results during a provider outage. The user selects an option before any addition. Model-only failures are preserved. The evaluator supports an estimated spending threshold between intents. The first fresh Gemini attempt stopped on a 503 on intent 1 after approximately $0.0011 in reported usage. The new run is independent.

The rehearsal passed 64 unit tests, 15 supplemental scenarios, the catalog checks, SDK client, concurrent checkout, delivery stream, group invites and speech mocks. The separate local run passed 36 of 40 with zero measured violations. Physical microphone input and an in-person rehearsal remain unverified.

## Gemini regression fixes

The model-only run revealed a cuisine change during a follow-up search and a missed empty-cart clarification. The web agent now retains supported explicit cuisine constraints for the current turn and requires a matching result before menu access or addition. Quantity changes with no unique target ask one question. All 67 tests passed. The local benchmark remained 36/40. The model run used the code before these fixes.

For common protein-and-dish names, repeated searches and menu views must retain the requested dish name. Two scripted substitution tests passed. The final local evaluation still passed 36/40 with 5/5 confirmation flows. This parser supports a bounded set of expressions and is not a general semantic guarantee.

The fresh model-only benchmark stopped at 31/40 on HTTP 503. It recorded 20 successes and 4/4 confirmation flows. A separate review found 12 unsuitable numbered offers in four failed cases even though the cart metric was zero. Both Gemini attempts and the post-fix local run are under evals/dec23. Estimated combined Gemini cost was $0.0675. No paid post-fix rerun was made.

## External checkout rehearsal

The expanded SDK test passed locally and on Render, including a changed cart, the ₹2,401 acknowledgement gate, an empty order history before acknowledgement and cancellation. Browser language switching and speech mocks passed. No physical microphone was used.

## 24 December verification

[Local planner results](evals/dec24/local/results.md) on 24 December 2026 at commit 18c000b — 36/40 official tasks passed, 0 measured cart constraint violations, 5/5 confirmation checks, 2.83 mean tool calls, 0.12 s median and 0.36 s p95 latency, $0 model cost. Cases 5, 6, 15 and 29 remain failures. The [offer audit](evals/dec24/local/offers.json) found zero complete numbered offers to inspect, so recommendation accuracy is unmeasured.

The five-case model retest and subsequent model attempt used temporary storage. Their files were unavailable after restart. Neither contributes to published scores. Keep the earlier partial Gemini baseline separate. Public voice language selection was checked, physical microphone and playback still need a device test.

## 24 December browsing checks and partial Gemini run

The [Gemini 2.5 Flash run](evals/dec24/model/results.md) at e227b34 stopped on HTTP 429 at case 5. Four of five attempted tasks passed. The remaining 35 were unrun. There were zero measured cart violations, 2/2 confirmation checks, four mean tool calls, 8.83 s median latency, 12.75 s p95 and $0.0106 estimated cost. The [offer audit](evals/dec24/model/offers.json) flagged none of three complete numbered offers. This sample is too small to estimate general accuracy.

After fixing the local parser, run python -m scripts.browse_smoke http://127.0.0.1:8000 from backend against a disposable local-mode server. Six supplemental cases passed. Four profiles yielded 12 catalogue-checked offers and four matching first selections. Two more cases checked an unavailable dish and an ambiguous query. These checks are separate from the 36/40 official local result.

## 24 December outage regression

Auto mode recovered before a tool call (503) and after a cart change (429). A repeated yes produced one matching order. All six browse cases, 15 ordering scenarios and 70 unit tests passed in Codespaces. Outage injection is local only. The partial real Gemini result remains unchanged.

## 24 December 2026 · Public MCP review

Local and public checks passed for profile persistence, all four evaluation diets, combined search limits and cross-account REST and MCP isolation. CI now runs the identity suite on a seeded server. The local planner reproduced 36/40 with 5/5 confirmation checks and zero measured cart violations. See [remaining gaps and reproduction steps](READINESS.md).

24 December 2026 · MCP Inspector CLI 2.20.0 discovered input and output schemas for all eight required tools on Render. All eight calls succeeded using one fresh evaluation account across separate CLI connections. The simulated ₹343 order was placed, tracked and cancelled. No LLM calls were needed.

## 24 December · Budget follow-up regression

Public group permissions, invite closure and stale-preview checks passed. The voice control tests passed without a physical microphone. A live Hinglish request produced a ₹272 preview. Doubling it exceeded the ₹400 chat limit and left one item. A subsequent yes incorrectly triggered a search. The agent now asks for a quantity or cheaper dish with zero calls and requires a fresh preview. The regression test failed before the fix and passed afterward. 78 Python tests passed. See [evaluation details](READINESS.md) for the 17-intent provider run and CI checks.

## 24 December · Quota recovery and dessert requests

[Gemini evaluation across three batches](evals/dec24/model-26/results.md) recorded 18/26 successes, 4/4 confirmation checks, zero measured cart violations, 3.38 mean tool calls, 7.92 s median and 17.83 s p95 latency. Estimated cost was $0.0496. Three turns were classified local. IDs 1–17 used 6d63e8c and IDs 18–26 used 2f0d302. All three runtime errors count as failures. The provider rate-limited case 26, ending that batch.

[Offer review](evals/dec24/model-26/offers.json) flagged three of nine offers, all on case 20. A broader search returned street food for a dessert request. That failure remains in the report. Two scripted model tests now verify that retries retain the dessert filter and unrelated menu and cart calls fail.

[Follow-up at b7960c3](evals/dec24/model-tail/results.md) covered IDs 35–40. All six passed with zero measured cart violations, five calls on average, 20.6 s median latency, 33.54 s p95 and $0.0168 estimated usage. Three produced previews, two returned no match and one asked a local clarification. The single confirmation check passed. There were no numbered offers to audit.

The temporary report for the earlier continuation disappeared on restart. Observed passes were 27, 28 and 31–34. Pune had no chicken biryani for 29. Case 30 showed Jain suggestions without a cart and failed. These observations are excluded from saved metrics. Case 20 returned no match on retest, consistent with no Mumbai dessert venue. Its original failure stands. The agent now removes duplicate venue, dish and price combinations before numbering choices and saving their IDs. All 81 Python tests passed after this change.

[Auto mode under simulated quota exhaustion](evals/dec24/quota/results.md) scored 36/40 with 5/5 confirmation checks and zero measured cart violations. A local HTTP server returned 429 once and the planner handled all 40 cases locally. No numbered offers were produced. Reproduce from backend with `python -m scripts.outage_smoke --quota-replay /tmp/twiggy-quota`.
