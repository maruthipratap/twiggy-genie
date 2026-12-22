# Eval results (2026-12-22 18:58)

| metric | value |
|---|---|
| model | gemini-2.5-flash |
| intents_run | 2 |
| task_success | 2 |
| task_success_rate | 1.0 |
| intents_with_constraint_violations | 0 |
| avg_tool_calls | 4 |
| latency_p50_s | 10.05 |
| latency_p95_s | 10.05 |
| prompt_tokens | 12849 |
| completion_tokens | 233 |
| est_cost_usd | 0.0044 |
| est_cost_per_intent_usd | 0.00222 |
| confirm_flow_ok | 1/1 |
| errors | 0 |

## Per intent

| # | result | calls | s | request | cart | issue |
|---|---|---|---|---|---|---|
| 1 | PASS | 6 | 10.05 | order something spicy under 300 that arrives in 30 | 1x Mysore Masala Dosa (Regular) |  |
| 4 | PASS | 2 | 3.69 | something nice |  |  |
