"""Reads the NYPD's weekly CompStat report for every precinct and saves the figures Nightbeat shows. Needs pdftotext.
  python nightbeat/update_weekly.py OUTPUT_FILE [PREVIOUS_FILE]

rows[precinct] = {week: [..5], month: [..5], month_before: [..5], shootings: [week, 28 days, 28 days a year ago]}
The five kinds, in order: robbery, felony assault, burglary, grand larceny, car theft."""
import json, re, subprocess, sys, time, urllib.request
from collections import Counter
from datetime import datetime, timezone

URL = "https://www.nyc.gov/assets/nypd/downloads/pdf/crime_statistics/cs-en-us-%03dpct.pdf"
PRECINCTS = [1, 5, 6, 7, 9, 10, 13, 14, 17, 18, 19, 20, 22, 23, 24, 25, 26, 28, 30, 32, 33, 34, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 52,
             60, 61, 62, 63, 66, 67, 68, 69, 70, 71, 72, 73, 75, 76, 77, 78, 79, 81, 83, 84, 88, 90, 94, 100, 101, 102, 103, 104, 105, 106, 107,
             108, 109, 110, 111, 112, 113, 114, 115, 116, 120, 121, 122, 123]
KINDS = ["Robbery", "Fel. Assault", "Burglary", "Gr. Larceny", "G.L.A."]


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; Nightbeat NYC; +https://kevinlp-terminal.github.io/nightbeat/)"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception:
            if attempt == 2:
                raise
            time.sleep(5)


def row(text, label):
    """[week, week a year ago, 28 days, 28 days a year ago, year, last year]"""
    m = re.search(r"^\s*" + re.escape(label) + r"\s+(.+)$", text, re.M)
    t = m[1].split()
    n = [int(t[i].replace(",", "")) for i in (0, 1, 3, 4, 6, 7)]
    return n


def parse(text, p):
    title = re.search(r"CompStat\s+(.+?Precinct|.+?Pct)", text)
    d = [datetime.strptime(x, "%m/%d/%Y").date() for x in re.findall(r"\b\d{1,2}/\d{1,2}/\d{4}\b", text)[:2]]
    if (d[1] - d[0]).days != 6:
        raise ValueError("dates %s" % d)
    k = [row(text, x) for x in KINDS]
    total = row(text, "TOTAL")
    # the printed total must equal the seven major crimes, or a row was misread
    all7 = [row(text, "Murder"), row(text, "Rape")] + k
    if [sum(r[i] for r in all7) for i in range(6)] != total:
        raise ValueError("total does not match")
    s = row(text, "Shooting Inc.")
    return d[0].isoformat(), d[1].isoformat(), title and title[1].strip(), dict(
        week=[r[0] for r in k], month=[r[2] for r in k], month_before=[r[3] for r in k], shootings=[s[0], s[2], s[3]])


def main():
    rows, ends, bad = {}, {}, []
    for p in PRECINCTS:
        try:
            pdf = fetch(URL % p)
            text = subprocess.run(["pdftotext", "-layout", "-", "-"], input=pdf, capture_output=True, check=True).stdout.decode()
            a, b, title, r = parse(text, p)
            rows[p], ends[p] = r, (a, b)
            print(p, title, a, b, sum(r["week"]))
        except Exception as e:
            bad.append(p)
            print(p, "FAILED", type(e).__name__, e)
            if len(bad) == 1:
                try:
                    print(text[:3000])
                except NameError:
                    pass
        time.sleep(0.5)
    if len(rows) < 70:
        sys.exit("Only %d precincts could be read, keeping the previous file" % len(rows))
    # every precinct must be for the same week; leave out any that lag
    start, end = Counter(ends.values()).most_common(1)[0][0]
    late = [p for p in rows if ends[p] != (start, end)]
    for p in late:
        del rows[p]
    past = {}
    if len(sys.argv) > 2:
        try:
            past = json.load(open(sys.argv[2])).get("history", {})
        except Exception:
            pass
    past[end] = {p: sum(r["week"]) for p, r in rows.items()}
    out = dict(start=start, end=end, updated=datetime.now(timezone.utc).isoformat(), rows=rows, history=dict(sorted(past.items())[-12:]))
    json.dump(out, open(sys.argv[1], "w"), separators=(",", ":"))
    print(len(rows), "precincts, week to", end, "failed", bad, "late", late)


if __name__ == "__main__":
    main()
