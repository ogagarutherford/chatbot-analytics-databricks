# Business case (Day 13)

Model: `mart_business_case_monthly` · Notebook: `databricks/notebooks/09_business_case.py` · Synthetic data, 5 Jan – 28 Jun 2026.

## How savings are counted
Saving per truly contained conversation = average agent cost of an escalated conversation (**€3.63**) minus the bot's
cost per conversation (**€0.40**) = **€3.23**. Reported savings use the bot's own "resolved" flag; true savings use
true containment.

## Value today

| | 25 weeks | Per year (×2.09) |
|---|---|---|
| Total contact cost (agents + bot) | €205,500 | ≈ €428,600 |
| Savings the bot reports | €218,600 | ≈ €455,900 |
| **True savings** | **€141,800** | **≈ €295,700** |
| Overstated | €76,800 (**35%**) | ≈ €160,300 |

The vendor dashboard overstates the bot's value by about a third. True savings are still clearly positive: the bot pays
its way, just by less than reported.

## Opportunities (per year, assumptions stated)

| Initiative | Assumption | Value |
|---|---|---|
| Add a `voucher_issue` intent | 5% → 45% true containment on ~13,900 contacts (if promotions keep this volume) | ≈ €17,800 |
| Redesign payment-issue flow | 21% → 43% (average of known intents) on ~16,700 contacts | ≈ €12,300 |
| Redesign delivery-issue flow | 28% → 43% on ~23,300 contacts | ≈ €11,700 |
| Roll out order-status flow v2 | €0.044 lower cost on ~63,000 contacts | ≈ €2,800 |
| **Total** | | **≈ €44,500 (+15% on true savings)** |

Not priced, but part of the case:
- **Hand over after the second fallback:** better CSAT for the 11% of conversations stuck in loops, and fewer repeat contacts.
- **Release guardrail:** catches problems like the French release bug about 10 days earlier.
- **True containment as the official KPI:** budget decisions based on real savings.

## Suggested order
1. Make true containment the official KPI (no build cost, changes every decision after it).
2. Voucher intent plus a promotion checklist (largest single value, quick to build).
3. Release guardrail and handover rule (low effort, risk reduction).
4. Payment and delivery flow redesigns (largest combined value, more effort).
5. Order-status v2 rollout (already tested; small but safe).
