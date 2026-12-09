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
    "صحة": ("mind", "الصحة النفسية ودعم الأسرة"),
    "تنمية": ("mind", "التنمية البشرية والعلوم الإنسانية"),
    "سيسكو": ("cisco", "كورسات سيسكو"),
    "نور": ("noor", "نور على نور"),
    "رمضان": ("noor", "نور على نور"),
    "دعوة": ("noor", "نور على نور"),
    "فقه": ("noor", "نور على نور"),
    "تفسير": ("noor", "نور على نور"),
    "أحاديث": ("noor", "نور على نور"),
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

VIEWS_NS = "media-online-eg-github-io"
AUTHOR = "مهندس/ أشرف الطاهر"

def ar_minutes(n):
    if n <= 1:
        return "دقيقة واحدة"
    if n == 2:
        return "دقيقتان"
    if n <= 10:
        return "%d دقائق" % n
    return "%d دقيقة" % n

def reading_minutes(body):
    return max(1, int(round(len(re.findall(r"\S+", body or "")) / 180.0)))

def get_views(slugs):
    """Reads public view counters (free, no sign-up). Returns {slug: count}; empty on any failure."""
    import time
    out = {}
    for sl in slugs:
        try:
            req = urllib.request.Request("https://abacus.jasoncameron.dev/get/%s/%s" % (VIEWS_NS, sl),
                                         headers={"User-Agent": "media-online-build"})
            with urllib.request.urlopen(req, timeout=15) as r:
                out[sl] = int(json.loads(r.read().decode("utf-8")).get("value", 0))
        except Exception:
            out[sl] = 0
        time.sleep(0.4)
    return out

CSS = """
:root{--bg:#0a0e1d;--card:#121a3c;--card2:#161f47;--txt:#eef1ff;--muted:#a6b0d8;--c1:#22d3ee;--c2:#8b5cf6;--line:rgba(148,163,255,.14);--line2:rgba(148,163,255,.28)}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--txt);font-family:'Cairo',"Segoe UI",Tahoma,system-ui,sans-serif;line-height:1.95}
a{color:var(--c1);text-decoration:none}
.wrap{max-width:820px;margin:0 auto;padding:26px 18px 60px}
.top{display:flex;justify-content:space-between;align-items:center;gap:12px;border-bottom:1px solid var(--line);padding-bottom:14px;margin-bottom:18px}
.brand{font-weight:900;font-size:20px;background:linear-gradient(90deg,var(--c1),var(--c2));-webkit-background-clip:text;background-clip:text;color:transparent}
.crumbs{font-size:13.5px;color:var(--muted);margin-bottom:16px}
.crumbs a{color:var(--muted)}.crumbs a:hover{color:var(--c1)}.crumbs span.sep{margin:0 7px;opacity:.6}
.badge{display:inline-block;font-size:12.5px;padding:4px 11px;border-radius:999px;background:rgba(34,211,238,.1);border:1px solid var(--line2);color:var(--c1);margin-bottom:12px}
h1{font-size:30px;line-height:1.55;margin:6px 0 10px;font-weight:900}
.meta{color:var(--muted);font-size:13.5px;margin-bottom:20px;display:flex;flex-wrap:wrap;gap:6px 16px}
.cover{width:100%;height:auto;border-radius:16px;margin:6px 0 24px;display:block}
p{font-size:17px;margin:0 0 18px}
.src{font-size:14px;color:var(--muted)}
h2{font-size:21px;margin:36px 0 12px;font-weight:800}
ul.rel{padding-inline-start:18px;margin:0}
ul.rel li{margin:8px 0;font-size:15.5px}
.share{display:flex;flex-wrap:wrap;align-items:center;gap:10px;margin:26px 0 6px}
.share b{font-size:14px;color:var(--muted);font-weight:700}
.share a{font-size:13.5px;font-weight:800;padding:7px 16px;border-radius:12px;background:var(--card);border:1px solid var(--line2);color:var(--txt)}
.share a:hover{background:var(--card2);color:var(--c1)}
.author{display:flex;gap:14px;align-items:flex-start;background:var(--card);border:1px solid var(--line);border-radius:18px;padding:18px 20px;margin:30px 0 0}
.author .av{flex:0 0 auto;width:46px;height:46px;border-radius:14px;background:linear-gradient(135deg,var(--c1),var(--c2));display:flex;align-items:center;justify-content:center;font-weight:900;color:#081018;font-size:20px}
.author b{display:block;font-size:16px}.author span{font-size:14px;color:var(--muted);line-height:1.8}
#mostread{display:none}
footer{margin-top:44px;border-top:1px solid var(--line);padding-top:18px;font-size:13px;color:var(--muted);display:flex;flex-wrap:wrap;gap:14px;justify-content:space-between}
footer a{color:var(--muted);border-bottom:1px dotted currentColor}
@media(max-width:560px){h1{font-size:25px}}

/* light theme (Dec 2026) */
:root{--bg:#e8f3ff;--card:#ffffff;--card2:#f0f7ff;--txt:#06182e;--muted:#1c3556;--c1:#0a54c8;--c2:#0b6e7f;--line:#9db6d6;--line2:#4f78ad}
body{font-size:18px}
.brand{--c1:#0a54c8;--c2:#0b6e7f}
.badge{background:var(--tint,#e8f3ff)!important;border:1.5px solid var(--c1)!important;color:var(--c1)!important;font-weight:800}
.author .av{color:#fff!important}
.share a{border:1.5px solid var(--c1)!important;color:var(--c1)!important}
.cover{border:1.5px solid var(--line)}
.top,footer{border-color:var(--line)}
.crumbs a{text-decoration:underline}
a:focus-visible{outline:3px solid var(--c2);outline-offset:2px}
body{border-top:6px solid var(--c1)}
body.c-tech{--c1:#0a54c8;--c2:#0844a4;--tint:#e4ecf9}
body.c-ai{--c1:#6d28d9;--c2:#5920b1;--tint:#efe7fb}
body.c-cyber{--c1:#b91c1c;--c2:#971616;--tint:#f7e6e6}
body.c-media{--c1:#a21caf;--c2:#84168f;--tint:#f5e6f6}
body.c-sport{--c1:#b03a08;--c2:#902f06;--tint:#f6e9e4}
body.c-econ{--c1:#8a5a00;--c2:#714900;--tint:#f2ede3}
body.c-culture{--c1:#0e7490;--c2:#0b5f76;--tint:#e4f0f3}
body.c-mind{--c1:#0369a1;--c2:#02577f;--tint:#e1eff6}
body.c-design{--c1:#3f6212;--c2:#33500e;--tint:#eaeee5}
body.c-cisco{--c1:#3730a3;--c2:#2d2785;--tint:#e9e8f5}
body.c-noor{--c1:#047857;--c2:#036247;--tint:#e3f0ed}
body.c-tools{--c1:#be185d;--c2:#9b134c;--tint:#f8e6ed}
h1{color:var(--c1)}
"""

HEAD_FONT = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
             '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
             '<link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800;900&display=swap" rel="stylesheet">')

THEME_C = """
/* ===== THEME C on content pages: تباين عالٍ ===== */
:root{--bg:#FFFFFF;--card:#FFFFFF;--card2:#F4F4F4;--txt:#0A0A0A;--muted:#1F1F1F;--muted2:#333333;
 --line:#8C8C8C;--line2:#4A4A4A;--c1:#0B3D91;--c2:#8A2B00;--ink:#FFFFFF;--ink2:#EFEFEF;
 --tint:#EEF3FC;--grad:linear-gradient(90deg,#0B3D91,#0B3D91);--grad-soft:linear-gradient(135deg,#F4F4F4,#F4F4F4)}
html,body{background:#FFFFFF!important;color:#0A0A0A!important}
body{font-size:18px!important;line-height:1.85!important}
body *{text-shadow:none!important}
.topbar,.nav,.top{background:#FFFFFF!important;backdrop-filter:none!important;border-bottom:2px solid #4A4A4A!important}
.brand,.hero h1,.copy b,footer b{background:none!important;-webkit-background-clip:border-box!important;background-clip:border-box!important;-webkit-text-fill-color:#0B3D91!important;color:#0B3D91!important}
h1,h2,h3,h4,.nname,.qcard b,.rmd b,.qsec .qsb b,.panel h3{color:#0B3D91!important}
a{color:#0B3D91!important;text-decoration:underline!important;text-underline-offset:3px;text-decoration-thickness:1.5px}
.crumbs,.meta,.src,.note,.dref,.ctgt,.nnum,footer,footer a,footer span{color:#1F1F1F!important}
p,li,.dtext,.art .bd{font-size:18px!important}
.author,.dcard,.ncard,.qcard,.qsec,.art,.panel,.tool,.cat,.feat,.fcard,.vid,.cta-card{background:#FFFFFF!important;border:2px solid #4A4A4A!important;box-shadow:none!important}
.disc{background:#F4F4F4!important;border:2px solid #4A4A4A!important;color:#0A0A0A!important}
.badge,.badge.new,.chip.on,.btn,.btn.p,.ctap,.nch.on,.qgo,.qsg,.rmd-go,.cf button,.tool .free,.vid .vs{background:#0B3D91!important;color:#FFFFFF!important;border:2px solid #0B3D91!important;text-decoration:none!important}
.chip,.btn.g,.nch,.share a{background:#FFFFFF!important;color:#0B3D91!important;border:2px solid #4A4A4A!important;text-decoration:none!important}
.share a{font-weight:800}
.cnum{background:#EEF3FC!important;border:2px solid #0B3D91!important;color:#0B3D91!important}
.crst{background:#F4F4F4!important;color:#0A0A0A!important;border:2px solid #4A4A4A!important}
.sbox input,.cf input,.cf textarea{border:2px solid #4A4A4A!important;background:#FFFFFF!important;color:#0A0A0A!important}
a:focus-visible:focus-visible,button:focus-visible:focus-visible,input:focus-visible:focus-visible{outline:3px solid #0B3D91!important;outline-offset:2px!important}

a:focus:focus,button:focus:focus,input:focus:focus,textarea:focus:focus,[tabindex]:focus:focus{outline-style:solid!important;outline-width:3px!important;outline-color:#0B3D91!important;outline-offset:3px!important;box-shadow:0 0 0 3px #FFFFFF,0 0 0 6px #0B3D91!important}

html,body{-webkit-text-size-adjust:100%!important;text-size-adjust:100%!important}

/* focus ring that survives page-level !important rules */
button:focus,a:focus,input:focus,textarea:focus,[tabindex]:focus,
.cbtn:focus,.btn:focus,.qgo:focus,.qsg:focus,.ctap:focus,.nch:focus,.chip:focus,.share a:focus,
.art .bd a:focus,.crumbs a:focus,footer a:focus{
 outline:3px solid #0B3D91!important;outline-offset:3px!important;
 box-shadow:0 0 0 3px #FFFFFF,0 0 0 6px #0B3D91!important}
"""

def page(title, desc, cat_name, date, body, cover, link, related, canonical, slug, cat_key="", top=None, mins=1):
    top = top or []
    rel = "\n".join('<li><a href="../%s/">%s</a></li>' % (r["slug"], esc(r["title"])) for r in related)
    cat_url = SITE + "#" + cat_key if cat_key else SITE
    ld = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": title,
        "description": desc,
        "inLanguage": "ar",
        "mainEntityOfPage": canonical,
        "publisher": {"@type": "Organization", "name": "ميديا أون لاين"},
        "author": {"@type": "Person", "name": AUTHOR},
        "articleSection": cat_name,
    }
    if date:
        ld["datePublished"] = date
        ld["dateModified"] = date
    if cover:
        ld["image"] = cover
    bc = {
        "@context": "https://schema.org", "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "الرئيسية", "item": SITE},
            {"@type": "ListItem", "position": 2, "name": cat_name, "item": cat_url},
            {"@type": "ListItem", "position": 3, "name": title, "item": canonical},
        ],
    }
    cover_html = ('<img class="cover" src="%s" alt="%s" loading="lazy">' % (esc(cover), esc(title))) if cover else ""
    src_html = ('<p class="src"><a href="%s" target="_blank" rel="noopener">المصدر / الرابط الأصلي</a></p>' % esc(link)) if link else ""
    q_url = urllib.parse.quote(canonical, safe="")
    q_txt = urllib.parse.quote(title + " - ميديا أون لاين", safe="")
    share = ('<div class="share"><b>شارك المقال:</b>'
             '<a href="https://wa.me/?text=%s%%20%s" target="_blank" rel="noopener">واتساب</a>'
             '<a href="https://www.facebook.com/sharer/sharer.php?u=%s" target="_blank" rel="noopener">فيسبوك</a>'
             '<a href="https://x.com/intent/post?text=%s&amp;url=%s" target="_blank" rel="noopener">X</a></div>'
             % (q_txt, q_url, q_url, q_txt, q_url))
    date_html = ("<span>آخر تحديث: %s</span>" % esc(date)) if date else ""
    mr = ""
    if top:
        mr = ('<section id="mostread-static"><h2>الأكثر قراءة</h2><ul class="rel">%s</ul></section>'
              % "\n".join('<li><a href="../%s/">%s</a></li>' % (r["slug"], esc(r["title"])) for r in top))
    counter = ('<script>try{var k="v_%s";if(!localStorage.getItem(k)){localStorage.setItem(k,"1");'
               'fetch("https://abacus.jasoncameron.dev/hit/%s/%s")}}catch(e){}</script>' % (slug, VIEWS_NS, slug))
    return """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} | ميديا أون لاين</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{canonical}">
<link rel="alternate" type="application/rss+xml" title="ميديا أون لاين" href="{site}feed.xml">
<meta property="og:type" content="article">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:locale" content="ar_AR">
<meta property="og:url" content="{canonical}">
<script type="application/ld+json">{ld}</script>
<script type="application/ld+json">{bc}</script>
{font}
<style>{css}</style>
</head>
<body class="c-{ck}">
<div class="wrap">
<div class="top"><a class="brand" href="{site}">ميديا أون لاين</a><a href="{site}">الموقع الرئيسي</a></div>
<nav class="crumbs" aria-label="مسار التنقل"><a href="{site}">الرئيسية</a><span class="sep">›</span><a href="{cat_url}">{cat_name}</a><span class="sep">›</span><span>{title}</span></nav>
<span class="badge">{cat_name}</span>
<h1>{title}</h1>
<div class="meta"><span>وقت القراءة: {mins}</span>{date_html}<span>بقلم {author}</span></div>
{cover_html}
{body_html}
{src_html}
{share}
<div class="author"><div class="av">أ</div><div><b>{author}</b><span>صاحب «ميديا أون لاين». يكتب شروحات عربية مبسطة في التقنية والذكاء الاصطناعي والإعلام الرقمي، وله قناة على <a href="https://www.youtube.com/@AshrafEltaherOfficial" target="_blank" rel="noopener">يوتيوب</a>.</span></div></div>
{mr}
<h2>مقالات ذات صلة</h2>
<ul class="rel">{rel}</ul>
<footer>
<span>ميديا أون لاين © 2026 — تصميم وتطوير: {author}</span>
<span><a href="{site}articles/">كل المقالات</a> &nbsp; <a href="{site}feed.xml">RSS</a> &nbsp; <a href="{backup}" target="_blank" rel="noopener">نسخة احتياطية من الموقع</a></span>
</footer>
</div>
{counter}
</body>
</html>
""".format(title=esc(title), desc=esc(desc), canonical=esc(canonical), ld=json.dumps(ld, ensure_ascii=False),
           bc=json.dumps(bc, ensure_ascii=False), site=SITE, cat_name=esc(cat_name), cat_url=esc(cat_url),
           date_html=date_html, mins=ar_minutes(mins), author=AUTHOR, cover_html=cover_html,
           body_html=paragraphs(body), src_html=src_html, share=share, mr=mr, rel=rel, backup=BACKUP,
           font=HEAD_FONT, css=CSS + THEME_C, counter=counter, ck=cat_key or 'tech')

def write_feed(arts):
    import datetime, email.utils
    items = []
    for a in reversed(arts[-30:] if len(arts) > 30 else arts):
        pub = ""
        try:
            dt = datetime.datetime.strptime(a["date"], "%Y-%m-%d").replace(tzinfo=datetime.timezone.utc)
            pub = "<pubDate>%s</pubDate>" % email.utils.format_datetime(dt)
        except Exception:
            pass
        u = SITE + "articles/" + a["slug"] + "/"
        desc = re.sub(r"\s+", " ", a["body"])[:300].strip()
        items.append("<item><title>%s</title><link>%s</link><guid isPermaLink=\"true\">%s</guid>%s<category>%s</category><description>%s</description></item>"
                     % (esc(a["title"]), esc(u), esc(u), pub, esc(CATS.get(a["cat"], ("", a["cat"]))[1]), esc(desc)))
    with open("feed.xml", "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>ميديا أون لاين</title><link>%s</link>'
                '<description>مقالات عربية في التقنية والذكاء الاصطناعي والإعلام والرياضة والاقتصاد والثقافة والصحة النفسية وكورسات سيسكو.</description>'
                '<language>ar</language>%s</channel></rss>\n' % (SITE, "".join(items)))

def write_videos():
    """Latest videos of the YouTube channel from its public RSS feed. Keeps the old file on failure."""
    CH = "UCv-Js7rQ3we_5d3AQ37rKmg"
    try:
        req = urllib.request.Request("https://www.youtube.com/feeds/videos.xml?channel_id=" + CH,
                                     headers={"User-Agent": "media-online-build"})
        with urllib.request.urlopen(req, timeout=30) as r:
            xml = r.read().decode("utf-8", "replace")
        out = []
        for e in re.findall(r"<entry>.*?</entry>", xml, re.S)[:8]:
            vid = re.search(r"<yt:videoId>(.*?)</yt:videoId>", e).group(1)
            ttl = html.unescape(re.search(r"<title>(.*?)</title>", e, re.S).group(1)).strip()
            pub = re.search(r"<published>(.*?)</published>", e).group(1)[:10]
            out.append({"id": vid, "t": ttl, "d": pub})
        if out:
            with open("videos.json", "w", encoding="utf-8") as f:
                json.dump(out, f, ensure_ascii=False)
    except Exception as ex:
        print("videos.json not updated:", ex)

def write_404():
    with open("404.html", "w", encoding="utf-8") as f:
        f.write("""<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex">
<title>الصفحة غير موجودة | ميديا أون لاين</title>%s<style>%s%s
.box{text-align:center;padding:70px 0 30px}.box .n{font-size:90px;font-weight:900;line-height:1.1;background:linear-gradient(90deg,var(--c1),var(--c2));-webkit-background-clip:text;background-clip:text;color:transparent}
.btn{display:inline-block;margin:6px;padding:12px 26px;border-radius:14px;font-weight:800;background:var(--card);border:1px solid var(--line2);color:var(--txt)}
.btn.p{background:linear-gradient(90deg,var(--c1),var(--c2));color:#fff;border:0}</style></head><body><div class="wrap">
<div class="top"><a class="brand" href="%s">ميديا أون لاين</a></div>
<div class="box"><div class="n">404</div><h1>الصفحة غير موجودة</h1>
<p>ربما تغيّر الرابط أو لم تعد الصفحة متاحة. يمكنك العودة للرئيسية أو تصفح كل المقالات.</p>
<a class="btn p" href="%s">الرئيسية</a><a class="btn" href="%sarticles/">كل المقالات</a></div></div></body></html>"""
                % (HEAD_FONT, CSS, THEME_C, SITE, SITE, SITE))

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
        if "commons.wikimedia.org" in cover and "ويكيميديا" not in body:
            _fn = cover.split("Special:FilePath/")[-1].split("?")[0].replace("_", " ")
            body = body + "\n\nالصورة: ويكيميديا كومنز، ملف " + _fn + "، وتفاصيل رخصته على صفحة الملف."
        arts.append({"cat": cat, "title": title, "date": date, "body": body, "link": link,
                     "cover": cover, "fresh": "نعم" in fresh, "slug": slug_for(cat, title)})
    os.makedirs(OUT, exist_ok=True)
    views = get_views([a["slug"] for a in arts])
    ranked = [a for a in sorted(arts, key=lambda x: -views.get(x["slug"], 0)) if views.get(a["slug"], 0) > 0]
    urls = [SITE]
    for i, a in enumerate(arts):
        cat_name = CATS.get(a["cat"], ("misc", a["cat"]))[1]
        desc = re.sub(r"\s+", " ", a["body"])[:155].strip()
        same = [x for x in arts if x["cat"] == a["cat"] and x["title"] != a["title"]]
        others = [x for x in reversed(arts) if x["cat"] != a["cat"]]
        related = (same + others)[:4]
        top = [x for x in ranked if x["slug"] != a["slug"]][:4] if len(ranked) >= 5 else []
        canonical = SITE + "articles/" + a["slug"] + "/"
        d = os.path.join(OUT, a["slug"])
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
            f.write(page(a["title"], desc, cat_name, a["date"], a["body"], a["cover"],
                         a["link"], related, canonical, a["slug"],
                         CATS.get(a["cat"], ("", ""))[0], top, reading_minutes(a["body"])))
        urls.append(canonical)
    # index of articles
    items = "\n".join('<li><a href="%s/">%s</a> <span class="d">%s</span></li>'
                      % (a["slug"], esc(a["title"]), esc(a["date"])) for a in arts)
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as f:
        f.write("""<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>كل المقالات | ميديا أون لاين</title>
<meta name="description" content="فهرس كل مقالات موقع ميديا أون لاين: التقنية والذكاء الاصطناعي والرياضة والاقتصاد والفن والثقافة والصحة النفسية وكورسات سيسكو.">
<link rel="canonical" href="%sarticles/">
<style>body{margin:0;background:#e8f3ff;color:#06182e;font-family:Tahoma,system-ui,sans-serif;line-height:2;padding:24px}
a{color:#0a54c8;text-decoration:underline}h1{font-size:26px}li{margin:9px 0;font-size:16px}.d{color:#33496a;font-size:13px}
.wrap{max-width:820px;margin:0 auto}%s</style></head><body><div class="wrap">
<h1>كل المقالات</h1><ul>%s</ul><p><a href="%s">العودة للموقع</a></p></div></body></html>"""
                % (SITE, THEME_C, items, SITE))
    urls.append(SITE + "articles/")
    write_feed(arts)
    write_404()
    write_videos()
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
    "صحة": ("mind", "الصحة النفسية ودعم الأسرة"),
    "تنمية": ("mind", "التنمية البشرية والعلوم الإنسانية"),
    "سيسكو": ("cisco", "كورسات سيسكو"),
    "نور": ("noor", "نور على نور"),
    "رمضان": ("noor", "نور على نور"),
    "دعوة": ("noor", "نور على نور"),
    "فقه": ("noor", "نور على نور"),
    "تفسير": ("noor", "نور على نور"),
    "أحاديث": ("noor", "نور على نور"),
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

VIEWS_NS = "media-online-eg-github-io"
AUTHOR = "مهندس/ أشرف الطاهر"

def ar_minutes(n):
    if n <= 1:
        return "دقيقة واحدة"
    if n == 2:
        return "دقيقتان"
    if n <= 10:
        return "%d دقائق" % n
    return "%d دقيقة" % n

def reading_minutes(body):
    return max(1, int(round(len(re.findall(r"\S+", body or "")) / 180.0)))

def get_views(slugs):
    """Reads public view counters (free, no sign-up). Returns {slug: count}; empty on any failure."""
    import time
    out = {}
    for sl in slugs:
        try:
            req = urllib.request.Request("https://abacus.jasoncameron.dev/get/%s/%s" % (VIEWS_NS, sl),
                                         headers={"User-Agent": "media-online-build"})
            with urllib.request.urlopen(req, timeout=15) as r:
                out[sl] = int(json.loads(r.read().decode("utf-8")).get("value", 0))
        except Exception:
            out[sl] = 0
        time.sleep(0.4)
    return out

CSS = """
:root{--bg:#0a0e1d;--card:#121a3c;--card2:#161f47;--txt:#eef1ff;--muted:#a6b0d8;--c1:#22d3ee;--c2:#8b5cf6;--line:rgba(148,163,255,.14);--line2:rgba(148,163,255,.28)}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--txt);font-family:'Cairo',"Segoe UI",Tahoma,system-ui,sans-serif;line-height:1.95}
a{color:var(--c1);text-decoration:none}
.wrap{max-width:820px;margin:0 auto;padding:26px 18px 60px}
.top{display:flex;justify-content:space-between;align-items:center;gap:12px;border-bottom:1px solid var(--line);padding-bottom:14px;margin-bottom:18px}
.brand{font-weight:900;font-size:20px;background:linear-gradient(90deg,var(--c1),var(--c2));-webkit-background-clip:text;background-clip:text;color:transparent}
.crumbs{font-size:13.5px;color:var(--muted);margin-bottom:16px}
.crumbs a{color:var(--muted)}.crumbs a:hover{color:var(--c1)}.crumbs span.sep{margin:0 7px;opacity:.6}
.badge{display:inline-block;font-size:12.5px;padding:4px 11px;border-radius:999px;background:rgba(34,211,238,.1);border:1px solid var(--line2);color:var(--c1);margin-bottom:12px}
h1{font-size:30px;line-height:1.55;margin:6px 0 10px;font-weight:900}
.meta{color:var(--muted);font-size:13.5px;margin-bottom:20px;display:flex;flex-wrap:wrap;gap:6px 16px}
.cover{width:100%;height:auto;border-radius:16px;margin:6px 0 24px;display:block}
p{font-size:17px;margin:0 0 18px}
.src{font-size:14px;color:var(--muted)}
h2{font-size:21px;margin:36px 0 12px;font-weight:800}
ul.rel{padding-inline-start:18px;margin:0}
ul.rel li{margin:8px 0;font-size:15.5px}
.share{display:flex;flex-wrap:wrap;align-items:center;gap:10px;margin:26px 0 6px}
.share b{font-size:14px;color:var(--muted);font-weight:700}
.share a{font-size:13.5px;font-weight:800;padding:7px 16px;border-radius:12px;background:var(--card);border:1px solid var(--line2);color:var(--txt)}
.share a:hover{background:var(--card2);color:var(--c1)}
.author{display:flex;gap:14px;align-items:flex-start;background:var(--card);border:1px solid var(--line);border-radius:18px;padding:18px 20px;margin:30px 0 0}
.author .av{flex:0 0 auto;width:46px;height:46px;border-radius:14px;background:linear-gradient(135deg,var(--c1),var(--c2));display:flex;align-items:center;justify-content:center;font-weight:900;color:#081018;font-size:20px}
.author b{display:block;font-size:16px}.author span{font-size:14px;color:var(--muted);line-height:1.8}
#mostread{display:none}
footer{margin-top:44px;border-top:1px solid var(--line);padding-top:18px;font-size:13px;color:var(--muted);display:flex;flex-wrap:wrap;gap:14px;justify-content:space-between}
footer a{color:var(--muted);border-bottom:1px dotted currentColor}
@media(max-width:560px){h1{font-size:25px}}

/* light theme (Dec 2026) */
:root{--bg:#e8f3ff;--card:#ffffff;--card2:#f0f7ff;--txt:#06182e;--muted:#1c3556;--c1:#0a54c8;--c2:#0b6e7f;--line:#9db6d6;--line2:#4f78ad}
body{font-size:18px}
.brand{--c1:#0a54c8;--c2:#0b6e7f}
.badge{background:var(--tint,#e8f3ff)!important;border:1.5px solid var(--c1)!important;color:var(--c1)!important;font-weight:800}
.author .av{color:#fff!important}
.share a{border:1.5px solid var(--c1)!important;color:var(--c1)!important}
.cover{border:1.5px solid var(--line)}
.top,footer{border-color:var(--line)}
.crumbs a{text-decoration:underline}
a:focus-visible{outline:3px solid var(--c2);outline-offset:2px}
body{border-top:6px solid var(--c1)}
body.c-tech{--c1:#0a54c8;--c2:#0844a4;--tint:#e4ecf9}
body.c-ai{--c1:#6d28d9;--c2:#5920b1;--tint:#efe7fb}
body.c-cyber{--c1:#b91c1c;--c2:#971616;--tint:#f7e6e6}
body.c-media{--c1:#a21caf;--c2:#84168f;--tint:#f5e6f6}
body.c-sport{--c1:#b03a08;--c2:#902f06;--tint:#f6e9e4}
body.c-econ{--c1:#8a5a00;--c2:#714900;--tint:#f2ede3}
body.c-culture{--c1:#0e7490;--c2:#0b5f76;--tint:#e4f0f3}
body.c-mind{--c1:#0369a1;--c2:#02577f;--tint:#e1eff6}
body.c-design{--c1:#3f6212;--c2:#33500e;--tint:#eaeee5}
body.c-cisco{--c1:#3730a3;--c2:#2d2785;--tint:#e9e8f5}
body.c-noor{--c1:#047857;--c2:#036247;--tint:#e3f0ed}
body.c-tools{--c1:#be185d;--c2:#9b134c;--tint:#f8e6ed}
h1{color:var(--c1)}
"""

HEAD_FONT = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
             '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
             '<link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800;900&display=swap" rel="stylesheet">')

THEME_C = """
/* ===== THEME C on content pages: تباين عالٍ ===== */
:root{--bg:#FFFFFF;--card:#FFFFFF;--card2:#F4F4F4;--txt:#0A0A0A;--muted:#1F1F1F;--muted2:#333333;
 --line:#8C8C8C;--line2:#4A4A4A;--c1:#0B3D91;--c2:#8A2B00;--ink:#FFFFFF;--ink2:#EFEFEF;
 --tint:#EEF3FC;--grad:linear-gradient(90deg,#0B3D91,#0B3D91);--grad-soft:linear-gradient(135deg,#F4F4F4,#F4F4F4)}
html,body{background:#FFFFFF!important;color:#0A0A0A!important}
body{font-size:18px!important;line-height:1.85!important}
body *{text-shadow:none!important}
.topbar,.nav,.top{background:#FFFFFF!important;backdrop-filter:none!important;border-bottom:2px solid #4A4A4A!important}
.brand,.hero h1,.copy b,footer b{background:none!important;-webkit-background-clip:border-box!important;background-clip:border-box!important;-webkit-text-fill-color:#0B3D91!important;color:#0B3D91!important}
h1,h2,h3,h4,.nname,.qcard b,.rmd b,.qsec .qsb b,.panel h3{color:#0B3D91!important}
a{color:#0B3D91!important;text-decoration:underline!important;text-underline-offset:3px;text-decoration-thickness:1.5px}
.crumbs,.meta,.src,.note,.dref,.ctgt,.nnum,footer,footer a,footer span{color:#1F1F1F!important}
p,li,.dtext,.art .bd{font-size:18px!important}
.author,.dcard,.ncard,.qcard,.qsec,.art,.panel,.tool,.cat,.feat,.fcard,.vid,.cta-card{background:#FFFFFF!important;border:2px solid #4A4A4A!important;box-shadow:none!important}
.disc{background:#F4F4F4!important;border:2px solid #4A4A4A!important;color:#0A0A0A!important}
.badge,.badge.new,.chip.on,.btn,.btn.p,.ctap,.nch.on,.qgo,.qsg,.rmd-go,.cf button,.tool .free,.vid .vs{background:#0B3D91!important;color:#FFFFFF!important;border:2px solid #0B3D91!important;text-decoration:none!important}
.chip,.btn.g,.nch,.share a{background:#FFFFFF!important;color:#0B3D91!important;border:2px solid #4A4A4A!important;text-decoration:none!important}
.share a{font-weight:800}
.cnum{background:#EEF3FC!important;border:2px solid #0B3D91!important;color:#0B3D91!important}
.crst{background:#F4F4F4!important;color:#0A0A0A!important;border:2px solid #4A4A4A!important}
.sbox input,.cf input,.cf textarea{border:2px solid #4A4A4A!important;background:#FFFFFF!important;color:#0A0A0A!important}
a:focus-visible:focus-visible,button:focus-visible:focus-visible,input:focus-visible:focus-visible{outline:3px solid #0B3D91!important;outline-offset:2px!important}

a:focus:focus,button:focus:focus,input:focus:focus,textarea:focus:focus,[tabindex]:focus:focus{outline-style:solid!important;outline-width:3px!important;outline-color:#0B3D91!important;outline-offset:3px!important;box-shadow:0 0 0 3px #FFFFFF,0 0 0 6px #0B3D91!important}

html,body{-webkit-text-size-adjust:100%!important;text-size-adjust:100%!important}

/* focus ring that survives page-level !important rules */
button:focus,a:focus,input:focus,textarea:focus,[tabindex]:focus,
.cbtn:focus,.btn:focus,.qgo:focus,.qsg:focus,.ctap:focus,.nch:focus,.chip:focus,.share a:focus,
.art .bd a:focus,.crumbs a:focus,footer a:focus{
 outline:3px solid #0B3D91!important;outline-offset:3px!important;
 box-shadow:0 0 0 3px #FFFFFF,0 0 0 6px #0B3D91!important}
"""

def page(title, desc, cat_name, date, body, cover, link, related, canonical, slug, cat_key="", top=None, mins=1):
    top = top or []
    rel = "\n".join('<li><a href="../%s/">%s</a></li>' % (r["slug"], esc(r["title"])) for r in related)
    cat_url = SITE + "#" + cat_key if cat_key else SITE
    ld = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": title,
        "description": desc,
        "inLanguage": "ar",
        "mainEntityOfPage": canonical,
        "publisher": {"@type": "Organization", "name": "ميديا أون لاين"},
        "author": {"@type": "Person", "name": AUTHOR},
        "articleSection": cat_name,
    }
    if date:
        ld["datePublished"] = date
        ld["dateModified"] = date
    if cover:
        ld["image"] = cover
    bc = {
        "@context": "https://schema.org", "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "الرئيسية", "item": SITE},
            {"@type": "ListItem", "position": 2, "name": cat_name, "item": cat_url},
            {"@type": "ListItem", "position": 3, "name": title, "item": canonical},
        ],
    }
    cover_html = ('<img class="cover" src="%s" alt="%s" loading="lazy">' % (esc(cover), esc(title))) if cover else ""
    src_html = ('<p class="src"><a href="%s" target="_blank" rel="noopener">المصدر / الرابط الأصلي</a></p>' % esc(link)) if link else ""
    q_url = urllib.parse.quote(canonical, safe="")
    q_txt = urllib.parse.quote(title + " - ميديا أون لاين", safe="")
    share = ('<div class="share"><b>شارك المقال:</b>'
             '<a href="https://wa.me/?text=%s%%20%s" target="_blank" rel="noopener">واتساب</a>'
             '<a href="https://www.facebook.com/sharer/sharer.php?u=%s" target="_blank" rel="noopener">فيسبوك</a>'
             '<a href="https://x.com/intent/post?text=%s&amp;url=%s" target="_blank" rel="noopener">X</a></div>'
             % (q_txt, q_url, q_url, q_txt, q_url))
    date_html = ("<span>آخر تحديث: %s</span>" % esc(date)) if date else ""
    mr = ""
    if top:
        mr = ('<section id="mostread-static"><h2>الأكثر قراءة</h2><ul class="rel">%s</ul></section>'
              % "\n".join('<li><a href="../%s/">%s</a></li>' % (r["slug"], esc(r["title"])) for r in top))
    counter = ('<script>try{var k="v_%s";if(!localStorage.getItem(k)){localStorage.setItem(k,"1");'
               'fetch("https://abacus.jasoncameron.dev/hit/%s/%s")}}catch(e){}</script>' % (slug, VIEWS_NS, slug))
    return """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} | ميديا أون لاين</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{canonical}">
<link rel="alternate" type="application/rss+xml" title="ميديا أون لاين" href="{site}feed.xml">
<meta property="og:type" content="article">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:locale" content="ar_AR">
<meta property="og:url" content="{canonical}">
<script type="application/ld+json">{ld}</script>
<script type="application/ld+json">{bc}</script>
{font}
<style>{css}</style>
</head>
<body class="c-{ck}">
<div class="wrap">
<div class="top"><a class="brand" href="{site}">ميديا أون لاين</a><a href="{site}">الموقع الرئيسي</a></div>
<nav class="crumbs" aria-label="مسار التنقل"><a href="{site}">الرئيسية</a><span class="sep">›</span><a href="{cat_url}">{cat_name}</a><span class="sep">›</span><span>{title}</span></nav>
<span class="badge">{cat_name}</span>
<h1>{title}</h1>
<div class="meta"><span>وقت القراءة: {mins}</span>{date_html}<span>بقلم {author}</span></div>
{cover_html}
{body_html}
{src_html}
{share}
<div class="author"><div class="av">أ</div><div><b>{author}</b><span>صاحب «ميديا أون لاين». يكتب شروحات عربية مبسطة في التقنية والذكاء الاصطناعي والإعلام الرقمي، وله قناة على <a href="https://www.youtube.com/@AshrafEltaherOfficial" target="_blank" rel="noopener">يوتيوب</a>.</span></div></div>
{mr}
<h2>مقالات ذات صلة</h2>
<ul class="rel">{rel}</ul>
<footer>
<span>ميديا أون لاين © 2026 — تصميم وتطوير: {author}</span>
<span><a href="{site}articles/">كل المقالات</a> &nbsp; <a href="{site}feed.xml">RSS</a> &nbsp; <a href="{backup}" target="_blank" rel="noopener">نسخة احتياطية من الموقع</a></span>
</footer>
</div>
{counter}
</body>
</html>
""".format(title=esc(title), desc=esc(desc), canonical=esc(canonical), ld=json.dumps(ld, ensure_ascii=False),
           bc=json.dumps(bc, ensure_ascii=False), site=SITE, cat_name=esc(cat_name), cat_url=esc(cat_url),
           date_html=date_html, mins=ar_minutes(mins), author=AUTHOR, cover_html=cover_html,
           body_html=paragraphs(body), src_html=src_html, share=share, mr=mr, rel=rel, backup=BACKUP,
           font=HEAD_FONT, css=CSS + THEME_C, counter=counter, ck=cat_key or 'tech')

def write_feed(arts):
    import datetime, email.utils
    items = []
    for a in reversed(arts[-30:] if len(arts) > 30 else arts):
        pub = ""
        try:
            dt = datetime.datetime.strptime(a["date"], "%Y-%m-%d").replace(tzinfo=datetime.timezone.utc)
            pub = "<pubDate>%s</pubDate>" % email.utils.format_datetime(dt)
        except Exception:
            pass
        u = SITE + "articles/" + a["slug"] + "/"
        desc = re.sub(r"\s+", " ", a["body"])[:300].strip()
        items.append("<item><title>%s</title><link>%s</link><guid isPermaLink=\"true\">%s</guid>%s<category>%s</category><description>%s</description></item>"
                     % (esc(a["title"]), esc(u), esc(u), pub, esc(CATS.get(a["cat"], ("", a["cat"]))[1]), esc(desc)))
    with open("feed.xml", "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>ميديا أون لاين</title><link>%s</link>'
                '<description>مقالات عربية في التقنية والذكاء الاصطناعي والإعلام والرياضة والاقتصاد والثقافة والصحة النفسية وكورسات سيسكو.</description>'
                '<language>ar</language>%s</channel></rss>\n' % (SITE, "".join(items)))

def write_videos():
    """Latest videos of the YouTube channel from its public RSS feed. Keeps the old file on failure."""
    CH = "UCv-Js7rQ3we_5d3AQ37rKmg"
    try:
        req = urllib.request.Request("https://www.youtube.com/feeds/videos.xml?channel_id=" + CH,
                                     headers={"User-Agent": "media-online-build"})
        with urllib.request.urlopen(req, timeout=30) as r:
            xml = r.read().decode("utf-8", "replace")
        out = []
        for e in re.findall(r"<entry>.*?</entry>", xml, re.S)[:8]:
            vid = re.search(r"<yt:videoId>(.*?)</yt:videoId>", e).group(1)
            ttl = html.unescape(re.search(r"<title>(.*?)</title>", e, re.S).group(1)).strip()
            pub = re.search(r"<published>(.*?)</published>", e).group(1)[:10]
            out.append({"id": vid, "t": ttl, "d": pub})
        if out:
            with open("videos.json", "w", encoding="utf-8") as f:
                json.dump(out, f, ensure_ascii=False)
    except Exception as ex:
        print("videos.json not updated:", ex)

def write_404():
    with open("404.html", "w", encoding="utf-8") as f:
        f.write("""<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex">
<title>الصفحة غير موجودة | ميديا أون لاين</title>%s<style>%s
.box{text-align:center;padding:70px 0 30px}.box .n{font-size:90px;font-weight:900;line-height:1.1;background:linear-gradient(90deg,var(--c1),var(--c2));-webkit-background-clip:text;background-clip:text;color:transparent}
.btn{display:inline-block;margin:6px;padding:12px 26px;border-radius:14px;font-weight:800;background:var(--card);border:1px solid var(--line2);color:var(--txt)}
.btn.p{background:linear-gradient(90deg,var(--c1),var(--c2));color:#fff;border:0}</style></head><body><div class="wrap">
<div class="top"><a class="brand" href="%s">ميديا أون لاين</a></div>
<div class="box"><div class="n">404</div><h1>الصفحة غير موجودة</h1>
<p>ربما تغيّر الرابط أو لم تعد الصفحة متاحة. يمكنك العودة للرئيسية أو تصفح كل المقالات.</p>
<a class="btn p" href="%s">الرئيسية</a><a class="btn" href="%sarticles/">كل المقالات</a></div></div></body></html>"""
                % (HEAD_FONT, CSS, SITE, SITE, SITE))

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
        if "commons.wikimedia.org" in cover and "ويكيميديا" not in body:
            _fn = cover.split("Special:FilePath/")[-1].split("?")[0].replace("_", " ")
            body = body + "\n\nالصورة: ويكيميديا كومنز، ملف " + _fn + "، وتفاصيل رخصته على صفحة الملف."
        arts.append({"cat": cat, "title": title, "date": date, "body": body, "link": link,
                     "cover": cover, "fresh": "نعم" in fresh, "slug": slug_for(cat, title)})
    os.makedirs(OUT, exist_ok=True)
    views = get_views([a["slug"] for a in arts])
    ranked = [a for a in sorted(arts, key=lambda x: -views.get(x["slug"], 0)) if views.get(a["slug"], 0) > 0]
    urls = [SITE]
    for i, a in enumerate(arts):
        cat_name = CATS.get(a["cat"], ("misc", a["cat"]))[1]
        desc = re.sub(r"\s+", " ", a["body"])[:155].strip()
        same = [x for x in arts if x["cat"] == a["cat"] and x["title"] != a["title"]]
        others = [x for x in reversed(arts) if x["cat"] != a["cat"]]
        related = (same + others)[:4]
        top = [x for x in ranked if x["slug"] != a["slug"]][:4] if len(ranked) >= 5 else []
        canonical = SITE + "articles/" + a["slug"] + "/"
        d = os.path.join(OUT, a["slug"])
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
            f.write(page(a["title"], desc, cat_name, a["date"], a["body"], a["cover"],
                         a["link"], related, canonical, a["slug"],
                         CATS.get(a["cat"], ("", ""))[0], top, reading_minutes(a["body"])))
        urls.append(canonical)
    # index of articles
    items = "\n".join('<li><a href="%s/">%s</a> <span class="d">%s</span></li>'
                      % (a["slug"], esc(a["title"]), esc(a["date"])) for a in arts)
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as f:
        f.write("""<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>كل المقالات | ميديا أون لاين</title>
<meta name="description" content="فهرس كل مقالات موقع ميديا أون لاين: التقنية والذكاء الاصطناعي والرياضة والاقتصاد والفن والثقافة والصحة النفسية وكورسات سيسكو.">
<link rel="canonical" href="%sarticles/">
<style>body{margin:0;background:#e8f3ff;color:#06182e;font-family:Tahoma,system-ui,sans-serif;line-height:2;padding:24px}
a{color:#0a54c8;text-decoration:underline}h1{font-size:26px}li{margin:9px 0;font-size:16px}.d{color:#33496a;font-size:13px}
.wrap{max-width:820px;margin:0 auto}</style></head><body><div class="wrap">
<h1>كل المقالات</h1><ul>%s</ul><p><a href="%s">العودة للموقع</a></p></div></body></html>"""
                % (SITE, items, SITE))
    urls.append(SITE + "articles/")
    write_feed(arts)
    write_404()
    write_videos()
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
