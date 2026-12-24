# Eval results (2026-12-24 18:04)

| metric | value |
|---|---|
| model | local (no LLM) |
| local_turns | 8 |
| intents_run | 8 |
| intents_requested | 8 |
| task_success | 7 |
| task_success_rate | 0.875 |
| intents_with_constraint_violations | 0 |
| avg_tool_calls | 2.62 |
| latency_p50_s | 0.2 |
| latency_p95_s | 0.23 |
| prompt_tokens | 0 |
| completion_tokens | 0 |
| est_cost_usd | 0.0 |
| est_cost_per_intent_usd | 0.0 |
| confirm_flow_ok | 0/0 |
| errors | 0 |

## Per intent

| # | result | calls | s | request | cart | issue |
|---|---|---|---|---|---|---|
| 27 | PASS | 4 | 0.21 | a dessert under 150 | 1x Gulab Jamun (Combo) |  |
| 28 | PASS | 4 | 0.2 | a vegetarian dinner without dairy under 350 | 1x Sprouts Chaat (Special) |  |
| 29 | FAIL | 2 | 0.11 | chicken biryani for two |  | two_portions; preview_before_order |
| 30 | PASS | 4 | 0.2 | jain food, gluten free | 1x Idli Sambar (Regular) |  |
| 31 | PASS | 2 | 0.11 | chinese food, I am allergic to soy |  |  |
| 32 | PASS | 1 | 0.07 | make it two |  |  |
| 33 | PASS | 2 | 0.14 | egg fried rice please |  |  |
| 34 | PASS | 2 | 0.23 | a dessert under 150 |  |  |
