#!/usr/bin/env python3
"""Download licensed Bali photos from Wikipedia/Wikimedia Commons.

Run this on your own computer (it needs internet), in the same folder as
places.json and index.html:

    python3 get_images.py

It creates an img/ folder and an images.js file. Upload index.html,
images.js and the whole img/ folder to your GitHub repo.
Only Commons files with a free licence (CC or public domain) are kept, and the
photographer and licence are saved so the page can show credits.
"""
import json, os, re, sys, time, html, urllib.parse, urllib.request

UA = "BaliTripPage/1.0 (personal trip planner; contact: your-email@example.com)"
WP = "https://en.wikipedia.org/w/api.php"
CM = "https://commons.wikimedia.org/w/api.php"
FREE = re.compile(r"^(CC[ -]|CC0|Public domain|PD)", re.I)


def get(url, binary=False):
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                data = r.read()
            return data if binary else json.loads(data.decode("utf-8"))
        except Exception as e:
            if attempt == 2:
                raise
            time.sleep(2 + attempt * 2)


def api(base, **p):
    p["format"] = "json"
    return get(base + "?" + urllib.parse.urlencode(p))


def strip(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()


def find_page(p):
    """Return (page title, thumbnail url, image file name) or None."""
    common = dict(action="query", prop="pageimages|extracts", piprop="thumbnail|name",
                  pithumbsize=900, exintro=1, explaintext=1, exchars=400, redirects=1)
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
            return pg["title"], th, pg["pageimage"]
    return None


def licence(fname):
    d = api(CM, action="query", titles="File:" + fname, prop="imageinfo", iiprop="extmetadata|url")
    for pg in d.get("query", {}).get("pages", {}).values():
        ii = (pg.get("imageinfo") or [None])[0]
        if not ii:
            return None
        m = ii.get("extmetadata", {})
        lic = strip(m.get("LicenseShortName", {}).get("value"))
        if not FREE.match(lic):
            return None
        return {"a": strip(m.get("Artist", {}).get("value"))[:80] or "Unknown author",
                "l": lic, "u": ii.get("descriptionurl", "")}
    return None


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    os.chdir(here)
    places = json.load(open("places.json", encoding="utf-8"))
    os.makedirs("img", exist_ok=True)
    out, missed = {}, []
    for n, p in enumerate(places, 1):
        try:
            hit = find_page(p)
            lic = licence(hit[2]) if hit else None
            if not (hit and lic):
                missed.append(p["title"] + ("  (no free photo)" if hit else "  (no match)"))
                print(f"[{n}/{len(places)}] -  {p['title']}")
                continue
            ext = os.path.splitext(urllib.parse.urlparse(hit[1]).path)[1].lower() or ".jpg"
            path = f"img/{p['key']}{ext}"
            open(path, "wb").write(get(hit[1], binary=True))
            lic["t"] = hit[0]
            lic["f"] = path
            out[p["key"]] = lic
            print(f"[{n}/{len(places)}] ok {p['title']}  <- {hit[0]}")
        except Exception as e:
            missed.append(p["title"] + f"  (error: {e})")
            print(f"[{n}/{len(places)}] !  {p['title']}: {e}")
        time.sleep(0.4)
    with open("images.js", "w", encoding="utf-8") as f:
        f.write("window.IMG=" + json.dumps(out, ensure_ascii=False, indent=0) + ";\n")
    with open("images_report.txt", "w", encoding="utf-8") as f:
        f.write(f"Downloaded {len(out)} of {len(places)}\n\nNo photo:\n" + "\n".join(missed) + "\n")
    print(f"\nDone: {len(out)} photos, {len(missed)} without. See images_report.txt")


if __name__ == "__main__":
    sys.exit(main())
