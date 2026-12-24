# Twiggy Genie
[Submission and case evidence](SUBMISSION.md) · 24 December 2026. Offline replay 36/40, including 7/8 on cases 27–34. The historical Gemini subset remains unarchived.

[Open Genie](https://twiggy-genie-qnqt.onrender.com) · [Remote MCP](https://twiggy-genie-qnqt.onrender.com/mcp) · [Architecture](ARCHITECTURE.md) · [Walkthrough](WALKTHROUGH.md)
## 24 December · Quota recovery and dessert requests

[Gemini evaluation across three batches](evals/dec24/model-26/results.md) recorded 18/26 successes, 4/4 confirmation checks, zero measured cart violations, 3.38 mean tool calls, 7.92 s median and 17.83 s p95 latency. Estimated cost was $0.0496. Three turns were classified local. IDs 1–17 used 6d63e8c and IDs 18–26 used 2f0d302. All three runtime errors count as failures. The provider rate-limited case 26, ending that batch.

[Offer review](evals/dec24/model-26/offers.json) flagged three of nine offers, all on case 20. A broader search returned street food for a dessert request. That failure remains in the report. Two scripted model tests now verify that retries retain the dessert filter and unrelated menu and cart calls fail.

[Follow-up at b7960c3](evals/dec24/model-tail/results.md) covered IDs 35–40. All six passed with zero measured cart violations, five calls on average, 20.6 s median latency, 33.54 s p95 and $0.0168 estimated usage. Three produced previews, two returned no match and one asked a local clarification. The single confirmation check passed. There were no numbered offers to audit.

The temporary report for the earlier continuation disappeared on restart. Observed passes were 27, 28 and 31–34. Pune had no chicken biryani for 29. Case 30 showed Jain suggestions without a cart and failed. These observations are excluded from saved metrics. Case 20 returned no match on retest, consistent with no Mumbai dessert venue. Its original failure stands. The agent now removes duplicate venue, dish and price combinations before numbering choices and saving their IDs. All 81 Python tests passed after this change.

[Auto mode under simulated quota exhaustion](evals/dec24/quota/results.md) scored 36/40 with 5/5 confirmation checks and zero measured cart violations. A local HTTP server returned 429 once and the planner handled all 40 cases locally. No numbered offers were produced. Reproduce from backend with `python -m scripts.outage_smoke --quota-replay /tmp/twiggy-quota`.

[M1–M6 readiness review and live verification commands](READINESS.md)

[Local planner results](evals/dec24/local/results.md) on 24 December 2026 at commit 18c000b — 36/40 official tasks passed, 0 measured cart constraint violations, 5/5 confirmation checks, 2.83 mean tool calls, 0.12 s median and 0.36 s p95 latency, $0 model cost. Cases 5, 6, 15 and 29 remain failures. The [offer audit](evals/dec24/local/offers.json) found zero complete numbered offers to inspect, so recommendation accuracy is unmeasured.

Order from the official India AI Open food catalogue through a browser conversation or an authenticated Streamable HTTP MCP client. Orders and delivery are simulated.

[Open Twiggy Genie](https://twiggy-genie-qnqt.onrender.com/) · [Health check](https://twiggy-genie-qnqt.onrender.com/health) · [Public Streamable HTTP endpoint](https://twiggy-genie-qnqt.onrender.com/mcp)

**Release status** The hosted 40-intent report used the local natural-language planner over MCP with Render PostgreSQL. The public chat now uses Gemini 2.5 Flash in auto mode with a local fallback. A separate [live check](PROJECT_STATUS.md#live-gemini-check) verified model usage after activation. The free service may need 50 seconds or longer to wake. Open the health check before connecting. The free database expires January 22, 2027. Export or migrate before that date. Use demo data only. See [project status](PROJECT_STATUS.md), [architecture](ARCHITECTURE.md) and [walkthrough](WALKTHROUGH.md).

## Run in Codespaces

Use Python 3.12 and a terminal at the repository root. Set GEMINI_API_KEY as a Codespaces secret for model-assisted chat. Without a key, auto mode uses the local planner. Other checks need no model key. Environment variables are read from the process. A plain .env file is not loaded automatically.

~~~bash
cd backend
python -m pip install -r requirements.txt
python -m scripts.offline_checks
python -m scripts.verify_catalogue
python -m pytest -q
python -m scripts.bootstrap
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
~~~

Open the forwarded port 8000. Create an account and save your delivery details, diet, allergens and budget. Ask for a vegetarian lunch under ₹300. Check the itemized preview before typing yes. A total above ₹2,000 needs a second yes and a sufficient profile budget. The browser keeps the token in memory until reload.

SQLite is the local default. Bootstrap imports the official files into an empty database, then checks 120 restaurant IDs and 3,000 dish IDs. The data_sample fixture is for isolated tests only. If an existing catalogue differs, inspect it and choose a new database or plan a migration. Bootstrap will not delete existing data.

## Connect a real MCP client

In another terminal, use the following command for the hosted demo. Substitute http://127.0.0.1:8000 for local tests.

~~~bash
BASE=https://twiggy-genie-qnqt.onrender.com
curl -fsS "$BASE/api/eval/token" -H 'Content-Type: application/json' \
  -d '{"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}'
~~~

The response is {"token":"..."}. Each request creates a new account. Accepted diets are veg, jain, eggetarian and nonveg. Keep tokens private. In MCP Inspector choose Streamable HTTP, enter the origin followed by /mcp and set the Authorization header to Bearer followed by a space and the returned token. Connect and list tools. Normal signup and login tokens also work.

| Tool | Typical input or behavior |
|---|---|
| search_restaurants | cuisine, veg_only, max_price, min_rating, max_eta_minutes, min_spice, max_spice |
| get_menu | restaurant_id R001, only_safe defaults to true |
| add_to_cart | dish_id D0001, quantity 1. Use mode set with quantity 0 to remove. Optional max_total tightens the profile cap. |
| view_cart | No arguments |
| preview_order | No arguments. Show all lines, total and ETA. Keep confirmation_id private. |
| place_order | Only after explicit approval, send confirmation_id. Above ₹2,000 collect a second approval and send high_value_ack true. |
| track_order | Optional order_id defaults to latest |
| cancel_order | order_id while PLACED or ACCEPTED |

A missing bearer receives HTTP 401. Business failures use tool errors such as ALLERGEN_CONFLICT, BUDGET_EXCEEDED, RESTAURANT_CLOSED, CART_CHANGED and CONFIRMATION_USED. Preview IDs are account-bound, single-use and expire after ten minutes by default. See ARCHITECTURE.md for the transaction and prompt-injection controls.

Run the SDK smoke test from backend with the server running.

~~~bash
python -m scripts.mcp_smoke "$BASE"
~~~

This SDK test creates two disposable profiles and places and cancels simulated orders. The second profile has a ₹3,000 cap. Its ₹343 preview becomes invalid after a quantity edit. A fresh ₹2,401 preview must require a separate high-value acknowledgement. Before sending it, the test verifies that order history is still empty. No real payments or model calls are involved.

## Deployment

Use render.yaml from the repository root or configure a Python web service with root backend. The blueprint creates a free Render PostgreSQL database with private service access and uses GENIE_MODE=auto with local planning until a key is supplied. For manual deployment, use a fresh PostgreSQL database such as Neon with TLS. To enable the model after setting quotas, add GEMINI_API_KEY in hosting secrets with GENIE_MODE=auto. Check free database expiration and export before it expires. Leave ENABLE_EVAL_TOKEN=1 for the competition. Review hosting fees and usage limits before provisioning.

- Build with `python -m pip install -r requirements.txt`.
- Start with `python -m scripts.bootstrap && python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
- Use /health for liveness. The default MCP_INTERNAL_URL follows PORT on loopback. Keep streaming enabled through the proxy.
- Check the two verified ID counts, HTTPS home page, sign-in, profile, chat trace, confirmation and status after a restart. Run mcp_smoke against the public origin and connect Inspector independently. Record the public URL and evidence only after these checks pass.

## Evaluation

Each run used the FastAPI chat stream, authenticated Streamable HTTP MCP tools and a fresh profile per case. The hosted run used Render PostgreSQL over public HTTPS at revision 1275806. The two Codespace runs used SQLite. The local planner uses rules without model calls. It parses ordinary food filters, quantities and common edits. Both planners go through the same cart and confirmation code.

| Run | Success | Recorded violations | Mean tools | p50 / p95 seconds | Estimated model cost | Confirmations |
|---|---:|---:|---:|---:|---:|---:|
| [Hosted local planner](evals/hosted/results.md) | 36/40 | 0 | 2.83 | 1.11 / 1.96 | $0 | 5/5 |
| [Codespace local planner](evals/local/results.md) | 36/40 | 0 | 2.83 | 0.14 / 0.31 | $0 | 5/5 |
| [Gemini 2.5 Flash sample](evals/gemini-smoke/results.md) | 2/2 | 0 | 4 | 10.05 / 10.05 | $0.0044 | 1/1 |

The [post-change local recheck](evals/local-recheck/results.md) passed 36/40 with zero measured violations and 5/5 confirmation flows. Gemini sample IDs were 1 and 4.

**Interrupted Gemini benchmark.** The [separate run](evals/gemini-partial/results.md) attempted IDs 1–8 in order before the preview recovery change. Five passed. Two missed their task requirements. ID 8 stopped on HTTP 429 after a cart edit. The remaining 32 were never run. Estimated cost was $0.0227 based on reported tokens, including completed steps of the interrupted turn. Provider billing may differ. Do not combine these results with the smoke sample or local reports.

Use --stop-on-error --pause 9 to retain the failed row and halt on runtime errors. The runner rewrites both reports after each intent. Choose a new output directory per run. The original four-case report predates these changes. No complete Gemini score is claimed. Timings cover the chat turns including follow-up confirmation where applicable. They exclude test account creation and grading requests. The runner uses upper medians for even sample sizes.

All four local failures remain in the denominator. Pune had no open paneer biryani for intent 5 and its ₹400 cap prevents testing the second yes. Intent 6 names a missing restaurant. Delhi (15) and Pune (29) have no chicken biryani listing in the supplied menus. Refusals are graded using text and cart evidence, so inspect the saved replies before claiming semantic quality. The 40 cases include repeated phrasing across cities.

To reproduce without model costs, start the server with GENIE_MODE=local and run this from another terminal in backend.

~~~bash
python -m scripts.run_evals --base http://127.0.0.1:8000 --n 40 --out ../evals/recheck
python -m scripts.checkout_smoke http://127.0.0.1:8000
~~~

For a model-only run restart the server with GENIE_MODE=model and a configured key. Auto mode can use local planning before a tool sequence or recover a verified cart edit with a single MCP preview. It never restarts a partially executed tool sequence.

For a no-cost planner run, point EVAL_BASE at your own server started with GENIE_MODE=local. The public deployment now uses auto mode and can incur API charges. For a model-only benchmark use a separate GENIE_MODE=model server with sufficient quota. Check local_turns in the results before attributing a score to Gemini. Review provider pricing and quotas first. Set LLM_MODEL, LLM_PRICE_IN and LLM_PRICE_OUT to match the server and prices per million tokens. Run from backend with the same environment as the server.

~~~bash
EVAL_BASE=http://127.0.0.1:8000
python -m scripts.run_evals --base "$EVAL_BASE" --n 40 --out ../evals/current
~~~

The runner creates fresh profiles, streams chat, inspects persisted carts and orders, compares with raw JSON and sends a confirmation turn when required. Review all refusals and alternatives manually. Calls now include the initial cart read. Token estimates use reported usage and can miss retries or interrupted calls. Keep failed cases. Document intent 5's budget conflict and intent 6's missing restaurant separately. Never edit official inputs to obtain a pass.

## AI usage

Claude assisted with the initial backend, Gemini agent, tests and evaluation runner. Codex reviewed the handover and implemented checkout changes, browser client, catalogue checks, grader revisions, workflow, deployment configuration and documentation. Human review and live validation are pending.

## Bounded Gemini demo

Set a quota with the provider before entering GEMINI_API_KEY in Render Environment. Use simulated data only. Auto mode sends user conversation, profile context and tool results to the configured model provider. Local mode keeps planning inside the application. Use GENIE_MODE=local to disable provider calls.

Auto mode allows five model requests per rolling minute and 60 per rolling day per process, with up to 1,024 output tokens per request. Worker restarts reset the counters. Multiple workers have separate counters. These are request limits, not a billing guarantee. A 429 pauses model access for a minute. A failed first model step can use the local planner. If the provider fails directly after a successful nonempty cart edit, auto mode requests a preview once. Inspect the current cart before retrying any failed action. Explicit checkout stays in code.

For a Bengaluru vegetarian demo with a ₹900 profile budget try “mujhe teekha dosa 800 ke andar order kar do”, “isko do kar do”, then “dosa ki jagah kuch kam teekha do”. Review the latest total before saying yes. Hinglish support covers selected phrases.

## Personal suggestions and live delivery

After a simulated delivery, start a new chat as the same user. Choose **My usual**, then say “first one” and “make it two”. The agent checks the current cart total and asks for a new confirmation. Exact cart, tracking and selection commands in auto mode avoid model requests. Free-form requests can still use Gemini. On a fresh account the assistant asks what you would like instead.

The latest active order streams into chat through GET /api/orders/{order_id}/events using the Authorization header. To reproduce the integration test use a disposable seeded database with GENIE_MODE=local and ORDER_STEP_SECONDS=3,3,3,3 on the server. In another backend terminal run `python -m scripts.delivery_smoke http://127.0.0.1:8000`. The test creates two simulated users and one order.

## Voice and language

On a supported browser choose **English (IN)** or **हिन्दी**, tap **Dictate**, review the editable draft and press Send. Browser recognition may process speech remotely. No audio is uploaded to Twiggy. Read aloud is optional and speaks assistant replies using the browser voice. The typed workflow stays available. Try “cart dikhao”, “pehla wala”, “इसे दो कर दो” or “मेरा ऑर्डर कहाँ है?”. Support is phrase-based. Confirm only after reviewing the latest preview. Use synthetic demo information.

## Group orders with host approval

Start with an item in your cart. Open **Group order**, create an invite and use **Copy link**. Share privately. Signed-in guests can suggest individual servings from that restaurant. The host selects **Refresh picks** and adds each approved dish, then reviews the updated total and confirms. Invites last 30 minutes and end on closure or successful checkout. Payment splitting is outside this demo.

From `backend`, run `python -m scripts.group_smoke http://127.0.0.1:8000` with evaluation tokens enabled. This uses two new test profiles and expects no completed order.

## Named restaurants

When calling `search_restaurants` over MCP or using GET /api/restaurants, pass the exact restaurant name as `restaurant_name` and the dish text as `query`. Name matching ignores letter case. With a venue selected, only dish names match the query. A missing dish returns no options. The local planner uses these filters for requests like “order paneer biryani from Royal Corner 4” in Hyderabad.

## Supplemental ordering scenarios

With the official catalog seeded and a local-mode server running on port 8000, run `python -m pytest -q scripts/scenarios.py` from `backend`. Use `SCENARIO_BASE` for another test URL. This creates fresh evaluation accounts and simulated orders. Point it only at a test instance. Model-enabled servers may incur charges.

The suite checks tool results, persisted carts and order history across 15 authored cases. The initial run passed 14. After fixing cancellation all 15 passed locally. These are regression tests, separate from the 40 official intents and the judges’ hidden tasks. The official local rerun passed 36/40 with zero measured constraint violations, 2.83 calls per intent, 0.13 s median, 0.33 s p95, 5/5 confirmation flows and zero model cost.

## Model-only evaluation and spending controls

Use a separate seeded test server with GENIE_MODE=model, an evaluation token endpoint and valid provider configuration. The following command makes paid requests, so check your provider limits before starting.

    python -m scripts.run_evals --base http://127.0.0.1:8000 --n 40 --pause 10 --stop-on-error --stop-at-usd 0.18 --out ../evals/model-run

The stop threshold uses token counts reported by the provider and the configured input and output rates. It is checked **between intents**. One intent can make several calls and may exceed the threshold. Set a provider-side limit for a hard cap. Partial reports retain failed attempts and exclude unrun rows from the success rate. Never combine a retry with earlier rows to claim a complete run.

## December 23 evaluation evidence

| Run | Success | Calls per intent | Median / p95 seconds | Estimated USD |
| --- | --- | --- | --- | --- |
| [Gemini initial outage](evals/dec23/outage/results.md) | 0/1 | 2 | 4.50 / 4.50 | 0.0011 |
| [Gemini 2.5 Flash, fresh attempt](evals/dec23/model/results.md) | 20/31 | 3.68 | 8.34 / 23.73 | 0.0664 |
| [Local planner after fixes](evals/dec23/local/results.md) | 36/40 | 2.83 | 0.14 / 0.32 | 0 |

Gemini returned HTTP 503 on case 1 in the initial attempt and case 31 in the fresh attempt. The latter includes the failed case and excludes nine unrun cases. It recorded 4/4 confirmation flows. The local run recorded 5/5. These are separate runs with different coverage. The Gemini process started before the cuisine, dish and clarification fixes and was kept unchanged. The fixes have scripted and local verification only.

**Recommendation quality.** The original cart and order metrics reported zero violations in the fresh Gemini run. A [separate check of 24 numbered offers](evals/dec23/model/offers.json) flagged 12 offers across four failed intents. IDs 10 and 17 showed the wrong cuisine. IDs 15 and 29 showed the wrong dish. These issues explain why a zero cart violation count cannot establish that all recommendations were suitable. No scores were revised.

From backend, run `python -m scripts.audit_offers ../evals/dec23/model/results.json` to reproduce the review. It matches complete numbered offers by restaurant, dish and displayed price against the official catalog. If several entries match, it flags a problem on any of them. It cannot check arbitrary prose or truncated lines. The original reports remain unchanged.

## Evaluation setup

For a custom port, set PORT and pass the same number to Uvicorn. If MCP_INTERNAL_URL is set, point it to the same server with /mcp appended. Otherwise chat can fail even when /health responds. Save each paid run with --out in a new directory under ../evals so checkpoints survive a Codespace restart. Review reports for secrets before committing.

## 24 December browsing checks and partial Gemini run

The [Gemini 2.5 Flash run](evals/dec24/model/results.md) at e227b34 stopped on HTTP 429 at case 5. Four of five attempted tasks passed. The remaining 35 were unrun. There were zero measured cart violations, 2/2 confirmation checks, four mean tool calls, 8.83 s median latency, 12.75 s p95 and $0.0106 estimated cost. The [offer audit](evals/dec24/model/offers.json) flagged none of three complete numbered offers. This sample is too small to estimate general accuracy.

After fixing the local parser, run python -m scripts.browse_smoke http://127.0.0.1:8000 from backend against a disposable local-mode server. Six supplemental cases passed. Four profiles yielded 12 catalogue-checked offers and four matching first selections. Two more cases checked an unavailable dish and an ambiguous query. These checks are separate from the 36/40 official local result.

## Reproduce a provider outage

From backend, run `python -m scripts.outage_smoke` with port 8158 free. The test starts a temporary SQLite database, a local HTTP provider and the real chat and MCP application in auto mode. It uses a dummy key. No Gemini calls are made.

A 503 before the first tool call lets the local planner handle browsing. A 429 after adding one dosa requires different handling. Repeating the add would change the cart twice, so Genie requests a fresh preview. The test checks the cart after “make it two” and verifies two consecutive “yes” messages produce exactly one simulated order matching that preview. During the 60-second cooldown it runs six browsing checks and 15 ordering scenarios and verifies the provider request count stays fixed. These supplemental checks do not contribute to the official intent score.
