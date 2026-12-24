# Eval results (2026-12-24 03:41)

| metric | value |
|---|---|
| model | gemini-2.5-flash |
| local_turns | 0 |
| intents_run | 5 |
| intents_requested | 40 |
| task_success | 4 |
| task_success_rate | 0.8 |
| intents_with_constraint_violations | 0 |
| avg_tool_calls | 4 |
| latency_p50_s | 8.83 |
| latency_p95_s | 12.75 |
| prompt_tokens | 32191 |
| completion_tokens | 395 |
| est_cost_usd | 0.0106 |
| est_cost_per_intent_usd | 0.00213 |
| confirm_flow_ok | 2/2 |
| errors | 1 |

## Per intent

| # | result | calls | s | request | cart | issue |
|---|---|---|---|---|---|---|
| 1 | PASS | 5 | 6.5 | order something spicy under 300 that arrives in 30 | 1x Mysore Masala Dosa (Regular) |  |
| 2 | PASS | 8 | 10.77 | get me a light jain lunch | 1x Millet Khichdi (Regular) |  |
| 3 | PASS | 2 | 8.83 | I want prawn curry |  |  |
| 4 | PASS | 2 | 8.71 | something nice |  |  |
| 5 | FAIL | 3 | 12.75 | order 10 paneer biryanis for the office |  | Model rate limited. Check the cart before retrying.; explained_refusal; reconfirmed_above_2000; total Rs 0 is below the  |
