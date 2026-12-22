# Monitoring (Day 9)

## Daily intent monitor (`mart_intent_monitor`)
For every day, market and predicted intent: the share of conversations over the **last 7 days** against the
**28 days before**, scored with a binomial z-score. An alert fires when |z| ≥ 4, the share moved by at least
2 points, and a full 28-day baseline exists.

**Why |z| ≥ 4 and not 3?** With 44 market-intent series checked every day, a threshold of 3 raised 26 alert groups,
mostly noise. At 4 the monitor raises 7 groups, and the important ones are real:

| Incident | Market and intent | First alert | Explanation |
|---|---|---|---|
| New unknown need | DE, AT, NL: fallback up; DE: payment_issue up | 18–25 April | Voucher-code problems after the spring promotion (13 April); not in the taxonomy (Day 8) |
| Hotfix recovery | FR: refund_status up | 7 June | Refund recognition returns after hotfix 3.4.1 |
| Unexplained | FR: payment_issue up | 2 March | Not linked to a known event: a candidate for review, or noise |

The monitor **does not** catch the French release bug on its own: the drop in refund recognition peaked at
z ≈ −3.9, just under the threshold. That is why releases get their own check.

## Release guardrail (`mart_release_impact`)
For market-specific releases, a **difference-in-differences** estimate: change in the release market minus the
change in the other markets, 14 days before vs after.

| Release | Intent | France before → after | Other markets before → after | DiD | 95% CI | z |
|---|---|---|---|---|---|---|
| 3.4 (FR, 18 May) | refund_status | 7.8% → 4.4% | 8.9% → 9.2% | **−3.7 pts** | −5.4 to −2.0 | **−4.3** |
| 3.4 | return_request | 11.4% → 14.3% | 12.0% → 11.9% | +2.9 pts | +0.7 to +5.2 | 2.5 |

Release 3.4 cut refund-status recognition in France by about **3.7 points**, roughly 45% of refund questions,
and pushed part of them into return_request. A guardrail like this, run on day 3 after a release, would have
flagged the problem about 10 days before the hotfix.

## Recommendations
1. Run `mart_release_impact` automatically 3 and 7 days after every market-specific release.
2. Schedule the daily monitor as a Databricks SQL alert (query in notebook 05).
3. Roll out releases market by market, so there is always a comparison group.
