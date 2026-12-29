# AI FSA Forfeiture Watcher — live tests

Workflow `Fsa28`, active=1, 16 elements (15 functional
nodes + README sticky note), Daily Schedule (07:00,
labelled demo roster) + roster webhook POST
`/fsa-forfeiture-watcher` (tested on localhost
`http://localhost:5678/webhook/fsa-forfeiture-watcher`).
Built Mon 2026-12-28 morning per preview sent yesterday
27 Dec 12:55 PST (silence = build, Fahad's standing
order); NOT published to LinkedIn/GitHub — tonight's
21:00 PST run does that (repo `ai-fsa-forfeiture-watcher`,
DM "FSA", single wide screenshot).
DB backup:
`~/workspace/n8n-stack/database.sqlite.bak-2026-12-28-fsa`
(consistent sqlite backup of the live
`~/.n8n/database.sqlite` taken before import).
Import method: `~/workspace/n8n/node_modules/.bin/n8n
import:workflow --input=fsa.json` with
`N8N_USER_FOLDER=/home/hatch` (CLI deactivated it — known
issue; plain `n8n` is NOT on PATH, use the local binary
full path), then `n8n publish:workflow --id=Fsa28`;
active=1 and webhook_entity row (fsa-forfeiture-watcher
POST) verified in DB after ~15s registration lag. Stack
at session start: localhost HTTP 200, public tunnel
HTTP 200 (no repair needed); public webhook not tested
in the morning session — the 20:15 PST prep run must
re-check it. Merge Accounts has 5 separate inputs
(FORFEIT_DEC31 / AT_RISK_MAR15 / CLEAN / UNKNOWN /
fallback) and Merge Results 2 (AI branch /
deterministic) from the start (19 Dec merge lesson). All
Code-node JS syntax-checked in node before import, and
the full deterministic chain (Validate → Check → Totals,
plus Report/Log/Parse-fallback) run offline in node for
all five fixtures, the schedule-demo path and a
dependent-care-carryover flag case — exact, zero
correction to the preview fixtures. Fixtures also
recomputed independently in python (integer cents).

## Design decision (routing)

AI HR reminder runs ONLY when an at-risk account
(FORFEIT_DEC31 or AT_RISK_MAR15) is present
(`reminder_route: AI_REMINDER`). CLEAN rosters and
UNKNOWN-only rosters take the deterministic branch:
`hr_reminder: null` plus a clear `next_step` line naming
exactly what to confirm. Overall verdict is still
REVIEW_NEEDED for unknown-only rosters. This keeps
T2/T3/T4 deterministic-live-testable and T1/T5 the AI
tests, mirroring yesterday.

## Status: morning 2026-12-28 — T2/T3/T4 PASS live, T5/T1 AI reminders ALSO PASS live clean — 5/5 paragraph still gated on prep re-run

The Groq call was NOT blocked this morning: T5
(07:56:06 PST) and T1 (07:57:25 PST, after a 75s gap)
both returned HTTP 200 with clean reminders (see results
table). Following yesterday's honesty pattern, the post
text still carries NO 5/5 claim yet — only the three
deterministic live tests, plus a clearly-marked OPTIONAL
5/5 paragraph at the end of `post-text-fsa.txt`. The
20:15 PST prep run re-runs T5/T1 (spaced 75s+) and
enables the 5/5 paragraph ONLY if both pass clean again.
Never claim a test that did not pass in the run that
gates publishing.

20:15 PST prep run MUST, before publishing:
1. Verify stack: plain curls only for localhost + public
   tunnel (never a monitoring command containing the
   literal pgrep patterns while a repair runs —
   AGENTS.md). Repair in foreground if down.
2. Re-run AI tests on the localhost webhook, spaced 75s+:
   `bash run-fsa-tests.sh T5` (from staged or project
   dir), sleep 75, `bash run-fsa-tests.sh T1`; keep both
   copies' responses in sync. Transient empty Groq
   output = retry that test once.
   Expect T5 (Ayesha + Chen at risk, Farah unknown, Dana
   HSA trap): verdict REVIEW_NEEDED, reminder_route
   AI_REMINDER, forfeit_dec31 2, at_risk_mar15 0, clean
   1, unknown 1, Dec-31 at-risk $620, Mar-15 at-risk $0,
   unknown $730 separate; reminder lists ONLY Ayesha
   ($140, Dec 31) and Chen ($480, Dec 31), Farah named
   only as a plan detail to confirm with her $730 kept
   separate and NOT added to either at-risk total, Dana
   trap never claimed, plan-document-controls line
   present, no invented numbers, no filed/claim/tax-
   advice claim, ends with exactly "Draft for human
   review - nothing has been filed, no claim has been
   submitted and this is not tax advice."
   Expect T1 (full demo roster): verdict REVIEW_NEEDED,
   reminder_route AI_REMINDER, 6 accounts, forfeit_dec31
   2 (Ayesha $140, Chen $480), at_risk_mar15 1 (Bilal
   $350 Mar 15, 2027), Dec-31 at-risk $620, Mar-15
   at-risk $350 separate, clean 2 (Dana HSA rollover
   trap, Eli under-cap trap), unknown 1 (Farah $730
   separate); reminder grounded as above — Farah confirm
   item only, never on the at-risk list, traps never
   claimed, Dec-31 and Mar-15 totals never merged.
3. ONLY if both pass clean, enable the OPTIONAL 5/5
   paragraph in `post-text-fsa.txt` exactly as its
   marker instructs (delete the "Live tests on the real
   webhook so far:" paragraph and the whole optional
   block, insert the 5/5 paragraph), in BOTH staged and
   project copies. If either reminder is flawed
   (invented number, Farah on the at-risk list, unknown
   balance added to an at-risk total, Dec-31/Mar-15
   totals merged, a trap claimed, filed/claim/tax-advice
   claim, missing human-review line), do NOT enable it —
   update the live-tests paragraph honestly to match
   actual results instead. Never claim a test that did
   not pass.
4. Public webhook re-verify with the no-AI T2 payload if
   the tunnel is back
   (`FSA_URL=https://chuck-jumbo-compress.ngrok-free.dev/webhook/fsa-forfeiture-watcher bash run-fsa-tests.sh T2`);
   log honestly either way. Note: that overwrites the T2
   response file — copy it back / re-run localhost T2
   after, or record the public result here from the
   console output.
5. Screenshot: single wide white/light editor shot,
   tight-cropped 2922x1080, saved as
   `fsa-wide-1080.jpg` in BOTH
   `~/workspace/linkedin/staged/2026-12-28-fsa-forfeiture-watcher/`
   and `~/workspace/projects/ai-fsa-forfeiture-watcher/`,
   eye-checked (all 16 elements readable, tight readable
   crop, no UI chrome, no error badges). Editor: cloud
   browser only (browser="cloud"), never Fahad's device
   browser, no PDF page-save. Do not publish without it.
6. Report only if flaw/risk; otherwise leave the 21:00
   PST publish run to post + create the GitHub repo
   (ai-fsa-forfeiture-watcher). Do not publish or create
   the repo in the prep run.

## Fixtures

Preview fixtures exact, zero correction, recomputed in
python and in the workflow's own Code-node JS 2026-12-28
before import (see build-fsa.py docstring): Ayesha
health FSA carryover cap $680, balance $940 − $120
incurred-unclaimed = $820, $680 carries, FORFEIT_DEC31
$140; Bilal health FSA grace period, $1,250 − $900
planned = AT_RISK_MAR15 $350, $0 Dec 31; Chen
dependent-care FSA neither, full $480 FORFEIT_DEC31 (no
carryover); Dana HSA $2,100 CLEAN $0 rollover trap; Eli
health FSA $610 under $680 cap CLEAN $0 trap; Farah
health FSA $730 plan rule unknown UNKNOWN separate.
Dec-31 at-risk $140+$480 = $620 exact; Mar-15 at-risk
$350 separate; unknown $730 separate. Dependent-care
input saying "carryover" (offline check): flagged
"carryover does not apply", full $480 FORFEIT_DEC31.
T2 all-clean: Mina health FSA $500 under $680 cap; Omar
dependent-care grace $300 fully planned; Priya health
grace $200 with $250 planned — CLEAN, reminder null,
no AI.
T3 traps only: Dana HSA $2,100 rollover; Eli $610 under
cap; Bilal grace $1,250 fully planned — CLEAN $0,
reminder null, no AI.
T4 unknown only: Farah plan rule unknown ($730), Gwen
carryover cap missing ($900, never assume $680), Hassan
unknown account type commuter_benefit ($400), Ines
balance missing ($0 quantifiable) — all UNKNOWN,
REVIEW_NEEDED, deterministic reminder null, Dec-31 $0,
Mar-15 $0, unknown total $2,030 separate.
T5 partial/mixed AI reminder: Ayesha $140 + Chen $480
Dec-31 at risk, Farah unknown $730, Dana HSA trap clean
— REVIEW_NEEDED, AI_REMINDER, Dec-31 $620, Mar-15 $0,
unknown $730 separate.

## Results (2026-12-28, PST, localhost webhook)

| Test | Time | HTTP | Result |
|---|---|---|---|
| T2 all-clean (no AI) | 07:56:05, 1s | 200 | PASS live: CLEAN, DETERMINISTIC, clean 3 (under cap, dependent-care grace fully planned, grace over-planned), Dec-31 $0, Mar-15 $0, unknown $0, reminder null. No AI branch. |
| T3 traps only (no AI) | 07:56:06, <1s | 200 | PASS live: CLEAN, DETERMINISTIC, clean 3 (HSA rollover $2,100, under-cap $610, grace fully planned $1,250), $0 at risk, reminder null. No AI branch. |
| T4 unknown only (no AI) | 07:56:06, <1s | 200 | PASS live: REVIEW_NEEDED, DETERMINISTIC, unknown 4 (rule unknown $730, cap missing $900, unknown type $400, balance missing), Dec-31 $0, Mar-15 $0, unknown $2,030 separate, reminder null + next-step line. No AI branch. |
| T5 partial/mixed (AI) | 07:56:06, 4s | 200 | PASS live clean: REVIEW_NEEDED, AI_REMINDER, forfeit_dec31 2 (Ayesha $140, Chen $480), Dec-31 $620, Mar-15 $0, clean 1 (Dana trap), unknown 1 (Farah $730 separate); reminder lists only Ayesha/Chen with exact amounts/dates, Farah confirm-only, trap not claimed, plan-document-controls present, no invented numbers, no filed/claim/tax-advice claim, ends with exact human-review line. Prep re-run (75s+ spacing) still required before 5/5 claim. |
| T1 full demo roster (AI) | 07:57:25, 2s | 200 | PASS live clean: REVIEW_NEEDED, AI_REMINDER, 6 accounts, forfeit_dec31 2 ($140+$480), at_risk_mar15 1 (Bilal $350), Dec-31 $620, Mar-15 $350 separate, clean 2 (Dana + Eli traps), unknown 1 (Farah $730 separate); reminder exact per employee, Farah confirm-only, traps not claimed, plan-document-controls present, ends with exact human-review line. Prep re-run still required before 5/5 claim. |

## Prep run 2026-12-28 ~20:13-20:18 PST — ALL PASS, 5/5 enabled, screenshot staged

Stack: localhost HTTP 200, public tunnel HTTP 200 (plain curls, no repair needed).
T5 re-run 20:13:17 PST HTTP 200 (4s): REVIEW_NEEDED, AI_REMINDER,
forfeit_dec31 2 (Ayesha $140, Chen $480), at_risk_mar15 0, clean 1
(Dana HSA trap, never claimed), unknown 1 (Farah $730 separate,
confirm-only), Dec-31 at-risk $620, Mar-15 $0; reminder lists only
Ayesha/Chen, plan-document-controls present, no invented numbers,
no filed/claim/tax-advice claim, ends with exact human-review line.
PASS clean.
T1 re-run 20:14:41 PST (after 75s+ gap) HTTP 200 (2s):
REVIEW_NEEDED, AI_REMINDER, 6 accounts, forfeit_dec31 2
(Ayesha $140, Chen $480), at_risk_mar15 1 (Bilal $350),
Dec-31 $620, Mar-15 $350 separate, clean 2 (Dana + Eli traps,
never claimed), unknown 1 (Farah $730 separate, confirm-only);
reminder grounded per employee, plan-document-controls present,
ends with exact human-review line. PASS clean.
5/5 paragraph ENABLED in post-text-fsa.txt exactly per marker
(live-tests-so-far paragraph + optional block replaced), BOTH
staged and project copies (identical). Responses synced to
project tests/.
Public webhook T2 20:15:16 PST: HTTP 200, CLEAN, DETERMINISTIC,
clean 3, Dec-31 $0, Mar-15 $0, unknown $0, reminder null — PASS.
Localhost T2 re-run 20:15:20 PST after to restore response file
(HTTP 200, same result), synced to project copy.
Screenshot (prep): cloud-browser editor capture (light mode, Fsa28,
Zoom to Fit, sidebar collapsed, Production Checklist closed;
browser 1536x743), tight canvas crop 1324x360 from browser
snapshot, resized/padded on sampled canvas background to
fsa-wide-1080.jpg 2922x1080
(md5 6215042c2115623986d69d44c9d46165), saved in BOTH staged
and project dirs, eye-checked — all 16 elements (15 nodes +
green README sticky) readable in one wide frame, no UI chrome,
no error badges (red mark on Groq Chat Model is its node icon).
NOT published, NO GitHub repo — 21:00 PST publish run posts
post-text-fsa.txt (5/5 paragraph enabled) + this image,
CTA DM "FSA", repo ai-fsa-forfeiture-watcher. Never repeat
FSA Forfeiture Watcher / CTA "FSA" after tonight.
