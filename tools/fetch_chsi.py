#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用 Playwright 抓取阳光高考「招生政策 / 工作动态 / 高考资讯」最新条目 -> chsi.json"""
import json
import re
import sys
import time

from playwright.sync_api import sync_playwright

PAGES = [
    ("zcdh", "招生政策", "https://gaokao.chsi.com.cn/gkxx/zcdh"),
    ("gzdt", "工作动态", "https://gaokao.chsi.com.cn/news/gzdt.do"),
    ("gkzx", "高考资讯", "https://gaokao.chsi.com.cn/gkzx.do"),
]

EXTRACT = """
() => {
  const out = [];
  document.querySelectorAll('a[href]').forEach(a => {
    const href = a.getAttribute('href') || '';
    const p = href.split('/');
    if (p.length < 6 || !/^\\d{8}$/.test(p[4]) || !/^[a-z]{2,6}$/.test(p[2])) return;
    out.push([href, (a.getAttribute('title') || a.textContent || '').trim()]);
  });
  return out;
}
"""


def norm_title(t):
    t = re.sub(r"\s+", " ", t or "").strip()
    t = re.sub(r"20\d{2}-\d{1,2}-\d{1,2}$", "", t).strip()
    t = re.sub(r"\s*20\d{2}-\d{1,2}-\d{1,2}.*$", "", t).strip()
    return t[:120]


def main():
    out, seen = [], set()
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox"])
        ctx = browser.new_context(
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                       "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
            locale="zh-CN",
            extra_http_headers={"Accept-Language": "zh-CN,zh;q=0.9"},
        )
        page = ctx.new_page()
        for key, name, url in PAGES:
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=60000)
                time.sleep(2)
                pairs = page.evaluate(EXTRACT)
            except Exception as e:
                print("PAGE FAIL", key, url, e)
                continue
            for href, title in pairs:
                seg = href.split("/")
                ymd = seg[4]
                if href in seen:
                    continue
                title = norm_title(title)
                if not title or len(title) < 5:
                    continue
                seen.add(href)
                out.append({
                    "src": "chsi",
                    "col": name,
                    "title": title,
                    "url": "https://gaokao.chsi.com.cn/" + "/".join(seg).lstrip("/"),
                    "date": "%s-%s-%s" % (ymd[:4], ymd[4:6], ymd[6:8]),
                })
            print(key, len(pairs))
        browser.close()
    out.sort(key=lambda x: x["date"], reverse=True)
    out = out[:40]
    with open(sys.argv[1] if len(sys.argv) > 1 else "chsi.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("chsi total", len(out), out[0]["date"] if out else "-")


if __name__ == "__main__":
    main()