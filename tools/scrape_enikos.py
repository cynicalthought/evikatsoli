"""Scrape Εύη Κατσώλη's enikos.gr author archive into per-page JSON files.
Usage: python3 -I scrape_enikos.py OUTDIR FIRST LAST
Resumable: pages already saved are skipped. Polite delay between requests.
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
    for a in h.split('<article class="archive-post')[1:]:
        a = a.split("</article>")[0]
        m = re.search(r'archive-post-title.*?<a href="([^"]+)">(.*?)</a>', a, re.S)
        if not m:
            continue
        url, title = m.group(1), text(m.group(2))
        ex = re.search(r'archive-post-excerpt[^>]*>(.*?)</div>', a, re.S)
        dt = re.search(r'post-datetime">(.*?)</div>\s*</div>', a, re.S)
        dts = text(dt.group(1)) if dt else ""
        d = TODAY
        md = re.search(r"(\d{1,2}) (\S+) (\d{4})", dts)
        if md and md.group(2) in MONTHS:
            d = f"{md.group(3)}-{MONTHS[md.group(2)]:02d}-{int(md.group(1)):02d}"
        img = re.search(r'<img[^>]+src="([^"]+)"', a)
        types = re.findall(r"type-label has-(\w+)", a)
        cm = re.match(r"https://www\.enikos\.gr/([^/]+)/", url)
        items.append({"t": title, "u": url, "c": cm.group(1) if cm else "", "d": d,
                      "x": text(ex.group(1)).rstrip(".…") if ex else "",
                      "i": img.group(1) if img else "", "v": types})
    return items

empty = 0
for p in range(FIRST, LAST + 1):
    fn = os.path.join(OUT, f"{p:05d}.json")
    if os.path.exists(fn):
        continue
    url = "https://www.enikos.gr/author/katsoli/" + (f"page/{p}/" if p > 1 else "")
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
    empty = 0 if items else empty + 1
    if empty >= 3:
        print('END at', p, flush=True); break
    json.dump(items, open(fn, "w", encoding="utf-8"), ensure_ascii=False)
    if p % 50 == 0 or not items:
        print(p, len(items), items[-1]["d"] if items else "-", flush=True)
    time.sleep(0.6)
print("DONE", flush=True)
