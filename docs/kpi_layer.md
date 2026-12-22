# KPI layer (Day 7)

| Model | Grain | Purpose |
|---|---|---|
| `mart_kpis_daily` | date × market × channel × predicted intent | Counts and sums only: the building blocks every dashboard aggregates |
| `mart_kpis_weekly` | week × market (+ `ALL`) | Leadership scorecard with the rates |

**Design rule:** store numerators and denominators, compute rates at the level you report.
Averaging daily rates gives the wrong answer when volumes differ between days.

Tests added: grain is unique, the daily table reconciles to `fct_conversations` (conversations, truly contained, cost),
and every rate sits between 0 and 1 with true containment never above reported containment. Total: 67 dbt tests.

## Findings (synthetic data, 5 Jan – 28 Jun 2026)

| Metric | Value |
|---|---|
| Conversations | 117,019 |
| Reported containment | 57.9% |
| **True containment** | **37.6%** |
| Escalation rate | 37.4% |
| Average CSAT | 3.53 / 5 |
| Cost per conversation | ~€1.76 |

1. **The bot overstates its success by about 20 points every week.** Roughly a third of reported containment is not real.
2. **A step change from the week of 13 April:** the fallback rate jumps from about 9–10% to 12–13% and stays there,
   and true containment drops from ~39% to ~35%. Something new appeared that the bot does not understand (investigated on Day 12).
3. **France, 18–31 May:** fallback reaches 15.3% in France against 12.5% elsewhere in the same weeks, and falls back
   after 1 June. This lines up with bot release 3.4 (FR only) and the 3.4.1 hotfix (investigated on Day 9).
4. **By intent:** order status is the bot's strongest area (56% truly contained); fallback conversations are almost never
   solved (6%) and have the lowest CSAT (2.67). Payment and delivery issues are weak spots (21% and 28%).
5. **Channels perform alike** (37–38% true containment), so channel is not the lever; intent coverage and recognition are.
