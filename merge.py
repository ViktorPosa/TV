#!/usr/bin/env python3
"""Merge M3U playlists listed in sources.txt into hu-de-uk.m3u.
Base channels (base.m3u) always stay; source entries follow their
source lists (removed there = removed here). Ordering after every
refresh: RTL/TV2 channels first, regional/music/small channels last."""
import re, sys, urllib.request, unicodedata

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "ignore")

def parse(text):
    entries, ext = [], None
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("#EXTINF"):
            ext = line
        elif line and not line.startswith("#") and ext:
            entries.append((ext, line)); ext = None
    return entries

def norm(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s.lower())
                   if not unicodedata.combining(c))

# regional / music / small no-name channels go to the end
END_WORDS = [
    # music
    "muzsika", "slager", "zenebutik", "oxygen music", "musicplus",
    "dance tv", "deluxe music", "radio",
    # regional / local
    "varosi", "tersegi", "regio", "telepaks", "fehervar", "bajai",
    "berente", "csurgo", "gyongyosi", "hevizi", "kanizsa", "kapos",
    "karcag", "kecskemet", "kiskoros", "komaromi", "komlos", "makoi",
    "mezokovesdi", "oroszlanyi", "ozdi", "rakosmente", "solvadkerti",
    "soltvadkerti", "szecseny", "szolnok", "keszthely", "szentendre",
    "tatai", "vasarhelyi", "zalaegerszegi", "budakalasz", "eger",
    "fuzesabony", "tisza tv", "balaton tv", "zuglo", "hegyvidek",
    "al fold", "alfold", "jaszsagi", "kecskemeti",
    # small no-name channels
    "7.tv", "16tv", "btv", "dstv", "estv", "pvtv", "sixo", "xv tv",
    "fix tv", "dtv", "heti tv", "williams", "globo", "golya", "halom",
    "egyker", "city tv", "citytv", "daru tv", "mora-net", "pilis",
    "trimedio", "volgyhid", "vtv", "tv7", "liceum", "apostol",
    "pax tv", "gran tv", "dikh", "hangulat", "budapest europa",
]

def tier(ext):
    name = norm(ext.rsplit(",", 1)[-1])
    m = re.search(r'group-title="([^"]*)"', ext)
    category = norm(m.group(1)) if m else ""
    if re.search(r"\brtl\b", name) or re.search(r"\btv2\b", name):
        return 0
    if "music" in category or any(w in name for w in END_WORDS):
        return 2
    return 1

def main():
    sources = []
    for raw in open("sources.txt", encoding="utf-8"):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "|" in line:
            group, url = [p.strip() for p in line.split("|", 1)]
        else:
            group, url = None, line
        sources.append((group, url))
    collected, seen = [], set()  # (tier, ext, stream), stable order
    # base.m3u: hand-picked channels that always stay in the playlist
    try:
        for ext, stream in parse(open("base.m3u", encoding="utf-8").read()):
            if stream not in seen:
                seen.add(stream); collected.append((tier(ext), ext, stream))
    except FileNotFoundError:
        pass
    for group, url in sources:
        try:
            entries = parse(fetch(url))
        except Exception as e:
            print(f"WARN: could not fetch {url}: {e}", file=sys.stderr); continue
        for ext, stream in entries:
            if stream in seen:
                continue
            seen.add(stream)
            t = tier(ext)  # classify by original category/name first
            # everything from sources.txt goes into its own group
            g = group or "Forrás"
            if 'group-title="' in ext:
                ext = re.sub(r'group-title="[^"]*"', f'group-title="{g}"', ext)
            else:
                ext = ext.replace("#EXTINF:-1", f'#EXTINF:-1 group-title="{g}"', 1)
            collected.append((t, ext, stream))
    collected.sort(key=lambda e: e[0])  # stable: keeps order within tiers
    out = ["#EXTM3U"]
    for _, ext, stream in collected:
        out += [ext, stream]
    with open("hu-de-uk.m3u", "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    print(f"Wrote {len(seen)} channels")

if __name__ == "__main__":
    main()
