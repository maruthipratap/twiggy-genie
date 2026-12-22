# Twiggy Genie | 23 December 2026 IST

Baseline checked against public main ec1ef79. Submission deadline 27 Dec 23:59 IST.

| Area | What exists on main | Release gap |
|---|---|---|
| M1 | Signup, login, profile, user-scoped cart and orders | No browser profile editor. Verify two identities on production. |
| M2 | Filters, coordinate ETA, cart and time-based status on read | Verify official seed and simulator on Postgres. Address alone uses city centroid. |
| M3 | Eight typed tools, HTTP bearer gate and one-use preview | Smoke uses sample d2/d5. Check official IDs and public HTTPS. |
| M4 | Gemini tool loop, stored conversations, SSE | No web client. A batch can replace a preview and immediately submit it. |
| M5 | Diet, allergens, description filtering, second yes | Budget only warns. Model prose can contradict tool results. |
| M6 | HTTP runner and JSON oracle | Committed 3/4 differs from transcript 4/4. Neither meets 25. Tighten grading before rerun. |

## Priority

1. Enforce budgets and bind consent to the displayed cart. Test official data and isolated identities.
2. Ship the profile/chat page, verify fresh boot and run pytest plus MCP smoke.
3. Grade exact requests, run 40 paid cases after cost notice, inspect failures and publish outcomes.
4. Verify public URL, logs, cold starts, MCP Inspector and walkthrough by 26 Dec. Reserve 27 Dec for fixes. Defer bonuses.

## Local implementation and verification

Changes are local to a snapshot of ec1ef79. No remote branch, deployment or competition submission has been made.

- M1 and M4 now have a same-origin signup, login, profile and streaming chat page. JavaScript syntax passed. Browser behavior needs verification.
- M2 and M5 now enforce cumulative budgets and invalidate changed previews. Checkout uses the stored ID without another model call. SQLite official-data integration passed for user isolation, allergies, budget, checkout, replay and cancellation.
- M3 smoke now uses official IDs and all eight tools. Network execution is pending.
- M6 now checks request suitability, one question, exact lines after confirmation and explicit evidence for refusals. Unverified free-text alternatives and an unexercised high-value branch fail conservatively. Review language judgments manually.
- Direct Python execution of 45 test cases passed on sample fixtures using a local SQLAlchemy install and stdlib assertions. Pytest itself was unavailable. Official data passed 120,000 profile/dish comparisons, 40 profile search checks and eight injection detections. These are distinct from M6.
- CI and a Render blueprint are included but unexecuted. Run CI, deploy with a fresh PostgreSQL database, verify the hosted smoke test and browser walkthrough, then run the paid evaluation and update README.
