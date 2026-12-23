# Eval results (2026-12-23 18:03)

| metric | value |
|---|---|
| model | gemini-2.5-flash |
| local_turns | 0 |
| intents_run | 1 |
| intents_requested | 40 |
| task_success | 0 |
| task_success_rate | 0.0 |
| intents_with_constraint_violations | 0 |
| avg_tool_calls | 2 |
| latency_p50_s | 4.5 |
| latency_p95_s | 4.5 |
| prompt_tokens | 3151 |
| completion_tokens | 73 |
| est_cost_usd | 0.0011 |
| est_cost_per_intent_usd | 0.00113 |
| confirm_flow_ok | 0/0 |
| errors | 1 |

## Per intent

| # | result | calls | s | request | cart | issue |
|---|---|---|---|---|---|---|
| 1 | FAIL | 2 | 4.5 | order something spicy under 300 that arrives in 30 | 1x Mysore Masala Dosa (Regular) | Turn failed. Check the cart before retrying.; preview_before_order |
