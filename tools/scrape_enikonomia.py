"""Scrape Εύη Κατσώλη's enikonomia.gr author archive into per-page JSON files.
Usage: python3 -I scrape_enikonomia.py OUTDIR FIRST LAST   (resumable, polite delay)
"""
import html, json, os, re, sys, time, urllib.request

OUT, FIRST, LAST = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
os.makedirs(OUT, exist_ok=True)
MONTHS = {"Ιανουαρίου":1,"Φεβρουαρίου":2,"Μαρτίου":3,"Απριλίου":4,"Μαΐου":5,"Ιουνίου":6,
          "Ιουλίου":7,"Αυγούστου":8,"Σεπτεμβρίου":9,"Οκτωβρίου":10,"Νοεμβρίου":11,"Δεκεμβρίου":12}
TODAY = time.strftime("%Y-%m-%d")

def text(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()

def parse(h):
    items = []
    for a in h.split('<div class="archive-post-wrapper">')[1:]:
        m = re.search(r'archive-post-title">\s*<a href="([^"]+)">(.*?)</a>', a, re.S)
        if not m:
            continue
        url, title = m.group(1), text(m.group(2))
        dt = re.search(r'post-datetime">(.*?)</div>', a, re.S)
        dts = text(dt.group(1)) if dt else ""
        d = TODAY
        md = re.search(r"(\d{1,2}) (\S+) (\d{4})", dts)
        if md and md.group(2) in MONTHS:
            d = f"{md.group(3)}-{MONTHS[md.group(2)]:02d}-{int(md.group(1)):02d}"
        cat = re.search(r'post-category">(.*?)</div>', a, re.S)
        ex = re.search(r'archive-post-excerpt">(.*?)</div>', a, re.S)
        img = re.search(r"background-image:url\(([^)]+)\)", a)
        items.append({"t": title, "u": url, "c": text(cat.group(1)) if cat else "", "d": d,
                      "x": text(ex.group(1)).rstrip(".…") if ex else "",
                      "i": img.group(1) if img else "", "v": []})
    return items

for p in range(FIRST, LAST + 1):
    fn = os.path.join(OUT, f"{p:05d}.json")
    if os.path.exists(fn):
        continue
    url = "https://www.enikonomia.gr/author/katsoli/" + (f"page/{p}/" if p > 1 else "")
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (portfolio archive builder)"})
            h = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
            break
        except Exception as e:
            print("retry", p, e, flush=True)
            time.sleep(5 * (attempt + 1))
    else:
        print("FAILED", p, flush=True)
        continue
    items = parse(h)
    json.dump(items, open(fn, "w", encoding="utf-8"), ensure_ascii=False)
    if p % 50 == 0 or not items:
        print(p, len(items), items[-1]["d"] if items else "-", flush=True)
    time.sleep(0.6)
print("DONE", flush=True)
