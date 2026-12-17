#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""抓取四个官方站点的最新动态 -> feed.json
数据源：浙江省教育考试院 / 浙江大学本科招生网 / 阳光高考 / 温州中学
"""
import json, re, ssl, sys, time, urllib.request, gzip, html as _html

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 "
      "(KHTML, like Gecko) Version/17.0 Safari/605.1.15")
ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE


def get(url, tries=3, referer=None):
    last = None
    for _ in range(tries):
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": UA,
                "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
                "Accept-Language": "zh-CN,zh;q=0.9",
                "Referer": referer or ("https://" + url.split('/')[2] + "/"),
            })
            with urllib.request.urlopen(req, timeout=30, context=ctx) as r:
                data = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    data = gzip.decompress(data)
                return data.decode("utf-8", "ignore")
        except Exception as e:
            last = e
            time.sleep(2)
    raise last


def clean(s):
    s = re.sub(r"<[^>]+>", "", s or "")
    s = s.replace("&nbsp;", " ")
    s = _html.unescape(s)
    return re.sub(r"\s+", " ", s).strip()


def norm_date(s):
    m = re.search(r"(20\d{2})[-/年.](\d{1,2})[-/月.](\d{1,2})", s or "")
    if m:
        return "%s-%02d-%02d" % (m.group(1), int(m.group(2)), int(m.group(3)))
    return ""


# ---------------- 1. 浙江省教育考试院 ----------------
ZJ_COLS = [("考试招生", "col3"), ("普通高考", "col17")]


def fetch_zjzs():
    out = []
    for name, col in ZJ_COLS:
        try:
            h = _html.unescape(get("https://www.zjzs.net/col/%s/index.html" % col))
        except Exception as e:
            print("zjzs %s fail %s" % (col, e))
            continue
        for m in re.finditer(
                r'<li>\s*<a\s*href="([^"]+)"(.*?)</a\s*>\s*<span[^>]*>\s*(20\d\d-\d{1,2}-\d{1,2})\s*</span',
                h, re.S):
            href, attrs, date = m.group(1), m.group(2), m.group(3)
            tt = re.search(r'title="([^"]*)"', attrs)
            t = clean(tt.group(1)) if tt else clean(attrs)
            if not t or 'art_' not in href:
                continue
            out.append({"src": "zjzs", "col": name, "title": t,
                        "url": href if href.startswith("http") else "https://www.zjzs.net" + href,
                        "date": norm_date(date)})
    return out


# ---------------- 2. 浙江大学本科招生网 ----------------
ZJU_LISTS = [("最新公告", "zxgg/list.htm")]


def fetch_zju():
    out = []
    for name, path in ZJU_LISTS:
        try:
            h = _html.unescape(get("http://zdzsc.zju.edu.cn/" + path))
        except Exception as e:
            print("zju %s fail %s" % (path, e))
            continue
        for m in re.finditer(r'<a[^>]*href="([^"]*page\.htm)"[^>]*>(.*?)</a>', h, re.S):
            href, inner = m.group(1), m.group(2)
            title = clean(re.sub(r'<div class="time">.*?</div>\s*</div>', '', inner, flags=re.S))
            if not title:
                tt = re.search(r'title="([^"]+)"', m.group(0))
                title = clean(tt.group(1)) if tt else ""
            mo = re.search(r'/(20\d\d)/(\d{2})(\d{2})/c\d+a\d+/page\.htm', href)
            date = "%s-%s-%s" % mo.group(1, 2, 3) if mo else norm_date(inner)
            if not title or not date:
                continue
            out.append({"src": "zju", "col": name, "title": title,
                        "url": href if href.startswith("http") else "http://zdzsc.zju.edu.cn" + href,
                        "date": date})
    return out


# ---------------- 3. 温州中学 ----------------
WZ_COLS = [("校园动态", 157), ("学校动态", 159), ("通知公告", 158)]


def fetch_wzms():
    out = []
    for name, cid in WZ_COLS:
        try:
            j = get("https://whs.wzedu.net.cn/api/jcms/news/pages?"
                    "pageNum=1&pageSize=20&id=27&prod=true&templateId=144&columnId=%s" % cid)
            data = json.loads(j).get("data") or ""
        except Exception as e:
            print("wzms %s fail %s" % (cid, e))
            continue
        for m in re.finditer(r"<a[^>]*href=[\"']([^\"']+)[\"'][^>]*>(.*?)</a>", data, re.S):
            href, inner = m.group(1), m.group(2)
            d = norm_date(inner)
            t = clean(re.sub(r"<p>.*?</p>", "", inner, flags=re.S))
            if not t or not d:
                continue
            u = href if href.startswith("http") else "https://whs.wzedu.net.cn" + href
            out.append({"src": "wzms", "col": name, "title": t, "url": u, "date": d})
    return out


# ---------------- 4. 阳光高考（chsi.json 由浏览器脚本产出） ----------------
def load_extra(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def main():
    feeds = []
    feeds += fetch_zjzs()
    feeds += fetch_zju()
    feeds += fetch_wzms()
    try:
        with open("feed.json", encoding="utf-8") as f:
            prev = json.load(f).get("items") or []
        feeds += [dict(x) for x in prev if x.get("src") in ("zjzs", "zju", "wzms")]
    except Exception:
        pass
    feeds += load_extra(sys.argv[1] if len(sys.argv) > 1 else "chsi.json")

    seen, uniq = set(), []
    for it in feeds:
        if not it.get("title"):
            continue
        key = (it["src"], it["title"].strip())
        if key in seen:
            continue
        seen.add(key)
        it["title"] = it["title"][:120]
        uniq.append(it)
    uniq.sort(key=lambda x: x.get("date") or "", reverse=True)
    uniq = uniq[:200]

    from datetime import datetime, timezone, timedelta
    tz = timezone(timedelta(hours=8))
    result = {
        "updated": datetime.now(tz).strftime("%Y-%m-%d %H:%M"),
        "counts": {s: sum(1 for x in uniq if x["src"] == s)
                   for s in ("zjzs", "zju", "chsi", "wzms")},
        "items": uniq[:150],
    }
    with open("feed_raw.json", "w", encoding="utf-8") as f:
        json.dump(uniq, f, ensure_ascii=False, indent=1)
    with open("feed.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print("total", len(result["items"]), result["counts"], result["updated"])


if __name__ == "__main__":
    main()