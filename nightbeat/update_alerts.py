"""Saves the last three days of official Notify NYC messages as alerts.json. Standard library only.
  python nightbeat/update_alerts.py OUTPUT_FILE"""
import json, re, sys, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

FEED = "https://feeds.everbridge.net/feeds/453003085617722/rss/rss.xml"
BOROS = ["MN", "BX", "BK", "QN", "SI"]


def parse(xml, now):
    items = []
    for it in ET.fromstring(xml).iter("item"):
        when = parsedate_to_datetime(it.findtext("pubDate"))
        if now - when > timedelta(days=3):
            continue
        title = re.sub(r"^Notify NYC\s*-?\s*", "", it.findtext("title") or "").strip()
        text = re.split(r"\s*To view this message in American Sign Language", (it.findtext("description") or "").strip())[0]
        lang = re.search(r"\[(.+?)\]", it.findtext("author") or "")
        tags = re.search(r"\(([^()]*)\)\s*$", title)
        items.append(dict(title=title, text=text, time=when.astimezone(timezone.utc).isoformat(), lang=lang[1] if lang else "English",
                          boros=[b for b in BOROS if tags and re.search(r"\b" + b + r"\b", tags[1])]))
    return sorted(items, key=lambda x: x["time"], reverse=True)


if __name__ == "__main__":
    now = datetime.now(timezone.utc)
    req = urllib.request.Request(FEED, headers={"User-Agent": "Nightbeat NYC"})
    with urllib.request.urlopen(req, timeout=60) as r:
        items = parse(r.read(), now)
    with open(sys.argv[1], "w", encoding="utf-8") as f:
        json.dump(dict(updated=now.isoformat(), items=items), f, ensure_ascii=False, separators=(",", ":"))
    print(len(items), "alerts")
