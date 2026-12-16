# KPI dictionary

| KPI | Definition | Grain | Notes |
|---|---|---|---|
| Conversations | Count of bot conversations started | day, market, channel, intent | Includes repeat contacts |
| Reported containment | Conversations with `bot_marked_resolved = true` ÷ conversations | as above | What the vendor dashboard shows |
| True containment | Conversations the bot resolved **and** with no contact from the same customer within 7 days ÷ conversations | as above | Headline KPI |
| Escalation rate | Conversations with `outcome = escalated` ÷ conversations | as above | Split by `escalation_reason` |
| Abandonment rate | `outcome = abandoned` ÷ conversations | as above | Silent failure |
| Fallback rate | `predicted_intent = fallback` ÷ conversations | as above | Early-warning signal for NLU problems |
| Repeat-contact rate (7 days) | Conversations followed by another from the same customer within 7 days ÷ conversations | as above | Inverse of first-contact resolution |
| NLU accuracy | Labelled conversations where predicted intent = human intent ÷ labelled conversations | intent | Also precision and recall per intent |
| CSAT | Mean survey score (1–5); also % scoring 4–5 | as above | Report response rate alongside |
| Average handle time (AHT) | Mean `agent_handle_time_sec` for escalated conversations | market, team | |
| Cost per contact | Bot: €0.40; agent: handle time × hourly cost | market | |
| Net savings | Truly contained conversations × (agent cost per contact − bot cost) | month | Business case |
