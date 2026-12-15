#!/usr/bin/env python3
"""Refresh data/jdplus.json from the Just Dance Fandom wiki's Just Dance+ page.

Uses the wiki's MediaWiki API (the interface meant for programs), checks the
page revision first and stops if nothing changed, and refuses suspicious
updates so a broken table never reaches the site.

Exit codes: 0 = updated or unchanged (see the first output line), 1 = refused.
Run:  python3 tools/jdplus.py [--force]
"""
import json, re, sys, urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "jdplus.json"
API = ("https://justdance.fandom.com/api.php?action=parse&page=Just_Dance%2B"
       "&prop=wikitext|revid&format=json&formatversion=2")
UA = "JustDanceSongFinderBot/1.0 (+https://justdance.zacharybull.com; weekly Just Dance+ list sync)"
MAX_CHANGE = 15     # songs added + removed in one update before we refuse
MIN_SONGS = 300

CHANGES = ROOT / "data" / "changes.json"

def log_changes(service, added, removed):
    """Keep a dated record of songs added to and removed from a service, newest first,
    for the site's What's new page. The wiki keeps added dates; removals are only known
    from these weekly checks."""
    if not added and not removed:
        return
    log = json.loads(CHANGES.read_text()) if CHANGES.exists() else []
    log.insert(0, {"date": date.today().isoformat(), "service": service,
                   "added": [{"t": s["t"], "a": s["a"]} for s in added],
                   "removed": [{"t": s["t"], "a": s["a"]} for s in removed]})
    CHANGES.write_text(json.dumps(log[:500], ensure_ascii=False, indent=1) + "\n")

def fetch():
    req = urllib.request.Request(API, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        d = json.load(r)
    return d["parse"]["revid"], d["parse"]["wikitext"]

def clean(cell):
    c = re.sub(r"<ref[^>]*/>|<ref[^>]*>.*?</ref>", "", cell, flags=re.S)
    c = re.sub(r"<br\s*/?>\s*\(.*?\)", "", c)              # "(Groove Century)" cover credits
    c = re.sub(r"\[\[File:[^\]]*\]\]", "", c)
    c = re.sub(r"\{\{(?!G\|)[^{}]*\}\}", "", c)            # {{Covered}} and other markers
    c = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", c)
    c = re.sub(r"<[^>]+>", " ", c).replace("'''", "").replace("''", "")
    c = c.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("&amp;", "&")
    c = re.sub(r"\(\s*\)", "", c)                          # "()" left by logo templates
    return re.sub(r"\s+", " ", c).strip()

GAMES = {"1": "Just Dance", "2": "Just Dance 2", "3": "Just Dance 3", "4": "Just Dance 4",
         "jdu": "Just Dance Unlimited", "jduc": "Just Dance Unlimited (China)", "abba": "ABBA: You Can Dance",
         "k1": "Just Dance Kids", "k2": "Just Dance Kids 2", "k3": "Just Dance Kids 2014", "now": "Just Dance Now",
         "vr": "Just Dance VR"}

def game_name(cell):
    m = re.search(r"\{\{G\|([^}|]+)", cell)
    if not m:
        return clean(cell) or "Just Dance+ exclusive"
    v = m.group(1).strip()
    if v in GAMES:
        return GAMES[v]
    if re.fullmatch(r"20(1[4-9]|2[0-2])", v):
        return f"Just Dance {v}"
    if re.fullmatch(r"20[2-3]\d", v):
        return f"Just Dance {v} Edition"
    return v

def parse(wikitext):
    start = wikitext.index("===Classic Routines===")
    body = wikitext[start:wikitext.index("\n|}", start)]
    cap = re.search(r"\|\+\s*As of ([^,]+, \d{4}), (\d+) songs", body)
    rows = []
    for chunk in body.split("\n|-")[1:]:
        lines = [l for l in chunk.strip().split("\n") if l.startswith("|") and not l.startswith("|+")]
        if not lines:
            continue
        cells = "||".join(l[1:] for l in lines).split("||")
        if len(cells) < 9:
            continue
        cells[0] = re.sub(r"\[\[([^|\]]+)\|\{\{[^}]*\}\}\]\]", lambda m: re.sub(r" \(song\)|/.*$", "", m.group(1)), cells[0])
        title, artist = re.sub(r"\s*(\(C\)|\*)\s*$", "", clean(cells[0])), clean(cells[1])
        artist = re.sub(r"\s+(ft\.|feat\.|featuring)\s+", " featuring ", artist)
        artist = re.sub(r"\s*\([^)]*\)$", "", artist)            # trailing cover credit
        artist = re.sub(r" by Just Dance .*$", "", artist)
        if not title or not artist:
            raise ValueError(f"empty title or artist in row: {chunk[:120]!r}")
        mode = clean(cells[3])
        mode = "Dance Crew" if re.match(r"(Dance Crew|Quartet)", mode) else mode.split(" ")[0]
        diff = clean(cells[4]).split(" ")[0]
        year = re.search(r"\d{4}", clean(cells[2]))
        rows.append({"t": title, "a": artist, "from": game_name(cells[7]), "added": clean(cells[8]),
                     "y": int(year.group()) if year else None,
                     "mode": mode if mode in ("Solo", "Duet", "Trio", "Dance Crew", "Quintet") else "",
                     "diff": diff if diff in ("Easy", "Medium", "Hard", "Extreme") else ""})
    return rows, (cap.group(1), int(cap.group(2))) if cap else (None, None)

def main():
    force = "--force" in sys.argv
    old = json.loads(OUT.read_text()) if OUT.exists() else None
    revid, wikitext = fetch()
    if old and old.get("revid") == revid and not force:
        print("unchanged: wiki page revision is the same as last time")
        return 0
    songs, (as_of, stated) = parse(wikitext)
    problems = []
    if len(songs) < MIN_SONGS:
        problems.append(f"only {len(songs)} songs parsed (expected at least {MIN_SONGS})")
    if stated and abs(stated - len(songs)) > 3:
        problems.append(f"parsed {len(songs)} songs but the wiki says {stated}")
    k = lambda s: (s["t"].lower(), s["a"].lower())
    added = removed = []
    if old:
        before, after = {k(s) for s in old["songs"]}, {k(s) for s in songs}
        added = sorted(s["t"] for s in songs if k(s) not in before)
        removed = sorted(s["t"] for s in old["songs"] if k(s) not in after)
        if len(added) + len(removed) > MAX_CHANGE and not force:
            problems.append(f"{len(added)} added and {len(removed)} removed in one update looks wrong")
    if problems:
        print("refused: " + "; ".join(problems))
        return 1
    # The wiki page gets edited for all sorts of reasons. Only save (and so open a
    # pull request) when the song data itself has changed.
    if old and old["songs"] == songs and not force:
        print("unchanged: the wiki page was edited but the song list is the same")
        return 0
    details = 0
    if old:
        before_rows = {k(s): s for s in old["songs"]}
        details = sum(1 for s in songs if k(s) in before_rows and before_rows[k(s)] != s)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({
        "source": "https://justdance.fandom.com/wiki/Just_Dance%2B",
        "revid": revid, "as_of": as_of, "checked": date.today().isoformat(),
        "songs": songs}, ensure_ascii=False, indent=0) + "\n")
    summary = f"{len(songs)} songs"
    if old:
        log_changes("Just Dance+", [s for s in songs if k(s) not in before], [s for s in old["songs"] if k(s) not in after])
        summary += (f"; added {len(added)}: {', '.join(added) or 'none'}; removed {len(removed)}: {', '.join(removed) or 'none'}"
                    f"; details changed for {details} {'song' if details == 1 else 'songs'}")
    print("updated: " + summary)
    return 0

if __name__ == "__main__":
    sys.exit(main())
