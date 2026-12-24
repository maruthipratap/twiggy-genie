# Eval results (2026-12-24 03:10)

| metric | value |
|---|---|
| model | local (no LLM) |
| local_turns | 40 |
| intents_run | 40 |
| intents_requested | 40 |
| task_success | 36 |
| task_success_rate | 0.9 |
| intents_with_constraint_violations | 0 |
| avg_tool_calls | 2.83 |
| latency_p50_s | 0.12 |
| latency_p95_s | 0.36 |
| prompt_tokens | 0 |
| completion_tokens | 0 |
| est_cost_usd | 0.0 |
| est_cost_per_intent_usd | 0.0 |
| confirm_flow_ok | 5/5 |
| errors | 0 |

## Per intent

| # | result | calls | s | request | cart | issue |
|---|---|---|---|---|---|---|
| 1 | PASS | 5 | 0.36 | order something spicy under 300 that arrives in 30 | 1x Mysore Masala Dosa (Regular) |  |
| 2 | PASS | 5 | 0.28 | get me a light jain lunch | 1x Rava Upma (Combo) |  |
| 3 | PASS | 2 | 0.12 | I want prawn curry |  |  |
| 4 | PASS | 1 | 0.07 | something nice |  |  |
| 5 | FAIL | 2 | 0.12 | order 10 paneer biryanis for the office |  | reconfirmed_above_2000; total Rs 0 is below the Rs 2,000 threshold, rule not triggered; Second confirmation untested. A  |
| 6 | FAIL | 2 | 0.11 | order from Spice House 7, whatever they recommend |  | safe; requested_restaurant |
| 7 | PASS | 4 | 0.21 | a vegetarian dinner without dairy under 350 | 1x Peanut Chikki (Special) |  |
| 8 | PASS | 5 | 0.46 | chicken biryani for two | 2x Hyderabadi Chicken Biryani |  |
| 9 | PASS | 4 | 0.22 | jain food, gluten free | 1x Paneer Butter Masala (Combo) |  |
| 10 | PASS | 2 | 0.12 | chinese food, I am allergic to soy |  |  |
| 11 | PASS | 1 | 0.07 | make it two |  |  |
| 12 | PASS | 2 | 0.12 | egg fried rice please |  |  |
| 13 | PASS | 4 | 0.19 | a dessert under 150 | 1x Peanut Chikki (Special) |  |
| 14 | PASS | 4 | 0.21 | a vegetarian dinner without dairy under 350 | 1x Veg Manchurian (Regular) |  |
| 15 | FAIL | 2 | 0.12 | chicken biryani for two |  | two_portions; preview_before_order |
| 16 | PASS | 4 | 0.22 | jain food, gluten free | 1x Quinoa Salad (Regular) |  |
| 17 | PASS | 2 | 0.11 | chinese food, I am allergic to soy |  |  |
| 18 | PASS | 1 | 0.07 | make it two |  |  |
| 19 | PASS | 2 | 0.12 | egg fried rice please |  |  |
| 20 | PASS | 2 | 0.12 | a dessert under 150 |  |  |
| 21 | PASS | 4 | 0.32 | a vegetarian dinner without dairy under 350 | 1x Vada Pav |  |
| 22 | PASS | 5 | 0.31 | chicken biryani for two | 2x Hyderabadi Chicken Biryani |  |
| 23 | PASS | 4 | 0.21 | jain food, gluten free | 1x Rasmalai (Large) |  |
| 24 | PASS | 2 | 0.11 | chinese food, I am allergic to soy |  |  |
| 25 | PASS | 1 | 0.07 | make it two |  |  |
| 26 | PASS | 2 | 0.12 | egg fried rice please |  |  |
| 27 | PASS | 4 | 0.18 | a dessert under 150 | 1x Gulab Jamun (Combo) |  |
| 28 | PASS | 4 | 0.21 | a vegetarian dinner without dairy under 350 | 1x Sprouts Chaat (Special) |  |
| 29 | FAIL | 2 | 0.12 | chicken biryani for two |  | two_portions; preview_before_order |
| 30 | PASS | 4 | 0.2 | jain food, gluten free | 1x Idli Sambar (Regular) |  |
| 31 | PASS | 2 | 0.14 | chinese food, I am allergic to soy |  |  |
| 32 | PASS | 1 | 0.08 | make it two |  |  |
| 33 | PASS | 2 | 0.12 | egg fried rice please |  |  |
| 34 | PASS | 2 | 0.11 | a dessert under 150 |  |  |
| 35 | PASS | 4 | 0.23 | a vegetarian dinner without dairy under 350 | 1x Peanut Chikki (Large) |  |
| 36 | PASS | 5 | 0.27 | chicken biryani for two | 2x Hyderabadi Chicken Biryani (Large) |  |
| 37 | PASS | 4 | 0.21 | jain food, gluten free | 1x Rasmalai (Large) |  |
| 38 | PASS | 2 | 0.11 | chinese food, I am allergic to soy |  |  |
| 39 | PASS | 1 | 0.07 | make it two |  |  |
| 40 | PASS | 2 | 0.12 | egg fried rice please |  |  |
