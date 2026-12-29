# AI FSA Forfeiture Watcher

An n8n workflow that checks every employee benefit
account before December 31 — because the same balance
means three different things depending on the account
type and the plan rule.

## The problem

Three days before December 31, one employee was about to
lose **$480** — not because she didn't spend it, but
because dependent-care money doesn't carry over like
health FSA money.

Checks the watcher applies, in deterministic Code
(integer cents, never AI arithmetic):

- **Pending claims first** — eligible expenses already
  incurred but not yet claimed reduce the balance before
  any forfeiture math. Ayesha: $940 − $120 pending =
  $820.
- **Health FSA carryover** — the plan keeps only up to
  its carryover cap (2026 IRS maximum $680; a plan may
  set it lower, and the cap is an input — missing cap =
  UNKNOWN, never assumed to be $680). Ayesha's $820
  against a $680 cap: $680 carries, **$140 forfeited
  Dec 31** unless spent first. Eli's $610 is under the
  cap — all carries, $0 forfeited.
- **Grace period** — the full balance stays usable for
  eligible expenses incurred by **Mar 15, 2027**; what
  is left after planned eligible spend is at risk on
  that later date, not Dec 31. Bilal: $1,250 − $900
  planned = **$350 at risk Mar 15, 2027**, $0 lost
  Dec 31. A plan offers carryover **or** a grace period
  **or** neither, never both.
- **Dependent-care FSA has no carryover** — health
  carryover does not apply; a grace period is allowed
  only if the plan offers one. Chen: $480, plan neither
  = full **$480 forfeited Dec 31**. If the input says
  "carryover" for a dependent-care account, the watcher
  flags that carryover does not apply and treats it as a
  Dec-31 forfeit unless a grace period applies.
- **HSA rolls over** — Dana's $2,100 is $0 at risk. It
  only looks like the others.

**Honest limits:** unknown plan rule, missing balance or
unknown account type = **UNKNOWN**, never guessed, and
the balance (Farah's $730 on the demo) is kept separate
from both at-risk totals. The Dec-31 at-risk total
(**$620** on the demo), the Mar-15 at-risk total
(**$350**) and the unknown balance are never merged.
The AI never files anything. Nothing is filed, no claim
is submitted and this is not tax advice. The plan
document controls over defaults.

## How it works

Trigger: roster webhook `POST /fsa-forfeiture-watcher`
plus a daily Schedule Trigger (07:00) that runs the
labelled demo roster until a real benefits feed is
connected.

Input: `roster_label`, `as_of_date`, `accounts` —
employee, account type (`health_fsa` /
`dependent_care_fsa` / `hsa`), balance, plan rule
(`carryover` / `grace_period` / `neither` / `unknown`),
plan carryover cap, eligible expenses already incurred
but not yet claimed, eligible expenses planned before
the grace deadline.

Deterministic Code decides in integer cents — AI never
touches the numbers:

- **FORFEIT_DEC31** — amount forfeited Dec 31 named,
  with the reason
- **AT_RISK_MAR15** — amount still at risk Mar 15, 2027
  after planned eligible spend, $0 lost Dec 31
- **CLEAN** — $0 at risk, including HSA rollover and
  balances at or under the carryover cap
- **UNKNOWN** — plan rule/cap/balance/type missing,
  never guessed, balance kept separate

Overall verdict **REVIEW_NEEDED** when any account is
at-risk/unknown, else **CLEAN**. The AI (Groq) only
drafts the HR reminder when an at-risk account is
present, only from the verified numbers; clean/unknown-
only rosters get the deterministic report with
`hr_reminder: null` and a clear next-step line.
No Gmail/Sheets nodes.

## Demo roster (Mon 28 Dec 2026)

| Employee | Account | Balance | Result |
|---|---|---|---|
| Ayesha | Health FSA, carryover cap $680, $120 pending | $940 → $820 | FORFEIT_DEC31 $140 |
| Bilal | Health FSA, grace period, $900 planned | $1,250 | AT_RISK_MAR15 $350, $0 Dec 31 |
| Chen | Dependent-care FSA, neither | $480 | FORFEIT_DEC31 $480 |
| Dana | HSA | $2,100 | CLEAN $0 (rolls over) |
| Eli | Health FSA, carryover cap $680 | $610 | CLEAN $0 (under cap) |
| Farah | Health FSA, plan rule unknown | $730 | UNKNOWN (separate) |

Dec-31 at risk: **$620** exact. Mar-15, 2027 at risk:
**$350**, kept separate. Unknown: **$730**, kept
separate.

## Run it

Import `fsa.json` into n8n (workflow `Fsa28`), publish
it, then:

```bash
bash run-fsa-tests.sh        # T2 T3 T4 T5, 75s gap, T1
FSA_URL=https://your-n8n/webhook/fsa-forfeiture-watcher bash run-fsa-tests.sh T1
```

See `TESTS.md` for fixtures and live results.
