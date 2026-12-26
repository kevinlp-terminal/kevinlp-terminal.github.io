"""KEVIN LP deal health: the whole scoring model.

Each deal gets four checks, typed in by hand from public filings (engine/checked_deals.json).
Each check is CLEAR, OPEN, WARNING or FAILED. The label is set by the worst check.
No weights, no probabilities, no share prices.
"""
from datetime import date

RECHECK_DAYS = 14   # a check older than this is shown as due for a re-check
LONG_STOP_DAYS = 30  # warn when the deal's deadline is this close

CHECKS = [  # key, name, what each result means
    ("vote", "Shareholder vote", {
        "CLEAR": "Target shareholders have approved the deal, or enough have accepted the offer.",
        "OPEN": "The vote or acceptance deadline is still to come.",
        "WARNING": "The target board is against the bid, or a rival bidder is in play.",
        "FAILED": "Shareholders voted it down, or the board withdrew its recommendation."}),
    ("financing", "Financing", {
        "CLEAR": "The documents say there is no financing condition, or (UK) an adviser has confirmed the cash is available.",
        "OPEN": "The deal depends on financing that is not yet in place.",
        "WARNING": "A financing condition is unmet and the bidder has flagged a problem raising the money.",
        "FAILED": "Committed funding has been withdrawn."}),
    ("regulatory", "Regulators", {
        "CLEAR": "The companies say every regulatory condition is satisfied.",
        "OPEN": "At least one required clearance is outstanding, with no in-depth review disclosed.",
        "WARNING": "An in-depth review is open (such as an FTC Second Request or a Phase 2 review), or a clearance depends on a sale or other remedy that is not finished.",
        "FAILED": "A regulator has blocked the deal or sued to stop it."}),
    ("termination", "Termination risk", {
        "CLEAR": "No termination notice or dispute found, and the deal's deadline is not close.",
        "OPEN": "Not used for this check.",
        "WARNING": f"The deadline in the deal documents is {LONG_STOP_DAYS} days away or less, or the parties are in a disclosed dispute.",
        "FAILED": "The deadline has passed with no extension announced, or one side has given notice to terminate."}),
]

LABELS = [  # label, css class, rule
    ("COMPLETED", "ABOVE", "A filing or announcement says the deal has closed."),
    ("ENDED", "NODATA", "It was terminated, withdrawn or lapsed."),
    ("AT RISK", "RED", "Any check is FAILED."),
    ("WATCH", "AMBER", "No check has failed, but at least one is WARNING."),
    ("WAITING", "OPENB", "Nothing worse than OPEN: normal steps are still to come."),
    ("ON TRACK", "GREEN", "All four checks are CLEAR. Only closing steps, such as the court hearing, remain."),
]


def score(deal, today):
    """Return (label, checks). checks = {key: (result, reason)}; empty once a deal has closed or ended."""
    if deal["outcome"] == "completed":
        return "COMPLETED", {}
    if deal["outcome"] == "ended":
        return "ENDED", {}
    checks = {k: tuple(deal["checks"][k]) for k, _, _ in CHECKS}
    for k, (result, _) in checks.items():
        if result not in ("CLEAR", "OPEN", "WARNING", "FAILED"):
            raise ValueError(f"{deal['target']}: bad result {result!r} for {k}")
    # The deadline test is the only check that moves by itself.
    if deal.get("long_stop"):
        left = (date.fromisoformat(deal["long_stop"]) - today).days
        result, reason = checks["termination"]
        if left < 0:
            checks["termination"] = ("FAILED", f"Deadline passed; no extension recorded here. {reason}")
        elif left <= LONG_STOP_DAYS and result != "FAILED":
            checks["termination"] = ("WARNING", f"Deadline is {left} days away. {reason}")
    results = {r for r, _ in checks.values()}
    if "FAILED" in results:
        return "AT RISK", checks
    if "WARNING" in results:
        return "WATCH", checks
    if "OPEN" in results:
        return "WAITING", checks
    return "ON TRACK", checks


def recheck_due(deal, today):
    """True when a live deal's evidence is old, or a date it was waiting for has gone by."""
    if deal["outcome"] != "live":
        return False
    if (today - date.fromisoformat(deal["checked"])).days > RECHECK_DAYS:
        return True
    return bool(deal.get("next_date")) and date.fromisoformat(deal["next_date"]) < today
