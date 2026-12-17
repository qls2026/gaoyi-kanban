#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把新抓到的条目合并进 feed.json（保留历史），同时维护 latest.json（本次新增/异动）"""
import json, os, sys
from datetime import datetime, timezone, timedelta

TZ = timezone(timedelta(hours=8))
now = datetime.now(TZ)
raw = json.load(open("feed_raw.json", encoding="utf-8"))
try:
    old = json.load(open("feed.json", encoding="utf-8"))
except Exception:
    old = {"items": [], "seen": {}}

# 已出现过的条目表： key -> first_seen
seen = old.get("seen") or {}
for it in old.get("items", []):
    seen.setdefault(it["url"], it.get("first_seen") or old.get("updated", ""))
items = {}
for it in old.get("items", []):
    items[it["url"]] = it
new_count = {s: 0 for s in ("zjzs", "zju", "chsi", "wzms")}
fresh = []
for it in raw:
    url = it["url"]
    it["first_seen"] = seen.get(url) or now.strftime("%Y-%m-%d %H:%M")
    if url not in seen:
        seen[url] = it["first_seen"]
        new_count[it["src"]] = new_count.get(it["src"], 0) + 1
        it["fresh"] = True
        fresh.append(it)
    prev = items.get(url)
    if prev and prev.get("fresh") and not it.get("fresh"):
        it["fresh"] = prev["fresh"]
    items[url] = it

all_items = sorted(items.values(), key=lambda x: (x.get("date") or "", x.get("first_seen") or ""), reverse=True)
all_items = all_items[:300]
# fresh 标记只保留最近 30 天的抓取批次
cutoff = (now - timedelta(days=30)).strftime("%Y-%m-%d")
for it in all_items:
    if it.get("fresh") and (it.get("first_seen") or "")[:10] < cutoff:
        it.pop("fresh", None)

feed = {
    "updated": now.strftime("%Y-%m-%d %H:%M"),
    "counts": {s: sum(1 for x in all_items if x["src"] == s) for s in ("zjzs", "zju", "chsi", "wzms")},
    "new": new_count,
    "items": all_items,
    "seen": seen,
}
json.dump(feed, open("feed.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

latest = {"updated": feed["updated"], "new": new_count, "items": [{k: v for k, v in x.items() if k != "fresh"} for x in fresh][:40]}
json.dump(latest, open("latest.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("feed", len(all_items), "new", new_count)
