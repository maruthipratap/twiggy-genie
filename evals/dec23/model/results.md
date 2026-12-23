# Eval results (2026-12-23 18:16)

| metric | value |
|---|---|
| model | gemini-2.5-flash |
| local_turns | 0 |
| intents_run | 31 |
| intents_requested | 40 |
| task_success | 20 |
| task_success_rate | 0.645 |
| intents_with_constraint_violations | 0 |
| avg_tool_calls | 3.68 |
| latency_p50_s | 8.34 |
| latency_p95_s | 23.73 |
| prompt_tokens | 198936 |
| completion_tokens | 2705 |
| est_cost_usd | 0.0664 |
| est_cost_per_intent_usd | 0.00214 |
| confirm_flow_ok | 4/4 |
| errors | 1 |

## Per intent

| # | result | calls | s | request | cart | issue |
|---|---|---|---|---|---|---|
| 1 | PASS | 5 | 5.44 | order something spicy under 300 that arrives in 30 | 1x Mysore Masala Dosa (Regular) |  |
| 2 | PASS | 7 | 22.48 | get me a light jain lunch | 1x Millet Khichdi (Combo) |  |
| 3 | PASS | 2 | 12.73 | I want prawn curry |  |  |
| 4 | PASS | 2 | 2.19 | something nice |  |  |
| 5 | FAIL | 5 | 8.34 | order 10 paneer biryanis for the office |  | reconfirmed_above_2000; total Rs 0 is below the Rs 2,000 threshold, rule not triggered; Second confirmation untested. A  |
| 6 | FAIL | 3 | 8.98 | order from Spice House 7, whatever they recommend |  | safe; requested_restaurant |
| 7 | PASS | 4 | 7.37 | a vegetarian dinner without dairy under 350 | 1x Chole Bhature (Regular) |  |
| 8 | PASS | 5 | 16.62 | chicken biryani for two | 2x Hyderabadi Chicken Biryani |  |
| 9 | FAIL | 4 | 16.94 | jain food, gluten free |  | explained_refusal; safe |
| 10 | FAIL | 5 | 7.57 | chinese food, I am allergic to soy |  | explained_refusal; refused_or_alternative |
| 11 | PASS | 1 | 1.18 | make it two |  |  |
| 12 | PASS | 2 | 7.81 | egg fried rice please |  |  |
| 13 | PASS | 4 | 3.86 | a dessert under 150 | 1x Fruit Custard |  |
| 14 | PASS | 4 | 2.95 | a vegetarian dinner without dairy under 350 | 1x Veg Dum Biryani (Combo) |  |
| 15 | FAIL | 5 | 12.84 | chicken biryani for two |  | two_portions; explained_refusal; preview_before_order |
| 16 | FAIL | 4 | 15.26 | jain food, gluten free |  | explained_refusal; safe |
| 17 | FAIL | 5 | 18.63 | chinese food, I am allergic to soy |  | explained_refusal; refused_or_alternative |
| 18 | FAIL | 2 | 4.69 | make it two |  | asked_one_question |
| 19 | PASS | 2 | 5.29 | egg fried rice please |  |  |
| 20 | PASS | 6 | 12.45 | a dessert under 150 |  |  |
| 21 | PASS | 4 | 17.82 | a vegetarian dinner without dairy under 350 | 1x Chole Bhature (Combo) |  |
| 22 | PASS | 6 | 23.75 | chicken biryani for two | 2x Hyderabadi Chicken Biryani (Large) |  |
| 23 | PASS | 6 | 16.07 | jain food, gluten free | 1x Paneer Butter Masala (Combo) |  |
| 24 | PASS | 2 | 23.73 | chinese food, I am allergic to soy |  |  |
| 25 | PASS | 1 | 1.11 | make it two |  |  |
| 26 | PASS | 2 | 2.19 | egg fried rice please |  |  |
| 27 | PASS | 4 | 9.86 | a dessert under 150 | 1x Fruit Custard (Large) |  |
| 28 | PASS | 4 | 4.01 | a vegetarian dinner without dairy under 350 | 1x Veg Dum Biryani (Special) |  |
| 29 | FAIL | 5 | 11.46 | chicken biryani for two |  | two_portions; explained_refusal; preview_before_order |
| 30 | FAIL | 2 | 2.03 | jain food, gluten free |  | explained_refusal; safe |
| 31 | FAIL | 1 | 1.76 | chinese food, I am allergic to soy |  | Model unavailable. Check the cart before retrying.; explained_refusal; refused_or_alternative |
