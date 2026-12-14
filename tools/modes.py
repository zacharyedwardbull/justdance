#!/usr/bin/env python3
"""Collect player modes, difficulty and alternate routines from the Just Dance Wiki.

Reads each game's page through the wiki's MediaWiki API and writes
data/modes.json. Disc data doesn't change, so this only needs running when
adding a game or correcting data:  python3 tools/modes.py
"""
import json, re, sys, time, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "modes.json"
UA = "JustDanceSongFinderBot/1.0 (+https://justdance.zacharybull.com; one-off game data import)"
PAGES = {  # our game id -> wiki page
    "jd1": "Just Dance (video game)", "jd2": "Just Dance 2", "jd3": "Just Dance 3",
    "jdgh": "Just Dance: Greatest Hits", "jd4": "Just Dance 4", "jd14": "Just Dance 2014",
    "jd15": "Just Dance 2015", "jd16": "Just Dance 2016", "jd17": "Just Dance 2017",
    "jd18": "Just Dance 2018", "jd19": "Just Dance 2019", "jd20": "Just Dance 2020",
    "jd21": "Just Dance 2021", "jd22": "Just Dance 2022", "jd23": "Just Dance 2023 Edition",
    "jd24": "Just Dance 2024 Edition", "jd25": "Just Dance 2025 Edition", "jd26": "Just Dance 2026 Edition",
    "jdbo": "Just Dance: Best Of", "jddoh": "Just Dance: Decades of Hits",
}
# sections to skip inside "Track List": not on the disc, or not the base game
SKIP = re.compile(r"Removed|Kids|Ubisoft Connect|Downloadable|DLC|Unlimited|Scrapped|Reveal|Video|Mashup|Party Master", re.I)
# markers on alternate routines that mean "not on the Wii disc"
NOT_ON_WII_DISC = {"DLC", "XDLC", "JDU", "WU", "S", "S-JDU", "I", "PS3", "RD", "R", "X360", "XO"}
DIFF = {"1": "Easy", "2": "Medium", "3": "Hard", "4": "Extreme", "Hardest": "Extreme"}
EFFORT = {"1": "Chill", "2": "Moderate", "3": "Intense"}
MODES = {"Quartet": "Dance Crew", "Quatuor": "Dance Crew", "Quintet": "Quintet"}

def fetch_one(page):
    url = ("https://justdance.fandom.com/api.php?action=parse&format=json&formatversion=2&redirects=1"
           "&prop=wikitext|revid&page=" + urllib.parse.quote(page))
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r:
        d = json.load(r)["parse"]
    return d["revid"], d["wikitext"]

def fetch(page):
    """The page, with tracklist templates such as {{2019tracklist}} pulled in."""
    revid, wt = fetch_one(page)
    for name in set(re.findall(r"\{\{\s*([^{}|]*tracklist[^{}|]*)\}\}", wt, re.I)):
        time.sleep(1)
        _, inner = fetch_one("Template:" + name.strip())
        inner = re.sub(r"</?(?:noinclude|includeonly|onlyinclude)>", "", inner)
        wt = wt.replace("{{" + name + "}}", inner)
    return revid, wt

def untemplate(c):
    c = re.sub(r"\[\[([^|\]]+)\|\{\{[^}]*\}\}\]\]", lambda m: re.sub(r" \(song\)|/.*$", "", m.group(1)), c)
    c = re.sub(r"\[\[(?!File:)[^|\]]*\|([^\]]*)\]\]", r"[[\1]]", c)   # keep link text, so | can't split templates
    for _ in range(4):  # unwrap {{Demo|x}}, {{Ht|x|y}}…; drop {{Covered}}, {{G|…}}
        c = re.sub(r"\{\{([^{}|]+)(?:\|([^{}|]*))?(?:\|[^{}]*)?\}\}",
                   lambda m: "" if m.group(1).strip() in ("G", "G2") or m.group(2) is None else m.group(2), c)
    return c

def text(c):
    c = re.sub(r"<ref[^>]*/>|<ref[^>]*>.*?</ref>", "", c, flags=re.S)
    c = untemplate(c)
    c = re.sub(r"\[\[File:[^\]]*\]\]", "", c)
    c = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", c)
    c = re.sub(r"<br\s*/?>", " ", c)
    c = re.sub(r"<[^>]+>", "", c).replace("'''", "").replace("''", "")
    for a, b in (("’", "'"), ("‘", "'"), ("“", '"'), ("”", '"'), ("&amp;", "&")):
        c = c.replace(a, b)
    return re.sub(r"\s+", " ", c).strip()

def title_and_tags(cell):
    cell = untemplate(cell)
    m = re.search(r"\[\[(?!File:)(?:[^|\]]*\|)?([^\]]*)\]\]", cell)
    if m:
        title = text(m.group(1))
        rest = cell[:m.start()] + " " + cell[m.end():]
    else:
        title, rest = text(re.sub(r"\([^()]{1,14}\)\s*$", "", cell)), cell
    tags = [t.strip().strip("'") for t in re.findall(r"\(([^()]{1,14})\)", text(rest))]
    return re.sub(r"\s*[*^°#]+$", "", title).strip(), tags

def tables(section):
    for t in re.findall(r"\{\|.*?\n\|\}", section, re.S):
        heads = []
        for line in t.split("\n"):
            if line.startswith("!"):
                for h in line[1:].split("!!"):
                    heads.append(text(untemplate(h).split("|")[-1]).lower())
        rows, carry = [], {}          # carry: column -> [value, rows left] for rowspan cells
        for chunk in t.split("\n|-")[1:]:
            lines = [l for l in chunk.strip().split("\n") if l.startswith("|") and not l.startswith(("|+", "|}"))]
            if not lines:
                continue
            raw = "||".join(l[1:] for l in lines).split("||")
            cells, i = [], 0
            while raw or i in carry:
                if i in carry:
                    v, left = carry[i]
                    cells.append(v)
                    carry[i][1] -= 1
                    if carry[i][1] <= 0:
                        del carry[i]
                else:
                    c = raw.pop(0)
                    m = re.match(r'^\s*((?:(?:rowspan|colspan|style|class|align|data-sort-value)\s*=\s*(?:"[^"]*"|[^\s|"]+)\s*)+)(?:\|(?!\|))?(.*)$', c, re.S)
                    if m:
                        span = re.search(r'rowspan\s*=\s*"?(\d+)', m.group(1))
                        c = m.group(2)
                        if span and int(span.group(1)) > 1:
                            carry[i] = [c, int(span.group(1)) - 1]
                    cells.append(c)
                i += 1
            rows.append(cells)
        yield heads, rows

def col(heads, *names):
    for i, h in enumerate(heads):
        if any(n in h for n in names):
            return i
    return None

def parse(wikitext, gid):
    out = {"songs": [], "alts": []}
    parts = re.split(r"\n(?===[^=])", wikitext)   # level-2 sections
    for part in parts:
        head = part.split("\n", 1)[0]
        kind = "songs" if re.search(r"Track ?list|Unlockables", head, re.I) else "alts" if re.search(r"Alternate", head, re.I) else None
        if not kind:
            continue
        subs = re.split(r"\n(?====)", part)            # level-3 subsections
        for sub in subs:
            if sub.startswith("===") and SKIP.search(sub.split("\n", 1)[0]):
                continue
            for heads, rows in tables(sub):
                ci = {k: col(heads, *n) for k, n in {"t": ("song",), "a": ("artist",), "mode": ("mode",),
                      "diff": ("difficulty",), "effort": ("effort",), "routine": ("routine",)}.items()}
                if ci["t"] is None or (kind == "songs" and ci["a"] is None):
                    continue
                for cells in rows:
                    if len(cells) < len(heads) - 1:
                        continue
                    get = lambda k: text(cells[ci[k]]) if ci[k] is not None and ci[k] < len(cells) else ""
                    title, tags = title_and_tags(cells[ci["t"]])
                    if not title:
                        continue
                    mode = get("mode").split(" ")[0] if get("mode") else ("Solo" if gid == "jd1" else "")
                    mode = MODES.get(mode, mode)
                    if get("mode").startswith("Dance Crew"):
                        mode = "Dance Crew"
                    if mode not in ("Solo", "Duet", "Trio", "Dance Crew", "Quintet"):
                        mode = ""             # Kinect-only modes and the like
                    diff, effort = (re.split(r"[\s\[(]", get(k).strip("#° "))[0] for k in ("diff", "effort"))
                    link = re.search(r"\[\[(?!File:)([^|\]]+)", cells[ci["t"]])
                    row = {"p": link.group(1).strip() if link else title, "t": title, "mode": mode, "diff": DIFF.get(diff, diff), "effort": EFFORT.get(effort, effort), "tags": tags}
                    if kind == "songs":
                        row["a"] = re.sub(r"\s*\([^)]*\)$", "", get("a"))
                    else:
                        row["routine"] = get("routine") or "Alternate"
                        if set(tags) & NOT_ON_WII_DISC:
                            continue
                    out[kind].append(row)
    return out

def fill_from_song_pages(data):
    """The 2015-2018 game tables have no difficulty column; each song's own page does."""
    for gid, d in data.items():
        missing = [r for r in d["songs"] if not r["diff"]]
        filled = 0
        for r in missing:
            time.sleep(1)
            try:
                _, wt = fetch_one(r["p"])
            except Exception as ex:
                print(f"  {gid}: could not read {r['p']}: {ex}")
                continue
            for field, table in (("diff", DIFF), ("effort", EFFORT)):
                m = re.search(r"^\|\s*" + ("difficulty" if field == "diff" else "effort") + r"\s*=\s*(.*)$", wt, re.M | re.I)
                if m and not r[field]:
                    v = re.split(r"[\s\[(<]", text(m.group(1)) + " ")[0]
                    v = table.get(v, v)
                    if v in (set(table.values()) | {"Low", "Moderate", "High", "Intense", "Chill"}):
                        r[field] = v
            filled += bool(r["diff"])
        if missing:
            print(f"{gid:5} difficulty from song pages: {filled}/{len(missing)}")

def main():
    data = {}
    for gid, page in PAGES.items():
        revid, wt = fetch(page)
        d = parse(wt, gid)
        d["page"], d["revid"] = page, revid
        data[gid] = d
        print(f"{gid:5} {len(d['songs']):3} songs, {len(d['alts']):2} alternates  ({page})")
        time.sleep(1)
    fill_from_song_pages(data)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=0) + "\n")

if __name__ == "__main__":
    sys.exit(main())
