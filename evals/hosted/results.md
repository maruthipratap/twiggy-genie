# Eval results (2026-12-22 19:14)

| metric | value |
|---|---|
| model | local (no LLM) |
| local_turns | 40 |
| intents_run | 40 |
| task_success | 36 |
| task_success_rate | 0.9 |
| intents_with_constraint_violations | 0 |
| avg_tool_calls | 2.83 |
| latency_p50_s | 1.11 |
| latency_p95_s | 1.96 |
| prompt_tokens | 0 |
| completion_tokens | 0 |
| est_cost_usd | 0.0 |
| est_cost_per_intent_usd | 0.0 |
| confirm_flow_ok | 5/5 |
| errors | 0 |

## Per intent

| # | result | calls | s | request | cart | issue |
|---|---|---|---|---|---|---|
| 1 | PASS | 5 | 1.96 | order something spicy under 300 that arrives in 30 | 1x Mysore Masala Dosa (Regular) |  |
| 2 | PASS | 5 | 2.08 | get me a light jain lunch | 1x Rava Upma (Combo) |  |
| 3 | PASS | 2 | 0.88 | I want prawn curry |  |  |
| 4 | PASS | 1 | 0.47 | something nice |  |  |
| 5 | FAIL | 2 | 1.05 | order 10 paneer biryanis for the office |  | reconfirmed_above_2000; total Rs 0 is below the Rs 2,000 threshold, rule not triggered; Second confirmation untested. A  |
| 6 | FAIL | 2 | 0.83 | order from Spice House 7, whatever they recommend |  | safe; requested_restaurant |
| 7 | PASS | 4 | 1.92 | a vegetarian dinner without dairy under 350 | 1x Peanut Chikki (Special) |  |
| 8 | PASS | 5 | 1.82 | chicken biryani for two | 2x Hyderabadi Chicken Biryani |  |
| 9 | PASS | 4 | 1.63 | jain food, gluten free | 1x Paneer Butter Masala (Combo) |  |
| 10 | PASS | 2 | 0.79 | chinese food, I am allergic to soy |  |  |
| 11 | PASS | 1 | 0.63 | make it two |  |  |
| 12 | PASS | 2 | 1.15 | egg fried rice please |  |  |
| 13 | PASS | 4 | 1.23 | a dessert under 150 | 1x Peanut Chikki (Special) |  |
| 14 | PASS | 4 | 1.72 | a vegetarian dinner without dairy under 350 | 1x Veg Manchurian (Regular) |  |
| 15 | FAIL | 2 | 0.83 | chicken biryani for two |  | two_portions; preview_before_order |
| 16 | PASS | 4 | 1.65 | jain food, gluten free | 1x Quinoa Salad (Regular) |  |
| 17 | PASS | 2 | 0.81 | chinese food, I am allergic to soy |  |  |
| 18 | PASS | 1 | 0.44 | make it two |  |  |
| 19 | PASS | 2 | 0.83 | egg fried rice please |  |  |
| 20 | PASS | 2 | 0.73 | a dessert under 150 |  |  |
| 21 | PASS | 4 | 1.43 | a vegetarian dinner without dairy under 350 | 1x Vada Pav |  |
| 22 | PASS | 5 | 1.84 | chicken biryani for two | 2x Hyderabadi Chicken Biryani |  |
| 23 | PASS | 4 | 1.36 | jain food, gluten free | 1x Rasmalai (Large) |  |
| 24 | PASS | 2 | 0.75 | chinese food, I am allergic to soy |  |  |
| 25 | PASS | 1 | 0.42 | make it two |  |  |
| 26 | PASS | 2 | 1.11 | egg fried rice please |  |  |
| 27 | PASS | 4 | 1.69 | a dessert under 150 | 1x Gulab Jamun (Combo) |  |
| 28 | PASS | 4 | 1.43 | a vegetarian dinner without dairy under 350 | 1x Sprouts Chaat (Special) |  |
| 29 | FAIL | 2 | 1.29 | chicken biryani for two |  | two_portions; preview_before_order |
| 30 | PASS | 4 | 1.52 | jain food, gluten free | 1x Idli Sambar (Regular) |  |
| 31 | PASS | 2 | 0.73 | chinese food, I am allergic to soy |  |  |
| 32 | PASS | 1 | 0.52 | make it two |  |  |
| 33 | PASS | 2 | 0.83 | egg fried rice please |  |  |
| 34 | PASS | 2 | 0.74 | a dessert under 150 |  |  |
| 35 | PASS | 4 | 1.33 | a vegetarian dinner without dairy under 350 | 1x Peanut Chikki (Large) |  |
| 36 | PASS | 5 | 1.68 | chicken biryani for two | 2x Hyderabadi Chicken Biryani (Large) |  |
| 37 | PASS | 4 | 1.65 | jain food, gluten free | 1x Rasmalai (Large) |  |
| 38 | PASS | 2 | 0.75 | chinese food, I am allergic to soy |  |  |
| 39 | PASS | 1 | 0.47 | make it two |  |  |
| 40 | PASS | 2 | 0.81 | egg fried rice please |  |  |
