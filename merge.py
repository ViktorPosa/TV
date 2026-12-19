#!/usr/bin/env python3
"""Merge M3U playlists listed in sources.txt into hu-de-uk.m3u.
Old entries are always replaced: the output contains exactly what the
source lists contain right now."""
import re, sys, urllib.request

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
    out, seen = ["#EXTM3U"], set()
    # base.m3u: hand-picked channels that always stay in the playlist
    try:
        for ext, stream in parse(open("base.m3u", encoding="utf-8").read()):
            if stream not in seen:
                seen.add(stream); out += [ext, stream]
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
            # everything from sources.txt goes into its own group
            group = group or "Forrás"
            if 'group-title="' in ext:
                ext = re.sub(r'group-title="[^"]*"', f'group-title="{group}"', ext)
            else:
                ext = ext.replace("#EXTINF:-1", f'#EXTINF:-1 group-title="{group}"', 1)
            out += [ext, stream]
    with open("hu-de-uk.m3u", "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    print(f"Wrote {len(seen)} channels")

if __name__ == "__main__":
    main()
