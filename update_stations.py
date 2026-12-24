"""Subway crime reports by station, from NYC Open Data (NYPD complaint data). Standard library only.
  python update_stations.py OUTPUT_FILE"""
import json, sys, time, urllib.parse, urllib.request
from collections import defaultdict

NOW, PAST = "5uac-w243", "qgea-i56i"          # this year, earlier years
KY = {"106": 0, "344": 1, "105": 2, "109": 3}   # serious assault, other assault, robbery, major theft
# Petty theft (341) is left out: recorded cases more than tripled in August 2026, which looks like a recording change.
# Stations are not compared with last year, because the two datasets spell their names differently.
W = "ky_cd in(105,106,109,344) and station_name is not null and station_name!='(null)'"


def q(ds, **p):
    out, off = [], 0
    while True:
        u = "https://data.cityofnewyork.us/resource/%s.json?%s" % (ds, urllib.parse.urlencode({**{"$" + k: v for k, v in p.items()}, "$limit": 5000, "$offset": off}))
        for a in range(4):
            try:
                r = json.load(urllib.request.urlopen(u, timeout=120)); break
            except Exception as e:
                print("retry", ds, e); time.sleep(8)
        else:
            sys.exit("no answer from " + ds)
        out += r
        if len(r) < 5000:
            return out
        off += 5000


last = q(NOW, select="max(rpt_dt) as m")[0]["m"][:10]
year = int(last[:4]); y1 = "%d%s" % (year - 1, last[4:])
S = defaultdict(lambda: dict(now=[0] * 4, hours=[0] * 6))
months = {str(year): defaultdict(lambda: [0] * 4), str(year - 1): defaultdict(lambda: [0] * 4)}
G = "station_name,boro_nm,latitude,longitude,ky_cd"
span = "rpt_dt between '%d-01-01T00:00:00' and '%sT23:59:59'"
for ds, y, end, key in ((NOW, year, last, "now"), (PAST, year - 1, y1, "before")):
    for r in q(ds, select=G + ",count(*) as n", where=W + " and " + span % (y, end), group=G, order=G) if key == "now" else []:
        S[r["station_name"].strip(), r.get("boro_nm", "").strip(), r.get("latitude"), r.get("longitude")][key][KY[str(int(float(r["ky_cd"])))]] += int(r["n"])
    top = "%d-12-31" % y if key == "before" else end
    for r in q(ds, select="date_extract_m(rpt_dt) as m,ky_cd,count(*) as n", where=W + " and " + span % (y, top), group="m,ky_cd", order="m,ky_cd"):
        months[str(y)][int(float(r["m"]))][KY[str(int(float(r["ky_cd"])))]] += int(r["n"])
for r in q(NOW, select="station_name,boro_nm,latitude,longitude,substring(cmplnt_fr_tm,1,2) as h,count(*) as n", where=W + " and " + span % (year, last),
           group="station_name,boro_nm,latitude,longitude,h", order="station_name,boro_nm,latitude,longitude,h"):
    if r.get("h", "").isdigit():
        S[r["station_name"].strip(), r.get("boro_nm", "").strip(), r.get("latitude"), r.get("longitude")]["hours"][int(r["h"]) // 4] += int(r["n"])
rows = [[*k, v["now"], v["hours"]] for k, v in sorted(S.items(), key=str)]
json.dump(dict(last=last, rows=rows, months={y: {m: v for m, v in sorted(d.items())} for y, d in months.items()}), open(sys.argv[1], "w"), separators=(",", ":"))
print(len(rows), "station points, to", last)
