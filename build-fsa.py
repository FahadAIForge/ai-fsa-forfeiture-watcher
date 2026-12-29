#!/usr/bin/env python3
"""Build the AI FSA Forfeiture Watcher n8n workflow JSON.

Three days before December 31, one employee was about to
lose $480 - not because she didn't spend it, but because
dependent-care money doesn't carry over like health FSA
money. Trigger: fsa-forfeiture-watcher webhook POST (one
employee benefit-account roster: employee, account type
health_fsa / dependent_care_fsa / hsa, balance, plan rule
carryover / grace_period / neither / unknown, plan
carryover cap, eligible expenses already incurred but not
yet claimed, eligible expenses planned before the grace
deadline) + a daily Schedule Trigger that runs the
labelled demo roster until a real benefits feed is
connected. Deterministic Code (integer cents) applies:
already-incurred unclaimed eligible expenses reduce the
balance first; health FSA carryover plan keeps only up to
the plan cap input (2026 IRS max $680, plan may set lower;
missing cap = UNKNOWN, never assume $680), excess
forfeited Dec 31; grace-period plan keeps the full balance
for expenses incurred by Mar 15, 2027, remainder after
planned eligible spend at risk on that later date, not
Dec 31; a plan offers carryover OR grace period OR
neither, never both; dependent-care FSA has NO carryover -
if the input says carryover, flag that carryover does not
apply and treat as Dec-31 forfeit unless grace (grace
allowed); HSA rolls over, $0 at risk; unknown plan rule /
missing balance / unknown account type = UNKNOWN, never
guessed. Dec-31 at-risk, Mar-15 at-risk and unknown
balance totals kept separate. AI (Groq) drafts ONLY the
HR reminder, only when an at-risk account is present, only
from verified numbers; it never files claims and never
gives tax advice. Clean/unknown-only rosters get the
deterministic report with reminder=null. The plan document
controls over defaults.

Verified 2026-12-27: 2026 health FSA contribution limit
$3,400, max carryover from 2026 plan year $680 (Rev. Proc.
2025-32), grace period up to 2.5 months (Mar 15 for a
calendar-year plan), carryover and grace period never
both, dependent-care FSA no carryover but grace period
allowed, dependent-care limit $7,500 from 2026
(https://www.capitolbenefits.com/fsa-year-end-deadlines-use-it-or-lose-it/
and https://beyondpayday.com/blog/fsa-use-it-or-lose-it-deadline).

Demo fixtures (python-verified, exact): (1) Ayesha health
FSA, carryover cap $680, balance $940, $120 eligible
already incurred unclaimed -> $820 after pending, $680
carries, $140 forfeited Dec 31 unless spent.
(2) Bilal health FSA, grace-period plan, balance $1,250,
$900 eligible planned in Feb -> $350 at risk Mar 15,
2027, $0 lost Dec 31. (3) Chen dependent-care FSA,
balance $480, plan neither -> full $480 forfeited Dec 31
(no-carryover trap). (4) Dana HSA $2,100 -> $0 at risk,
rolls over (trap). (5) Eli health FSA, carryover cap
$680, balance $610 -> all carries, $0 forfeited (trap).
UNKNOWN separate: Farah health FSA $730, plan rule
unknown, never guessed. Dec-31 at-risk $140+$480 = $620;
Mar-15 at-risk $350 separate; unknown $730 separate.
Statuses FORFEIT_DEC31 / AT_RISK_MAR15 / CLEAN / UNKNOWN;
overall REVIEW_NEEDED when any at-risk/unknown, else CLEAN.
"""
import json
import uuid

WORKFLOW_ID = "Fsa28"
WORKFLOW_NAME = "AI FSA Forfeiture Watcher"
WEBHOOK_PATH = "fsa-forfeiture-watcher"
GROQ_CREDENTIAL_ID = "7JX1ltl0qs1xrSEY"
WEBHOOK_ID = "e8a3c1d5-7f42-4b9e-9a6c-2d5f8b1e4a73"
ENDING = ("Draft for human review - nothing has been filed, "
          "no claim has been submitted and this is not tax advice.")


def nid():
    return str(uuid.uuid4())


VALIDATE_JS = """const body = $json.body || $json;
// Schedule Trigger runs carry no roster: fall back to the
// labelled demo roster so the daily run is runnable as-is.
// In live use the webhook forwards one benefit-account
// roster. Missing plan rule / cap / balance are kept
// missing on purpose - the watcher marks them UNKNOWN,
// never guesses, because the plan document controls.
const DEMO = {
  roster_label: 'Demo benefit accounts - Mon 28 Dec 2026',
  as_of_date: '2026-12-28',
  accounts: [
    {account_id: 'A1', employee: 'Ayesha', account_type: 'health_fsa', balance: 940, plan_rule: 'carryover', carryover_cap: 680, incurred_unclaimed_eligible: 120, planned_eligible_before_grace: 0},
    {account_id: 'A2', employee: 'Bilal', account_type: 'health_fsa', balance: 1250, plan_rule: 'grace_period', carryover_cap: null, incurred_unclaimed_eligible: 0, planned_eligible_before_grace: 900},
    {account_id: 'A3', employee: 'Chen', account_type: 'dependent_care_fsa', balance: 480, plan_rule: 'neither', carryover_cap: null, incurred_unclaimed_eligible: 0, planned_eligible_before_grace: 0},
    {account_id: 'A4', employee: 'Dana', account_type: 'hsa', balance: 2100, plan_rule: 'neither', carryover_cap: null, incurred_unclaimed_eligible: 0, planned_eligible_before_grace: 0},
    {account_id: 'A5', employee: 'Eli', account_type: 'health_fsa', balance: 610, plan_rule: 'carryover', carryover_cap: 680, incurred_unclaimed_eligible: 0, planned_eligible_before_grace: 0},
    {account_id: 'A6', employee: 'Farah', account_type: 'health_fsa', balance: 730, plan_rule: 'unknown', carryover_cap: null, incurred_unclaimed_eligible: 0, planned_eligible_before_grace: 0}
  ]
};
const hasAccounts = Array.isArray(body.accounts);
const src = hasAccounts ? body : DEMO;
const roster_label = (src.roster_label || 'Employee benefit accounts').toString().trim();
const as_of_date = (src.as_of_date || '2026-12-28').toString().trim();
const source = hasAccounts ? 'webhook' : 'schedule-demo';
function norm(v) {
  if (v === null || v === undefined) return null;
  const s = v.toString().trim().toLowerCase().replace(/[\\s-]+/g, '_');
  return s === '' ? null : s;
}
function cents(v) {
  return (typeof v === 'number' && isFinite(v)) ? Math.round(v * 100) : null;
}
if (!src.accounts.length) throw new Error('Invalid roster: accounts must be a non-empty array');
return src.accounts.map(function(x, i) {
  if (!x || !x.employee) throw new Error('Invalid roster: account #' + (i + 1) + ' needs an employee name');
  return {json: {
    seq: i, roster_label, as_of_date, source,
    account_id: x.account_id ? x.account_id.toString().trim() : 'A' + (i + 1),
    employee: x.employee.toString().trim(),
    account_type: norm(x.account_type),
    balance_cents: cents(x.balance),
    plan_rule: norm(x.plan_rule),
    carryover_cap_cents: cents(x.carryover_cap),
    incurred_unclaimed_cents: cents(x.incurred_unclaimed_eligible) || 0,
    planned_before_grace_cents: cents(x.planned_eligible_before_grace) || 0
  }};
});
"""

CHECK_JS = """// Deterministic per-account FSA forfeiture check - AI
// never touches this. Integer cents. Already-incurred
// unclaimed eligible expenses reduce the balance first.
// Health FSA carryover: keep only up to the plan cap input
// (missing cap = UNKNOWN, never assume $680), excess
// forfeited Dec 31. Grace period: full balance usable for
// expenses incurred by Mar 15, 2027; remainder after
// planned eligible spend at risk Mar 15, not Dec 31.
// Carryover OR grace OR neither, never both.
// Dependent-care FSA has NO carryover: input saying
// carryover is flagged and treated as Dec-31 forfeit
// unless grace. HSA rolls over, $0. Unknown plan rule /
// missing balance / unknown account type = UNKNOWN, never
// guessed. The plan document controls.
function money(c) { return c === null || c === undefined ? 'UNKNOWN' : '$' + (c / 100).toFixed(2); }
const TYPES = {health_fsa: 'health FSA', dependent_care_fsa: 'dependent-care FSA', hsa: 'HSA'};
return $input.all().map(function(item) {
  const e = item.json;
  const flags = [];
  const reasons = [];
  const unknown_reasons = [];
  let dec31_c = 0, mar15_c = 0, unknown_c = 0, carries_c = 0;
  const typeLabel = TYPES[e.account_type] || (e.account_type || 'unknown account type');
  const label = e.employee + ' (' + typeLabel + ')';
  const pending = Math.max(0, e.incurred_unclaimed_cents || 0);
  const planned = Math.max(0, e.planned_before_grace_cents || 0);
  let adjusted = null;
  if (e.balance_cents === null || e.balance_cents < 0) {
    unknown_reasons.push('balance is missing or invalid, so forfeiture cannot be checked');
  } else {
    adjusted = Math.max(0, e.balance_cents - pending);
    if (pending > 0) {
      flags.push(label + ' balance ' + money(e.balance_cents) + ' less ' + money(pending)
        + ' eligible already incurred but not yet claimed = ' + money(adjusted) + ' before forfeiture math');
      if (pending > e.balance_cents) flags.push(label + ' pending eligible expenses exceed the balance - adjusted balance floored at $0.00, confirm the figures');
    }
  }
  if (!TYPES[e.account_type]) {
    unknown_reasons.push('account type "' + (e.account_type || 'missing') + '" is not health_fsa, dependent_care_fsa or hsa');
  } else if (adjusted !== null) {
    if (e.account_type === 'hsa') {
      carries_c = adjusted;
      flags.push(label + ' HSA balance ' + money(adjusted) + ' rolls over - $0 at risk, no Dec 31 forfeiture');
    } else if (e.plan_rule === 'carryover' && e.account_type === 'dependent_care_fsa') {
      dec31_c = adjusted;
      reasons.push('dependent-care FSA has no carryover - carryover does not apply to this account, so the full '
        + money(adjusted) + ' is forfeited Dec 31 unless the plan actually offers a grace period (confirm the plan document)');
      flags.push(label + ' FORFEIT_DEC31 - carryover does not apply to dependent-care FSA, ' + money(dec31_c) + ' forfeited Dec 31');
    } else if (e.plan_rule === 'carryover') {
      if (e.carryover_cap_cents === null || e.carryover_cap_cents < 0) {
        unknown_reasons.push('carryover plan but the plan carryover cap was not supplied - the cap is never assumed to be $680');
      } else if (adjusted > e.carryover_cap_cents) {
        carries_c = e.carryover_cap_cents;
        dec31_c = adjusted - e.carryover_cap_cents;
        reasons.push('carryover plan cap ' + money(e.carryover_cap_cents) + ': ' + money(carries_c)
          + ' carries into 2027, excess ' + money(dec31_c) + ' forfeited Dec 31 unless spent on eligible expenses first');
        flags.push(label + ' FORFEIT_DEC31 - ' + money(adjusted) + ' after pending, cap ' + money(e.carryover_cap_cents)
          + ', ' + money(dec31_c) + ' forfeited Dec 31');
      } else {
        carries_c = adjusted;
        flags.push(label + ' balance ' + money(adjusted) + ' is at or under the carryover cap '
          + money(e.carryover_cap_cents) + ' - all carries, $0 forfeited');
      }
    } else if (e.plan_rule === 'grace_period') {
      mar15_c = Math.max(0, adjusted - planned);
      if (mar15_c > 0) {
        reasons.push('grace-period plan: $0 lost Dec 31, full ' + money(adjusted)
          + ' usable for eligible expenses incurred by Mar 15, 2027; after ' + money(planned)
          + ' planned eligible spend, ' + money(mar15_c) + ' still at risk on Mar 15, 2027');
        flags.push(label + ' AT_RISK_MAR15 - ' + money(adjusted) + ' grace balance less ' + money(planned)
          + ' planned = ' + money(mar15_c) + ' at risk Mar 15, 2027, $0 Dec 31');
      } else {
        flags.push(label + ' grace-period plan: ' + money(planned) + ' planned eligible spend covers the '
          + money(adjusted) + ' balance - $0 at risk Dec 31 and $0 at risk Mar 15, 2027');
      }
    } else if (e.plan_rule === 'neither') {
      dec31_c = adjusted;
      if (dec31_c > 0) {
        reasons.push('plan offers neither carryover nor grace period, so the full ' + money(dec31_c)
          + ' is forfeited Dec 31 unless spent on eligible expenses first'
          + (e.account_type === 'dependent_care_fsa' ? ' (dependent-care FSA has no carryover)' : ''));
        flags.push(label + ' FORFEIT_DEC31 - neither carryover nor grace, full ' + money(dec31_c) + ' forfeited Dec 31');
      } else {
        flags.push(label + ' balance after pending is $0.00 - nothing to forfeit');
      }
    } else {
      unknown_reasons.push('plan rule is "' + (e.plan_rule || 'missing')
        + '" - whether this plan offers carryover, a grace period or neither must be confirmed from the plan document, never guessed');
    }
  }
  if (unknown_reasons.length) {
    dec31_c = 0; mar15_c = 0;
    unknown_c = adjusted === null ? 0 : adjusted;
    flags.push(label + ' UNKNOWN - ' + unknown_reasons.join('; ') + '; balance '
      + (adjusted === null ? 'UNKNOWN' : money(adjusted))
      + ' kept separate from the Dec-31 and Mar-15 at-risk totals, never guessed');
  }
  const status = unknown_reasons.length ? 'UNKNOWN'
    : (dec31_c > 0 ? 'FORFEIT_DEC31' : (mar15_c > 0 ? 'AT_RISK_MAR15' : 'CLEAN'));
  if (status === 'CLEAN' && !flags.length) flags.push(label + ' CLEAN - $0 at risk');
  const action_item = status === 'FORFEIT_DEC31'
    ? label + ': ' + money(dec31_c) + ' forfeited Dec 31 unless spent on eligible expenses first - ' + reasons.join('; ')
    : (status === 'AT_RISK_MAR15'
      ? label + ': ' + money(mar15_c) + ' at risk Mar 15, 2027 ($0 lost Dec 31) - ' + reasons.join('; ')
      : (status === 'UNKNOWN'
        ? label + ': confirm ' + unknown_reasons.join('; ') + ' - balance '
          + (adjusted === null ? 'UNKNOWN' : money(adjusted))
          + ' is kept separate from the at-risk totals, never guessed'
        : null));
  const line = label + ': balance ' + money(e.balance_cents)
    + (pending > 0 && adjusted !== null ? ', ' + money(adjusted) + ' after pending claims' : '')
    + ', ' + status
    + (status === 'FORFEIT_DEC31' ? ' (' + money(dec31_c) + ' Dec 31)' : '')
    + (status === 'AT_RISK_MAR15' ? ' (' + money(mar15_c) + ' Mar 15, 2027)' : '')
    + (status === 'UNKNOWN' ? ' (' + money(unknown_c) + ' unknown, separate)' : '');
  return {json: Object.assign({}, e, {
    status, flags, action_item, account_line: line,
    reasons, unknown_reasons,
    adjusted_balance_cents: adjusted,
    dec31_at_risk_cents: dec31_c, mar15_at_risk_cents: mar15_c,
    unknown_balance_cents: unknown_c, carries_over_cents: carries_c,
    balance_amount: e.balance_cents === null ? null : e.balance_cents / 100,
    adjusted_balance_amount: adjusted === null ? null : adjusted / 100,
    dec31_at_risk_amount: dec31_c / 100,
    mar15_at_risk_amount: mar15_c / 100,
    unknown_balance_amount: unknown_c / 100,
    carries_over_amount: carries_c / 100
  })};
});
"""

TOTALS_JS = """const meta = $('Validate Accounts').first().json;
// Merge Accounts appends FORFEIT_DEC31 / AT_RISK_MAR15 /
// CLEAN / UNKNOWN (+fallback). Dedupe by account_id,
// restore roster order, then deterministic totals in
// integer cents. Dec-31 at-risk, Mar-15 at-risk and
// unknown balance are kept separate - never merged, never
// guessed. AI HR reminder runs ONLY when an at-risk
// account is present; clean/unknown-only rosters return
// the deterministic report with reminder=null and a clear
// next-step line. The plan document controls; nothing is
// filed and this is not tax advice.
const seen = {};
const accounts = [];
$input.all().forEach(function(i) {
  const t = i.json;
  if (t && t.account_id && !seen[t.account_id]) { seen[t.account_id] = true; accounts.push(t); }
});
if (!accounts.length) throw new Error('FSA check failed: no accounts reached the report');
accounts.sort(function(a, b) { return a.seq - b.seq; });
function money(c) { return '$' + (c / 100).toFixed(2); }
function sum(key) { return accounts.reduce(function(s, t) { return s + (t[key] || 0); }, 0); }
function count(status) { return accounts.filter(function(t) { return t.status === status; }).length; }
const dec31_c = sum('dec31_at_risk_cents');
const mar15_c = sum('mar15_at_risk_cents');
const unknown_c = sum('unknown_balance_cents');
const atRisk = accounts.filter(function(t) { return t.status === 'FORFEIT_DEC31' || t.status === 'AT_RISK_MAR15'; });
const review = accounts.filter(function(t) { return t.status !== 'CLEAN'; });
const verdict = review.length ? 'REVIEW_NEEDED' : 'CLEAN';
const reminder_route = atRisk.length ? 'AI_REMINDER' : 'DETERMINISTIC';
const flags = [];
accounts.forEach(function(t) { t.flags.forEach(function(f) { flags.push(f); }); });
const totals = {
  accounts_total: accounts.length,
  forfeit_dec31_count: count('FORFEIT_DEC31'),
  at_risk_mar15_count: count('AT_RISK_MAR15'),
  clean_count: count('CLEAN'),
  unknown_count: count('UNKNOWN'),
  dec31_at_risk_total: dec31_c / 100,
  mar15_at_risk_total: mar15_c / 100,
  unknown_balance_total: unknown_c / 100,
  as_of_date: meta.as_of_date
};
const at_risk_lines = atRisk.map(function(t) { return t.action_item; });
const confirm_lines = review.filter(function(t) { return t.status === 'UNKNOWN'; })
  .map(function(t) { return t.action_item; });
const action_lines = review.map(function(t) { return t.action_item; });
const reminder_context = 'Roster: ' + meta.roster_label + '. As of ' + meta.as_of_date
  + '. ' + accounts.length + ' accounts checked. Forfeited Dec 31: ' + totals.forfeit_dec31_count
  + ' accounts, ' + money(dec31_c) + ' at risk Dec 31. At risk Mar 15, 2027: ' + totals.at_risk_mar15_count
  + ' accounts, ' + money(mar15_c) + ' at risk Mar 15, 2027 (kept separate from the Dec-31 total). Clean: '
  + totals.clean_count + ' (including any HSA that rolls over and any balance at or under its carryover cap at $0 - do not claim them). Unknown: '
  + totals.unknown_count + ' (unknown balance total ' + money(unknown_c)
  + ', kept separate from both at-risk totals, never guessed).'
  + ' At-risk list (the ONLY employees to remind about money at risk): '
  + (at_risk_lines.length ? at_risk_lines.join('; ') : 'none') + '.'
  + ' Confirm list (plan rule/cap/balance/type to confirm from the plan document, do NOT put these on the at-risk list and do NOT add their balances to either at-risk total): '
  + (confirm_lines.length ? confirm_lines.join('; ') : 'none') + '.';
const next_step = verdict === 'CLEAN'
  ? 'No action needed on this roster: no balance is at risk as entered, including any HSA that rolls over, any balance at or under its carryover cap, and any grace balance fully covered by planned eligible spend. The plan document controls.'
  : (atRisk.length
    ? 'HR reminder draft below. Nothing has been filed, no claim has been submitted and this is not tax advice - check each plan document, then remind each at-risk employee yourself before their deadline.'
    : 'Next step: no verified at-risk amount on this roster, but review is still needed - ' + confirm_lines.join('; ') + '. Nothing has been filed, no claim has been submitted and this is not tax advice. The plan document controls.');
return [{json: {
  roster_label: meta.roster_label, as_of_date: meta.as_of_date,
  source: meta.source, accounts: accounts,
  account_lines: accounts.map(function(t) { return t.account_line; }),
  at_risk_lines: at_risk_lines, action_lines: action_lines,
  totals: totals, verdict: verdict, reminder_route: reminder_route,
  flags: flags, reminder_context: reminder_context,
  hr_reminder: null, next_step: next_step,
  note: verdict === 'REVIEW_NEEDED'
    ? 'Review needed before Dec 31: ' + money(dec31_c) + ' forfeited Dec 31 across '
      + totals.forfeit_dec31_count + ' account(s), ' + money(mar15_c)
      + ' at risk Mar 15, 2027 across ' + totals.at_risk_mar15_count + ' account(s) (kept separate), '
      + totals.unknown_count + ' unknown (balance ' + money(unknown_c)
      + ' kept separate, never guessed), ' + totals.clean_count
      + ' clean. Nothing has been filed, no claim has been submitted and this is not tax advice; the plan document controls.'
    : 'Clean roster as of ' + meta.as_of_date + ': all ' + accounts.length
      + ' accounts check out as entered, $0 at risk. Nothing has been filed and no claim has been submitted.'
}}];
"""

PARSE_JS = """// AI Agent output {output: '<json>'} for the flagged
// roster - recover the HR reminder draft and re-attach it
// to the checked roster. Every number always comes from
// FSA Totals Check, never the AI. The reminder is a draft
// for a human to review - nothing is filed, no claim is
// submitted, this is not tax advice, and the plan document
// controls.
const base = $('FSA Totals Check').first().json;
function textOf(raw) {
  if (typeof raw === 'string') return raw.trim();
  if (raw && typeof raw === 'object') return (raw.output || raw.text || raw.message || '').toString().trim();
  return '';
}
let raw = textOf($json.output);
raw = raw.replace(/```json/gi, '').replace(/```/g, '').trim();
let parsed = null;
try { parsed = JSON.parse(raw); } catch (e) {
  const m = raw.match(/\\{[\\s\\S]*\\}/);
  if (m) { try { parsed = JSON.parse(m[0]); } catch (e2) { parsed = null; } }
}
let draft = parsed && parsed.hr_reminder ? parsed.hr_reminder.toString().trim() : '';
const fallback = 'HR reminder draft for this benefit-account roster: ' + base.at_risk_lines.join('; ')
  + '. Dec-31 at-risk total $' + base.totals.dec31_at_risk_total.toFixed(2)
  + '; Mar-15, 2027 at-risk total $' + base.totals.mar15_at_risk_total.toFixed(2) + ' (kept separate). '
  + (base.action_lines.length > base.at_risk_lines.length
    ? 'Also confirm: ' + base.action_lines.filter(function(l) { return base.at_risk_lines.indexOf(l) === -1; }).join('; ') + '. '
    : '')
  + 'The plan document controls. '
  + 'Draft for human review - nothing has been filed, no claim has been submitted and this is not tax advice.';
return {json: Object.assign({}, base, {hr_reminder: draft || fallback})};
"""

BUILD_REPORT_JS = """const d = $json;
function esc(v) {
  return (v === null || v === undefined ? '-' : v.toString())
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}
function money(v) { return v === null || v === undefined ? 'UNKNOWN' : '$' + v.toFixed(2); }
const rows = d.accounts.map(function(t) {
  return '<tr><td>' + esc(t.employee) + '</td><td>' + esc(t.account_type || '-') + '</td><td>'
    + money(t.balance_amount) + '</td><td>' + money(t.adjusted_balance_amount) + '</td><td>'
    + esc(t.plan_rule || '-') + '</td><td>' + esc(t.status) + '</td><td>'
    + (t.status === 'FORFEIT_DEC31' ? money(t.dec31_at_risk_amount) + ' Dec 31'
      : t.status === 'AT_RISK_MAR15' ? money(t.mar15_at_risk_amount) + ' Mar 15, 2027'
      : t.status === 'UNKNOWN' ? 'unknown ' + money(t.unknown_balance_amount) + ' (separate)' : '-')
    + '</td><td>' + esc(t.flags.join('; ') || '-') + '</td></tr>';
}).join('');
const t = d.totals;
const html = '<!DOCTYPE html><html><head><meta charset="utf-8"><title>FSA Forfeiture Watch - ' + esc(d.roster_label) + '</title></head><body>'
  + '<h1>FSA Forfeiture Watch</h1>'
  + '<p>' + esc(d.roster_label) + ' | As of: ' + esc(d.as_of_date) + ' | Verdict: ' + d.verdict + '</p>'
  + '<p><strong>' + money(t.dec31_at_risk_total) + ' forfeited Dec 31 (' + t.forfeit_dec31_count
  + ' account(s)). ' + money(t.mar15_at_risk_total) + ' at risk Mar 15, 2027 (' + t.at_risk_mar15_count
  + ' account(s), kept separate). ' + t.clean_count + ' clean, ' + t.unknown_count + ' unknown (balance '
  + money(t.unknown_balance_total) + ' kept separate, never guessed).</strong></p>'
  + '<table border="1" cellpadding="6"><tr><th>Employee</th><th>Account</th><th>Balance</th><th>After pending</th><th>Plan rule</th><th>Status</th><th>At risk</th><th>Flags</th></tr>' + rows + '</table>'
  + (d.hr_reminder ? '<p><em>' + esc(d.hr_reminder) + '</em></p>' : '<p><em>' + esc(d.next_step) + '</em></p>')
  + '<p><small>Deterministic code decides in integer cents: already-incurred unclaimed eligible expenses reduce the balance first; health FSA carryover keeps only up to the plan cap input (2026 IRS max $680, missing cap = UNKNOWN, never assumed), excess forfeited Dec 31; grace-period plan keeps the full balance for expenses incurred by Mar 15, 2027, remainder after planned eligible spend at risk Mar 15, not Dec 31; carryover OR grace OR neither, never both; dependent-care FSA has no carryover (input saying carryover is flagged and treated as Dec-31 forfeit unless grace); HSA rolls over, $0 at risk. Unknown plan rule, missing balance or unknown account type = UNKNOWN, never guessed, kept separate from both at-risk totals. AI only drafts the HR reminder from the verified numbers when an at-risk account is present. Nothing is filed, no claim is submitted and this is not tax advice; the plan document controls over defaults.</small></p>'
  + '</body></html>';
return [{json: Object.assign({}, d, {report_html: html})}];
"""

LOG_JS = """const d = $json;
return [{json: {
  logged: true,
  roster_label: d.roster_label,
  as_of_date: d.as_of_date,
  source: d.source,
  verdict: d.verdict,
  totals: d.totals,
  flags: d.flags,
  summary: 'FSA forfeiture watch ' + d.roster_label + ': ' + d.verdict + ', $'
    + d.totals.dec31_at_risk_total + ' forfeited Dec 31, $'
    + d.totals.mar15_at_risk_total + ' at risk Mar 15, 2027, '
    + d.totals.clean_count + ' clean, ' + d.totals.unknown_count
    + ' unknown (balance $' + d.totals.unknown_balance_total
    + ' kept separate).'
}}];
"""

DRAFT_PROMPT = (
    "={{ '<context>You draft a short HR reminder for one employee benefit-account roster checked by deterministic code - you did NOT decide any number, and you must never say anything has been filed or any claim submitted, and never give tax advice. The plan document controls. Use ONLY the verified numbers and lists given; never invent a number, name or fact that is not in the input. The at-risk list is the ONLY employees to remind about money at risk, each with their exact amount and exact deadline date (Dec 31 or Mar 15, 2027 - never mix the two totals). Unknown accounts go on a separate confirm list only, never on the at-risk list, and their balances are never added to either at-risk total. Clean accounts, including any HSA that rolls over or balance at or under its carryover cap, are never claimed.</context>'"
    " + '<task>Return ONLY one JSON object, no markdown, no fences, no commentary, with flat keys: verdict, hr_reminder.</task>'"
    " + '<input>Verdict: ' + $json.verdict + ' | ' + $json.reminder_context + '</input>'"
    " + '<rules>verdict must be exactly the verdict given. hr_reminder: under 190 words, plain and direct, addressed to HR who will remind each employee. List each at-risk-list employee with their account type, the reason in a few words, their exact at-risk amount and its exact deadline date, then the Dec-31 at-risk total and the Mar-15, 2027 at-risk total separately. Then name each confirm-list employee only as a plan detail to confirm, with their balance kept separate and no at-risk amount for them. Say the plan document controls. Never add a number or fact not in the input. End with exactly: " + ENDING + "</rules>' }}"
)

STICKY = """## AI FSA Forfeiture Watcher (demo roster - schedule runs labelled demo)
Three days before December 31, one employee was about to lose $480 - not because she didn't spend it, but because dependent-care money doesn't carry over like health FSA money. Roster Webhook POST /fsa-forfeiture-watcher ({roster_label, as_of_date, accounts:[{account_id, employee, account_type: health_fsa|dependent_care_fsa|hsa, balance, plan_rule: carryover|grace_period|neither|unknown, carryover_cap, incurred_unclaimed_eligible, planned_eligible_before_grace}]}) + daily Schedule (07:00, demo roster until a real benefits feed is connected). Deterministic Code in integer cents: already-incurred unclaimed eligible expenses reduce the balance first (Ayesha $940 - $120 pending = $820); health FSA carryover keeps only up to the plan cap input (cap $680, missing cap = UNKNOWN, never assume $680), excess $140 forfeited Dec 31; grace-period plan keeps the full balance to Mar 15, 2027 (Bilal $1,250 - $900 planned = $350 at risk Mar 15, $0 Dec 31); carryover OR grace OR neither, never both; dependent-care FSA has NO carryover (Chen $480, neither = full $480 forfeited Dec 31; input saying carryover is flagged, treated as Dec-31 forfeit unless grace); HSA rolls over (Dana $2,100, $0 trap); balance at/under cap all carries (Eli $610 under $680, $0 trap). Unknown plan rule = UNKNOWN, never guessed (Farah $730 separate). Dec-31 at-risk $620, Mar-15 at-risk $350 separate, unknown $730 separate. AI (Groq) drafts the HR reminder ONLY when an at-risk account is present, only from verified numbers; clean/unknown-only rosters get the deterministic report, reminder=null. Nothing filed, no claim submitted, not tax advice; the plan document controls."""


def switch_rule(status, field="status"):
    return {
        "conditions": {
            "options": {"caseSensitive": True, "leftValue": "",
                        "typeValidation": "loose", "version": 2},
            "conditions": [{
                "id": str(uuid.uuid4()),
                "leftValue": "={{ $json." + field + " }}",
                "rightValue": status,
                "operator": {"type": "string", "operation": "equals"},
            }],
            "combinator": "and",
        },
        "renameOutput": True,
        "outputKey": status,
    }


def node(name, ntype, version, x, y, params, extra=None):
    n = {"id": nid(), "name": name, "type": ntype, "typeVersion": version,
         "position": [x, y], "parameters": params}
    if extra:
        n.update(extra)
    return n


def build():
    nodes = [
        node("README Note", "n8n-nodes-base.stickyNote", 1, 0, 0,
             {"color": 4, "content": STICKY, "height": 400, "width": 680}),
        node("Daily Schedule (07:00 demo)", "n8n-nodes-base.scheduleTrigger", 1.2, 0, 460,
             {"rule": {"interval": [{"field": "cronExpression",
                                     "expression": "0 7 * * *"}]}},
             {"notes": "Daily FSA forfeiture watch 07:00. Runs the labelled demo benefit-account roster until a real benefits feed is connected; live rosters arrive on the webhook."}),
        node("Roster Webhook", "n8n-nodes-base.webhook", 2, 0, 680,
             {"httpMethod": "POST", "options": {}, "path": WEBHOOK_PATH,
              "responseMode": "responseNode"},
             {"notes": "POST one employee benefit-account roster here (JSON): {roster_label: 'Benefit accounts', as_of_date: '2026-12-28', accounts: [{account_id: 'A1', employee: 'Ayesha', account_type: 'health_fsa', balance: 940, plan_rule: 'carryover', carryover_cap: 680, incurred_unclaimed_eligible: 120, planned_eligible_before_grace: 0}, ...]}. Unknown plan rule / missing cap / missing balance = UNKNOWN, never guessed. Nothing is filed, no claim submitted, not tax advice; the plan document controls.",
              "webhookId": WEBHOOK_ID}),
        node("Validate Accounts", "n8n-nodes-base.code", 2, 280, 560,
             {"jsCode": VALIDATE_JS}),
        node("Check Forfeiture Risk", "n8n-nodes-base.code", 2, 520, 560,
             {"jsCode": CHECK_JS}),
        node("Route by Status", "n8n-nodes-base.switch", 3.2, 760, 560,
             {"mode": "rules",
              "rules": {"values": [switch_rule("FORFEIT_DEC31"),
                                   switch_rule("AT_RISK_MAR15"),
                                   switch_rule("CLEAN"),
                                   switch_rule("UNKNOWN")]},
              "options": {"fallbackOutput": "extra",
                          "renameFallbackOutput": True,
                          "fallbackOutputKey": "UNKNOWN"}}),
        node("Merge Accounts", "n8n-nodes-base.merge", 3, 1000, 560,
             {"mode": "append", "numberInputs": 5, "options": {}}),
        node("FSA Totals Check", "n8n-nodes-base.code", 2, 1240, 560,
             {"jsCode": TOTALS_JS}),
        node("Route by Verdict", "n8n-nodes-base.switch", 3.2, 1480, 560,
             {"mode": "rules",
              "rules": {"values": [switch_rule("DETERMINISTIC", "reminder_route"),
                                   switch_rule("AI_REMINDER", "reminder_route")]},
              "options": {"fallbackOutput": "extra",
                          "renameFallbackOutput": True,
                          "fallbackOutputKey": "AI_REMINDER"}}),
        node("AI HR Reminder Draft", "@n8n/n8n-nodes-langchain.agent", 3.1, 1720, 300,
             {"promptType": "define", "text": DRAFT_PROMPT,
              "options": {"systemMessage": "You draft a short HR reminder for one flagged benefit-account roster, only from the verified numbers and lists given. At-risk list only for money at risk, each with exact amount and deadline date; unknown accounts are confirm items only, balances kept separate; clean accounts are never claimed. Never say anything was filed or any claim submitted; never give tax advice; the plan document controls; never invent numbers. Return ONLY the JSON object - no markdown, no fences, no extra commentary."}}),
        node("Parse Reminder", "n8n-nodes-base.code", 2, 1960, 300,
             {"jsCode": PARSE_JS, "mode": "runOnceForEachItem"}),
        node("Merge Results", "n8n-nodes-base.merge", 3, 2200, 560,
             {"mode": "append", "numberInputs": 2, "options": {}}),
        node("Build FSA Report", "n8n-nodes-base.code", 2, 2440, 560,
             {"jsCode": BUILD_REPORT_JS}),
        node("Respond — FSA Watch", "n8n-nodes-base.respondToWebhook", 1.1, 2680, 560,
             {"respondWith": "text",
              "responseBody": "={{ JSON.stringify($json) }}",
              "options": {"responseHeaders": {"entries": [
                  {"name": "Content-Type", "value": "application/json; charset=utf-8"}]}}}),
        node("Log Run Summary", "n8n-nodes-base.code", 2, 2920, 560,
             {"jsCode": LOG_JS}),
        node("Groq Chat Model", "@n8n/n8n-nodes-langchain.lmChatGroq", 1, 1720, 60,
             {"model": "openai/gpt-oss-120b",
              "options": {"temperature": 0.3, "maxTokensToSample": 8000}},
             {"credentials": {"groqApi": {"id": GROQ_CREDENTIAL_ID, "name": "Groq account"}}}),
    ]

    connections = {}
    for src, dst, inp in [
        ("Daily Schedule (07:00 demo)", "Validate Accounts", 0),
        ("Roster Webhook", "Validate Accounts", 0),
        ("Validate Accounts", "Check Forfeiture Risk", 0),
        ("Check Forfeiture Risk", "Route by Status", 0),
        ("Merge Accounts", "FSA Totals Check", 0),
        ("FSA Totals Check", "Route by Verdict", 0),
        ("AI HR Reminder Draft", "Parse Reminder", 0),
        ("Parse Reminder", "Merge Results", 0),
        ("Merge Results", "Build FSA Report", 0),
        ("Build FSA Report", "Respond — FSA Watch", 0),
        ("Respond — FSA Watch", "Log Run Summary", 0),
    ]:
        connections.setdefault(src, {"main": [[]]})
        connections[src]["main"][0].append({"index": inp, "node": dst, "type": "main"})
    connections["Route by Status"] = {"main": [
        [{"index": i, "node": "Merge Accounts", "type": "main"}] for i in range(5)
    ]}
    # DETERMINISTIC (CLEAN, or UNKNOWN-only) skips the AI:
    # reminder stays null, next_step carries the action.
    # AI_REMINDER (any at-risk) + fallback go to the AI draft.
    connections["Route by Verdict"] = {"main": [
        [{"index": 1, "node": "Merge Results", "type": "main"}],
        [{"index": 0, "node": "AI HR Reminder Draft", "type": "main"}],
        [{"index": 0, "node": "AI HR Reminder Draft", "type": "main"}],
    ]}
    connections["Groq Chat Model"] = {"ai_languageModel": [
        [{"index": 0, "node": "AI HR Reminder Draft", "type": "ai_languageModel"}],
    ]}

    return {"id": WORKFLOW_ID, "active": True, "connections": connections,
            "name": WORKFLOW_NAME, "nodes": nodes, "pinData": {},
            "settings": {"executionOrder": "v1"}}


if __name__ == "__main__":
    wf = build()
    out = "/home/hatch/workspace/projects/ai-fsa-forfeiture-watcher/fsa.json"
    with open(out, "w") as f:
        json.dump(wf, f, indent=1, ensure_ascii=False)
    print("wrote", out, "nodes:", len(wf["nodes"]), "id:", wf["id"])
    print("webhookId:", WEBHOOK_ID)
