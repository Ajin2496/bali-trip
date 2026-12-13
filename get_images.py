#!/usr/bin/env python3
"""Download up to 5 free-licence photos per place from Wikipedia / Wikimedia Commons.

Run this on your own computer (it needs internet), in the same folder as
places.json and index.html:

    python3 get_images.py

It creates an img/ folder (files like must01-1.jpg ... must01-5.jpg) and an
images.js file with photographer and licence for every photo. Upload
index.html, images.js and the whole img/ folder to your GitHub repo.
Only Commons files with a free licence (CC or public domain) are kept.
Open photo_review.html afterwards to check every photo and mark any to replace or remove.
Places with fewer than 5 photos are listed in images_report.txt.
"""
from urllib.parse import quote
import json, os, re, sys, time, html, urllib.parse, urllib.request

UA = "BaliTripPage/1.0 (personal trip planner; contact: your-email@example.com)"
WP = "https://en.wikipedia.org/w/api.php"
CM = "https://commons.wikimedia.org/w/api.php"
FREE = re.compile(r"^(CC[ -]|CC0|Public domain|PD)", re.I)
SKIP = re.compile(r"map|logo|flag|coat of arms|diagram|icon|poster|screenshot|\.svg|\.gif|\.pdf|\.tif", re.I)
MAXN = 5


def get(url, binary=False):
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=40) as r:
                data = r.read()
            return data if binary else json.loads(data.decode("utf-8"))
        except Exception:
            if attempt == 2:
                raise
            time.sleep(2 + attempt * 2)


def api(base, **p):
    p["format"] = "json"
    return get(base + "?" + urllib.parse.urlencode(p))


def strip(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()


def lic_from(ii):
    m = ii.get("extmetadata", {})
    lic = strip(m.get("LicenseShortName", {}).get("value"))
    if not FREE.match(lic):
        return None
    return {"a": strip(m.get("Artist", {}).get("value"))[:80] or "Unknown author",
            "l": lic, "u": ii.get("descriptionurl", "")}


def lead_photo(p):
    """The photo Wikipedia uses at the top of the article (best hero image)."""
    common = dict(action="query", prop="pageimages|extracts", piprop="thumbnail|name",
                  pithumbsize=1000, exintro=1, explaintext=1, exchars=400, redirects=1)
    if p.get("wiki"):
        d = api(WP, titles=p["wiki"], **common)
        pages = list(d.get("query", {}).get("pages", {}).values())
    else:
        q = re.split(r" / | and |:|\(", p["title"])[0].strip() + " Bali"
        d = api(WP, generator="search", gsrsearch=q, gsrlimit=5, exlimit=5, pilimit=5, **common)
        pages = sorted(d.get("query", {}).get("pages", {}).values(), key=lambda x: x.get("index", 99))
    for pg in pages:
        th = pg.get("thumbnail", {}).get("source")
        txt = (pg.get("extract") or "") + " " + pg.get("title", "")
        if th and pg.get("pageimage") and re.search(r"bali|indonesia", txt, re.I):
            return pg["pageimage"]
    return None


def commons_files(term, limit=25):
    d = api(CM, action="query", generator="search", gsrnamespace=6, gsrsearch=term, gsrlimit=limit,
            prop="imageinfo", iiprop="url|extmetadata|mime|size", iiurlwidth=1000)
    pages = sorted(d.get("query", {}).get("pages", {}).values(), key=lambda x: x.get("index", 99))
    out = []
    for pg in pages:
        ii = (pg.get("imageinfo") or [None])[0]
        name = pg.get("title", "")
        if not ii or SKIP.search(name) or ii.get("mime") not in ("image/jpeg", "image/png"):
            continue
        if ii.get("width", 0) < 900:
            continue
        lic = lic_from(ii)
        if lic and ii.get("thumburl"):
            out.append((name, ii["thumburl"], lic))
    return out


def one_file(fname):
    d = api(CM, action="query", titles="File:" + fname, prop="imageinfo",
            iiprop="url|extmetadata|mime|size", iiurlwidth=1000)
    for pg in d.get("query", {}).get("pages", {}).values():
        ii = (pg.get("imageinfo") or [None])[0]
        if ii:
            lic = lic_from(ii)
            if lic and ii.get("thumburl"):
                return pg.get("title", ""), ii["thumburl"], lic
    return None


def photos_for(p):
    found, seen = [], set()
    lead = lead_photo(p)
    if lead:
        f = one_file(lead)
        if f:
            found.append(f)
            seen.add(f[0])
    base = p.get("wiki") or re.split(r" / | and |:|\(", p["title"])[0].strip()
    for term in (base + " Bali", base):
        if len(found) >= MAXN:
            break
        for f in commons_files(term):
            if f[0] not in seen:
                seen.add(f[0])
                found.append(f)
            if len(found) >= MAXN:
                break
    return found[:MAXN]


TABS = {"must": "Must-visit", "hidden": "Hidden gems", "adv": "Adventure", "act": "Activities",
        "club": "Beach clubs", "dive": "Snorkel and dive", "night": "Nightlife and shows",
        "well": "Wellness and classes", "stay": "Stays"}


def write_review(places, out):
    import csv
    rows = []
    cards = []
    for p in places:
        items = out.get(p["key"], [])
        m = re.match(r"([a-z]+)(\d+)", p["key"])
        code = f"{m.group(1)}{int(m.group(2)) + 1:02d}"
        tab = TABS.get(m.group(1), m.group(1))
        body = []
        for k, it in enumerate(items, 1):
            name = f"{code}-{k}"
            rows.append([tab, p["title"], it["f"], it["a"], it["l"], it["u"]])
            body.append(
                f'<figure><img src="{html.escape(it["f"])}" loading="lazy" alt="">'
                f'<figcaption><b>{name}</b><br>{html.escape(it["a"])}, {html.escape(it["l"])} '
                f'<a href="{html.escape(it["u"])}" target="_blank">source</a><br>'
                f'<select data-n="{name}"><option value="">OK</option><option value="rep">I will replace</option>'
                f'<option value="hide">Remove</option></select></figcaption></figure>')
        if not items:
            body.append("<p class=none>No free-licence photo found. Add your own as "
                        f"<b>{code}-1.jpg</b>.</p>")
        cards.append(f'<section><h3>{html.escape(tab)} &middot; {html.escape(p["title"])} '
                     f'<small>({code})</small> <a class=gi target=_blank href="https://www.google.com/search?tbm=isch&q={quote(p["title"]+" Bali")}">&#128270; Google Images</a></h3><div class=row>{"".join(body)}</div></section>')
    page = """<!doctype html><meta charset=utf-8><title>Photo review</title>
<style>body{font-family:Arial,sans-serif;margin:0;background:#f4f6f5;color:#13302d}
header{position:sticky;top:0;background:#0f766e;color:#fff;padding:10px 16px;z-index:5;display:flex;gap:12px;align-items:center;flex-wrap:wrap}
header button{padding:8px 14px;border:0;border-radius:8px;font-weight:700;cursor:pointer}
main{padding:12px 16px}section{background:#fff;border-radius:12px;padding:10px 14px;margin:0 0 12px}
h3{margin:0 0 8px;font-size:1rem}.row{display:flex;gap:10px;overflow-x:auto}
figure{margin:0;flex:0 0 190px;font-size:.72rem}figure img{width:190px;height:125px;object-fit:cover;border-radius:8px;background:#ddd}
.none{color:#b45309}select{margin-top:4px;width:100%}</style>
<header><b>Photo review</b><span>Leave OK for good photos. Mark the others, then:</span>
<button onclick="go()">Copy my decisions</button><span id=m></span></header><main>""" + "".join(cards) + """</main>
<script>function go(){var r=[],h=[];document.querySelectorAll('select').forEach(function(s){if(s.value=='rep')r.push(s.dataset.n);if(s.value=='hide')h.push(s.dataset.n)});
var t='window.REPLACED = '+JSON.stringify(r)+';\\nwindow.HIDE = '+JSON.stringify(h)+';\\n';
var done=function(){document.getElementById('m').textContent='Copied: '+r.length+' to replace, '+h.length+' to remove'};
if(navigator.clipboard)navigator.clipboard.writeText(t).then(done,function(){prompt('Copy:',t)});else prompt('Copy:',t)}</script>"""
    open("photo_review.html", "w", encoding="utf-8").write(page)
    with open("photo_review.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Category", "Place", "File", "Photographer", "Licence", "Source page"])
        w.writerows(rows)


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    os.chdir(here)
    places = json.load(open("places.json", encoding="utf-8"))
    os.makedirs("img", exist_ok=True)
    out, report = {}, []
    for n, p in enumerate(places, 1):
        try:
            m = re.match(r"([a-z]+)(\d+)", p["key"])
            base = f"{m.group(1)}{int(m.group(2)) + 1:02d}"
            items = []
            for k, (name, url, lic) in enumerate(photos_for(p), 1):
                ext = os.path.splitext(urllib.parse.urlparse(url).path)[1].lower() or ".jpg"
                path = f"img/{base}-{k}{ext}"
                open(path, "wb").write(get(url, binary=True))
                items.append(dict(lic, f=path, t=name))
                time.sleep(0.3)
            if items:
                out[p["key"]] = items
            print(f"[{n}/{len(places)}] {len(items)} photos  {p['title']}")
            if len(items) < MAXN:
                report.append(f"{base}  {p['title']}: {len(items)} of {MAXN}")
        except Exception as e:
            report.append(f"{p['title']}: error {e}")
            print(f"[{n}/{len(places)}] !  {p['title']}: {e}")
        time.sleep(0.4)
    with open("images.js", "w", encoding="utf-8") as f:
        f.write("window.IMG=" + json.dumps(out, ensure_ascii=False, indent=0) + ";\n")
    total = sum(len(v) for v in out.values())
    with open("images_report.txt", "w", encoding="utf-8") as f:
        f.write(f"Downloaded {total} photos for {len(out)} of {len(places)} places\n\n"
                "Places with fewer than 5 photos (add your own as e.g. must01-2.jpg):\n" + "\n".join(report) + "\n")
    write_review(places, out)
    print(f"\nDone: {total} photos. Open photo_review.html to check them, and see images_report.txt")


if __name__ == "__main__":
    sys.exit(main())
