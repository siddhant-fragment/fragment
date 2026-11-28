"""Find companies at the make-vs-buy moment for a ledger.

Step 1: YC companies (2019+, active) whose product holds or moves
        money that isn't theirs: credits, wallets, payouts, marketplaces,
        agent spend, billing.
Step 2: read their public job posts (Ashby, Greenhouse, Lever) and keep the
        ones asking for ledger / reconciliation / billing-infrastructure work.
        That job post is the company deciding to build a ledger in-house.

  python3 -m prospects.scan > data/scan_leads.jsonl
"""
import json, re, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from .net import fetch_json

ROOT = Path(__file__).resolve().parent.parent
YEAR = re.compile(r"(20\d\d)")
HOLDS = re.compile(r"\b(credits?|wallets?|payouts?|pay(s|ing)? out|marketplace|payments?|billing|invoic\w+|"
                   r"usage[- ]based|metered|balances?|escrow|money movement|spend(ing)?|payroll|treasury|"
                   r"stablecoin|card issu\w+|banking|brokerage|lending|loans?)\b", re.I)
# Strong = the job is the ledger. Medium = ledger work named inside another job.
STRONG = re.compile(r"\b(ledger|billing|payments?|reconciliation|money movement|financial (systems|infrastructure)|"
                    r"fintech platform|revenue (engineer|infrastructure))\b", re.I)
MEDIUM = re.compile(r"double[- ]entry|\bledgers?\b|reconcil\w+|billing (system|infrastructure|platform|engine)|"
                    r"usage[- ]based billing|metering|payouts? (system|infrastructure)|money movement|"
                    r"idempoten\w+.{0,40}payment|stripe (connect|billing)", re.I)


def companies():
    for c in json.loads((ROOT / ".cache/yc_all.json").read_text()):
        m = YEAR.search(c.get("batch") or "")
        if not m or int(m.group(1)) < 2019 or c.get("status") != "Active":
            continue
        text = f"{c.get('one_liner','')} {c.get('long_description','')}"
        yield c   # HOLDS is used for scoring later, not as a gate


def postings(slug):
    a = fetch_json(f"https://api.ashbyhq.com/posting-api/job-board/{slug}", 20)
    if a and a.get("jobs"):
        return "ashby", [(j["title"], j.get("descriptionPlain", ""), j.get("jobUrl", "")) for j in a["jobs"]]
    g = fetch_json(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true", 20)
    if g and g.get("jobs"):
        return "greenhouse", [(j["title"], re.sub("<[^>]+>|&[a-z]+;", " ", j.get("content", "")), j.get("absolute_url", "")) for j in g["jobs"]]
    l = fetch_json(f"https://api.lever.co/v0/postings/{slug}?mode=json", 20)
    if isinstance(l, list) and l:
        return "lever", [(j["text"], j.get("descriptionPlain", ""), j.get("hostedUrl", "")) for j in l]
    return None, []


def slugs(c):
    base = [c.get("slug", ""), re.sub(r"[^a-z0-9]", "", c["name"].lower()), re.sub(r"[^a-z0-9]+", "-", c["name"].lower()).strip("-")]
    return list(dict.fromkeys(s for s in base if s))


def check(c):
    for s in slugs(c):
        ats, jobs = postings(s)
        if not jobs:
            continue
        hits = []
        for t, d, u in jobs:
            eng = re.search(r"engineer|developer|architect|infrastructure", t, re.I)
            if eng and STRONG.search(t):
                hits.append({"strength": "strong", "title": t, "url": u, "quote": ""})
            elif m := MEDIUM.search(d or ""):
                q = (d or "")[max(0, m.start() - 90): m.end() + 90].replace("\n", " ")
                hits.append({"strength": "medium", "title": t, "url": u, "quote": q.strip()})
        if hits:
            hits.sort(key=lambda h: h["strength"] != "strong")
            return {"company": c["name"], "domain": c.get("website", ""), "batch": c.get("batch"),
                    "team_size": c.get("team_size"), "one_liner": c.get("one_liner", ""),
                    "yc_url": c.get("url", ""), "ats": f"{ats}:{s}", "jobs_total": len(jobs), "hits": hits[:4]}
        return None
    return None


if __name__ == "__main__":
    cs = list(companies())
    print(f"checking {len(cs)} companies", file=sys.stderr)
    with ThreadPoolExecutor(6) as ex:
        for r in ex.map(check, cs):
            if r:
                print(json.dumps(r), flush=True)
