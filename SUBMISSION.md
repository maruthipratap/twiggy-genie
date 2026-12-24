# Twiggy Genie | AI Engineer | Round 2

[Public repository](https://github.com/maruthipratap/twiggy-genie) · [Live application](https://twiggy-genie-qnqt.onrender.com) · [Streamable HTTP MCP](https://twiggy-genie-qnqt.onrender.com/mcp)

## Three lines for the submission form

```text
Twiggy Genie lets people order food through web chat or an MCP assistant using the same authenticated tools.
It checks diet, allergies and budget, previews the cart and requires an extra confirmation above ₹2,000.
Users can change quantities, track simulated deliveries live and keep ordering during model outages.
```

## Demo and evidence

Follow the [walkthrough](WALKTHROUGH.md) with the [architecture](ARCHITECTURE.md) and [public test record](READINESS.md) open. Claude and ChatGPT/Codex assisted development, testing and documentation.

- M1 and M2. Create two profiles, compare their carts and demonstrate a filtered search. Show the ETA calculation and delivery events in the public test record.
- M3. Follow the [token and Inspector instructions](README.md). Preview with one token, show rejection with the second and return to the owner to place and track. Keep bearer tokens off screen.
- M4 and M5. Ask for a vegetarian dish under ₹500, then say “make it two”. Check the revised total before saying “yes”. Explain how changing the cart invalidates a preview. Show the high-value test separately because case 5 never reached the threshold.
- M6. Compare the [26-case model-enabled run](evals/dec24/model-26/results.md) with the [simulated outage](evals/dec24/final/results.md). The former scored 18/26. The latter scored 36/40 with zero measured cart violations. Cases 5, 6, 15 and 29 failed. Cart checks cannot establish offer accuracy. The fallback run contained no numbered offers to audit.

## Cases 27–34

The historical model-enabled observation was 6/8 with misses on 29 and 30. Its raw report was lost. No timings or costs are attributed to it. The [new subset](evals/dec24/final/cases-27-34/results.md) scored 7/8 on the local planner with a simulated 429 on 7a861a8. Case 29 failed to produce the requested two portions and preview. These eight rows are already counted in the 40.

From backend with dependencies installed, reproduce the fallback and inspect the eight rows. Timings vary.

    python -m scripts.outage_smoke --quota-replay /tmp/twiggy-replay
    sed -n "/^| 27 |/,/^| 34 |/p" /tmp/twiggy-replay/results.md

## Final checks

81 Python tests and mocked voice controls passed. On a microphone-equipped browser, allow access, dictate “a dessert under 150”, verify the transcript and spoken response, then deny permission and confirm typing still works. Physical audio remains unverified.

The [public rules](https://acciojob.com/aiopen/rules) list 26 December 2026 at 23:59 IST. Check the participant-only brief and form before submitting. Keep the service available through 31 January 2027.
