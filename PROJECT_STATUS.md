# Twiggy Genie | 23 December 2026 IST

Deadline 27 December 23:59 IST. Baseline ec1ef79. Main includes the authenticated chat and benchmark. The swap update adds an atomic replacement operation.

| Area | Verified in the Codespace | Remaining |
|---|---|---|
| M1 | Browser signup, sign-out, login, diet and allergen preferences. All four eval profiles and isolation on SQLite and PostgreSQL 16 | Repeat against public HTTPS. Add token revocation before wider use. |
| M2 | Verified 120 restaurant and 3,000 dish IDs. Browser order reached DELIVERED. Cancellation exercised separately | Address text uses city centroid unless coordinates supplied. |
| M3 | Python MCP SDK exercised all eight tools, schemas, auth, rejection, preview, placement and replay on both engines | Repeat on public HTTPS and in Inspector. |
| M4 | Gemini previewed a ₹272 dosa at 23 min. Browser yes placed exactly one simulated order. Tracking worked. | More free-form edits and Hinglish coverage. Local planner has limited vocabulary. |
| M5 | 49 pytest cases passed overall. Eight flagged descriptions, 120,000 dish/profile checks. Two simultaneous ₹2,058 checkouts produced one 201 and one 409 on both engines. | External clients are responsible for collecting human consent. |
| M6 | 36/40 local via real chat and MCP. No recorded violations, 5/5 confirmation flows. Separate Gemini diagnostic 2/2 | HTTP 429 interrupted full Gemini attempt. Do not combine the reports. |

## Release priorities

1. Deploy a persistent database and a hosted service. Keep billing limits on model usage. Validate HTTPS /health, browser and MCP smoke including cold start.
2. Update README with the verified public URL. Check CI, review the four local failures and rehearse WALKTHROUGH.md. Rerun the model-only benchmark when quota permits.
3. Freeze changes by 26 December and reserve the final day for submission issues. No submission yet.
