# fragment-prospects

Which companies need [Fragment](https://fragment.dev)'s ledger now? A small, rerunnable prospect model built for my open application to Fragment (Siddhant Tiwary, [siddhanttiwary.com](https://siddhanttiwary.com)).

## The idea first

**If you owe money to your users, you need a ledger before you need a bank.** Prepaid AI credits, wallet balances, marketplace payouts and agent spend are all money a company holds that isn't its own. The best time to sell a ledger is the week a company decides to build one, and that decision is public: it's a job post.

**The test:** is this company hiring someone to build the ledger it should be buying?

Why that test works:
1. **Money you hold for others is a liability.** Prepaid credits are deferred revenue until used; balances and pending payouts are owed to someone. Every top-up, burn, refund, expiry and payout is an entry, and the books must balance to the cent.
2. **The homegrown ledger breaks at the first reconciliation.** A balance column in Postgres works until the processor, the bank and the product disagree.
3. **The make-vs-buy moment is public.** A payments/billing/ledger engineer post, or "double-entry" and "reconciliation" in an engineer's job description, is a company about to spend a year building what Fragment sells. Before the hire starts it's a sale; after, it's a migration.
4. **Agents multiply entries.** Agents that bill or spend per call create thousands of tiny entries, and Fragment prices per entry.

## How it works

1. `prospects/scan.py` reads the public job boards (Ashby, Greenhouse, Lever) of every active YC company since 2019: **3,815 companies, about 7 minutes**. It keeps engineering posts that are payments/billing/ledger roles, or that name ledger, double-entry, reconciliation, metering or billing-infrastructure work. 64 leads.
2. Each lead is checked by hand: is the job board really this company's (name collisions are common), and does it hold money for others? 7 survive. A second pass covers non-YC AI companies selling credits or paying out (12 more).
3. `prospects/model.py` scores each one; `prospects/build.py` ranks them and writes the CSV and PDF.

## The model (out of 100)

| Factor | Points |
|---|---|
| Hiring to build a ledger: the job is payments/billing eng 30, ledger work inside another job 20 | 30 |
| Holds money that isn't its own: wallets or payouts 20, credits or agent spend 16, usage billing 10 | 20 |
| Its AI agents bill, spend or pay out money (AI product alone: 5) | 10 |
| Seed to Series B | 10 |
| Team of 10-150 | 10 |
| Ledger today is homegrown (not a big platform team) | 10 |
| Segment Fragment already sells to | 5 |
| Warm path (shared investor with Fragment) | 5 |

A = 75+, B = 60-74. Excluded (`data/exclusions.json`): Fragment's named customers, ledger/billing-infra competitors, late-stage companies, and OpenRouter (being acquired by Stripe).

## Results (2026-11-28)

16 ranked, 6 tier A.

| # | Company | Person | Money held | The job post | Fit |
|---|---|---|---|---|---|
| 1 | Warp | Adam Rankin (Co-Founder & CTO) | marketplace_payouts | Staff Software Engineer, Payments | A 90 |
| 2 | E2B | Vasek Mlejnsky (Co-founder & CEO) | usage_billing, prepaid_credits | Billing Engineer | A 81 |
| 3 | Curri | Brian Gonzalez (Co-founder & CTO) | marketplace_payouts | Senior Software Engineer, Finance | A 81 |
| 4 | Ziina | Andrew Gold (Co-founder & Head of Engineering) | customer_wallets | Backend Engineer, Payments Platform | A 81 |
| 5 | Chariot | Salomon Serfati (CEO (ex-backend engineer)) | marketplace_payouts | Backend Engineer, Payments | A 81 |
| 6 | Tank Payments | Jad Rahbany (Co-founder & CTO) | marketplace_payouts | Software Engineer | A 76 |
| 7 | Gamma | Grant Lee (Co-founder & CEO) | prepaid_credits | Software Engineer, Growth | B 72 |
| 8 | Braintrust | Ankur Goyal (Founder & CEO) | usage_billing | Software Engineer, Billing | B 71 |
| 9 | Vast.ai | Jake Cannell (Co-founder & CEO) | prepaid_credits, marketplace_payouts | Director of Engineering | B 71 |
| 10 | Thera | Akhil Reddy (Founder & CEO) | customer_wallets, marketplace_payouts | Staff Engineer | B 71 |
| 11 | Thndr | Ahmad Hammouda (Co-founder & CEO) | customer_wallets | Senior Backend Engineer - Money Movements Squad | B 68 |
| 12 | Krea | Victor Perez (Co-founder & CEO) | prepaid_credits | Growth Engineer | B 67 |
| 13 | Cartesia | Karan Goel (Co-founder & CEO) | prepaid_credits, usage_billing | Engineering Manager, Product | B 67 |
| 14 | Runpod | Zhen Lu (Co-founder & CEO) | prepaid_credits | Senior Software Development Engineer in Test, scope includes 'billing systems' | B 67 |
| 15 | OpusClip | Young Zhao (Co-founder & CEO) | prepaid_credits | Senior Software Engineer, Platform, Taiwan | B 67 |
| 16 | OpenArt | Coco Mao (Co-founder & CEO) | prepaid_credits, usage_billing | Senior/Staff Software Engineer, Enterprise AI Platform | B 67 |

Full rows with job URLs, first notes and sources: [`out/ranked.csv`](out/ranked.csv). Two-page summary: [`out/Fragment_First30Days.pdf`](out/Fragment_First30Days.pdf).

**Honest caveats:** job posts change daily, so rerun the scan before outreach. Thndr already runs its ledger on TigerBeetle (scored down). Team sizes are mostly unknown. Nothing has been sent to anyone.

## Rerun

```
python3 -m prospects.scan > data/scan_leads.jsonl   # job-board scan (~7 min)
python3 -m prospects.build                          # -> out/ranked.csv, out/Fragment_First30Days.pdf
```
