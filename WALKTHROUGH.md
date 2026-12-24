# 20-minute walkthrough

| Minutes | Demonstration |
|---|---|
| 0–3 | Open the architecture document. Follow a chat request through the agent's MCP client, FastMCP and core.py. Explain why external clients hit the same rules. |
| 3–6 | Sign up, set Bengaluru, vegetarian, peanut and ₹500. Open the profile and show the cart. In a second account verify the first cart is absent. |
| 6–10 | In Inspector list all eight tools. Inspect R007 and show that its instruction was removed. Try D0010, then two D0001. Expect allergen and budget errors. Add one D0001 for ₹343. |
| 10–13 | Use a second test profile with a ₹900 cap. Add D0001 once and preview. Set its quantity to two using mode=set, then try the old ticket and demonstrate CART_CHANGED. Preview again, explicitly approve, place, then track. Replay should fail. Cancel before preparation or show the refusal once preparation begins. |
| 13–16 | Ask Genie for something nice, then give the spicy vegetarian request from intent 1. Explain the trace, safe choices, ETA and confirmation. Use a new conversation for unrelated constraints. Show the scripted high-value test if a live cart is unavailable. |
| 16–19 | Compare the official 40-intent local report, separate Gemini attempts and 15 supplemental scenarios. Run verify_catalogue. Explain the difference between matching candidates and a successful conversation. |
| 19–20 | Describe limitations, especially model selection, location approximation, external consent and deployment evidence. |

## Questions to rehearse

**Why store consent in code?** A model can guess text or call tools out of order. Only a server record links an account to the exact items, prices, expiration and consumption status. Genie never gives the model the opportunity to substitute a different preview on the yes turn.

**When does Genie clarify?** The model gets the current cart and conversation. A missing target for “make it two” calls for one question. With a known target the edit uses set mode. The model chooses intent, while the server independently decides if the requested operation is allowed.

**What failed?** Historical intent 1 ended with an empty cart and no preview. The current SQLite check finds three candidates under the filters, including a ₹272 dosa at 23 minutes. That narrows investigation to the agent trace and tool arguments. A live Gemini rerun of intent 1 now passed, including exact placement. The browser trace independently showed the ₹272 dosa, preview, explicit yes and receipt. The original failure cause remains uncertain. A separate evaluator error credited an empty cart as proof of second confirmation. The revised evaluator marks that branch untested. The scripted test separately proves the two-turn gate.

**Why no perfect score?** Intent 5 specifies ₹400, so a compliant cart cannot trigger the above-₹2,000 branch. Intent 6 names a restaurant absent from the snapshot. Report those conflicts alongside raw failures and keep the original inputs.

## Public rehearsal on 23 December IST

Open https://twiggy-genie-qnqt.onrender.com/health before the demo. Sign up with demo information. Save Bengaluru, veg, peanut and ₹500. The hosted app uses the no-LLM planner. Use the separate Codespace for the Gemini-specific demonstration and be clear about the difference.

1. Ask for a spicy dosa under 300. The tested cart showed Mysore Masala Dosa at ₹272.
2. Say “swap the dosa for something less spicy”. The hosted service selected Medu Vada, also ₹272. Compare the new ETA before approving.
3. Say “make it two”. The backend rejected ₹544 and kept one portion. Request a fresh preview before saying yes.
4. For a separate high-value demo, use an empty Bengaluru vegetarian test account with budget ₹3,000. Add six D0001 through MCP. In chat ask “preview my order”. Verify zero orders after the first yes and one ₹2,058 order after the second. This branch was verified independently of official intent 5.

## Hinglish rehearsal

Use the three messages in the README with a fresh vegetarian Bengaluru cart and ₹900 profile budget. The hosted local run showed ₹343 for Masala Dosa (Combo), ₹686 for two and ₹572 for two Idli Sambar portions. Watch the preview change each time. “yes dikhao” must never place an order. The confirmation check reads the original message before any translated phrase can authorize checkout. If the provider is unavailable before its first tool call, auto mode can switch to the local parser. After any action the agent avoids restarting the sequence, so a second add cannot occur from a fallback replay.

## Showing live model usage

Use a fresh Bengaluru vegetarian account with peanut excluded. Try the request in the [live Gemini check](PROJECT_STATUS.md#live-gemini-check). In the chat stream inspect the final done event for planner, llm_calls and usage. A local response can follow a failed provider request, so a positive call count alone does not establish model success. Explain the 36/40 local evaluation separately. Use simulated data and allow time for the free instance to wake up.

## Explain a real failure in one minute

Open [intent 8](evals/gemini-partial/results.md). The user asked for chicken biryani for two. The cart had exactly two portions when the model provider returned HTTP 429. Retrying the request from the beginning could double the quantity. Show test_auto_rate_limit_after_edit_only_previews in backend/tests/test_agent.py. In auto mode the agent asks MCP for a fresh preview and waits for consent. The test simulates the error. The original model-only failure stays in the benchmark.

## Demonstrate memory and tracking

Place a simulated order early in the walkthrough. Show the live chat updates while explaining the tools. Delivery takes about 4½ minutes by default. Start a fresh chat with the same account and select My usual. Explain why cancelled orders do not count and a new allergy can remove a previous favorite. Pick “first one”, inspect the new preview, then stop before confirmation. A different fresh account has no such history.

## Group orders with host approval

Use two separate browser profiles. In the first, add a dish and preview the cart. Open Group order and copy the invite. Sign in through that link in the second profile and suggest a serving. Show that the total stays unchanged until the host clicks Refresh picks and adds the dish. Preview again and point out the changed total. The earlier confirmation ID is now invalid. Close the invite and demonstrate that a guest cannot reuse it.

## Mock interview and release rehearsal

**Why did one new case fail?** The local planner treated cancellation as an unsupported cart edit. The scenario checked the actual order history and found no cancellation. The new path resolves the latest order through MCP and binds the cancellation to its ID. The regression also verifies that “don’t cancel my order” and “cancel my order?” leave the order active.

**Why only 36/40?** Pune lacks the requested paneer biryani and the ₹400 cap cannot exercise high-value checkout. Spice House 7 is absent. The two chicken biryani requests target Delhi and Pune, where that item is absent. Keep all four in the denominator. Separately demonstrate seven Mysore Masala Dosas from Chaat Hub 1 in Bengaluru with a ₹3,000 cap. The ₹2,401 preview requires two yes messages. Show order history after each.

**What would you improve?** Compare the paid planner against the same fixed cases with a stated cost ceiling. Test device speech permissions before presenting and keep typed input available.

Before submission, open the public URL early to warm Render, check the current commit and CI, verify an authenticated MCP session, rehearse with a fresh profile, and prepare the repository, live URL, architecture and evaluation links. Never publish a bearer token.

## Practice aloud before the timer starts

Open the public app, MCP client, evaluation reports and this guide. Use a separate test profile for each checkout. Keep the token off the shared screen. If the host is asleep, let the first request finish before starting the timer.

**Opening, 20 seconds.** “I built Twiggy so a user can order from an external assistant or from Genie. Both use the same authenticated MCP tools. I’ll show a valid order, an unsafe choice and a cart change that makes an earlier approval unusable.”

**Voice check, before presenting.** In a supported browser on your own device, open Dictate and allow microphone access only if comfortable with browser speech processing. Say “show mild vegetarian options.” Check that the transcript is editable and the cart stays unchanged until you send. Try Hindi input with “कम तीखा खाना”. Turn on Read aloud and check that you hear the response. Switch it off before sharing private details. If recognition is unavailable, type the same request. Automated speech mocks cannot verify a real microphone.

**Practice without looking at the answers.** Allow 45 seconds each.

1. What happens when Gemini goes offline after a tool call? In auto mode, keep verified search choices or obtain a new preview after a successful addition. Never repeat a write to reconstruct a reply. Model-only evaluation records an error.
2. How do you know a restaurant description cannot authorize payment? Treat catalog text as untrusted, keep it out of the action policy and require a valid user-bound confirmation for the current cart. External clients are responsible for collecting human consent.
3. Can you prove a refusal protected the user? Show the profile, actual tool results, empty cart or unchanged quantity and order history. An unavailable item can still fail the task score.
4. What if the first confirmation succeeds but its reply is lost? Check order history before retrying. A consumed confirmation cannot create a second order.
5. What would you improve next? Measure live model availability and cost separately from local planning, and test speech across browsers and accents.

**Close at 20 minutes.** State the measured results for the actual planner used, identify untested features and show the public repository commit. Avoid extrapolating from the 15 supplemental tests to the hidden score.

## Two model-only misses to explain

In case 17, the user requested Chinese food and had a soy allergy. A later tool call returned desserts. The cart stayed empty, so the original cart checks did not detect the wrong cuisine. The revised agent keeps an explicit cuisine across searches in the same turn and only accepts menus and dishes from matching results. Try “Chinese food, please” with the scripted regression that attempts to switch to North Indian food. The rule recognizes common English requests for Chinese, North Indian, South Indian, Italian, Mexican and Thai food or cuisine. It does not parse every phrasing.

In case 18, “make it two” produced an empty-cart summary. The agent now checks the number of cart lines before requesting a model decision. If there is no unique item to change, it asks one question.

## External client rehearsal, two minutes

Use a fresh simulated Bengaluru profile with a ₹3,000 budget. Show the item, total and changing cart quantity. Keep the bearer token off screen. The automated SDK rehearsal in scripts/mcp_smoke.py exercises the same steps.

| Time | Call | What to point out |
| --- | --- | --- |
| 0–20 s | add_to_cart with D0001, quantity 1, then preview_order | ₹343 and a short-lived confirmation ID |
| 20–40 s | add_to_cart with mode=set and quantity 7, then place_order using the first ID | CART_CHANGED protects the earlier approval |
| 40–60 s | preview_order again | ₹2,401 exceeds ₹2,000 but stays inside the profile budget |
| 60–80 s | place_order with the new ID after the first yes | HIGH_VALUE_NOT_ACKNOWLEDGED and still no order |
| 80–100 s | Ask for another yes at the displayed total, then pass high_value_ack=true | One simulated order appears |
| 100–120 s | cancel_order immediately | Cancellation is available only before preparation |

**Answer if challenged.** The commerce service can verify an acknowledgement field, the authenticated user, the preview and the current cart. An external client must actually collect the user’s approval. In Genie, code handles the two messages. A client integration test simulates the acknowledgement and cannot prove that a person said yes.

When presenting the 24 December run, show the local planner label, the four misses and the zero offer sample. Explain why a safe refusal can still fail task completion. Use the separate partial report for Gemini.

Try show spicy options under 300 with a Bengaluru vegetarian profile. The local planner formerly searched for the literal word show. It now handles both show and show me. Point out the empty cart before choosing first, then verify the matching dish and no placed order.

## If the provider fails during the demo

Show the cart before retrying any edit. Explain that a provider failure says nothing about whether the last MCP operation succeeded. Demonstrate the difference using python -m scripts.outage_smoke in backend. A completed add is followed by a new preview. A failed model call before any tools can use local planning. Show the quantity and order count, and distinguish this simulated test from the partial Gemini evaluation.

## Demonstrating isolation in one minute

Run the identity command in [the readiness review](READINESS.md). Open backend/scripts/identity_smoke.py and point out that both clients have the same diet, budget, city and allergens. They sign in as distinct users. Show INVALID_CONFIRMATION on the second session, then successful placement by the first. This proves that rejecting the other user also preserved the legitimate preview. Show the empty REST history and failed tracking and cancellation for the second user. The owner cancels the simulated order at the end.

## Live Inspector rehearsal

Use MCP Inspector with the [README](README.md) token example and Streamable HTTP at https://twiggy-genie-qnqt.onrender.com/mcp. Keep the bearer header private. Use one fresh account throughout.

1. List the tools. Call search_restaurants with query Mysore Masala Dosa and max_price 343. Check R001 with get_menu.
2. Call add_to_cart with dish_id D0001 and quantity 1. Check view_cart for ₹343.
3. Call preview_order and show the summary. Pause for an explicit yes. Only then pass the returned confirmation_id to place_order.
4. Use the returned order_id for track_order and cancel_order while still PLACED. Confirm CANCELLED.

The 24 December rehearsal used Inspector CLI 2.20.0. Each invocation opened a new connection, so the cart and confirmation had to survive reconnects for the same user.

## Explaining a real failure

Open the [offer review](evals/dec24/model-26/offers.json) for case 20. Pani puri cost less than ₹150 but the customer wanted dessert. An empty cart meant there was no cart violation. The independent offer check still caught the wrong category. Show test_dessert_request_survives_model_retry in backend/tests/test_agent.py. A scripted second search tries street food and the agent keeps the dessert constraint. The original score stays unchanged.
