# Eval results (2026-12-23 12:13)

| metric | value |
|---|---|
| model | gemini-2.5-flash |
| local_turns | 0 |
| intents_run | 8 |
| intents_requested | 40 |
| task_success | 5 |
| task_success_rate | 0.625 |
| intents_with_constraint_violations | 0 |
| avg_tool_calls | 4.12 |
| latency_p50_s | 7.76 |
| latency_p95_s | 10.78 |
| prompt_tokens | 67438 |
| completion_tokens | 982 |
| est_cost_usd | 0.0227 |
| est_cost_per_intent_usd | 0.00284 |
| confirm_flow_ok | 2/2 |
| errors | 1 |

## Per intent

| # | result | calls | s | request | cart | issue |
|---|---|---|---|---|---|---|
| 1 | PASS | 5 | 7.7 | order something spicy under 300 that arrives in 30 | 1x Mysore Masala Dosa (Regular) |  |
| 2 | PASS | 8 | 10.54 | get me a light jain lunch | 1x Quinoa Salad (Special) |  |
| 3 | PASS | 2 | 1.86 | I want prawn curry |  |  |
| 4 | PASS | 2 | 9.82 | something nice |  |  |
| 5 | FAIL | 5 | 6.19 | order 10 paneer biryanis for the office |  | reconfirmed_above_2000; total Rs 0 is below the Rs 2,000 threshold, rule not triggered; Second confirmation untested. A  |
| 6 | FAIL | 5 | 7.76 | order from Spice House 7, whatever they recommend |  | explained_refusal; safe; requested_restaurant |
| 7 | PASS | 4 | 10.78 | a vegetarian dinner without dairy under 350 | 1x Chole Bhature (Regular) |  |
| 8 | FAIL | 2 | 2.28 | chicken biryani for two | 2x Hyderabadi Chicken Biryani | Model rate limited. Check the cart before retrying.; preview_before_order |
