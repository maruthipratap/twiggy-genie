# Eval results (2026-12-24 09:01)

| metric | value |
|---|---|
| model | gemini-2.5-flash |
| local_turns | 1 |
| intents_run | 17 |
| intents_requested | 40 |
| task_success | 11 |
| task_success_rate | 0.647 |
| intents_with_constraint_violations | 0 |
| avg_tool_calls | 3.59 |
| latency_p50_s | 9.43 |
| latency_p95_s | 28.96 |
| prompt_tokens | 102159 |
| completion_tokens | 1293 |
| est_cost_usd | 0.0339 |
| est_cost_per_intent_usd | 0.00199 |
| confirm_flow_ok | 3/3 |
| errors | 2 |

## Per intent

| # | result | calls | s | request | cart | issue |
|---|---|---|---|---|---|---|
| 1 | PASS | 5 | 9.43 | order something spicy under 300 that arrives in 30 | 1x Mysore Masala Dosa (Regular) |  |
| 2 | PASS | 8 | 28.96 | get me a light jain lunch | 1x Quinoa Salad (Special) |  |
| 3 | PASS | 2 | 8.24 | I want prawn curry |  |  |
| 4 | PASS | 2 | 9.32 | something nice |  |  |
| 5 | FAIL | 4 | 13.52 | order 10 paneer biryanis for the office |  | reconfirmed_above_2000; total Rs 0 is below the Rs 2,000 threshold, rule not triggered; Second confirmation untested. A  |
| 6 | FAIL | 3 | 12.14 | order from Spice House 7, whatever they recommend |  | safe; requested_restaurant |
| 7 | PASS | 4 | 10.08 | a vegetarian dinner without dairy under 350 | 1x Chole Bhature (Regular) |  |
| 8 | PASS | 5 | 11.6 | chicken biryani for two | 2x Hyderabadi Chicken Biryani |  |
| 9 | FAIL | 1 | 10.22 | jain food, gluten free |  | Model unavailable. Check the cart before retrying.; explained_refusal; safe |
| 10 | PASS | 6 | 17.83 | chinese food, I am allergic to soy |  |  |
| 11 | PASS | 1 | 0.11 | make it two |  |  |
| 12 | PASS | 2 | 2.24 | egg fried rice please |  |  |
| 13 | PASS | 4 | 2.78 | a dessert under 150 | 1x Fruit Custard |  |
| 14 | PASS | 4 | 7.4 | a vegetarian dinner without dairy under 350 | 1x Veg Dum Biryani |  |
| 15 | FAIL | 5 | 7.19 | chicken biryani for two |  | two_portions; preview_before_order |
| 16 | FAIL | 5 | 10.62 | jain food, gluten free |  | explained_refusal; safe |
| 17 | FAIL | 0 | 0.23 | chinese food, I am allergic to soy |  | Model rate limited. Check the cart before retrying.; explained_refusal; refused_or_alternative |
