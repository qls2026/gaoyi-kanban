#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 chsi.json（阳光高考条目）按 URL 去重合并进 feed_raw.json。
用法: python3 tools/merge_chsi.py            # fetch.py 前置一步
      python3 tools/merge_chsi.py --record   # 只记录已抓条目，不产生新增（首次铺底用）
"""
import json, os, sys, shutil

CHSI = "chsi.json"
RAW = "feed_raw.json"
BASE = "raw_base.json"
SEEN = "chsi_seen.json"

record_only = "--record" in sys.argv

chsi = json.load(open(CHSI, encoding="utf-8"))
raw = json.load(open(RAW, encoding="utf-8")) if os.path.exists(RAW) else []
have = {x["url"] for x in raw}
seen = set(json.load(open(SEEN, encoding="utf-8"))) if os.path.exists(SEEN) else set()

added = 0
for it in chsi:
    u = it["url"]
    if u in seen or u in have:
        continue
    if not record_only:
        raw.append(it)
        added += 1
    seen.add(u)

json.dump(sorted(seen), open(SEEN, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
json.dump(raw, open(RAW, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
try:
    shutil.copyfile(RAW, BASE)
except Exception:
    pass
print("chsi items", len(chsi), "added", added, "baseline updated")