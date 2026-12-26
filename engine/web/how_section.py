"""Builds the "How this works" section, checked-deals table and methodology note as plain HTML,
so the page can be read even if JavaScript does not run."""
import json
import os
from datetime import date
from html import escape as e

from health_rules import CHECKS, LABELS, LONG_STOP_DAYS, RECHECK_DAYS, recheck_due, score

REPO = "https://github.com/kevinlp-terminal/kevinlp-terminal.github.io"
CSS = {l: c for l, c, _ in LABELS}
RCSS = {"CLEAR": "g", "OPEN": "c", "WARNING": "am", "FAILED": "rd"}


def fd(s):
    d = date.fromisoformat(s)
    return f"{d.day} {d:%b %Y}"


def a(url, text):
    return f'<a href="{e(url)}" target="_blank" rel="noopener">{e(text)}</a>'


def badge(label):
    return f'<span class="badge {CSS[label]}">{label}</span>'


def row(d, today):
    label, checks = score(d, today)
    due = '<div class="badge stale">RE-CHECK DUE</div>' if recheck_due(d, today) else ""
    names = {k: n for k, n, _ in CHECKS}
    why = "".join(f'<div><b>{names[k]}:</b> <span class="{RCSS[r]}">{r}</span>. {e(t)}</div>' for k, (r, t) in checks.items()) \
        or "<div>Not scored: the deal is over.</div>"
    asof = d.get("status_note") or fd(d["status_date"])
    links = "".join(f"<li>{a(u, t)}</li>" for t, u in d["sources"])
    return (f'<tr><td class="w1" data-l="Deal"><b class="wh">{e(d["target"])}</b><br>Bidder: {e(d["bidder"])}<br><span class="gr">{d["region"]}</span></td>'
            f'<td data-l="Announced">{fd(d["announced"])}</td>'
            f'<td class="w1" data-l="Latest status">{e(d["status"])}<div class="gr">Source: {e(asof)}</div></td>'
            f'<td data-l="Deal health">{badge(label)}{due}</td>'
            f'<td class="w2" data-l="Why">{why}</td>'
            f'<td class="w1" data-l="Documents"><ul>{links}</ul></td></tr>')


def build(snap, base, today=None):
    today = today or date.today()
    deals = json.load(open(os.path.join(base, "checked_deals.json"), encoding="utf-8"))
    total = len(snap["deals"])
    last = {}
    for p in snap["prices"]:
        last[p["id"]] = max(last.get(p["id"], ""), p["date"])
    pend = [d for d in snap["deals"] if d["status"] == "Pending"]
    old = sum(1 for d in pend if d["id"] not in last or (today - date.fromisoformat(last[d["id"]])).days > 7)
    checked = fd(max(d["checked"] for d in deals))
    labels = "".join(f"<tr><td>{badge(l)}</td><td>{e(r)}</td></tr>" for l, _, r in LABELS)
    rules = "".join(f'<h3>{e(n)}</h3><ul>' + "".join(
        f'<li><span class="{RCSS[r]}">{r}</span>: {e(t)}</li>' for r, t in m.items() if t != "Not used for this check.") + "</ul>"
        for _, n, m in CHECKS)
    return f"""<section id="how">
<h2>HOW THIS WORKS</h2>
<div class="how">
<div><h3>Sources</h3><p>UK: Rule 2.7 firm offer announcements and other RNS notices. US: SEC filings, mainly 8-Ks and 10-Qs. Both: company press releases and regulators' decisions. Share prices come from Yahoo Finance.</p></div>
<div><h3>How often it updates</h3><p>Share prices are scheduled to refresh four times each weekday. <b class="wh">Deal statuses and the checks below are updated by hand, with no fixed schedule.</b> The table was last checked on {checked}.</p></div>
<div><h3>How deal health is scored</h3><p>Four checks against public documents: shareholder vote, financing, regulators and termination risk. Each is CLEAR, OPEN, WARNING or FAILED, and the worst one sets the label. Share prices play no part.</p></div>
<div><h3>Limits</h3><p>Coverage is incomplete and updates can be late. There is no non-public information. A deal can change after its last check, so open the documents before relying on a label. Only {len(deals)} of the {total} deals on this site have been scored this way.</p></div>
</div>
<div class="scroll"><table class="lab"><tr><th>LABEL</th><th>RULE (first match from the top)</th></tr>{labels}</table></div>
<h2>DEAL HEALTH: {len(deals)} CHECKED DEALS</h2>
<p class="note">A sample chosen to show different stages, not a ranking. Labels with no deal in the table are simply not in use today.</p>
<div class="scroll"><table class="chk"><tr><th>DEAL</th><th>ANNOUNCED</th><th>LATEST STATUS</th><th>DEAL HEALTH</th><th>WHY</th><th>DOCUMENTS</th></tr>
{"".join(row(d, today) for d in deals)}</table></div>
<p><b class="wh">Check one yourself: Silicon Labs.</b> Open the February announcement for the price and the financing wording, the May 8-K for the expired US waiting period, and the Q3 10-Q for the vote and the approvals still required. Then apply the rules above.</p>
<details class="th" id="methodology"><summary>METHODOLOGY NOTE</summary><div class="box">
<h3>Scoring rules</h3><p>Every live deal gets the four checks below. FAILED on any check makes it AT RISK. Otherwise WARNING makes it WATCH, OPEN makes it WAITING, and four CLEARs make it ON TRACK. Closed and terminated deals are labelled COMPLETED or ENDED and are not scored.</p>
{rules}
<p>Results are entered by hand from the documents linked beside each deal. The one automatic part is the deadline: the site compares it with today's date each time it rebuilds, warning at {LONG_STOP_DAYS} days. A live deal shows RE-CHECK DUE when its last check is more than {RECHECK_DAYS} days old or a date it was waiting for has passed.</p>
<h3>The price signal is separate</h3><p>The HLTH screen covers every live deal with a logged price and looks only at the share price. It can disagree with deal health. The first match applies:</p>
<ul><li>ABOVE OFFER: the share price is higher than the offer.</li>
<li>RED: the spread is 10% or more, or it is 2 or more standard deviations above its own average, or implied probability is under 70%.</li>
<li>AMBER: the same tests at 5%, 1 standard deviation and 85%.</li><li>GREEN: none of these.</li></ul>
<p>Spread is offer value / share price - 1. Implied probability is (price - fallback) / (offer - fallback), where the fallback is normally the share price before the bid. It is a rough market measure, not a forecast.</p>
<h3>Every data source</h3>
<ul><li>UK announcements: RNS, read through Investegate, company websites and other sites that republish RNS.</li>
<li>US filings: SEC EDGAR (8-K, 10-Q, proxy statements and prospectuses).</li>
<li>Company press releases and investor pages.</li>
<li>Regulators' decisions, or a published summary where the original could not be linked.</li>
<li>Takeover Panel disclosure table, used for some UK completions.</li>
<li>Share prices: Yahoo Finance daily closes, with some entered by hand.</li>
<li>Press and data sites for the wider database. Most US rows were compiled from a DealRoom list and have not been checked one by one against SEC filings.</li></ul>
<h3>What the tracker does not cover</h3>
<ul><li>Every UK or US takeover. The US list is limited to larger deals, mostly $1bn or more.</li>
<li>Private company deals, minority stakes and asset sales.</li>
<li>Non-public information, broker research, rumours, or how likely a regulator is to approve.</li>
<li>Credit terms, covenants, ratings and bond prices.</li>
<li>Real-time news. Of the {len(pend)} deals marked Pending in the wider database, {old} have no share price from the past week. Some may have completed since their status was last reviewed.</li></ul>
</div></details>
<p class="note">The full scoring logic and site code are in the {a(REPO, "GitHub repo")} (rules: {a(REPO + "/blob/main/engine/web/health_rules.py", "health_rules.py")}, evidence: {a(REPO + "/blob/main/engine/checked_deals.json", "checked_deals.json")}). It is incomplete. Still missing: automatic reading of RNS and SEC filings, an automatic search for new deals, four-check scores for the other {total - len(deals)} deals, and primary filing links for most US rows.</p>
</section>"""
