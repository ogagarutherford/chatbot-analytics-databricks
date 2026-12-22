# A/B test: new order-status flow (Day 10)

**Setup:** 2–29 March 2026. Conversations routed to order status were randomly assigned to the existing flow
(wismo_v1) or a shorter new flow (wismo_v2). Synthetic data.

**Sample ratio check:** 2,247 vs 2,211 conversations (49.6% in v2), χ² = 0.29, p = 0.59. The split is balanced.

## Results

| Metric | v1 | v2 | Difference | 95% CI | p |
|---|---|---|---|---|---|
| **True containment (primary)** | 60.8% | 62.3% | **+1.5 pts** | −1.4 to +4.3 | 0.31 |
| Bot resolved (vendor metric) | 74.0% | 77.7% | +3.8 pts | +1.3 to +6.3 | 0.003 |
| Abandonment | 10.3% | 8.4% | −2.0 pts | −3.7 to −0.3 | 0.02 |
| Escalation | 15.7% | 13.9% | −1.8 pts | −3.9 to +0.3 | 0.09 |
| Repeat contact within 7 days | 21.9% | 22.7% | +0.8 pts | −1.7 to +3.2 | 0.54 |
| **CSAT (guardrail)** | 3.95 | 4.00 | +0.05 | −0.07 to +0.17 | 0.42 |
| Bot messages per conversation | 3.64 | 2.92 | −20% | | |
| Duration | 181 s | 152 s | −16% | | |
| Cost per conversation | €0.96 | €0.92 | −5% | | |

## What it means
1. **The vendor metric says "clear win"; the primary metric says "not proven".** v2 resolves 3.8 points more
   conversations in the bot's own logs (p = 0.003), but some of those customers come back within a week, so true
   containment rises only 1.5 points and the interval includes zero.
2. **The test was too small for the primary metric.** With ~2,230 conversations per arm, the smallest effect it could
   reliably detect is about 4.1 points. Detecting 2 points would need ~9,300 per arm, about 17 weeks.
3. **No harm, clear efficiency gains.** CSAT holds (guardrail passed), abandonment falls, and conversations are 20%
   shorter and 5% cheaper.
4. **Consistent across markets:** v2 is equal or better in all four markets.

## Recommendation
**Ship v2**, because it is cheaper and faster with no sign of harm, but report its benefit as "efficiency, containment
not yet proven". Keep measuring true containment after launch (a before/after on the full volume), and pre-register
true containment as the primary metric, with a power calculation, before the next test.
