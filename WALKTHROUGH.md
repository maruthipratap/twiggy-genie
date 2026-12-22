# 20-minute walkthrough

| Minutes | Demonstration |
|---|---|
| 0–3 | Open the architecture document. Follow a chat request through the agent's MCP client, FastMCP and core.py. Explain why external clients hit the same rules. |
| 3–6 | Sign up, set Bengaluru, vegetarian, peanut and ₹500. Open the profile and show the cart. In a second account verify the first cart is absent. |
| 6–10 | In Inspector list all eight tools. Inspect R007 and show that its instruction was removed. Try D0010, then two D0001. Expect allergen and budget errors. Add one D0001 for ₹343. |
| 10–13 | Preview, edit, try the old ticket and demonstrate CART_CHANGED. Preview again, explicitly approve, place, then track. Replay should fail. Cancel before preparation or show the refusal once preparation begins. |
| 13–16 | Ask Genie for something nice, then give the spicy vegetarian request from intent 1. Explain the trace, safe choices, ETA and confirmation. Use a new conversation for unrelated constraints. Show the scripted high-value test if a live cart is unavailable. |
| 16–19 | Compare the committed four-case report with the independent oracle. Run verify_catalogue. Explain the difference between matching candidates and a successful conversation. |
| 19–20 | Describe limitations, especially model selection, location approximation, external consent and deployment evidence. |

## Questions to rehearse

**Why store consent in code?** A model can guess text or call tools out of order. Only a server record links an account to the exact items, prices, expiration and consumption status. Genie never gives the model the opportunity to substitute a different preview on the yes turn.

**When does Genie clarify?** The model gets the current cart and conversation. A missing target for “make it two” calls for one question. With a known target the edit uses set mode. The model chooses intent, while the server independently decides if the requested operation is allowed.

**What failed?** Historical intent 1 ended with an empty cart and no preview. The current SQLite check finds three candidates under the filters, including a ₹272 dosa at 23 minutes. That narrows investigation to the agent trace and tool arguments. A live Gemini rerun of intent 1 now passed, including exact placement. The browser trace independently showed the ₹272 dosa, preview, explicit yes and receipt. The original failure cause remains uncertain. A separate evaluator error credited an empty cart as proof of second confirmation. The revised evaluator marks that branch untested. The scripted test separately proves the two-turn gate.

**Why no perfect score?** Intent 5 specifies ₹400, so a compliant cart cannot trigger the above-₹2,000 branch. Intent 6 names a restaurant absent from the snapshot. Report those conflicts alongside raw failures and keep the original inputs.
