#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generates a static page per article from the Google Sheet, plus sitemap and robots.
Runs inside GitHub Actions on a schedule; commits results back to main."""
import csv, hashlib, html, io, json, os, re, sys, urllib.parse, urllib.request

SID = "1FIeQmcXnZHM0dZcL2sc5ISGjGKKhwF9Tc1ZZOQ7UJ-0"
SITE = "https://media-online-eg.github.io/media-online/"
BACKUP = "https://sites.google.com/view/media-online-eg"
CATS = {
    "تقنية": ("tech", "أخبار التقنية"),
    "ذكاء": ("ai", "الذكاء الاصطناعي"),
    "أمن": ("cyber", "الأمن السيبراني"),
    "إعلام": ("media", "الإعلام"),
    "تصميم": ("design", "تصميم"),
    "رياضة": ("sport", "الرياضة"),
    "اقتصاد": ("econ", "الاقتصاد"),
    "ثقافة": ("culture", "الفن والثقافة"),
    "سيسكو": ("cisco", "كورسات سيسكو"),
}
OUT = "articles"

def fetch(tab):
    url = ("https://docs.google.com/spreadsheets/d/%s/gviz/tq?tqx=out:csv&sheet=%s"
           % (SID, urllib.parse.quote(tab)))
    req = urllib.request.Request(url, headers={"User-Agent": "media-online-build"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")

def slug_for(cat, title):
    key = CATS.get(cat, ("misc", ""))[0]
    h = hashlib.sha1(title.encode("utf-8")).hexdigest()[:8]
    return "%s-%s" % (key, h)

def esc(s):
    return html.escape(s or "", quote=True)

def paragraphs(body):
    parts = [p.strip() for p in re.split(r"\n\s*\n|\r\n\r\n", body or "") if p.strip()]
    return "\n".join("<p>%s</p>" % esc(p).replace("\n", "<br>") for p in parts)

def page(title, desc, cat_name, date, body, cover, link, related, canonical, slug):
    rel = "\n".join(
        '<li><a href="../../%s/">%s</a></li>' % (r["slug"], esc(r["title"])) for r in related)
    ld = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": title,
        "description": desc,
        "inLanguage": "ar",
        "mainEntityOfPage": canonical,
        "publisher": {"@type": "Organization", "name": "ميديا أون لاين"},
        "author": {"@type": "Person", "name": "أشرف الطاهر"},
        "articleSection": cat_name,
    }
    if date:
        ld["datePublished"] = date
        ld["dateModified"] = date
    if cover:
        ld["image"] = cover
    cover_html = ('<img class="cover" src="%s" alt="%s" loading="lazy">' % (esc(cover), esc(title))) if cover else ""
    src_html = ('<p class="src"><a href="%s" target="_blank" rel="noopener">المصدر / الرابط الأصلي</a></p>' % esc(link)) if link else ""
    return """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} | ميديا أون لاين</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="article">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:locale" content="ar_AR">
<meta property="og:url" content="{canonical}">
<script type="application/ld+json">{ld}</script>
<style>
:root{{--bg:#070b18;--card:#0f1730;--txt:#e8ecf8;--muted:#9aa7c7;--c1:#5ee7ff;--c2:#7c5cff}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--txt);font-family:"Segoe UI",Tahoma,system-ui,sans-serif;line-height:1.95}}
a{{color:var(--c1)}}
.wrap{{max-width:820px;margin:0 auto;padding:26px 18px 60px}}
.top{{display:flex;justify-content:space-between;align-items:center;gap:12px;border-bottom:1px solid #1b2547;padding-bottom:14px;margin-bottom:26px}}
.brand{{font-weight:900;font-size:19px;background:linear-gradient(90deg,var(--c1),var(--c2));-webkit-background-clip:text;background-clip:text;color:transparent}}
.badge{{display:inline-block;font-size:12.5px;padding:4px 11px;border-radius:999px;background:#132043;color:var(--c1);margin-bottom:14px}}
h1{{font-size:30px;line-height:1.5;margin:6px 0 10px}}
.meta{{color:var(--muted);font-size:13.5px;margin-bottom:22px}}
.cover{{width:100%;height:auto;border-radius:16px;margin:6px 0 24px;display:block}}
p{{font-size:17px;margin:0 0 18px}}
.src{{font-size:14px;color:var(--muted)}}
h2{{font-size:20px;margin:34px 0 12px}}
ul.rel{{padding-inline-start:18px}}
ul.rel li{{margin:8px 0;font-size:15.5px}}
footer{{margin-top:44px;border-top:1px solid #1b2547;padding-top:18px;font-size:13px;color:var(--muted);display:flex;flex-wrap:wrap;gap:14px;justify-content:space-between}}
footer a{{color:var(--muted);text-decoration:none;border-bottom:1px dotted currentColor}}
</style>
</head>
<body>
<div class="wrap">
<div class="top"><a class="brand" href="{site}">ميديا أون لاين</a><a href="{site}">الموقع الرئيسي</a></div>
<span class="badge">{cat_name}</span>
<h1>{title}</h1>
<div class="meta">{date}</div>
{cover_html}
{body_html}
{src_html}
<h2>مقالات ذات صلة</h2>
<ul class="rel">{rel}</ul>
<footer>
<span>ميديا أون لاين © 2026 — تصميم وتطوير: أشرف الطاهر</span>
<a href="{backup}" target="_blank" rel="noopener">نسخة احتياطية من الموقع</a>
</footer>
</div>
</body>
</html>
""".format(title=esc(title), desc=esc(desc), canonical=esc(canonical), ld=json.dumps(ld, ensure_ascii=False),
           site=SITE, cat_name=esc(cat_name), date=esc(date), cover_html=cover_html,
           body_html=paragraphs(body), src_html=src_html, rel=rel, backup=BACKUP)

def main():
    rows = list(csv.reader(io.StringIO(fetch("مقالات"))))
    rows = rows[1:]
    arts = []
    for r in rows:
        if not r or not "".join(r).strip():
            continue
        r += [""] * (7 - len(r))
        cat, title, date, body, link, imgs, fresh = (r[0].strip(), r[1].strip(), r[2].strip(),
                                                     r[3].strip(), r[4].strip(), r[5].strip(), r[6].strip())
        if not title:
            continue
        cover = next((u for u in imgs.split() if u.startswith("http")), "")
        arts.append({"cat": cat, "title": title, "date": date, "body": body, "link": link,
                     "cover": cover, "fresh": "نعم" in fresh, "slug": slug_for(cat, title)})
    os.makedirs(OUT, exist_ok=True)
    urls = [SITE]
    for i, a in enumerate(arts):
        cat_name = CATS.get(a["cat"], ("misc", a["cat"]))[1]
        desc = re.sub(r"\s+", " ", a["body"])[:155].strip()
        related = [x for x in arts if x["cat"] == a["cat"] and x["title"] != a["title"]][:4]
        canonical = SITE + "articles/" + a["slug"] + "/"
        d = os.path.join(OUT, a["slug"])
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
            f.write(page(a["title"], desc, cat_name, a["date"], a["body"], a["cover"],
                         a["link"], related, canonical, a["slug"]))
        urls.append(canonical)
    # index of articles
    items = "\n".join('<li><a href="%s/">%s</a> <span class="d">%s</span></li>'
                      % (a["slug"], esc(a["title"]), esc(a["date"])) for a in arts)
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as f:
        f.write("""<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>كل المقالات | ميديا أون لاين</title>
<meta name="description" content="فهرس كل مقالات موقع ميديا أون لاين: التقنية والذكاء الاصطناعي والرياضة والاقتصاد والفن والثقافة وكورسات سيسكو.">
<link rel="canonical" href="%sarticles/">
<style>body{margin:0;background:#070b18;color:#e8ecf8;font-family:Tahoma,system-ui,sans-serif;line-height:2;padding:24px}
a{color:#5ee7ff;text-decoration:none}h1{font-size:26px}li{margin:9px 0;font-size:16px}.d{color:#9aa7c7;font-size:13px}
.wrap{max-width:820px;margin:0 auto}</style></head><body><div class="wrap">
<h1>كل المقالات</h1><ul>%s</ul><p><a href="%s">العودة للموقع</a></p></div></body></html>"""
                % (SITE, items, SITE))
    urls.append(SITE + "articles/")
    with open("sitemap.xml", "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
        for u in urls:
            f.write("  <url><loc>%s</loc></url>\n" % esc(u))
        f.write("</urlset>\n")
    with open("articles.json", "w", encoding="utf-8") as f:
        json.dump([{"t": a["title"], "s": a["slug"]} for a in arts], f, ensure_ascii=False)
    with open("robots.txt", "w", encoding="utf-8") as f:
        f.write("User-agent: *\nAllow: /\nDisallow: /admin.html\nSitemap: %ssitemap.xml\n" % SITE)
    print("generated %d article pages" % len(arts))

if __name__ == "__main__":
    main()
