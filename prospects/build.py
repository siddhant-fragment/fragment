"""Score verified companies; write out/ranked.csv and the 2-page PDF.

  python3 -m prospects.build
"""
import csv, html, json, subprocess
from pathlib import Path
from .model import score, tier, disqualify, is_warm

ROOT = Path(__file__).resolve().parent.parent
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
SEG = {"fintech": "Fintech & wallets", "marketplace": "Marketplaces", "vertical-ai": "Vertical AI",
       "ai-infra": "AI infrastructure & credits", "other": "Other"}
MONEY = {"customer_wallets": "customer wallets", "marketplace_payouts": "marketplace payouts",
         "prepaid_credits": "prepaid credits", "agent_spend": "agent spend", "usage_billing": "usage billing"}
STATS = {}


def load():
    rows, seen = [], set()
    for f in sorted((ROOT / "data").glob("candidates*.jsonl")):
        for l in f.read_text().splitlines():
            if l.strip():
                c = json.loads(l)
                k = c["company"].lower()
                if k not in seen:
                    seen.add(k); rows.append(c)
    over = json.loads((ROOT / "data/overrides.json").read_text())
    excl = json.loads((ROOT / "data/exclusions.json").read_text())
    keep, dropped = [], []
    for c in rows:
        c.update(over.get(c["company"], {}))
        why = disqualify(c, excl)
        if why:
            dropped.append((c["company"], why)); continue
        c["score"] = score(c); c["tier"] = tier(c["score"])
        keep.append(c)
    keep.sort(key=lambda c: (-c["score"], c.get("ledger_hiring") != "strong"))
    STATS.update(verified=len(rows), kept=len(keep))
    return keep, dropped


def cut(t, n):
    t = (t or "").strip().rstrip(".")
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0].rstrip(",;:(") + "…"


def write_csv(keep):
    cols = ["tier", "score", "company", "segment", "stage", "team_size", "person", "title", "money_held", "ledger_hiring",
            "hiring_evidence", "agents_move_money", "ledger_today", "warm_path", "why_now", "first_note", "linkedin", "sources"]
    with open(ROOT / "out/ranked.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore"); w.writeheader()
        for c in keep:
            w.writerow({**c, "money_held": "; ".join(c.get("money_held", [])), "sources": " ".join(c.get("sources", []))})


def render(keep, top=20):
    e = html.escape
    pick = keep[:top]
    order = sorted(pick, key=lambda c: (c["segment"], -c["score"]))
    rows, last, n = [], None, 1
    for c in order:
        if c["segment"] != last:
            rows.append(f'<tr class="g"><td colspan="6">{e(SEG.get(c["segment"], c["segment"]))}</td></tr>'); last = c["segment"]
        warm = f'<br><span class="w">Warm: {e(cut(c["warm_path"], 70))}</span>' if is_warm(c.get("warm_path")) else ""
        rows.append(
            f'<tr><td class="n">{n}</td><td><b>{e(c["person"])}</b><br><span class="m">{e(cut(c["title"], 36))}</span></td>'
            f'<td><b>{e(c["company"])}</b><br><span class="m">{e(cut(c.get("stage_note") or c["stage"], 38))}</span></td>'
            f'<td>Holds: {e(", ".join(MONEY.get(m, m) for m in c.get("money_held", [])))}<br><span class="st">Hiring: {e(cut(c.get("hiring_evidence") or "none found", 70))}</span>{warm}</td>'
            f'<td class="q">{e(cut(c["first_note"], 160))}</td><td class="s">{c["tier"]}<br>{c["score"]}</td></tr>')
        n += 1
    page = ((ROOT / "prospects/template.html").read_text()
            .replace("{{ROWS}}", "".join(rows)).replace("{{N}}", str(len(pick)))
            .replace("{{VERIFIED}}", str(STATS["verified"])).replace("{{HIRING}}", str(sum(c.get("ledger_hiring") in ("strong", "medium") for c in pick))).replace("{{SCANNED}}", str(STATS.get("scanned", 0)))
            .replace("{{TOPA}}", str(sum(c["tier"] == "A" for c in pick))))
    (ROOT / "out/first30.html").write_text(page)
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={ROOT/'out/Fragment_First30Days.pdf'}", str(ROOT / "out/first30.html")],
                   check=True, capture_output=True)


if __name__ == "__main__":
    keep, dropped = load()
    f = ROOT / "data/scan_count.txt"
    STATS["scanned"] = int(f.read_text()) if f.exists() else 0
    write_csv(keep); render(keep)
    print(f"kept {len(keep)} (A={sum(c['tier']=='A' for c in keep)}, B={sum(c['tier']=='B' for c in keep)}), dropped {len(dropped)}")
    for n_, w in dropped:
        print(f"  dropped {n_}: {w}")
