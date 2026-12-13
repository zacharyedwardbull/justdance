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
slugs = [r["slug"] for r in records.values()]
dupes = {x for x in slugs if slugs.count(x) > 1}
assert not dupes, f"song slugs clash: {dupes}"

by_artist = {}
for r in records.values():
    by_artist.setdefault(re.sub(r"^the ", "", fold(lead_name(r["a"]))), []).append(r)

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
<meta property="og:site_name" content="Just Dance song finder">
<meta property="og:title" content="{e(og_title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/og.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{up}favicon.svg" type="image/svg+xml">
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

def write(path, page):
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
    desc = (f"Every song on {g['name']} ({g['year']}): all {n} tracks with artists, "
            f"which other Just Dance games have them, and console or region notes. Released on {pl}.")
    extra = " In Europe the Wii version was sold as Just Dance: Best Of." if g["id"] == "jdgh" else ""
    rows = []
    for s in songs:
        others = [o for o, _ in records[key(s["t"], s["a"])]["in"] if o is not g]
        others = sorted({o["id"]: o for o in others}.values(), key=lambda o: -o["year"])
        also = "".join(f'<a href="../{o["s"]}/" style="background:{o["c"]}">{e(o["name"])}</a>' for o in others)
        note = f"<small>{e(s['n'])}</small>" if s["n"] else ""
        rows.append(f'<tr><td><b><a href="{song_href(s, "../")}">{e(s["t"])}</a></b>{note}</td>'
                    f'<td>{e(s["a"])}</td><td class=also>{also}</td></tr>')
    prev = by_year[idx - 1] if idx > 0 else None
    nxt = by_year[idx + 1] if idx + 1 < len(by_year) else None
    pn = (f'<div>{f"<a href=\"../{prev["s"]}/\">← {e(prev["name"])}</a>" if prev else ""}</div>'
          f'<div>{f"<a href=\"../{nxt["s"]}/\">{e(nxt["name"])} →</a>" if nxt else ""}</div>')
    url = f"{SITE}/{g['s']}/"
    urls.append(url)
    write(g["s"], head(f"{g['name']} song list: all {n} songs", desc, url, f"{g['name']} song list", "../") + f"""
<header class="band"><div class="wrap">
<a class="crumb" href="../">← Search all Just Dance songs</a>
<h1>{e(g['name'])} song list</h1>
<p>{e(g['name'])} came out in {g['year']} on {e(pl)}. It has {n} songs on the disc, listed below with the other Just Dance games that also include each one.{e(extra)}</p>
<div class="chips">{''.join(f'<span>{e(p)}</span>' for p in plats(g))}</div>
{search_form("../")}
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
""")

# ---------- song pages ----------
for r in sorted(records.values(), key=sort_key):
    up = "../../"
    ins = sorted(r["in"], key=lambda x: -x[0]["year"])
    gnames = [f"{g['name']} ({g['year']})" for g, _ in ins]
    if len(ins) == 1:
        answer = f"{r['t']} by {r['a']} is on {gnames[0]}."
    else:
        answer = f"{r['t']} by {r['a']} is on {len(ins)} Just Dance games: {join_list(gnames)}."
    picks = []
    for c in CONSOLES:
        best = next(((g, n) for g, n in ins if c in g["p"] and not hide_for(n, c)), None)
        if best:
            g, n = best
            note = f" <small>({e(n)})</small>" if n else ""
            picks.append(f'<li><span>On {e(PLAT_NAMES.get(c, c))}</span><a href="{up}{g["s"]}/">{e(g["name"])}</a>{note}</li>')
    rows = "".join(
        f'<tr><td><b><a href="{up}{g["s"]}/">{e(g["name"])}</a></b>{f"<small>{e(n)}</small>" if n else ""}</td>'
        f'<td>{g["year"]}</td><td>{e(", ".join(plats(g)))}</td></tr>' for g, n in ins)
    artist = lead_name(r["a"])
    more = [o for o in by_artist[re.sub(r"^the ", "", fold(artist))] if o is not r]
    more_html = ""
    if more:
        items = "".join(
            f'<li><a href="{up}songs/{o["slug"]}/">{e(o["t"])}</a> · '
            f'{e(join_list(sorted({g["name"] for g, _ in o["in"]})))}</li>' for o in sorted(more, key=sort_key))
        more_html = f"<h2>More {e(artist)} songs in Just Dance</h2><ul class=more>{items}</ul>"
    platforms_note = ("Where several games have it, this shows the newest one for each console. " if len(ins) > 1 else "")
    desc = (f"{answer} See which Just Dance disc to play it on for Wii, Switch, PlayStation or Xbox, "
            f"with region and console notes.")
    url = f"{SITE}/songs/{r['slug']}/"
    urls.append(url)
    write(f"songs/{r['slug']}", head(f"{r['t']} ({artist}) in Just Dance: which game has it", desc, url,
                                     f"Which Just Dance has {r['t']}?", up) + f"""
<header class="band"><div class="wrap">
<a class="crumb" href="{up}">← Search all Just Dance songs</a>
<h1>Which Just Dance has {e(r['t'])}?</h1>
<p>{e(answer)}</p>
{search_form(up)}
</div></header>
<main class="band"><div class="wrap">
<h2>Which disc to play it on</h2>
<p class="hint">{platforms_note}Consoles not listed have no Just Dance disc with this song.</p>
<ul class="pick">{''.join(picks) or '<li>Not on any disc for the consoles covered here.</li>'}</ul>
<h2>Every Just Dance game with this song</h2>
<table><thead><tr><th>Game</th><th>Year</th><th>Consoles</th></tr></thead><tbody>{rows}</tbody></table>
<p class="hint" style="margin-top:14px">It may also be on Just Dance Unlimited or Just Dance+, which aren't covered here.</p>
{more_html}
</div></main>
{FOOTER.format(links=game_links(None, up))}
</body>
</html>
""")

# footer links on the main page
new = re.sub(r"<!--games-->.*?<!--/games-->", lambda _: "<!--games-->" + game_links() + "<!--/games-->", src, flags=re.S)
INDEX.write_text(new)

(ROOT / "sitemap.xml").write_text(
    '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + "".join(f"  <url><loc>{u}</loc></url>\n" for u in urls) + "</urlset>\n")
(ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n")
print(f"Built {len(games)} game pages and {len(records)} song pages; sitemap has {len(urls)} URLs")
