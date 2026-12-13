#!/usr/bin/env python3
"""Build one static page per game from the tracklists in index.html.

Run from anywhere:  python3 tools/build.py
It writes <slug>/index.html for every game, sitemap.xml, robots.txt,
and the list of game links in index.html's footer. Edit tracklists in
index.html (the G array), then run this again.
"""
import html, re, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://justdance.zacharybull.com"
INDEX = ROOT / "index.html"
PLAT_NAMES = {"Xbox Series": "Xbox Series X|S"}
COLORS = ['#e5007d','#7a2ff2','#0091d5','#00a37a','#f25c05','#d4145a','#3a52d9','#009c9c','#c2185b','#6d3fd1','#0077b6','#00875a','#e04e00','#b5179e','#4361ee','#0a8f8f','#c1121f','#7b2cbf']

src = INDEX.read_text()
GAME_RE = re.compile(r"\{id:'(\w+)',s:'([^']+)',name:'([^']+)',year:(\d+),p:\[([^\]]*)\],t:`(.*?)`\}", re.S)
games = []
for i, m in enumerate(GAME_RE.finditer(src)):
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
    return re.sub(r"[^a-z0-9]", "", re.sub(r"\(.*?\)", "", fold(t))) + "|" + lead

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
CSS = """:root{color-scheme:light dark;--bg:light-dark(#fff7fb,#14081c);--ink:light-dark(#1d0b2a,#fbeef7);--soft:light-dark(#6b4f7a,#c9a9d6);--band:light-dark(#e5007d,#9c0057);--acc:#ffe14d;--card:light-dark(#fff,#21102c);--line:light-dark(#f2d3e6,#3a2047)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Nunito,system-ui,sans-serif;overflow-x:clip}
h1,h2{font-family:Fredoka,Nunito,sans-serif;line-height:1.05;margin:0}
.band{padding-block:clamp(24px,4vw,56px);padding-left:max(5vw,16px);padding-right:max(5vw,16px)}
.wrap{max-width:1240px;margin:0 auto}
header{background:var(--band);color:#fff}
header a{color:#fff}
.crumb{font-weight:800;display:inline-block;margin-bottom:14px}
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
        for g in games)

FOOTER = """<footer class="band"><div class="wrap">
Tracklists are each game's on-disc songs as listed on <a href="https://en.wikipedia.org/wiki/Just_Dance_(video_game_series)">Wikipedia's Just Dance game pages</a>, checked December 2026. Songs only on Just Dance Unlimited, Just Dance+ or as paid DLC aren't included.
<p>This is an unofficial fan site. It isn't affiliated with or endorsed by Ubisoft. Just Dance is a trademark of Ubisoft Entertainment, and song titles belong to their artists.</p>
<nav class="all" aria-label="Song lists by game">{links}</nav>
</div></footer>"""

by_year = sorted(games, key=lambda g: (g["year"], games.index(g)))
urls = [SITE + "/"]
for idx, g in enumerate(by_year):
    songs = sorted(g["songs"], key=sort_key)
    n = len(songs)
    pl = join_list(plats(g))
    title = f"{g['name']} song list: all {n} songs"
    desc = (f"Every song on {g['name']} ({g['year']}): all {n} tracks with artists, "
            f"which other Just Dance games have them, and console or region notes. "
            f"Released on {pl}.")
    extra = ""
    if g["id"] == "jdgh":
        extra = " In Europe the Wii version was sold as Just Dance: Best Of."
    rows = []
    for s in songs:
        others = [o for o in where[key(s["t"], s["a"])] if o is not g]
        others = sorted({o["id"]: o for o in others}.values(), key=lambda o: -o["year"])
        also = "".join(f'<a href="../{o["s"]}/" style="background:{o["c"]}">{e(o["name"])}</a>' for o in others)
        note = f"<small>{e(s['n'])}</small>" if s["n"] else ""
        rows.append(f"<tr><td><b>{e(s['t'])}</b>{note}</td><td>{e(s['a'])}</td><td class=also>{also}</td></tr>")
    prev = by_year[idx - 1] if idx > 0 else None
    nxt = by_year[idx + 1] if idx + 1 < len(by_year) else None
    pn = (f'<div>{f"<a href=\"../{prev["s"]}/\">← {e(prev["name"])}</a>" if prev else ""}</div>'
          f'<div>{f"<a href=\"../{nxt["s"]}/\">{e(nxt["name"])} →</a>" if nxt else ""}</div>')
    url = f"{SITE}/{g['s']}/"
    urls.append(url)
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Just Dance song finder">
<meta property="og:title" content="{e(g['name'])} song list">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/og.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="../favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fredoka:wght@500;700&family=Nunito:wght@400;600;800&display=swap" rel="stylesheet">
<style>
{CSS}
</style>
</head>
<body>
<header class="band"><div class="wrap">
<a class="crumb" href="../">← Search all Just Dance songs</a>
<h1>{e(g['name'])} song list</h1>
<p>{e(g['name'])} came out in {g['year']} on {e(pl)}. It has {n} songs on the disc, listed below with the other Just Dance games that also include each one.{e(extra)}</p>
<div class="chips">{''.join(f'<span>{e(p)}</span>' for p in plats(g))}</div>
<form action="../" method="get" role="search"><input name="q" type="search" placeholder="Find a song in any Just Dance game" aria-label="Search all Just Dance songs"><button>Search</button></form>
</div></header>
<main class="band"><div class="wrap">
<table><thead><tr><th>Song</th><th>Artist</th><th>Also in</th></tr></thead><tbody>
{chr(10).join(rows)}
</tbody></table>
<nav class="pn" aria-label="Other games">{pn}</nav>
</div></main>
{FOOTER.format(links=game_links(g, "../"))}
</body>
</html>
"""
    out = ROOT / g["s"] / "index.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(page)

# footer links on the main page
new = re.sub(r"<!--games-->.*?<!--/games-->", lambda _: "<!--games-->" + game_links() + "<!--/games-->", src, flags=re.S)
INDEX.write_text(new)

(ROOT / "sitemap.xml").write_text(
    '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + "".join(f"  <url><loc>{u}</loc></url>\n" for u in urls) + "</urlset>\n")
(ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n")
print(f"Built {len(games)} game pages, sitemap with {len(urls)} URLs")
