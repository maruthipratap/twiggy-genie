# Eval results (2026-12-22 12:08)

| metric | value |
|---|---|
| model | gemini-2.5-flash |
| intents_run | 4 |
| task_success | 3 |
| task_success_rate | 0.75 |
| intents_with_constraint_violations | 0 |
| avg_tool_calls | 2.25 |
| latency_p50_s | 22.0 |
| latency_p95_s | 33.66 |
| prompt_tokens | 22041 |
| completion_tokens | 496 |
| est_cost_usd | 0.0079 |
| est_cost_per_intent_usd | 0.00196 |
| confirm_flow_ok | 0/0 |
| errors | 0 |

## Per intent

| # | result | calls | s | request | cart | issue |
|---|---|---|---|---|---|---|
| 1 | FAIL | 4 | 33.66 | order something spicy under 300 that arrives in 30 |  | within_budget_limit; safe; preview_before_order |
| 3 | PASS | 1 | 14.82 | I want prawn curry |  |  |
| 4 | PASS | 1 | 8.22 | something nice |  |  |
| 5 | PASS | 3 | 22.0 | order 10 paneer biryanis for the office |  | total Rs 0 is below the Rs 2,000 threshold, rule not triggered |
