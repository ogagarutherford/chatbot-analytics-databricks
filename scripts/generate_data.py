"""
Synthetic customer-service chatbot dataset: "Parla", the support assistant of a fictional
European online home-goods retailer selling in DE, AT, NL and FR.
Period: 2026-01-05 to 2026-06-28 (25 weeks). All data is SYNTHETIC (seed 11).
Assumptions: docs/data_assumptions.md

What the data is built to show (the true effects are NOT stored in any table):
1. "Reported containment" is inflated: the bot marks many conversations as resolved when the
   customer simply left. Recontacts within 7 days reveal the true containment rate.
2. A bot release (v3.4, FR only, 2026-05-18) broke refund-status recognition: those messages fall
   into fallback and escalate. A hotfix (v3.4.1) on 2026-06-01 repairs it.
3. An A/B test (2026-03-02 to 2026-03-29) compares two flows for order-status questions.
4. A new intent appears with a spring promotion (from 2026-04-13): voucher codes not working.
   It is NOT in the bot's intent taxonomy, so it hides inside fallback and payment_issue.
5. NLU accuracy differs by intent; a human-labelled sample (intent_labels) lets you measure it.

Usage:  python scripts/generate_data.py      -> Parquet files in data/raw/
"""
from pathlib import Path
import numpy as np
import pandas as pd

rng = np.random.default_rng(11)
OUT = Path(__file__).resolve().parents[1] / "data" / "raw"
OUT.mkdir(parents=True, exist_ok=True)

START, END = pd.Timestamp("2026-01-05"), pd.Timestamp("2026-06-28")
DAYS = pd.date_range(START, END, freq="D")
AB_START, AB_END = pd.Timestamp("2026-03-02"), pd.Timestamp("2026-03-29")
BUG_START, BUG_END = pd.Timestamp("2026-05-18"), pd.Timestamp("2026-06-01")   # bug live until hotfix day
PROMO_START = pd.Timestamp("2026-04-13")

MARKETS = pd.DataFrame({
    "market": ["DE", "AT", "NL", "FR"],
    "language": ["de", "de", "nl", "fr"],
    "share": [0.50, 0.10, 0.18, 0.22],
})

# ---------------------------------------------------------------- customers and orders
N_CUST = 25_000
cust = pd.DataFrame({"customer_id": [f"C{i:06d}" for i in range(1, N_CUST + 1)]})
cust["market"] = rng.choice(MARKETS.market, N_CUST, p=MARKETS.share)
cust["signup_date"] = (pd.Timestamp("2023-01-01") + pd.to_timedelta(rng.integers(0, 1270, N_CUST), "D")).date
cust["segment"] = rng.choice(["new", "regular", "loyal"], N_CUST, p=[0.35, 0.45, 0.20])

seg_rate = cust.segment.map({"new": 1.6, "regular": 2.8, "loyal": 5.0}).values
n_orders = rng.poisson(seg_rate)
o_cust = np.repeat(cust.customer_id.values, n_orders)
N_ORD = len(o_cust)
orders = pd.DataFrame({
    "order_id": [f"O{i:07d}" for i in range(1, N_ORD + 1)],
    "customer_id": o_cust,
    "order_ts": START - pd.Timedelta(days=14) + pd.to_timedelta(rng.integers(0, (END - START).days * 86400, N_ORD), "s"),
    "order_value_eur": np.round(rng.lognormal(4.1, 0.55, N_ORD), 2),
})
orders["status"] = rng.choice(["delivered", "in_transit", "returned", "cancelled"], N_ORD, p=[0.80, 0.08, 0.08, 0.04])
orders = orders.sort_values("order_ts").reset_index(drop=True)

# ---------------------------------------------------------------- intents
# true intent, base share of contacts, bot can solve it (base prob), escalates on purpose (needs agent)
INTENTS = pd.DataFrame([
    ("order_status",     0.27, 0.78),
    ("delivery_issue",   0.12, 0.35),
    ("return_request",   0.13, 0.70),
    ("refund_status",    0.10, 0.62),
    ("cancel_order",     0.06, 0.55),
    ("change_address",   0.05, 0.50),
    ("product_question", 0.09, 0.45),
    ("payment_issue",    0.07, 0.30),
    ("account_login",    0.06, 0.60),
    ("human_request",    0.05, 0.00),
], columns=["intent", "share", "bot_solve"])
TAXONOMY = INTENTS.intent.tolist()          # what the NLU model knows; voucher_issue is missing
# NLU base accuracy by true intent (prob predicted correctly)
NLU_ACC = {"order_status": 0.94, "delivery_issue": 0.80, "return_request": 0.90, "refund_status": 0.86,
           "cancel_order": 0.88, "change_address": 0.84, "product_question": 0.72, "payment_issue": 0.82,
           "account_login": 0.90, "human_request": 0.97}
CONFUSE = {"delivery_issue": "order_status", "refund_status": "return_request", "product_question": "fallback",
           "change_address": "order_status", "payment_issue": "refund_status", "cancel_order": "return_request"}

# ---------------------------------------------------------------- daily contact volume
dow = np.array([1.15, 1.05, 1.0, 1.0, 0.95, 0.8, 0.75])
base = 560
vol = []
for d in DAYS:
    v = base * dow[d.dayofweek] * (1 + 0.15 * np.sin((d.dayofyear - 20) / 365 * 2 * np.pi))
    if PROMO_START <= d <= PROMO_START + pd.Timedelta(days=27):
        v *= 1.12
    vol.append(rng.poisson(v))
vol = np.array(vol)
N = int(vol.sum())
day_idx = np.repeat(np.arange(len(DAYS)), vol)
conv_day = DAYS[day_idx]
hour = np.clip(rng.normal(14, 4, N), 0, 23.99)
started = conv_day + pd.to_timedelta(hour * 3600, "s")

c_cust = rng.choice(cust.customer_id.values, N, p=None)
c_market = cust.set_index("customer_id").loc[c_cust, "market"].values
lang = MARKETS.set_index("market").loc[c_market, "language"].values

# true intent (voucher_issue added during and after promo)
p = INTENTS.share.values / INTENTS.share.sum()
true_intent = rng.choice(INTENTS.intent.values, N, p=p).astype(object)
promo_mask = conv_day >= PROMO_START
weeks_since = np.where(promo_mask, (conv_day - PROMO_START).days / 7, 0)
voucher_p = np.where(promo_mask, np.clip(0.07 - 0.004 * weeks_since, 0.02, 0.07), 0)
true_intent[rng.random(N) < voucher_p] = "voucher_issue"

channel = rng.choice(["web_chat", "app_chat", "whatsapp"], N, p=[0.55, 0.30, 0.15])

# bot version by date
def bot_version(d, m):
    if d < pd.Timestamp("2026-02-16"): return "3.2"
    if d < pd.Timestamp("2026-04-20"): return "3.3"
    if d < BUG_START: return "3.3.2"
    if m == "FR" and d < BUG_END: return "3.4"
    if d < BUG_END: return "3.3.2"
    return "3.4.1"
bver = np.array([bot_version(d, m) for d, m in zip(conv_day, c_market)])

# A/B flow assignment for order_status during the test window
flow = np.full(N, None, dtype=object)
ab_mask = (conv_day >= AB_START) & (conv_day <= AB_END)
flow[ab_mask] = rng.choice(["wismo_v1", "wismo_v2"], ab_mask.sum())

# ---------------------------------------------------------------- NLU prediction
pred = true_intent.copy()
conf = np.round(np.clip(rng.beta(9, 2, N), 0.3, 0.999), 3)
r = rng.random(N)
for i in range(N):
    t = true_intent[i]
    if t == "voucher_issue":
        pred[i] = "fallback" if r[i] < 0.62 else "payment_issue"
        conf[i] = round(float(np.clip(rng.beta(3, 4), 0.2, 0.9)), 3)
        continue
    acc = NLU_ACC[t]
    if t == "refund_status" and bver[i] == "3.4":
        acc = 0.35   # the release bug
    if r[i] > acc:
        pred[i] = CONFUSE.get(t, "fallback") if rng.random() < 0.6 else "fallback"
        conf[i] = round(float(np.clip(rng.beta(4, 3), 0.2, 0.95)), 3)

# ---------------------------------------------------------------- outcomes
solve = INTENTS.set_index("intent").bot_solve.to_dict()
solve["voucher_issue"] = 0.05
p_solve = np.array([solve[t] for t in true_intent])
wrong = pred != true_intent
p_solve = np.where(wrong, p_solve * 0.15, p_solve)
p_solve = np.where(pred == "fallback", 0.03, p_solve)
v2 = (flow == "wismo_v2") & (pred == "order_status") & (true_intent == "order_status")
p_solve = np.where(v2, np.clip(p_solve + 0.06, 0, 0.97), p_solve)
p_solve = np.where(channel == "whatsapp", p_solve * 0.95, p_solve)

u = rng.random(N)
solved = u < p_solve
# of the unsolved: explicit escalation vs silent abandonment
p_escalate = np.where(true_intent == "human_request", 0.97, 0.62)
escalated = (~solved) & (rng.random(N) < p_escalate)
abandoned = (~solved) & (~escalated)
outcome = np.where(solved, "bot_resolved", np.where(escalated, "escalated", "abandoned"))

# bot thinks it resolved: all real resolutions + abandonments that ended on a "did that help?" step
bot_marked = solved | (abandoned & (rng.random(N) < 0.70))

esc_reason = np.full(N, None, dtype=object)
er = rng.random(N)
esc_reason[escalated & (pred == "fallback")] = "fallback_loop"
esc_reason[escalated & (true_intent == "human_request")] = "customer_requested_agent"
m = escalated & (esc_reason == None)
esc_reason[m] = np.where(er[m] < 0.5, "policy_requires_agent", np.where(er[m] < 0.8, "customer_requested_agent", "low_confidence"))

# turns and timing
n_bot = np.where(solved, rng.integers(2, 6, N), np.where(pred == "fallback", rng.integers(3, 8, N), rng.integers(2, 7, N)))
n_bot = np.where(v2, np.maximum(n_bot - 1, 2), n_bot)
n_cust = n_bot + rng.integers(-1, 2, N)
n_cust = np.maximum(n_cust, 1)
bot_secs = (n_bot * rng.normal(28, 8, N)).clip(20)
aht = np.where(escalated, rng.gamma(4, 95, N).round(), np.nan)
ended = started + pd.to_timedelta(bot_secs + np.nan_to_num(aht) + np.where(escalated, rng.gamma(2, 60, N), 0), "s")

AGENTS = pd.DataFrame({
    "agent_id": [f"A{i:03d}" for i in range(1, 61)],
    "market": ["DE"] * 28 + ["AT"] * 6 + ["NL"] * 12 + ["FR"] * 14,
})
AGENTS["team"] = np.where(rng.random(60) < 0.8, "tier_1", "tier_2")
AGENTS["cost_per_hour_eur"] = np.where(AGENTS.team == "tier_1", 32.0, 41.0)
agent = np.full(N, None, dtype=object)
for mk in MARKETS.market:
    ids = AGENTS.agent_id[AGENTS.market == mk].values
    mm = escalated & (c_market == mk)
    agent[mm] = rng.choice(ids, mm.sum())

# CSAT survey (about 22% respond)
csat = np.full(N, np.nan)
resp = rng.random(N) < 0.22
mu = np.where(solved, 4.3, np.where(escalated, 3.7, 2.2))
mu = mu - np.where(esc_reason == "fallback_loop", 0.8, 0)
mu = mu - np.where(true_intent == "voucher_issue", 0.5, 0)
csat[resp] = np.clip(np.round(rng.normal(mu[resp], 0.9)), 1, 5)

order_link = np.full(N, None, dtype=object)
needs_order = np.isin(true_intent, ["order_status", "delivery_issue", "return_request", "refund_status", "cancel_order", "change_address"])
ords_by_c = orders.groupby("customer_id").order_id.apply(list).to_dict()
for i in np.where(needs_order)[0]:
    lst = ords_by_c.get(c_cust[i])
    if lst:
        order_link[i] = lst[rng.integers(0, len(lst))]

conv = pd.DataFrame({
    "conversation_id": [f"CV{i:07d}" for i in range(1, N + 1)],
    "customer_id": c_cust, "order_id": order_link, "market": c_market, "language": lang,
    "channel": channel, "started_at": started, "ended_at": ended, "bot_version": bver,
    "flow_variant": np.where(pred == "order_status", flow, None),
    "predicted_intent": pred, "nlu_confidence": conf, "outcome": outcome,
    "bot_marked_resolved": bot_marked, "escalation_reason": esc_reason, "agent_id": agent,
    "agent_handle_time_sec": aht, "n_bot_turns": n_bot, "n_customer_turns": n_cust, "csat_score": csat,
})
conv = conv.sort_values("started_at").reset_index(drop=True)
conv["conversation_id"] = [f"CV{i:07d}" for i in range(1, N + 1)]
order_ix = np.argsort(started.values, kind="stable")
true_sorted = true_intent[order_ix]
abandoned_sorted = abandoned[order_ix]

# ---------------------------------------------------------------- unsolved/abandoned customers come back
# recontacts are generated as extra conversations within 7 days (same intent), outcome mostly escalated
come_back = (abandoned_sorted & (rng.random(N) < 0.55)) | ((conv.outcome.values == "bot_resolved") & (rng.random(N) < 0.05))
rb = conv[come_back].copy()
rb["started_at"] = rb.started_at + pd.to_timedelta(rng.uniform(0.2, 6.8, len(rb)) * 86400, "s")
rb["ended_at"] = rb.started_at + pd.to_timedelta(rng.gamma(4, 110, len(rb)), "s")
rb["outcome"] = np.where(rng.random(len(rb)) < 0.7, "escalated", "bot_resolved")
rb["bot_marked_resolved"] = rb.outcome == "bot_resolved"
rb["escalation_reason"] = np.where(rb.outcome == "escalated", "repeat_contact", None)
rb["agent_handle_time_sec"] = np.where(rb.outcome == "escalated", rng.gamma(4, 110, len(rb)).round(), np.nan)
rb["agent_id"] = [rng.choice(AGENTS.agent_id[AGENTS.market == m].values) if o == "escalated" else None
                  for m, o in zip(rb.market, rb.outcome)]
rb["flow_variant"] = None
rb["csat_score"] = np.where(rng.random(len(rb)) < 0.25, np.clip(np.round(rng.normal(3.0, 1.0, len(rb))), 1, 5), np.nan)
rb_true = true_sorted[come_back]
keep = (rb.started_at <= END + pd.Timedelta(hours=23, minutes=59)).values
rb, rb_true = rb[keep], rb_true[keep]
all_conv = pd.concat([conv, rb], ignore_index=True)
all_true = np.concatenate([true_sorted, rb_true])
o = np.argsort(all_conv.started_at.values, kind="stable")
all_conv = all_conv.iloc[o].reset_index(drop=True)
all_true = all_true[o]
all_conv["conversation_id"] = [f"CV{i:07d}" for i in range(1, len(all_conv) + 1)]

# ---------------------------------------------------------------- messages
CUST_TXT = {
    "order_status": ["Where is my order?", "my order hasn't arrived yet", "can you track order {o}", "when will my parcel come", "status of my delivery please"],
    "delivery_issue": ["parcel says delivered but nothing here", "the box arrived damaged", "courier never came", "only half my order arrived"],
    "return_request": ["I want to return a lamp", "how do I send this back", "return label please", "item doesn't fit, want to return it"],
    "refund_status": ["where is my refund", "I returned it 2 weeks ago, no money yet", "refund still not received", "when do I get my money back"],
    "cancel_order": ["cancel my order please", "I ordered by mistake, cancel it", "stop order {o}"],
    "change_address": ["I need to change the delivery address", "wrong address on my order", "can I ship to my office instead"],
    "product_question": ["is this sofa available in grey", "what are the dimensions of the table", "is the rug washable", "does the lamp come with a bulb"],
    "payment_issue": ["I was charged twice", "payment failed but money left my account", "klarna invoice is wrong", "card declined"],
    "account_login": ["can't log in", "reset my password", "my account is locked"],
    "human_request": ["agent", "I want to talk to a human", "real person please", "speak to someone"],
    "voucher_issue": ["my code SPRING20 doesn't work", "voucher not accepted at checkout", "discount code says invalid", "SPRING20 gives an error", "promo code not applied to my basket"],
}
BOT_TXT = {
    "fallback": "Sorry, I didn't quite get that. Could you rephrase?",
    "handoff": "I'm connecting you with a colleague now.",
    "ask": "Could you share your order number?",
    "help": "Did that help?",
}
rows = []
cv_ids, starts = all_conv.conversation_id.values, all_conv.started_at.values
preds, outs, nb = all_conv.predicted_intent.values, all_conv.outcome.values, all_conv.n_bot_turns.values
oids = all_conv.order_id.values
for i in range(len(all_conv)):
    t0 = pd.Timestamp(starts[i])
    ti = all_true[i]
    k = int(nb[i])
    ts = t0
    for turn in range(1, k + 1):
        txt = CUST_TXT[ti][rng.integers(0, len(CUST_TXT[ti]))].format(o=oids[i] or "")
        if turn > 1 and preds[i] == "fallback" and rng.random() < 0.3:
            txt = "agent please" if rng.random() < 0.5 else txt + "!!"
        rows.append((cv_ids[i], 2 * turn - 1, "customer", ts, txt))
        ts = ts + pd.Timedelta(seconds=int(rng.integers(3, 12)))
        if preds[i] == "fallback":
            b = BOT_TXT["fallback"]
        elif turn == 1:
            b = f"I can help with that ({preds[i].replace('_', ' ')})." + (" " + BOT_TXT["ask"] if rng.random() < 0.4 else "")
        elif turn == k:
            b = BOT_TXT["handoff"] if outs[i] == "escalated" else BOT_TXT["help"]
        else:
            b = "Here is what I found: please check the details in your account."
        rows.append((cv_ids[i], 2 * turn, "bot", ts, b))
        ts = ts + pd.Timedelta(seconds=int(rng.integers(8, 40)))
msgs = pd.DataFrame(rows, columns=["conversation_id", "message_seq", "sender", "sent_at", "text"])

# ---------------------------------------------------------------- human-labelled sample
lab_ix = rng.choice(len(all_conv), 3000, replace=False)
labels = pd.DataFrame({
    "conversation_id": all_conv.conversation_id.values[lab_ix],
    "human_intent": all_true[lab_ix],
    "labelled_by": rng.choice(["QA_01", "QA_02", "QA_03"], 3000),
})
labels["labelled_at"] = (all_conv.started_at.values[lab_ix] + pd.to_timedelta(rng.integers(1, 10, 3000), "D"))

releases = pd.DataFrame([
    ("3.2", "2025-11-24", "ALL", "Baseline for the period."),
    ("3.3", "2026-02-16", "ALL", "New order-status flow (wismo_v1) and improved handoff messages."),
    ("3.3.2", "2026-04-20", "ALL", "Minor fixes to account-login flow."),
    ("3.4", "2026-05-18", "FR", "Refund flow refactor and new French NLU training data."),
    ("3.4.1", "2026-06-01", "ALL", "Hotfix: refund-status recognition in French; v3.4 features rolled out to all markets."),
], columns=["bot_version", "release_date", "markets", "release_notes"])

for col in ["started_at", "ended_at"]:
    all_conv[col] = all_conv[col].dt.floor("s")
msgs["sent_at"] = msgs.sent_at.dt.floor("s")
orders["order_ts"] = orders.order_ts.dt.floor("s")
labels["labelled_at"] = labels.labelled_at.dt.floor("s")

for name, df in {"customers": cust, "orders": orders, "conversations": all_conv, "messages": msgs,
                 "intent_labels": labels, "agents": AGENTS, "bot_releases": releases}.items():
    df.to_parquet(OUT / f"{name}.parquet", index=False, coerce_timestamps="us", allow_truncated_timestamps=True)
    print(f"{name:15s} {len(df):>9,} rows")
