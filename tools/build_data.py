"""Merge scraped pages into compact per-year JSON files for the site.
Usage: python3 -I build_data.py SCRATCH_DIR SITE_DIR
Row format: [title, path, category, date, image, flags, source]
  source 0 = enikos.gr, 1 = enikonomia.gr; flags: v=video g=gallery a=audio
"""
import glob, json, os, sys
from collections import Counter, defaultdict

SRC, SITE = sys.argv[1], sys.argv[2]
OUT = os.path.join(SITE, "data")
os.makedirs(OUT, exist_ok=True)

CATS = {"politics":"Πολιτική","society":"Κοινωνία","economy":"Οικονομία","international":"Διεθνή",
        "lifestyle":"Lifestyle","media":"Media","sports":"Αθλητικά","sport":"Αθλητικά","health":"Υγεία",
        "tech":"Τεχνολογία","technology":"Τεχνολογία","culture":"Πολιτισμός","entertainment":"Ψυχαγωγία",
        "world":"Διεθνή","greece":"Ελλάδα","cars":"Αυτοκίνητο","food":"Γεύση","travel":"Ταξίδια",
        "science":"Επιστήμη","weather":"Καιρός","uncategorized":"Γενικά","my-money":"Τα λεφτά μου",
        "timeliness":"Επικαιρότητα"}
HOSTS = ["https://www.enikos.gr/", "https://www.enikonomia.gr/"]
DEFAULT_IMG = "default-post-img"

rows, seen = [], set()
for s, folder in enumerate(["pages", "pages_eko"]):
    last = None
    for fn in sorted(glob.glob(os.path.join(SRC, folder, "*.json"))):
        for it in json.load(open(fn, encoding="utf-8")):
            if it["u"] in seen:
                continue
            seen.add(it["u"])
            d = it["d"]
            if d < "2000":           # bad/missing date on site: borrow neighbour's
                d = last or d
            last = d
            c = it["c"]
            c = CATS.get(c, c.replace("-", " ").capitalize()) if c and c.isascii() else c
            img = "" if DEFAULT_IMG in it["i"] else it["i"]
            for h in HOSTS:
                img = img.replace(h + "wp-content/uploads/", "")
            flags = "".join(sorted({"video":"v","gallery":"g","audio":"a"}[v] for v in it["v"] if v in ("video","gallery","audio")))
            rows.append([it["t"], it["u"].replace(HOSTS[s], ""), c, d, img, flags, s])

rows.sort(key=lambda r: r[3], reverse=True)
by_year = defaultdict(list)
for r in rows:
    by_year[r[3][:4]].append(r)
for y, rs in by_year.items():
    json.dump(rs, open(os.path.join(OUT, f"{y}.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

videos = [r for r in rows if "v" in r[5]]
meta = {
    "updated": rows[0][3] if rows else "",
    "total": len(rows),
    "bySource": [sum(1 for r in rows if r[6] == 0), sum(1 for r in rows if r[6] == 1)],
    "videos": len(videos),
    "first": rows[-1][3] if rows else "",
    "years": [{"y": y, "n": len(by_year[y])} for y in sorted(by_year, reverse=True)],
    "categories": [c for c, n in Counter(r[2] for r in rows).most_common(12) if c],
    "latest": rows[:40],
    "latestVideos": videos[:24],
}
json.dump(meta, open(os.path.join(OUT, "meta.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print(json.dumps({k: meta[k] for k in ("total", "bySource", "videos", "first", "updated", "categories")}, ensure_ascii=False))
print([(y["y"], y["n"]) for y in meta["years"]])
