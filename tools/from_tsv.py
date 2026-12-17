#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把手机浏览器导出的 chsi_items.tsv（col\tdate\ttitle\turl）转成 chsi.json"""
import json
import sys

src = sys.argv[1] if len(sys.argv) > 1 else "chsi_items.tsv"
dst = sys.argv[2] if len(sys.argv) > 2 else "chsi.json"
out, seen = [], set()
for line in open(src, encoding="utf-8"):
    p = line.rstrip("\n").split("\t")
    if len(p) < 4 or not p[2].strip():
        continue
    title = p[2].strip()[:120]
    if title in seen:
        continue
    seen.add(title)
    out.append({"src": "chsi", "col": p[0].strip(), "date": p[1].strip(),
                "title": title, "url": p[3].strip()})
out.sort(key=lambda x: x["date"], reverse=True)
json.dump(out, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("chsi", len(out), out[0]["date"] if out else "-")