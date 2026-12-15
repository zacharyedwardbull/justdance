#!/usr/bin/env python3
"""Refresh data/jdnow.json from the Just Dance Fandom wiki's Just Dance Now page.

Works like tools/jdplus.py: reads the page through the wiki's MediaWiki API,
stops if the page revision hasn't changed, and refuses suspicious updates so
a broken table never reaches the site.

Exit codes: 0 = updated or unchanged (see the first output line), 1 = refused.
Run:  python3 tools/jdnow.py [--force]
"""
import json, re, sys, urllib.request
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import modes            # table reading helpers
import jdplus           # game-code names

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "jdnow.json"
API = ("https://justdance.fandom.com/api.php?action=parse&page=Just_Dance_Now"
       "&prop=wikitext|revid&format=json&formatversion=2")
UA = "JustDanceSongFinderBot/1.0 (+https://justdance.zacharybull.com; weekly Just Dance Now list sync)"
MAX_CHANGE = 25     # songs added + removed in one update before we refuse (the catalogue rotates a lot)
MIN_SONGS = 250
GAMES = dict(jdplus.GAMES, jdp="Just Dance+", plus="Just Dance+", jdnow="Just Dance Now",
             now="Just Dance Now exclusive", doh="Just Dance: Decades of Hits")

def fetch():
    req = urllib.request.Request(API, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        d = json.load(r)
    return d["parse"]["revid"], d["parse"]["wikitext"]

def game_name(cell):
    m = re.search(r"\{\{G\|([^}|]+)", cell)
    if m and m.group(1).strip() in GAMES:
        return GAMES[m.group(1).strip()]
    name = jdplus.game_name(cell)
    return "Just Dance Now exclusive" if name == "Just Dance+ exclusive" else name

def parse(wikitext):
    start = wikitext.index("===Classic Routines===")
    end = wikitext.index("===Alternate Routines===", start)
    section = wikitext[start:end]
    stated = re.search(r"(\d+) songs are available", section)
    songs = {}
    for heads, rows in modes.tables(section):
        ci = {k: modes.col(heads, *n) for k, n in {
            "t": ("song",), "a": ("artist",), "y": ("year",), "mode": ("mode",),
            "diff": ("difficulty",), "g": ("original",), "d": ("release",)}.items()}
        if ci["t"] is None or ci["a"] is None:
            continue
        for cells in rows:
            if len(cells) < len(heads) - 1:
                continue
            cell = lambda k: cells[ci[k]] if ci[k] is not None and ci[k] < len(cells) else ""
            title, tags = modes.title_and_tags(cell("t"))
            if not title:
                continue
            artist = modes.text(cell("a"))
            artist = re.sub(r"\s*\([^)]*\)$", "", artist)                  # trailing cover credit
            artist = re.sub(r"\s+(ft\.|feat\.|featuring)\s+", " featuring ", artist)
            mode = modes.text(cell("mode"))
            mode = "Dance Crew" if re.match(r"(Dance Crew|Quartet|Quatuor)", mode) else mode.split(" ")[0]
            diff = modes.text(cell("diff")).split(" ")[0]
            year = re.search(r"\d{4}", modes.text(cell("y")))
            added = modes.text(re.sub(r"<s>.*?</s>", "", cell("d"), flags=re.S))   # struck dates are old releases
            k = (title.lower(), artist.lower())
            row = songs.get(k) or {
                "t": title, "a": artist, "from": game_name(cell("g")), "added": "",
                "y": int(year.group()) if year else None,
                "mode": mode if mode in ("Solo", "Duet", "Trio", "Dance Crew", "Quintet") else "",
                "diff": diff if diff in ("Easy", "Medium", "Hard", "Extreme") else "",
                "pack": "SP" in tags}
            if added:
                row["added"] = added              # rows repeat for re-releases; keep the latest date
            songs[k] = row
    return list(songs.values()), int(stated.group(1)) if stated else None

def main():
    force = "--force" in sys.argv
    old = json.loads(OUT.read_text()) if OUT.exists() else None
    revid, wikitext = fetch()
    if old and old.get("revid") == revid and not force:
        print("unchanged: wiki page revision is the same as last time")
        return 0
    songs, stated = parse(wikitext)
    problems = []
    if len(songs) < MIN_SONGS:
        problems.append(f"only {len(songs)} songs parsed (expected at least {MIN_SONGS})")
    if stated and abs(stated - len(songs)) > 15:      # the wiki's count includes a few entries outside the table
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
        "source": "https://justdance.fandom.com/wiki/Just_Dance_Now",
        "revid": revid, "stated": stated, "checked": date.today().isoformat(),
        "songs": songs}, ensure_ascii=False, indent=0) + "\n")
    summary = f"{len(songs)} songs"
    if old:
        jdplus.log_changes("Just Dance Now", [s for s in songs if k(s) not in before], [s for s in old["songs"] if k(s) not in after])
        summary += (f"; added {len(added)}: {', '.join(added) or 'none'}; removed {len(removed)}: {', '.join(removed) or 'none'}"
                    f"; details changed for {details} {'song' if details == 1 else 'songs'}")
    print("updated: " + summary)
    return 0

if __name__ == "__main__":
    sys.exit(main())
