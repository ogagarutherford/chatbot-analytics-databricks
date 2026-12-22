# Silver layer (Day 4)

Notebook: `databricks/notebooks/03_silver_transform.py`

## Business rules defined here

| Field | Rule |
|---|---|
| `has_recontact_7d` | The same customer starts another conversation within 7 days of this one ending |
| `is_repeat_contact_7d` | This conversation starts within 7 days of the customer's previous one ending |
| `is_truly_contained` | `outcome = bot_resolved` **and** no recontact within 7 days |
| `is_falsely_marked_resolved` | The bot logged it as resolved, but the customer actually left or was escalated |
| `had_fallback_loop` | The bot replied with its "didn't get that" message at least twice |
| `customer_asked_for_agent` | A customer message mentions an agent, a human, a real person or speaking to someone |
| `agent_cost_eur` | Agent handle time (hours) × the agent's hourly cost |
| `bot_cost_eur` | Assumed €0.40 per conversation |

## Checks (8)
Row counts match bronze, keys stay unique, every conversation has transcript stats, exactly one outcome per row,
no negative durations, escalated conversations have an agent, and true containment only applies to bot-resolved conversations.

## First finding
Across all conversations, the bot reports about **58%** containment, but only about **38%** are truly contained:
roughly a third of what the bot counts as success is not. The gap is widest in April–May (true containment 35–37%), when the voucher problem and the French release bug hit.
