"""The fit model: which companies need Fragment's ledger now.

THESIS: If you owe money to your users, you need a ledger before you need a bank.
Prepaid AI credits, customer wallets, marketplace payouts and agent spend are
all money a company holds that isn't its own. The best time to sell a ledger is
the week a company decides to build one: you can see it in its job posts.

TEST:   "Is this company hiring someone to build the ledger it should be buying?"

Why (accounting + economics, not vibes):
 1. Money you hold for others is a liability, not revenue. Prepaid credits are
    deferred revenue until used; wallet balances and pending payouts are owed
    to someone. Every top-up, burn, refund, expiry and payout is an entry, and
    the books have to balance to the cent.
 2. The homegrown ledger breaks at the first reconciliation. A balance column in
    Postgres works until the processor, the bank and the product disagree, and
    then finance closes the month by hand.
 3. The make-vs-buy moment is public. A "payments / billing / ledger engineer"
    job post, or "double-entry" and "reconciliation" in an engineer's job
    description, is a company about to spend a year building what Fragment
    sells. Before the hire starts, that's a sale; after, it's a migration.
 4. Agents multiply entries. An agent that bills or spends per call creates
    thousands of tiny ledger entries, and Fragment prices per entry, so
    agent-native companies are where usage, and revenue, compound.

One JSON line per company in data/candidates_*.jsonl. Fields:
  company, domain, person, title, linkedin, segment,
  money_held        list of: customer_wallets, marketplace_payouts, prepaid_credits, agent_spend, usage_billing
  ledger_hiring     "strong" (the job IS payments/billing/ledger eng) | "medium" (ledger work inside another job) | "none"
  hiring_evidence   job title + URL
  agents_move_money true if the product's AI agents bill, spend or pay out money
  ai_native         true if the company sells an AI product
  stage, stage_note, team_size
  ledger_today      "homegrown" (evidence of a DIY ledger) | "unknown" | "mature" (big in-house platform team)
  warm_path         text or "" (shared investor with Fragment: FirstMark, Stripe, BoxGroup, Avid, Gradient)
  why_now, first_note (<= 25 words), sources
"""

MONEY = {"customer_wallets": 20, "marketplace_payouts": 20, "agent_spend": 16, "prepaid_credits": 16, "usage_billing": 10}
W = {
    "ledger_hiring": {"strong": 30, "medium": 20, "none": 6},
    "stage": {"pre-seed": 6, "seed": 10, "series-a": 10, "series-b": 10, "series-c": 4, "later": 0},
    "ledger_today": {"homegrown": 10, "unknown": 6, "mature": 0},
}
CORE_SEGMENTS = {"fintech", "marketplace", "vertical-ai", "ai-infra"}
WARM = 5   # max 100: hiring 30 + money 20 + agents 10 + stage 10 + team 10 + ledger_today 10 + segment 5 + warm 5


def pts_team(n):
    if not n:
        return 5
    return 10 if 10 <= n <= 150 else 6 if n < 10 else 3


def pts_agents(c):
    return 10 if c.get("agents_move_money") else 5 if c.get("ai_native") else 0


def score(c):
    s = W["ledger_hiring"].get(c.get("ledger_hiring"), 6)
    s += max([MONEY.get(m, 0) for m in c.get("money_held", [])] or [0])
    s += pts_agents(c)
    s += W["stage"].get(c.get("stage"), 0)
    s += pts_team(c.get("team_size"))
    s += W["ledger_today"].get(c.get("ledger_today", "unknown"), 6)
    s += 5 if c.get("segment") in CORE_SEGMENTS else 2
    s += WARM if is_warm(c.get("warm_path")) else 0
    return min(100, s)


def is_warm(text):
    t = (text or "").strip().lower()
    return bool(t) and not t.startswith("yc")


def tier(p):
    return "A" if p >= 75 else "B" if p >= 60 else "C"


def disqualify(c, excl):
    n = c.get("company", "").lower()
    for g, names in excl.items():
        if g.startswith("_"):
            continue
        if any(x.lower() == n for x in names):
            return f"excluded: {g}"
    if not c.get("money_held"):
        return "holds no money for others"
    if c.get("stage") == "later":
        return "too late-stage"
    if not c.get("sources"):
        return "no source"
    if not c.get("person"):
        return "no named decision-maker"
    return ""
