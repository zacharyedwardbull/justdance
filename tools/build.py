#!/usr/bin/env python3
"""Build the static pages from the tracklists in index.html and data/jdplus.json.

Run from anywhere:  python3 tools/build.py
It writes a page per game, a page per song, the Just Dance+ page,
sitemap.xml and robots.txt, and fills the generated parts of index.html
(the Just Dance+ entry in the G array and the footer). Edit disc tracklists
in index.html; data/jdplus.json is refreshed by tools/jdplus.py.
"""
import difflib, hashlib, html, json, re, unicodedata
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://justdance.zacharybull.com"
INDEX = ROOT / "index.html"
PLAT_NAMES = {"Xbox Series": "Xbox Series X|S"}
COLORS = ['#e5007d','#7a2ff2','#0091d5','#00a37a','#f25c05','#d4145a','#3a52d9','#009c9c','#c2185b','#6d3fd1','#0077b6','#00875a','#e04e00','#b5179e','#4361ee','#0a8f8f','#c1121f','#7b2cbf','#1d0b2a']

src = INDEX.read_text()
JDP_BLOCK = re.compile(r"/\*jdplus\*/.*?/\*/jdplus\*/", re.S)
JDP_FILE = ROOT / "data" / "jdplus.json"
jdp = json.loads(JDP_FILE.read_text()) if JDP_FILE.exists() else {"songs": [], "as_of": None}
JDP_GAME = {"id": "jdplus", "s": "just-dance-plus", "name": "Just Dance+", "year": 2022,
            "p": ["Switch", "PS5", "Xbox Series"], "c": "#1d0b2a"}
JDP_CONSOLES = "Switch, Switch 2, PS5 and Xbox Series X|S"
JDN_FILE = ROOT / "data" / "jdnow.json"
jdn = json.loads(JDN_FILE.read_text()) if JDN_FILE.exists() else {"songs": []}
JDN_GAME = {"id": "jdnow", "s": "just-dance-now", "name": "Just Dance Now", "year": 2014,
            "p": ["Just Dance Now"], "c": "#00838f"}
JDN_SCREENS = "a phone as the controller and a TV, computer or tablet as the screen"
JDN_BLOCK = re.compile(r"/\*jdnow\*/.*?/\*/jdnow\*/", re.S)
GAME_RE = re.compile(r"\{id:'(\w+)',s:'([^']+)',name:'([^']+)',year:(\d+),p:\[([^\]]*)\],t:`(.*?)`\}", re.S)
games = []
for i, m in enumerate(GAME_RE.finditer(JDN_BLOCK.sub("", JDP_BLOCK.sub("", src)))):
    gid, slug, name, year, plats, body = m.groups()
    songs = []
    for line in body.strip().split("\n"):
        sm = re.match(r"^(.*?) \| (.*?)(?: \[(.*)\])?$", line)
        if sm:
            songs.append({"t": sm[1], "a": sm[2], "n": sm[3] or ""})
    games.append({"id": gid, "s": slug, "name": name, "year": int(year),
                  "p": re.findall(r"'([^']+)'", plats), "songs": songs,
                  "c": COLORS[i % len(COLORS)]})
assert len(games) >= 18, f"only parsed {len(games)} games"

def fold(x):
    return "".join(c for c in unicodedata.normalize("NFD", x) if not unicodedata.combining(c)).lower()

def key(t, a):
    lead = re.split(r" featuring | feat\. | and | vs\. |, | & ", fold(a))[0]
    lead = re.sub(r"^the ", "", lead).strip()
    return re.sub(r"[^a-z0-9]", "", re.sub(r"\(.*?\)", "", fold(t))) + "|" + re.sub(r"[^a-z0-9]", "", lead)

where = {}
for g in games:
    for s in g["songs"]:
        where.setdefault(key(s["t"], s["a"]), []).append(g)

def sort_key(s):
    return re.sub(r"^[^a-z0-9]+", "", fold(s["t"]))

def plats(g):
    return [PLAT_NAMES.get(p, p) for p in g["p"]]

def join_list(items):
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]

e = html.escape

def fit(parts, limit=155):
    """Join description sentences, adding each optional one only if it still fits
    in the ~155 characters Google shows. The first part is always kept."""
    out = parts[0]
    for p in parts[1:]:
        if p and len(out) + 1 + len(p) <= limit:
            out += " " + p
    return out

def short_game(name):
    return name.replace("Just Dance: ", "")

def short_artist(a):
    if len(a) <= 40:
        return a
    return re.split(r",| and | featuring | & ", a)[0].strip() + " and others"
CSS = """:root{color-scheme:light dark;--bg:light-dark(#fff7fb,#14081c);--ink:light-dark(#1d0b2a,#fbeef7);--soft:light-dark(#6b4f7a,#c9a9d6);--band:light-dark(#e5007d,#9c0057);--acc:#ffe14d;--card:light-dark(#fff,#21102c);--line:light-dark(#f2d3e6,#3a2047)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Nunito,system-ui,sans-serif;overflow-x:clip}
h1,h2{font-family:Fredoka,Nunito,sans-serif;line-height:1.05;margin:0}
.band{padding-block:clamp(24px,4vw,56px);padding-left:max(5vw,16px);padding-right:max(5vw,16px)}
.wrap{max-width:1240px;margin:0 auto}
header{background:var(--band);color:#fff}
header a{color:#fff}
.crumb{font-weight:800;display:inline-block}
.topbar{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:24px}
.crumb .short{display:none}
@media(max-width:640px){.crumb .long{display:none}.crumb .short{display:inline}.brand{font-size:16px}.brand,.crumb{white-space:nowrap}}
@media(max-width:360px){.topbar{gap:8px}.brand{font-size:14px;gap:6px}.crumb{font-size:14px}}
.brand{display:inline-flex;align-items:center;gap:8px;font:600 18px Fredoka,sans-serif;color:#fff;text-decoration:none}
.brand img{border-radius:6px;box-shadow:0 0 0 2px #fff}
h1{font-size:clamp(34px,6vw,54px);font-weight:700}
header p{margin:12px 0 18px;font-size:17px;max-width:44em}
.chips{display:flex;flex-wrap:wrap;gap:8px}
.chips span{border:2px solid rgba(255,255,255,.6);border-radius:999px;padding:4px 14px;font-weight:700;font-size:15px}
form{display:flex;gap:8px;flex-wrap:wrap;margin-top:20px}
input{flex:1 1 240px;font:600 16px Nunito,sans-serif;padding:12px 16px;border-radius:12px;border:3px solid transparent;background:#fff;color:#1d0b2a;min-height:48px}
input:focus{outline:none;border-color:var(--acc)}
button{font:800 16px Nunito,sans-serif;min-height:48px;padding:0 20px;border-radius:12px;border:0;background:var(--acc);color:#1d0b2a;cursor:pointer}
a:focus-visible,button:focus-visible{outline:3px solid var(--acc);outline-offset:2px}
table{width:100%;border-collapse:collapse;background:var(--card);border-radius:14px;overflow:hidden;border:1px solid var(--line)}
th,td{text-align:left;padding:10px 14px;border-bottom:1px solid var(--line);vertical-align:top}
th{font-size:14px;color:var(--soft)}
td b{display:block}
td small{color:var(--soft);font-size:13px}
.also a{display:inline-block;margin:2px 4px 2px 0;padding:2px 9px;border-radius:8px;color:#fff;text-decoration:none;font:600 13px/1.4 Fredoka,sans-serif}
.pn{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;margin-top:24px;font-weight:800}
.pn a{color:var(--ink)}
footer{font-size:14px;color:var(--soft)}
footer a{color:inherit}
.all{display:flex;flex-wrap:wrap;gap:6px 16px;margin-top:16px}
@media(max-width:600px){table{font-size:14px}thead{display:none}tr{display:grid;padding-block:8px;border-bottom:1px solid var(--line)}td{border:0;padding:2px 14px}}"""

def game_links(current=None, up=""):
    return "".join(
        f'<a href="{up}{g["s"]}/"{" aria-current=page" if g is current else ""}>{e(g["name"])}</a>'
        for g in games) + f'<a href="{up}just-dance-plus/">Just Dance+</a><a href="{up}just-dance-now/">Just Dance Now</a>'

def jdp_note(up):
    return (f'Just Dance+ and Just Dance Now songs, and player modes and difficulty for every disc game, come from the '
            f'<a href="https://justdance.fandom.com/wiki/Just_Dance%2B">Just Dance Wiki</a> on Fandom. The Just Dance+ '
            f'and Just Dance Now lists are checked weekly (Just Dance+ list dated {e(jdp["as_of"] or "unknown")}). Just Dance Unlimited, '
            f'which is no longer sold, and paid DLC aren\'t included.')

FOOTER = """<footer class="band"><div class="wrap">
Tracklists are each game's on-disc songs as listed on <a href="https://en.wikipedia.org/wiki/Just_Dance_(video_game_series)">Wikipedia's Just Dance game pages</a>, or on the Just Dance Wiki for Best Of and Decades of Hits, checked December 2026. {jdp}
<p>This is an unofficial fan site. It isn't affiliated with or endorsed by Ubisoft. Just Dance is a trademark of Ubisoft Entertainment, and song titles belong to their artists.</p>
<nav class="all" aria-label="Song lists by game">{links}</nav>
<nav class="all" aria-label="Song lists by players, difficulty and artist">{lists}</nav>
</div></footer>"""

# list pages: (path, link text)
LISTS = [("whats-new", "What's new"), ("duet-songs", "Songs for 2 players"), ("trio-songs", "Songs for 3 players"), ("songs-for-4-players", "Songs for 4 players"),
         ("easy-songs", "Easy songs"), ("hardest-songs", "Hardest songs"), ("wii-songs", "Every song on Wii"),
         ("christmas-songs", "Christmas songs"), ("halloween-songs", "Halloween songs"), ("artists", "Songs by artist")]

# Holiday lists, picked by hand because the song data has no themes. Christmas follows the
# Just Dance Wiki's "Christmas Songs" category; Halloween was checked song by song on the wiki.
# A slug that no longer exists stops the build, so a renamed song can't quietly drop off a list.
THEMES = {
    "christmas-songs": ("Christmas", {
        "last-christmas-wham", "santa-tell-me-ariana-grande", "rockin-around-the-christmas-tree-brenda-lee",
        "sleigh-ride-ronettes", "it-s-the-most-wonderful-time-of-the-year-andy-williams", "make-it-jingle-big-freedia",
        "jingle-bells-santa-clones", "crazy-christmas-santa-clones", "xmas-tree-bollywood-santa"}),
    "halloween-songs": ("Halloween", {
        "this-is-halloween-danny-elfman", "monster-mash-bobby-boris-pickett", "ghostbusters-ray-parker-jr",
        "time-warp-cast-of-the-rocky-horror-picture-show", "halloween-s-here-just-dance-band",
        "friendly-phantom-halloween-thrills", "ghost-in-the-keys-halloween-thrills", "rave-in-the-grave-aronchupa",
        "boss-witch-doja-cat", "witch-apashe", "zombieboy-lady-gaga"}),
}

def list_links(up):
    return "".join(f'<a href="{up}{p}/">{e(t)}</a>' for p, t in LISTS)

# ---------- song records (same merging rules as the finder's JavaScript) ----------
CONSOLES = ["Wii", "Wii U", "Switch", "PS3", "PS4", "PS5", "Xbox 360", "Xbox One", "Xbox Series"]
PRX = {"Wii": r"\bWii\b(?! U)", "Wii U": r"Wii U", "Switch": r"Switch", "PS3": r"PS3", "PS4": r"PS4",
       "PS5": r"PS5", "Xbox 360": r"Xbox 360", "Xbox One": r"Xbox One", "Xbox Series": r"Xbox Series"}

def hide_for(n, p):
    if not n:
        return False
    if p == "Wii" and re.search(r"not on Wii\b|China only", n):
        return True
    if re.search(r" only\b", n) and re.search(r"PS\d|Xbox|Switch|Wii", n):
        return not re.search(PRX[p], n)
    return False

# Notes that mean an ordinary copy of the disc doesn't have the song ready to play: special and
# retailer editions, promo or unlock codes, rewards, and region-only songs. Such a disc is only
# suggested when no other disc has the song. Keep in step with limited() in index.html.
LIMITED = re.compile(r"edition only|Best Buy|Target|Zellers|code|promo|unlock|Ubisoft Club|Warm-up|PAL only|NTSC|France only|China only")

def limited(n, p=None):
    if not n:
        return False
    if p == "Switch" and "Switch version" in n:
        return False
    return bool(LIMITED.search(n))

def prefer_ready(options, p=None):
    """Discs, newest first, with ones where the song needs an unlock or a special copy moved last."""
    return sorted(options, key=lambda gn: limited(gn[1], p))

def lead_name(a):
    return re.split(r" featuring | feat\. | and | vs\. |, | & ", a)[0].strip()

def slugify(x):
    return re.sub(r"[^a-z0-9]+", "-", fold(x).replace("$", "s").replace("ł", "l")).strip("-")

def song_slug(t, a):
    lead = re.sub(r"^the ", "", fold(lead_name(a)))
    return slugify(re.sub(r"\(.*?\)", "", t)) + "-" + slugify(lead)

records = {}
for g in games:
    for s in g["songs"]:
        k = key(s["t"], s["a"])
        if k not in records:
            records[k] = {"t": s["t"], "a": s["a"], "slug": song_slug(s["t"], s["a"]), "in": []}
        records[k]["in"].append((g, s["n"]))
for r in records.values():
    r["plus"] = None
    r["now"] = None
def tkey(t):
    return re.sub(r"[^a-z0-9]", "", re.sub(r"\(.*?\)", "", fold(t)))

def disc_match(s):
    """The two sources spell some songs differently (Galop/Gallop, cover credits).
    Within the game the song first came from, match on title, or on a close title by the same artist."""
    best, best_ratio = None, 0
    for k, r in records.items():
        if not any(g["name"] == s["from"] for g, _ in r["in"]):
            continue
        ratio = difflib.SequenceMatcher(None, tkey(s["t"]), tkey(r["t"])).ratio()
        same_artist = k.split("|")[1] == key(s["t"], s["a"]).split("|")[1]
        if ratio == 1 or ratio >= 0.9 or (same_artist and ratio >= 0.75):
            if ratio > best_ratio:
                best, best_ratio = k, ratio
    return best

for s in jdp["songs"]:
    k = key(s["t"], s["a"])
    if k not in records:
        k = disc_match(s) or k
    s["canon"] = (records[k]["t"], records[k]["a"]) if k in records else (s["t"], s["a"])
    if k not in records:
        records[k] = {"t": s["t"], "a": s["a"], "slug": song_slug(s["t"], s["a"]), "in": [], "plus": None, "now": None}
    if not records[k]["plus"]:
        records[k]["plus"] = s
def any_match(s):
    """Last resort: a close title by the same artist anywhere on the site."""
    best, best_ratio = None, 0
    artist = key(s["t"], s["a"]).split("|")[1]
    for k, r in records.items():
        if k.split("|")[1] != artist:
            continue
        ratio = difflib.SequenceMatcher(None, tkey(s["t"]), tkey(r["t"])).ratio()
        if ratio >= 0.85 and ratio > best_ratio:
            best, best_ratio = k, ratio
    return best

def plus_title_match(s):
    """The two subscription lists sometimes credit different artists for the same
    non-disc song (Alphabet Song: The Just Dance Kids / Traditional). Match an exact
    title against Just Dance+ songs that are on no disc, only when there's one candidate."""
    hits = [k for k, r in records.items()
            if r["plus"] and not r["in"] and not r["now"] and tkey(r["t"]) == tkey(s["t"])]
    return hits[0] if len(hits) == 1 else None

for s in jdn["songs"]:
    k = key(s["t"], s["a"])
    if k not in records:
        k = disc_match(s) or any_match(s) or plus_title_match(s) or k
    s["canon"] = (records[k]["t"], records[k]["a"]) if k in records else (s["t"], s["a"])
    if k not in records:
        records[k] = {"t": s["t"], "a": s["a"], "slug": song_slug(s["t"], s["a"]), "in": [], "plus": None, "now": None}
    if not records[k]["now"]:
        records[k]["now"] = s
slugs = [r["slug"] for r in records.values()]
dupes = {x for x in slugs if slugs.count(x) > 1}
assert not dupes, f"song slugs clash: {dupes}"

by_artist = {}
for r in records.values():
    by_artist.setdefault(re.sub(r"^the ", "", fold(lead_name(r["a"]))), []).append(r)

# artists with 3+ songs get a page: fold key -> (slug, display name, records)
artist_page = {}
for k, rs in by_artist.items():
    if len(rs) >= 3:
        names = [lead_name(r["a"]) for r in rs]
        name = max(set(names), key=names.count)
        artist_page[k] = (slugify(re.sub(r"^the ", "", name, flags=re.I)) or slugify(name), name, rs)
_aslugs = [v[0] for v in artist_page.values()]
assert len(_aslugs) == len(set(_aslugs)), "artist slugs clash"

# ---------- player modes and difficulty (data/modes.json, from tools/modes.py) ----------
MODES_FILE = ROOT / "data" / "modes.json"
wiki_modes = json.loads(MODES_FILE.read_text()) if MODES_FILE.exists() else {}
PARTS = {"Solo": "Solo", "Duet": "Duet (2 parts)", "Trio": "Trio (3 parts)", "Dance Crew": "Dance Crew (4 parts)", "Quintet": "Quintet (5 parts)"}
routine_info = {}   # (game id, song key) -> {"mode", "diff", "alts": [{"routine", "mode", "diff"}]}
mode_report = []
for g in games:
    wm = wiki_modes.get(g["id"])
    if not wm:
        continue
    pool = list(wm["songs"])
    unmatched = []
    for s in g["songs"]:
        best, best_ratio = None, 0
        for w in pool:
            ratio = difflib.SequenceMatcher(None, tkey(s["t"]), tkey(w["t"])).ratio()
            same_artist = key(s["t"], s["a"]).split("|")[1] == key(w["t"], w.get("a", "")).split("|")[1]
            if (ratio == 1 or ratio >= 0.9 or (same_artist and ratio >= 0.75)) and ratio > best_ratio:
                best, best_ratio = w, ratio
        if not best:
            unmatched.append(s["t"])
            continue
        alts = [{"routine": a["routine"], "mode": a["mode"], "diff": a["diff"]}
                for a in wm["alts"] if tkey(a["t"]) == tkey(best["t"]) and a["mode"]]
        routine_info[(g["id"], key(s["t"], s["a"]))] = {"mode": best["mode"], "diff": best["diff"], "alts": alts}
    mode_report.append((g["name"], len(g["songs"]) - len(unmatched), len(g["songs"]), unmatched))

for s in jdp["songs"]:
    if s.get("mode"):
        routine_info.setdefault(("jdplus", key(*s["canon"])), {"mode": s["mode"], "diff": s.get("diff", ""), "alts": []})
for s in jdn["songs"]:
    if s.get("mode"):
        routine_info.setdefault(("jdnow", key(*s["canon"])), {"mode": s["mode"], "diff": s.get("diff", ""), "alts": []})

def routine_text(info):
    """'Duet (2 parts) · Medium' for the main routine."""
    if not info or not info["mode"]:
        return ""
    return " · ".join(x for x in (PARTS.get(info["mode"], info["mode"]), info["diff"]) if x)

def alts_html(info):
    if not info or not info["alts"]:
        return ""
    items = "; ".join(f'{e(a["routine"])}: {e(" · ".join(x for x in (PARTS.get(a["mode"], a["mode"]), a["diff"]) if x))}'
                      for a in info["alts"])
    return f"<small>Also: {items}</small>"

def song_href(s, up):
    return f'{up}songs/{records[key(s["t"], s["a"])]["slug"]}/'

def head(title, desc, url, og_title, up):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Just Dance Song Finder">
<meta property="og:title" content="{e(og_title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/og.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{up}favicon.ico" sizes="48x48">
<link rel="icon" href="{up}favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="{up}apple-touch-icon.png">
<link rel="manifest" href="{up}site.webmanifest">
<meta name="theme-color" content="#e5007d" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#9c0057" media="(prefers-color-scheme: dark)">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fredoka:wght@500;700&family=Nunito:wght@400;600;800&display=swap" rel="stylesheet">
<style>
{CSS}
.pick{{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,220px),1fr));gap:10px;margin:0 0 32px;padding:0;list-style:none}}
.pick li{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px 16px}}
.pick span{{display:block;color:var(--soft);font-size:14px;font-weight:700}}
.pick a{{font:600 18px/1.25 Fredoka,sans-serif;color:var(--ink)}}
main h2{{font-size:26px;margin:0 0 14px}}
td a{{color:var(--ink)}}
.more{{columns:2 260px;padding-left:18px;margin:0 0 32px}}
.more a{{color:var(--ink);font-weight:700}}
.hint{{color:var(--soft);font-size:15px;margin:0 0 32px}}
</style>
</head>
<body>"""

def search_form(up):
    return (f'<form action="{up}" method="get" role="search"><input name="q" type="search" '
            f'placeholder="Find a song in any Just Dance game" aria-label="Search all Just Dance songs">'
            f'<button>Search</button></form>')

PAGE_HASH = {}   # url -> hash of the page, for sitemap <lastmod>

def write(path, page):
    PAGE_HASH[f"{SITE}/{path}/"] = hashlib.sha1(page.encode()).hexdigest()
    out = ROOT / path / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page)

# ---------- game pages ----------
by_year = sorted(games, key=lambda g: (g["year"], games.index(g)))
urls = [SITE + "/"]
for idx, g in enumerate(by_year):
    songs = sorted(g["songs"], key=sort_key)
    n = len(songs)
    pl = join_list(plats(g))
    desc = fit([f"All {n} songs on {g['name']}, with players and difficulty for each and which other Just Dance games have them.",
                f"Released {g['year']} on {pl}."])
    extra = {"jdgh": " Europe's Wii got Just Dance: Best Of instead, a different disc with fewer songs.",
             "jdbo": " It's the European Wii version of Just Dance: Greatest Hits, with fewer songs and a few that Greatest Hits doesn't have.",
             "jddoh": " Its songs span the 1970s to the 2020s, and Wannabe has the series' first five-player routine."}.get(g["id"], "")
    rows = []
    for s in songs:
        others = [o for o, _ in records[key(s["t"], s["a"])]["in"] if o is not g]
        others = sorted({o["id"]: o for o in others}.values(), key=lambda o: -o["year"])
        if records[key(s["t"], s["a"])]["now"]:
            others.insert(0, JDN_GAME)
        if records[key(s["t"], s["a"])]["plus"]:
            others.insert(0, JDP_GAME)
        also = "".join(f'<a href="../{o["s"]}/" style="background:{o["c"]}">{e(o["name"])}</a>' for o in others)
        note = f"<small>{e(s['n'])}</small>" if s["n"] else ""
        info = routine_info.get((g["id"], key(s["t"], s["a"])))
        mode = PARTS.get(info["mode"], info["mode"]) if info else ""
        rows.append(f'<tr><td><b><a href="{song_href(s, "../")}">{e(s["t"])}</a></b>{note}</td>'
                    f'<td>{e(s["a"])}</td><td>{e(mode)}{alts_html(info)}</td><td>{e(info["diff"]) if info else ""}</td>'
                    f'<td class=also>{also}</td></tr>')
    prev = by_year[idx - 1] if idx > 0 else None
    nxt = by_year[idx + 1] if idx + 1 < len(by_year) else None
    pn = (f'<div>{f"<a href=\"../{prev["s"]}/\">← {e(prev["name"])}</a>" if prev else ""}</div>'
          f'<div>{f"<a href=\"../{nxt["s"]}/\">{e(nxt["name"])} →</a>" if nxt else ""}</div>')
    url = f"{SITE}/{g['s']}/"
    urls.append(url)
    write(g["s"], head(f"{g['name']} song list: all {n} songs with players and difficulty", desc, url, f"{g['name']} song list", "../") + f"""
<header class="band"><div class="wrap">
<div class="topbar"><a class="brand" href="../"><img src="../favicon.svg" width="24" height="24" alt="">Just Dance Song Finder</a><a class="crumb" href="../">← <span class="long">Search all Just Dance songs</span><span class="short">All songs</span></a></div>
<h1>{e(g['name'])} song list</h1>
<p>{e(g['name'])} came out in {g['year']} on {e(pl)}. It has {n} songs on the disc, listed below with the other Just Dance games, Just Dance+ and Just Dance Now, that also include each one.{e(extra)}</p>
<div class="chips">{''.join(f'<span>{e(p)}</span>' for p in plats(g))}</div>
{search_form("../")}
</div></header>
<main class="band"><div class="wrap">
<table><thead><tr><th>Song</th><th>Artist</th><th>Players</th><th>Difficulty</th><th>Also in</th></tr></thead><tbody>
{chr(10).join(rows)}
</tbody></table>
<nav class="pn" aria-label="Other games">{pn}</nav>
</div></main>
{FOOTER.format(links=game_links(g, "../"), jdp=jdp_note("../"), lists=list_links("../"))}
</body>
</html>
""")

# ---------- song pages ----------
for r in sorted(records.values(), key=sort_key):
    up = "../../"
    ins = sorted(r["in"], key=lambda x: -x[0]["year"])
    gnames = [f"{g['name']} ({g['year']})" for g, _ in ins]
    plus, now = r["plus"], r["now"]
    ways = (["with a Just Dance+ subscription"] if plus else []) + (["in the Just Dance Now app"] if now else [])
    if not ins:
        origin = (plus or now)["from"]
        answer = (f"{r['t']} by {r['a']} isn't on any Just Dance disc, but you can play it {' or '.join(ways)}"
                  + (f" (it's a {origin.replace(' exclusive', '')} exclusive)." if origin.endswith("exclusive")
                     else f" (it comes from {origin}, but as an extra that isn't on the disc's main tracklist, "
                          f"such as a download, a Just Dance Unlimited song or a Kids Mode routine)."
                     if any(g["name"] == origin for g in games) else f" (it first appeared in {origin})."))
    elif len(ins) == 1:
        answer = f"{r['t']} by {r['a']} is on {gnames[0]}."
    else:
        answer = f"{r['t']} by {r['a']} is on {len(ins)} Just Dance games: {join_list(gnames)}."
    if ins and ways:
        answer += f" You can also play it {' or '.join(ways)}."
    picks = []
    for c in CONSOLES:
        best = next(iter(prefer_ready([(g, n) for g, n in ins if c in g["p"] and not hide_for(n, c)], c)), None)
        if best:
            g, n = best
            note = f" <small>({e(n)})</small>" if n else ""
            rt = routine_text(routine_info.get((g["id"], key(r["t"], r["a"]))))
            rt = f'<small style="display:block">{e(rt)}</small>' if rt else ""
            picks.append(f'<li><span>On {e(PLAT_NAMES.get(c, c))}</span><a href="{up}{g["s"]}/">{e(g["name"])}</a>{note}{rt}</li>')
    if plus:
        rt = routine_text(routine_info.get(("jdplus", key(r["t"], r["a"]))))
        rt = f'<small style="display:block">{e(rt)}</small>' if rt else ""
        picks.append(f'<li><span>Subscription on {e(JDP_CONSOLES)}</span><a href="{up}just-dance-plus/">Just Dance+</a>{rt}</li>')
    if now:
        rt = routine_text(routine_info.get(("jdnow", key(r["t"], r["a"]))))
        rt = f'<small style="display:block">{e(rt)}{" · paid song pack" if now.get("pack") else ""}</small>' if rt else ""
        picks.append(f'<li><span>No console: phone and a screen</span><a href="{up}just-dance-now/">Just Dance Now</a>{rt}</li>')
    rows = "".join(
        f'<tr><td><b><a href="{up}{g["s"]}/">{e(g["name"])}</a></b>{f"<small>{e(n)}</small>" if n else ""}</td>'
        f'<td>{g["year"]}</td><td>{e(", ".join(plats(g)))}</td>'
        f'<td>{e(routine_text(routine_info.get((g["id"], key(r["t"], r["a"])))))}{alts_html(routine_info.get((g["id"], key(r["t"], r["a"]))))}</td></tr>'
        for g, n in ins)
    artist = lead_name(r["a"])
    more = [o for o in by_artist[re.sub(r"^the ", "", fold(artist))] if o is not r]
    more_html = ""
    if more:
        items = "".join(
            f'<li><a href="{up}songs/{o["slug"]}/">{e(o["t"])}</a> · '
            f'{e(join_list(sorted({g["name"] for g, _ in o["in"]}) + (["Just Dance+"] if o["plus"] else []) + (["Just Dance Now"] if o["now"] else [])))}</li>' for o in sorted(more, key=sort_key))
        ap = artist_page.get(re.sub(r"^the ", "", fold(artist)))
        link = f' <a class="seeall" href="{up}artists/{ap[0]}/">See all {len(ap[2])}</a>' if ap else ""
        more_html = f"<h2>More {e(artist)} songs in Just Dance{link}</h2><ul class=more>{items}</ul>"
    platforms_note = ("Where several games have it, this shows the newest one for each console, skipping discs where "
                      "only some copies have it or it needs unlocking. " if len(ins) > 1 else "")
    if plus:
        when = "at launch" if plus["added"].lower().startswith("available at launch") else f"since {plus['added']}"
        plus_hint = (f"On Just Dance+ {when}. Just Dance+ needs Just Dance 2023 Edition or later and a subscription, "
                     f"and songs can leave it when licences end (list dated {jdp['as_of']}).")
    else:
        plus_hint = f"Not on Just Dance+ (list dated {jdp['as_of']}). Just Dance Unlimited, no longer sold, isn't covered."
    if now:
        plus_hint += (f" On Just Dance Now since {now['added']}"
                      + (", in a paid song pack" if now.get("pack") else "")
                      + f": the app is free to download and uses {JDN_SCREENS}, no console needed. Its songs change often.")
    else:
        plus_hint += " Not on Just Dance Now right now."
    heading = "Which disc to play it on" if ins else "How to play it"
    table = (f'<h2>Every Just Dance game with this song</h2><table><thead><tr><th>Game</th><th>Year</th><th>Consoles</th><th>Routine</th></tr></thead>'
             f'<tbody>{rows}</tbody></table>') if ins else ""
    services = [x for x, y in (("Just Dance+", plus), ("Just Dance Now", now)) if y]
    who = f"{r['t']} by {short_artist(r['a'])}"
    if not ins:
        lead = f"{who} isn't on a Just Dance disc, but it's on {join_list(services)}."
    else:
        gl = list({g["id"]: g for g, _ in ins}.values())[::-1]    # oldest first, each game once
        tail = f", plus {join_list(services)}." if services else "."
        full = f"{who} is on {join_list([g['name'] for g in gl])}{tail}"
        short = f"{who} is on {join_list([short_game(g['name']) for g in gl])}{tail}"
        if len(gl) > 3:
            lead = f"{who} is on {len(gl)} Just Dance games, from {gl[0]['name']} to {gl[-1]['name']}{tail}"
        else:
            lead = full if len(full) <= 155 else short
    desc = fit([lead, "Players and difficulty for each.",
                "See which disc to use on Wii, Switch, PlayStation or Xbox." if ins else "No console needed for Just Dance Now."
                if now else ""])
    url = f"{SITE}/songs/{r['slug']}/"
    urls.append(url)
    theme_html = "".join(f'<p class="hint">See every <a href="{up}{p}/">Just Dance {name} song</a> for your party.</p>'
                         for p, (name, slugs) in THEMES.items() if r["slug"] in slugs)
    write(f"songs/{r['slug']}", head(f"{r['t']} ({artist}) in Just Dance: which game has it", desc, url,
                                     f"Which Just Dance has {r['t']}?", up) + f"""
<header class="band"><div class="wrap">
<div class="topbar"><a class="brand" href="{up}"><img src="{up}favicon.svg" width="24" height="24" alt="">Just Dance Song Finder</a><a class="crumb" href="{up}">← <span class="long">Search all Just Dance songs</span><span class="short">All songs</span></a></div>
<h1>Which Just Dance has {e(r['t'])}?</h1>
<p>{e(answer)}</p>
{search_form(up)}
</div></header>
<main class="band"><div class="wrap">
<h2>{heading}</h2>
<p class="hint">{platforms_note if ins else ""}{"Consoles not listed have no Just Dance disc with this song." if ins else ""}</p>
<ul class="pick">{''.join(picks) or '<li>Not on any disc for the consoles covered here.</li>'}</ul>
{table}
<p class="hint" style="margin-top:14px">{e(plus_hint)}</p>
{theme_html}{more_html}
</div></main>
{FOOTER.format(links=game_links(None, up), jdp=jdp_note(up), lists=list_links(up))}
</body>
</html>
""")

# ---------- Just Dance+ page ----------
if jdp["songs"]:
    up = "../"
    names = {g["name"]: g for g in games}
    def origin_cell(s_):
        o = s_["from"]
        g = names.get(o)
        if not g:
            return e(o)
        extra = not any(x is g for x, _ in records[key(*s_["canon"])]["in"])
        return f'<a href="{up}{g["s"]}/">{e(o)}</a>' + ("<small>As an extra, not on the disc</small>" if extra else "")
    plus_songs = sorted({key(*s["canon"]): s for s in jdp["songs"]}.values(), key=sort_key)
    n = len(plus_songs)
    rows = "".join(
        f'<tr><td><b><a href="{up}songs/{records[key(*s["canon"])]["slug"]}/">{e(s["t"])}</a></b></td>'
        f'<td>{e(s["a"])}</td><td>{e(PARTS.get(s.get("mode", ""), s.get("mode", "")))}</td><td>{e(s.get("diff", ""))}</td>'
        f'<td>{origin_cell(s)}</td><td>{e(s["added"])}</td></tr>' for s in plus_songs)
    exclusive = sum(1 for s in plus_songs if s["from"] == "Just Dance+ exclusive")
    desc = (f"All {n} songs on Just Dance+, the subscription for Just Dance 2023 Edition and later, with players, difficulty and when each was added.")

    url = f"{SITE}/just-dance-plus/"
    urls.insert(1, url)
    write("just-dance-plus", head(f"Just Dance+ song list: all {n} songs", desc, url, "Just Dance+ song list", up) + f"""
<header class="band"><div class="wrap">
<div class="topbar"><a class="brand" href="{up}"><img src="{up}favicon.svg" width="24" height="24" alt="">Just Dance Song Finder</a><a class="crumb" href="{up}">← <span class="long">Search all Just Dance songs</span><span class="short">All songs</span></a></div>
<h1>Just Dance+ song list</h1>
<p>Just Dance+ is Ubisoft's Just Dance subscription. It launched in November 2022 alongside Just Dance 2023 Edition and works with that game and later ones on {e(JDP_CONSOLES)}. It has {n} songs: {n - exclusive} brought back from earlier games and {exclusive} made for Just Dance+. Songs can leave when licences end; this list is dated {e(jdp["as_of"])} and is checked weekly.</p>
<div class="chips"><span>Switch</span><span>Switch 2</span><span>PS5</span><span>Xbox Series X|S</span></div>
{search_form(up)}
</div></header>
<main class="band"><div class="wrap">
<table><thead><tr><th>Song</th><th>Artist</th><th>Players</th><th>Difficulty</th><th>First appeared in</th><th>Added</th></tr></thead><tbody>
{rows}
</tbody></table>
</div></main>
{FOOTER.format(links=game_links(None, up), jdp=jdp_note(up), lists=list_links(up))}
</body>
</html>
""")

# ---------- Just Dance Now page ----------
if jdn["songs"]:
    up = "../"
    names = {g["name"]: g for g in games}
    def origin_now(s_):
        if s_["from"] == "Just Dance+":
            return '<a href="' + up + 'just-dance-plus/">Just Dance+</a>'
        return origin_cell(s_) if s_["from"] in names else e(s_["from"])
    now_songs = sorted({key(*s["canon"]): s for s in jdn["songs"]}.values(), key=sort_key)
    n = len(now_songs)
    on_disc = sum(1 for s in now_songs if records[key(*s["canon"])]["in"])
    packs = sum(1 for s in now_songs if s.get("pack"))
    rows = "".join(
        f'<tr><td><b><a href="{up}songs/{records[key(*s["canon"])]["slug"]}/">{e(s["t"])}</a></b>'
        f'{"<small>Paid song pack</small>" if s.get("pack") else ""}</td>'
        f'<td>{e(s["a"])}</td><td>{e(PARTS.get(s.get("mode", ""), s.get("mode", "")))}</td><td>{e(s.get("diff", ""))}</td>'
        f'<td>{origin_now(s)}</td><td>{e(s["added"])}</td></tr>' for s in now_songs)
    desc = (f"All {n} songs on Just Dance Now, the free Just Dance app that uses your phone as the controller, "
            f"with players, difficulty and when each was added.")
    url = f"{SITE}/just-dance-now/"
    urls.insert(2, url)
    write("just-dance-now", head(f"Just Dance Now song list: all {n} songs", desc, url, "Just Dance Now song list", up) + f"""
<header class="band"><div class="wrap">
<div class="topbar"><a class="brand" href="{up}"><img src="{up}favicon.svg" width="24" height="24" alt="">Just Dance Song Finder</a><a class="crumb" href="{up}">← <span class="long">Search all Just Dance songs</span><span class="short">All songs</span></a></div>
<h1>Just Dance Now song list</h1>
<p>Just Dance Now is Ubisoft's Just Dance app. It's free to download and needs no console: you use {e(JDN_SCREENS)}, which makes it the easiest way to play at a party without a Wii, Switch or PlayStation. It has {n} songs, {on_disc} of them also on a Just Dance disc{f", and {packs} in paid song packs" if packs else ""}. Its songs change often, so this list is checked weekly.</p>
{search_form(up)}
</div></header>
<main class="band"><div class="wrap">
<table><thead><tr><th>Song</th><th>Artist</th><th>Players</th><th>Difficulty</th><th>First appeared in</th><th>Added</th></tr></thead><tbody>
{rows}
</tbody></table>
</div></main>
{FOOTER.format(links=game_links(None, up), jdp=jdp_note(up), lists=list_links(up))}
</body>
</html>
""")

# ---------- list pages: by players, difficulty, console and artist ----------
EXTRA_CSS = """<style>
.jump{display:flex;flex-wrap:wrap;gap:6px;margin:18px 0 0;padding:0;list-style:none}
.jump a{display:inline-block;padding:5px 12px;border-radius:999px;background:rgba(255,255,255,.16);color:#fff;font-weight:700;font-size:14px;text-decoration:none}
.jump a:hover{background:rgba(255,255,255,.3)}
main h2 a{color:var(--ink)}
main h2 small{display:block;font:600 15px Nunito,sans-serif;color:var(--soft);margin-top:4px}
main section{margin-bottom:36px}
td small{display:block;color:var(--soft)}
.seeall{font:700 15px Nunito,sans-serif;margin-left:8px;color:var(--ink)}
.alist{columns:3 220px;padding-left:18px}
.alist li{margin:0 0 6px}
.alist a{color:var(--ink);font-weight:700}
</style>"""

def routines():
    """Every routine you can play: (record, game, note, routine name, mode, difficulty)."""
    out = []
    for r in records.values():
        k = key(r["t"], r["a"])
        seen = set()
        for g, n in r["in"]:
            info = routine_info.get((g["id"], k))
            if not info or g["id"] in seen:
                continue
            seen.add(g["id"])
            out.append((r, g, n, "", info["mode"], info["diff"]))
            out += [(r, g, n, a["routine"], a["mode"], a["diff"]) for a in info["alts"]]
        info = routine_info.get(("jdplus", k))
        if r["plus"] and info:
            out.append((r, JDP_GAME, "", "", info["mode"], info["diff"]))
        info = routine_info.get(("jdnow", k))
        if r["now"] and info:
            out.append((r, JDN_GAME, "Paid song pack" if r["now"].get("pack") else "", "", info["mode"], info["diff"]))
    return out
ROUTINES = routines()
GAME_ORDER = list(reversed(by_year)) + [JDP_GAME, JDN_GAME]

def page_shell(path, title, desc, h1, intro, body, jump="", up="../"):
    url = f"{SITE}/{path}/"
    urls.append(url)
    write(path, head(title, desc, url, h1, up).replace("</head>", EXTRA_CSS + "\n</head>") + f"""
<header class="band"><div class="wrap">
<div class="topbar"><a class="brand" href="{up}"><img src="{up}favicon.svg" width="24" height="24" alt="">Just Dance Song Finder</a><a class="crumb" href="{up}">← <span class="long">Search all Just Dance songs</span><span class="short">All songs</span></a></div>
<h1>{e(h1)}</h1>
<p>{intro}</p>
{search_form(up)}
{jump}
</div></header>
<main class="band"><div class="wrap">
{body}
</div></main>
{FOOTER.format(links=game_links(None, up), jdp=jdp_note(up), lists=list_links(up))}
</body>
</html>
""")

def routine_page(path, title, h1, intro_fn, desc_fn, test, songs=None):
    up = "../"
    hits = [x for x in ROUTINES if test(x[4], x[5]) and (songs is None or x[0]["slug"] in songs)]
    sections, jump = [], []
    for g in GAME_ORDER:
        rows = sorted([x for x in hits if x[1] is g], key=lambda x: (sort_key(x[0]), x[3]))
        if not rows:
            continue
        n_songs = len({x[0]["slug"] for x in rows})
        where = ("subscription on " + JDP_CONSOLES if g is JDP_GAME else "app, no console needed" if g is JDN_GAME
                 else f'{g["year"]} · {", ".join(plats(g))}')
        body = "".join(
            f'<tr><td><b><a href="{up}songs/{r["slug"]}/">{e(r["t"])}</a></b>'
            + (f"<small>{e(rn)} routine</small>" if rn else "") + (f"<small>{e(n)}</small>" if n else "")
            + f'</td><td>{e(r["a"])}</td><td>{e(PARTS.get(m, m))}</td><td>{e(d)}</td></tr>'
            for r, _, n, rn, m, d in rows)
        sections.append(f'<section id="{g["s"]}"><h2><a href="{up}{g["s"]}/">{e(g["name"])}</a>'
                        f'<small>{e(where)} · {n_songs} song{"s" if n_songs != 1 else ""}</small></h2>'
                        f'<table><thead><tr><th>Song</th><th>Artist</th><th>Players</th><th>Difficulty</th></tr></thead>'
                        f'<tbody>{body}</tbody></table></section>')
        jump.append(f'<li><a href="#{g["s"]}">{e(g["name"])} ({n_songs})</a></li>')
    n = len({x[0]["slug"] for x in hits})
    games_n = len({x[1]["id"] for x in hits if x[1] is not JDP_GAME and x[1] is not JDN_GAME})
    page_shell(path, title.format(n=n), desc_fn(n, games_n), h1, intro_fn(n, games_n), "".join(sections),
               f'<ul class="jump" aria-label="Jump to a game">{"".join(jump)}</ul>')

PARTY_TIP = ("Songs are grouped by game, newest first, so you can see which disc to put in. "
             "Use the finder's party mode to plan a whole night with as few disc swaps as possible.")
routine_page("songs-for-4-players", "Just Dance songs for 4 players: {n} songs with a Dance Crew routine",
    "Just Dance songs for 4 players",
    lambda n, gn: f"Every Dance Crew routine, where four dancers each have their own part: {n} songs across {gn} games, Just Dance+ and Just Dance Now. Five-part routines are included too, since four people can dance them. {PARTY_TIP}",
    lambda n, gn: f"All {n} Just Dance songs for 4 players: every Dance Crew routine, grouped by game, Just Dance+ and Just Dance Now, with difficulty for each.",
    lambda m, d: m in ("Dance Crew", "Quintet"))
routine_page("duet-songs", "Just Dance songs for 2 players: all {n} duets",
    "Just Dance songs for 2 players",
    lambda n, gn: f"Every duet, where two people each dance their own part: {n} songs across {gn} games, Just Dance+ and Just Dance Now. {PARTY_TIP}",
    lambda n, gn: f"All {n} Just Dance songs for 2 players: every duet routine, grouped by game, Just Dance+ and Just Dance Now, with difficulty for each.",
    lambda m, d: m == "Duet")
routine_page("trio-songs", "Just Dance songs for 3 players: {n} songs with a trio routine",
    "Just Dance songs for 3 players",
    lambda n, gn: f"Every trio routine, where three dancers each have their own part: {n} songs across {gn} games, Just Dance+ and Just Dance Now. {PARTY_TIP}",
    lambda n, gn: f"All {n} Just Dance songs with a 3-player trio routine, grouped by game, Just Dance+ and Just Dance Now, with difficulty for each.",
    lambda m, d: m == "Trio")
routine_page("easy-songs", "Easy Just Dance songs: {n} songs with an Easy routine",
    "Easy Just Dance songs",
    lambda n, gn: f"Every routine rated Easy: {n} songs across {gn} games, Just Dance+ and Just Dance Now, good for beginners, kids and warming up. {PARTY_TIP}",
    lambda n, gn: f"All {n} Just Dance songs with an Easy routine, grouped by game, Just Dance+ and Just Dance Now, with how many players each routine is for.",
    lambda m, d: d == "Easy")
routine_page("hardest-songs", "The hardest Just Dance songs: {n} songs with a Hard or Extreme routine",
    "The hardest Just Dance songs",
    lambda n, gn: f"Every routine rated Hard or Extreme: {n} songs across {gn} games, Just Dance+ and Just Dance Now. Extreme routines are usually alternate versions of a song. {PARTY_TIP}",
    lambda n, gn: f"All {n} Just Dance songs with a Hard or Extreme routine, grouped by game, Just Dance+ and Just Dance Now, with how many players each is for.",
    lambda m, d: d in ("Hard", "Extreme"))

all_slugs = {r["slug"] for r in records.values()}
for p, (name, slugs) in THEMES.items():
    missing = slugs - all_slugs
    assert not missing, f"{name} list has songs that no longer exist: {sorted(missing)}"
routine_page("christmas-songs", "Just Dance Christmas songs: all {n} festive routines",
    "Just Dance Christmas songs",
    lambda n, gn: f"Every Christmas song in Just Dance: {n} songs across {gn} games, Just Dance+ and Just Dance Now. "
                  "Some were only ever downloads or extras, never on a disc's main tracklist, so check each song's page "
                  f"for how to play it. {PARTY_TIP}",
    lambda n, gn: f"All {n} Christmas songs in Just Dance, from Last Christmas to Santa Tell Me, with players, difficulty and which game has each.",
    lambda m, d: True, THEMES["christmas-songs"][1])
routine_page("halloween-songs", "Just Dance Halloween songs: all {n} spooky routines",
    "Just Dance Halloween songs",
    lambda n, gn: f"Every Halloween song in Just Dance: {n} songs across {gn} games, Just Dance+ and Just Dance Now, "
                  f"from Monster Mash and Ghostbusters to Time Warp. {PARTY_TIP}",
    lambda n, gn: f"All {n} Halloween songs in Just Dance, from This Is Halloween to Monster Mash, with players, difficulty and which game has each.",
    lambda m, d: True, THEMES["halloween-songs"][1])

# every song on Wii, with the newest Wii disc for each
wii = []
for r in records.values():
    on = prefer_ready(sorted([(g, n) for g, n in r["in"] if "Wii" in g["p"] and not hide_for(n, "Wii")], key=lambda x: -x[0]["year"]), "Wii")
    on = list({g["id"]: (g, n) for g, n in on}.values())
    if on:
        wii.append((r, on))
wii.sort(key=lambda x: sort_key(x[0]))
wii_games = [g for g in by_year if "Wii" in g["p"]]
rows = []
for r, on in wii:
    g, n = on[0]
    rt = routine_text(routine_info.get((g["id"], key(r["t"], r["a"]))))
    also = f'<small>Also on {e(join_list([x["name"] for x, _ in on[1:]]))}</small>' if len(on) > 1 else ""
    rows.append(f'<tr><td><b><a href="../songs/{r["slug"]}/">{e(r["t"])}</a></b></td><td>{e(r["a"])}</td>'
                f'<td><a href="../{g["s"]}/">{e(g["name"])}</a>{f"<small>{e(n)}</small>" if n else ""}{also}</td><td>{e(rt)}</td></tr>')
page_shell("wii-songs", f"Every Just Dance song on Wii: all {len(wii)} songs and which disc has each",
    f"All {len(wii)} Just Dance songs you can play on Wii, across {len(wii_games)} discs, with which disc has each song and its players and difficulty.",
    "Every Just Dance song on Wii",
    f"{len(wii)} songs across {len(wii_games)} Wii discs, from Just Dance (2009) to Just Dance 2020, the last Just Dance on Wii. "
    "Each song shows the newest Wii disc that has it, with that routine's players and difficulty. Songs that were only on other consoles or in China are left out.",
    '<table><thead><tr><th>Song</th><th>Artist</th><th>Newest Wii disc</th><th>Routine</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table>")

# artist pages and the artist index
for k, (aslug, name, rs) in sorted(artist_page.items(), key=lambda x: x[1][0]):
    up = "../../"
    rows = []
    for r in sorted(rs, key=sort_key):
        ins = sorted({g["id"]: g for g, _ in r["in"]}.values(), key=lambda g: -g["year"])
        gl = ", ".join(f'<a href="{up}{g["s"]}/">{e(g["name"])}</a>' for g in ins) or "Not on a disc"
        newest = routine_text(routine_info.get((ins[0]["id"], key(r["t"], r["a"])))) if ins else \
            routine_text(routine_info.get(("jdplus", key(r["t"], r["a"])))) or routine_text(routine_info.get(("jdnow", key(r["t"], r["a"]))))
        rows.append(f'<tr><td><b><a href="{up}songs/{r["slug"]}/">{e(r["t"])}</a></b>'
                    f'{f"<small>{e(r["a"])}</small>" if r["a"] != name else ""}</td><td>{gl}</td>'
                    f'<td>{e(", ".join(x for x, y in (("Just Dance+", r["plus"]), ("Just Dance Now", r["now"])) if y))}</td><td>{e(newest)}</td></tr>')
    plus_n = sum(1 for r in rs if r["plus"])
    page_shell(f"artists/{aslug}", f"{name} songs in Just Dance: all {len(rs)} and which games have them",
        f"All {len(rs)} {name} songs in Just Dance, with every game that has each one, whether it's on Just Dance+, and players and difficulty.",
        f"{name} songs in Just Dance",
        f"{e(name)} has {len(rs)} songs across the Just Dance games{f', and {plus_n} of them are on Just Dance+' if plus_n else ''}. "
        f'<a href="../" style="color:inherit">See every artist</a>.',
        '<table><thead><tr><th>Song</th><th>Games</th><th>Also on</th><th>Routine (newest game)</th></tr></thead><tbody>'
        + "".join(rows) + "</tbody></table>", up=up)
items = "".join(f'<li><a href="{a[0]}/">{e(a[1])}</a> · {len(a[2])} songs</li>'
                for a in sorted(artist_page.values(), key=lambda a: (-len(a[2]), fold(a[1]))))
page_shell("artists", f"Just Dance songs by artist: {len(artist_page)} artists with 3 or more songs",
    f"Every artist with three or more songs in Just Dance, from Katy Perry to Britney Spears, with a page listing all their songs and which games have them.",
    "Just Dance songs by artist",
    f"The {len(artist_page)} artists with three or more songs across the Just Dance games and Just Dance+, most songs first.",
    f'<ul class="alist">{items}</ul>')

# ---------- generated parts of the main page ----------
def js_text(x):
    return x.replace("\\", "\\\\").replace("`", "\\`").replace("${", "\\${")

# ---------- What's new: recent Just Dance+ and Just Dance Now additions, and logged removals ----------
WINDOW = 6                                   # months shown
RELEASES = {"jddoh": date(2026, 10, 13)}     # disc games with a known release day
CHANGES_FILE = ROOT / "data" / "changes.json"
changes = json.loads(CHANGES_FILE.read_text()) if CHANGES_FILE.exists() else []

def when(text):
    try:
        return datetime.strptime(text, "%B %d, %Y").date()
    except (TypeError, ValueError):
        return None

def month_key(d):
    return (d.year, d.month)

added = {}                                   # (song key, month) -> row
for svc, lst in (("Just Dance+", jdp["songs"]), ("Just Dance Now", jdn["songs"])):
    for s_ in lst:
        d = when(s_.get("added"))
        if not d:
            continue
        k = key(*s_["canon"])
        row = added.setdefault((k, month_key(d)), {"r": records[k], "d": d, "where": [], "mode": s_.get("mode", ""), "diff": s_.get("diff", "")})
        row["where"].append(svc)
        row["d"] = max(row["d"], d)
months = sorted({m for _, m in added}, reverse=True)
if months:
    newest = months[0]
    n_ = newest[0] * 12 + newest[1] - 1 - (WINDOW - 1)
    first = (n_ // 12, n_ % 12 + 1)            # the oldest month shown
    months = [m for m in months if m >= first]
    new_games = [(g, RELEASES[g["id"]]) for g in games if g["id"] in RELEASES and month_key(RELEASES[g["id"]]) >= first]
    removed_rows = [(c, x) for c in changes for x in c["removed"] if month_key(date.fromisoformat(c["date"])) >= first]
    up = "../"
    sections, jump = [], []
    for m in months:
        label = date(m[0], m[1], 1).strftime("%B %Y")
        anchor = date(m[0], m[1], 1).strftime("%B-%Y").lower()
        rows = sorted((r for (k, mm), r in added.items() if mm == m), key=lambda r: (-r["d"].toordinal(), sort_key(r["r"])))
        games_here = [(g, d) for g, d in new_games if month_key(d) == m]
        n = len(rows)
        intro = (f"{n} {'song' if n == 1 else 'songs'} added or brought back"
                 + "".join(f'. New game: <a href="{up}{g["s"]}/">{e(g["name"])}</a>, out {d.strftime("%B")} {d.day}' for g, d in games_here))
        body = "".join(
            f'<tr><td><b><a href="{up}songs/{r["r"]["slug"]}/">{e(r["r"]["t"])}</a></b></td><td>{e(r["r"]["a"])}</td>'
            f'<td>{e(" and ".join(r["where"]))}</td><td>{e(PARTS.get(r["mode"], r["mode"]))}</td><td>{e(r["diff"])}</td>'
            f'<td>{r["d"].strftime("%B")} {r["d"].day}</td></tr>' for r in rows)
        sections.append(f'<section id="{anchor}"><h2>{e(label)}<small>{intro}</small></h2>'
                        f'<table><thead><tr><th>Song</th><th>Artist</th><th>Added to</th><th>Players</th><th>Difficulty</th><th>Date</th></tr></thead>'
                        f'<tbody>{body}</tbody></table></section>')
        jump.append(f'<li><a href="#{anchor}">{e(label)} ({n})</a></li>')
    if removed_rows:
        def removed_row(c_, x):
            r = records.get(key(x["t"], x["a"]))
            name = f'<a href="{up}songs/{r["slug"]}/">{e(x["t"])}</a>' if r else e(x["t"])
            d = date.fromisoformat(c_["date"])
            return (f'<tr><td><b>{name}</b></td><td>{e(x["a"])}</td><td>{e(c_["service"])}</td>'
                    f'<td>{d.strftime("%B")} {d.day}, {d.year}</td></tr>')
        rrows = "".join(removed_row(c_, x) for c_, x in removed_rows)
        removed_html = (f'<section id="removed"><h2>Recently removed<small>Songs taken off Just Dance+ or Just Dance Now, '
                        f'found by the weekly check</small></h2><table><thead><tr><th>Song</th><th>Artist</th><th>Removed from</th>'
                        f'<th>Noticed</th></tr></thead><tbody>{rrows}</tbody></table></section>')
    else:
        removed_html = ('<section id="removed"><h2>Recently removed<small>Songs taken off Just Dance+ or Just Dance Now</small></h2>'
                        '<p>None noticed yet. The weekly check started keeping a record of removed songs in December 2026, '
                        'so this fills up as the services change.</p></section>')
    jump.append('<li><a href="#removed">Recently removed</a></li>')
    total = sum(1 for (k, mm) in added if mm in months)
    first_label = date(first[0], first[1], 1).strftime("%B %Y")
    newest_label = date(newest[0], newest[1], 1).strftime("%B %Y")
    page_shell("whats-new", f"New Just Dance songs: what's been added to Just Dance+ and Just Dance Now",
               f"New songs on Just Dance+ and Just Dance Now, month by month since {first_label}, with players and difficulty, "
               f"plus songs recently removed.",
               "What's new in Just Dance",
               f"Songs added to Just Dance+ and Just Dance Now over the last {WINDOW} months: {total} in all, newest first. "
               f"Dates come from the Just Dance Wiki and this page is checked weekly, so a song added this week may take a few days to appear. "
               f"“Brought back” songs are ones that were removed and later returned.",
               "".join(sections) + removed_html, f'<ul class="jump" aria-label="Jump to a month">{"".join(jump)}</ul>')

entry = ""
if jdp["songs"]:
    lines = "\n".join(f"{js_text(s['canon'][0])} | {js_text(s['canon'][1])} [subscription]" for s in jdp["songs"])
    entry = (f"{{id:'jdplus',s:'just-dance-plus',name:'Just Dance+',year:2022,"
             f"p:['Switch','PS5','Xbox Series'],t:`{lines}`}},")
new = JDP_BLOCK.sub(lambda _: "/*jdplus*/" + entry + "/*/jdplus*/", src)
nentry = ""
if jdn["songs"]:
    lines = "\n".join(f"{js_text(s['canon'][0])} | {js_text(s['canon'][1])} [{'app, paid song pack' if s.get('pack') else 'app'}]"
                      for s in jdn["songs"])
    nentry = (f"{{id:'jdnow',s:'just-dance-now',name:'Just Dance Now',year:2014,"
              f"p:['Just Dance Now'],t:`{lines}`}},")
new = JDN_BLOCK.sub(lambda _: "/*jdnow*/" + nentry + "/*/jdnow*/", new)
new = re.sub(r"<!--games-->.*?<!--/games-->", lambda _: "<!--games-->" + game_links() + "<!--/games-->", new, flags=re.S)
mjs = {}
for (gid, k), info in routine_info.items():
    if info["mode"]:
        mjs.setdefault(gid, {})[k] = [info["mode"], info["diff"]] + [[a["mode"], a["diff"], a["routine"]] for a in info["alts"]]
new = re.sub(r"/\*modes\*/.*?/\*/modes\*/", lambda _: "/*modes*/const MODES=" + json.dumps(mjs, ensure_ascii=False, separators=(",", ":")) + ";/*/modes*/", new, flags=re.S)
new = re.sub(r"<!--lists-->.*?<!--/lists-->", lambda _: "<!--lists-->" + list_links("") + "<!--/lists-->", new, flags=re.S)
new = re.sub(r"<!--jdp-->.*?<!--/jdp-->", lambda _: "<!--jdp-->" + jdp_note("") + "<!--/jdp-->", new, flags=re.S)
INDEX.write_text(new)

# how many Just Dance+ songs from games we list matched a disc song (a parsing sanity check)
ours = [s for s in jdp["songs"] if s["from"] in {g["name"] for g in games}]
hit = [s for s in ours if any(g["name"] == s["from"] for g, _ in records[key(*s["canon"])]["in"])]
missed = [f'{s["t"]} ({s["from"]})' for s in ours if s not in hit]
if ours:
    print(f"Just Dance+: {len(hit)}/{len(ours)} songs from listed games matched their disc entry")
    if missed:
        print("  unmatched: " + "; ".join(missed[:40]))
    if len(hit) / len(ours) < 0.8:
        raise SystemExit("refused: under 80% of Just Dance+ songs matched their disc entry; the wiki table may have changed")

PAGE_HASH[f"{SITE}/"] = hashlib.sha1(new.encode()).hexdigest()
LASTMOD_FILE = ROOT / "data" / "lastmod.json"
lastmod = json.loads(LASTMOD_FILE.read_text()) if LASTMOD_FILE.exists() else {}
today = date.today().isoformat()
for u in urls:
    h = PAGE_HASH.get(u)
    if h and lastmod.get(u, {}).get("hash") != h:
        lastmod[u] = {"hash": h, "date": today}
lastmod = {u: lastmod[u] for u in urls if u in lastmod}
LASTMOD_FILE.write_text(json.dumps(lastmod, indent=0, sort_keys=True) + "\n")
(ROOT / "sitemap.xml").write_text(
    '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + "".join(f"  <url><loc>{u}</loc>" + (f"<lastmod>{lastmod[u]['date']}</lastmod>" if u in lastmod else "")
              + "</url>\n" for u in urls) + "</urlset>\n")
now_ours = [s for s in jdn["songs"] if s["from"] in {g["name"] for g in games}]
now_hit = [s for s in now_ours if any(g["name"] == s["from"] for g, _ in records[key(*s["canon"])]["in"])]
if now_ours:
    print(f"Just Dance Now: {len(now_hit)}/{len(now_ours)} songs from listed games matched their disc entry")
    miss = [f'{s["t"]} ({s["from"]})' for s in now_ours if s not in now_hit]
    if miss:
        print("  unmatched: " + "; ".join(miss[:40]))
    if len(now_hit) / len(now_ours) < 0.8:
        raise SystemExit("refused: under 80% of Just Dance Now songs matched their disc entry; the wiki table may have changed")
(ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n")
for name, hit, total, missed in mode_report:
    print(f"Modes: {name}: {hit}/{total}" + (f"  (no wiki row: {', '.join(missed)})" if missed else ""))
# Remove pages for songs that no longer exist (renamed, merged or dropped from a list),
# so stale copies don't stay online. Only folders holding nothing but our index.html.
live_slugs = {r["slug"] for r in records.values()}
for d in sorted((ROOT / "songs").iterdir()):
    if d.is_dir() and d.name not in live_slugs and [f.name for f in d.iterdir()] == ["index.html"]:
        (d / "index.html").unlink()
        d.rmdir()
        print(f"removed old song page: songs/{d.name}/")
print(f"Built {len(games)} game pages and {len(records)} song pages; sitemap has {len(urls)} URLs")
