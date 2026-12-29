"""Малює панелі профілю GitHub (SVG з анімацією). Лише стандартна бібліотека.

python profile/build.py OUT          - за збереженим data.json
python profile/build.py OUT --fetch  - спершу свіжі числа з GitHub (потрібен GITHUB_TOKEN)
"""
import base64, datetime as dt, json, math, os, random, re, sys, urllib.request
from html import escape
from pathlib import Path

HERE = Path(__file__).parent
USER, MAIN = "hatogg", "OptimaX-by-X44TO"
W = 720
BG, RED, HOT, DIM, TXT, MUT = "#0a0505", "#e5181d", "#ff5a5f", "#2a0c0e", "#f3eded", "#a08c8d"
MONTHS = "січ лют бер кві тра чер лип сер вер жов лис гру".split()

ABOUT = [  # хеш, текст, дата; найновіше зверху
    ("0a2c288", "OptimaX 7.9: звук, мікрофон, перевірка античитів", "гру 2026"),
    ("74daa2c", "7.8: FPS з генерацією кадрів, пінг до сервера гри", "гру 2026"),
    ("55aadc3", "7.7: оптимізація ноутбуків і слабких ПК", "гру 2026"),
    ("90a01a5", "7.4: частина на Rust, фон не заважає грі", "гру 2026"),
    ("b77a1d7", "7.0: новий вигляд, графіт і червоний", "лис 2026"),
    ("297250d", "init: OptimaX, оптимізатор Windows", "жов 2026"),
]
STACK = [("python", "Python", "#4b8bbe"), ("rust", "Rust", "#e0723c"), ("qt", "PyQt6", "#41cd52"),
         ("kotlin", "Kotlin", "#a97bff"), ("android", "Android", "#3ddc84"), ("html5", "HTML", "#e34f26"),
         ("css", "CSS", "#8a5cd6"), ("javascript", "JavaScript", "#f7df1e"), ("git", "Git", "#f05032"),
         ("githubactions", "Actions", "#2088ff"), ("cloudflare", "Cloudflare", "#f38020"), ("sqlite", "SQLite", "#5aa9d6")]
GLYPH = {
    "X": ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
    "4": ["#...#", "#...#", "#...#", "#####", "....#", "....#", "....#"],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "O": ["#####", "#...#", "#...#", "#...#", "#...#", "#...#", "#####"],
}


# ---------- дані ----------
def api(path, body=None):
    req = urllib.request.Request("https://api.github.com" + path, data=json.dumps(body).encode() if body else None)
    req.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
    req.add_header("Accept", "application/vnd.github+json")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def fetch():
    q = "query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"
    cal = api("/graphql", {"query": q, "variables": {"u": USER}})["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    repos = [r for r in api(f"/users/{USER}/repos?per_page=100") if not r["fork"]]
    langs = {}
    for r in repos:
        for k, v in api(f"/repos/{USER}/{r['name']}/languages").items():
            if r["name"] != USER:
                langs[k] = langs.get(k, 0) + v
    rel, page = [], 1
    while True:
        part = api(f"/repos/{USER}/{MAIN}/releases?per_page=100&page={page}")
        rel += part
        page += 1
        if len(part) < 100:
            break
    last = next(r for r in rel if not r["prerelease"] and not r["draft"])
    count = lambda kind, query: api(f"/search/{kind}?q={query}&per_page=1")["total_count"]
    return {
        "commits": count("commits", f"author:{USER}"), "prs": count("issues", f"author:{USER}+type:pr"),
        "issues": count("issues", f"user:{USER}+type:issue"), "stars": sum(r["stargazers_count"] for r in repos),
        "repos": len(repos), "downloads": sum(a["download_count"] for r in rel for a in r["assets"]),
        "contributions": cal["totalContributions"], "release": last["tag_name"], "release_date": last["published_at"][:10],
        "languages": dict(sorted(langs.items(), key=lambda x: -x[1])),
        "days": {d["date"]: d["contributionCount"] for w in cal["weeks"] for d in w["contributionDays"]},
    }


# ---------- спільне ----------
def fonts():
    css = ""
    for w in (500, 800):
        for part, rng in (("latin", "U+0-3FF,U+2000-21FF"), ("cyr", "U+400-4FF")):
            b = base64.b64encode((HERE / f"fonts/{part}-{w}.woff2").read_bytes()).decode()
            css += f"@font-face{{font-family:J;font-weight:{w};src:url(data:font/woff2;base64,{b}) format('woff2');unicode-range:{rng}}}"
    return css


FONT = fonts()
BASE = f"""{FONT}
text{{font-family:J,ui-monospace,monospace;font-weight:500;fill:{TXT}}}
.b{{font-weight:800}}.m{{fill:{MUT}}}.r{{fill:{HOT}}}.e{{text-anchor:end}}.c{{text-anchor:middle}}
@keyframes in{{from{{opacity:0}}}}
@keyframes up{{from{{opacity:0;transform:translateY(10px)}}}}
@keyframes pop{{from{{opacity:0;transform:scale(0)}}}}
@keyframes blink{{50%{{opacity:.15}}}}
.i{{animation:in .4s both}}.u{{animation:up .5s cubic-bezier(.2,.8,.2,1) both}}
.p{{transform-box:fill-box;transform-origin:center;animation:pop .35s cubic-bezier(.2,.8,.2,1) both}}
.k{{animation:blink 1.1s steps(1) infinite}}
"""
CALM = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"


def svg(h, label, body, css="", w=W):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{escape(label, True)}">'
            f'<style>{BASE}{css}{CALM}</style><rect width="{w}" height="{h}" rx="12" fill="{BG}"/>{body}</svg>\n')


def text(x, y, s, cls="", size=15, style=""):
    st = f' style="{style}"' if style else ""
    return f'<text x="{x}" y="{y}" class="{cls}" font-size="{size}"{st}>{s}</text>'


def head(title, cmd, x=28, y=38):
    cur = f'<rect class="k" x="{x + 22 + len(title) * 10.8 + 12 + len(cmd) * 8.4 + 5:.0f}" y="{y - 12}" width="8" height="15" fill="{RED}"/>' if cmd else ""
    return (f'<rect class="p" x="{x}" y="{y - 11}" width="12" height="12" rx="2" fill="{RED}"/>' + text(x + 22, y, title, "b i", 18)
            + (text(f"{x + 22 + len(title) * 10.8 + 12:.0f}", y, escape(cmd), "m i", 14, "animation-delay:.2s") if cmd else "") + cur)


def num(n):
    return f"{n:,}".replace(",", " ")


# ---------- панелі ----------
def hero(d):
    rnd = random.Random(44)
    css = ("@keyframes fly{from{opacity:0;transform:translate(var(--x),var(--y)) scale(.3)}40%{opacity:1}}"
           "@keyframes glow{0%,86%,100%{fill-opacity:1}93%{fill-opacity:.45}}"
           ".f{animation:fly 1.5s cubic-bezier(.2,.75,.2,1) both,glow 6s linear infinite}")
    out, c = [], 5
    rows = (HERE / "logo.txt").read_text().split()
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch == ".":
                continue
            col = "#ffb3b0" if ch == "y" else rnd.choice(["#c51217", RED, RED, "#f2353a"])
            wave = 2.2 + (x + y) * .035
            out.append(f'<rect class="f" x="{28 + x * c}" y="{52 + y * c}" width="4.3" height="4.3" rx=".8" fill="{col}" '
                       f'style="--x:{rnd.randint(-60, 160)}px;--y:{rnd.randint(-90, 90)}px;animation-delay:{rnd.random() * .5:.2f}s,{wave:.2f}s"/>')
    x0, s = 318, 13
    for i, g in enumerate("X44TO"):
        for y, row in enumerate(GLYPH[g]):
            for x, ch in enumerate(row):
                if ch == "#":
                    delay = .5 + i * .14 + y * .04 + x * .02
                    out.append(f'<rect class="p" x="{x0 + i * 76 + x * s}" y="{44 + y * s}" width="11.6" height="11.6" rx="2" fill="{RED}" style="animation-delay:{delay:.2f}s"/>')
    out.append(text(x0, 168, "Роблю OptimaX: Windows для ігор,", "b u", 17, "animation-delay:1.4s"))
    out.append(text(x0, 192, "швидкість якої доведено замірами.", "b u", 17, "animation-delay:1.5s"))
    out.append(f'<rect class="k" x="{x0}" y="208" width="9" height="9" rx="2" fill="{RED}"/>' + text(x0 + 18, 217, "Без реклами. Відкритий код.", "m u", 14, "animation-delay:1.6s"))
    return svg(246, "X44TO. Роблю OptimaX: Windows для ігор, швидкість якої доведено замірами. Без реклами, відкритий код.", "".join(out), css)


def about(d):
    css = f"@keyframes draw{{from{{transform:scaleY(0)}}}}.l{{transform-origin:0 74px;animation:draw 1.4s .2s ease-out both}}@keyframes ring{{to{{r:13px;opacity:0}}}}.o{{animation:ring 2s ease-out infinite}}"
    step, y0 = 34, 74
    b = head("про мене", "git log --graph") + f'<rect class="l" x="35" y="{y0}" width="3" height="{step * (len(ABOUT) - 1)}" fill="{RED}"/>'
    b += f'<circle class="o" cx="36.5" cy="{y0}" r="6" fill="none" stroke="{HOT}" stroke-width="2"/>'
    for i, (h, t, when) in enumerate(ABOUT):
        y, dl = y0 + i * step, f"animation-delay:{.25 + i * .18:.2f}s"
        b += f'<rect class="p" x="30" y="{y - 6.5}" width="13" height="13" rx="3" fill="{BG if i == 0 else RED}" stroke="{RED}" stroke-width="3" style="{dl}"/>'
        ref = '<tspan class="r b">(main) </tspan>' if i == 0 else ""
        b += text(58, y + 5, f'<tspan class="m">{h}</tspan> {ref}{escape(t)}', "u", 14, dl) + text(W - 26, y + 5, when, "m e u", 12, dl)
    label = "Історія OptimaX. " + ". ".join(f"{t} ({w})" for _, t, w in ABOUT)
    return svg(y0 + step * len(ABOUT) + 2, label, b, css)


def stack(d):
    css = "@keyframes flip{from{opacity:0;transform:scaleX(0)}}.t{transform-box:fill-box;transform-origin:center;animation:flip .55s cubic-bezier(.2,.8,.2,1) both}"
    b, n = head("стек", f"ls ~/stack | wc -l  {len(STACK)}"), 6
    cw = (W - 40) / n
    for i, (ic, name, col) in enumerate(STACK):
        x, y = 20 + (i % n + .5) * cw, 66 + i // n * 92
        path = re.search(r'<path d="([^"]+)"', (HERE / f"icons/{ic}.svg").read_text()).group(1)
        dl = f"animation-delay:{.2 + i * .08:.2f}s"
        b += f'<g transform="translate({x - 18:.1f} {y}) scale(1.5)"><path class="t" style="{dl}" fill="{col}" d="{path}"/></g>' + text(f"{x:.1f}", y + 60, name, "c i", 14, dl)
    return svg(250, "Стек: " + ", ".join(s[1] for s in STACK), b, css)


def stats(d):
    css = ("@keyframes drop{from{opacity:0;transform:translateY(-46px)}}.d{animation:drop .45s cubic-bezier(.3,1.3,.5,1) both}")
    items = [("коміти", d["commits"]), ("PR", d["prs"]), ("issues", d["issues"]), ("зірки", d["stars"]), ("репо", d["repos"])]
    top = max(math.log1p(v) for _, v in items) or 1
    b, base = head("статистика", ""), 214
    for i, (n, v) in enumerate(items):
        x, k = 28 + i * 70, max(1, round(math.log1p(v) / top * 12)) if v else 0
        for j in range(k):
            b += f'<rect class="d" x="{x}" y="{base - (j + 1) * 10}" width="48" height="8.4" rx="2" fill="{HOT if j == k - 1 else RED}" style="animation-delay:{.2 + i * .12 + j * .06:.2f}s"/>'
        b += text(x + 24, base - k * 10 - 8, num(v), "b c i", 16, f"animation-delay:{.4 + i * .12 + k * .06:.2f}s") + text(x + 24, base + 22, n, "c m", 13)
    b += head("мови", "", 400)
    total = sum(d["languages"].values())
    top5 = list(d["languages"].items())[:5]
    cols = [RED, "#ffffff", "#ff9a94", "#8f3a3d", "#5d4a4b"]
    cells = []
    for (_, v), c in zip(top5[1:], cols[1:]):
        cells += [c] * max(1, round(v / total * 100))
    cells = [cols[0]] * (100 - len(cells)) + cells
    for i, c in enumerate(cells):
        x, y = i % 10, i // 10
        b += f'<rect class="p" x="{400 + x * 13.6:.1f}" y="{62 + y * 13.6:.1f}" width="11.6" height="11.6" rx="2" fill="{c}" style="animation-delay:{.3 + (x + y) * .05:.2f}s"/>'
    for i, ((n, v), c) in enumerate(zip(top5, cols)):
        y, dl = 74 + i * 27, f"animation-delay:{.6 + i * .1:.2f}s"
        p = v / total * 100
        b += f'<rect class="p" x="556" y="{y - 10}" width="11" height="11" rx="2" fill="{c}" style="{dl}"/>' + text(574, y, escape(n), "i", 13, dl) + text(W - 24, y, f"{p:.1f}%".replace(".", ","), "m e i", 12, dl)
    label = "Статистика: " + ", ".join(f"{n} {v}" for n, v in items) + ". Мови: " + ", ".join(f"{n} {v / total * 100:.1f}%" for n, v in top5)
    return svg(258, label, b, css)


def streaks(days, today):
    act = sorted(dt.date.fromisoformat(k) for k, v in days.items() if v)
    runs = []
    for a in act:
        if runs and (a - runs[-1][1]).days == 1:
            runs[-1][1] = a
        else:
            runs.append([a, a])
    ln = lambda r: (r[1] - r[0]).days + 1
    best = max(runs, key=ln) if runs else None
    cur = runs[-1] if runs and (today - runs[-1][1]).days <= 1 else None
    return cur, best, ln


def plural(n):
    if n % 10 == 1 and n % 100 != 11:
        return "день"
    return "дні" if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else "днів"


def streak(d):
    today = max(dt.date.fromisoformat(max(d["days"])), dt.date.fromisoformat(d["today"]))
    first = min((k for k, v in d["days"].items() if v), default=today.isoformat())
    weeks = 26 if (today - dt.date.fromisoformat(first)).days < 26 * 7 else 53
    sun = today - dt.timedelta(days=(today.weekday() + 1) % 7)
    start = sun - dt.timedelta(weeks=weeks - 1)
    step = 456 / weeks if weeks == 53 else 17.6
    cur, best, ln = streaks(d["days"], today)
    vals = sorted(v for v in d["days"].values() if v)
    q = [vals[int(len(vals) * f)] for f in (.25, .5, .75)] if vals else [1, 2, 3]
    pal = ["#1d0b0c", "#5c1114", "#9c1519", RED, "#ff7a78"]
    css = "@keyframes wave{0%,8%,100%{fill-opacity:1}4%{fill-opacity:.35}}.w{transform-box:fill-box;transform-origin:center;animation:pop .35s both,wave 7s linear infinite}"
    b, seen, last_x = head("серія", "git shortlog --since=1.year"), None, -99
    for w in range(weeks):
        x = 58 + w * step
        for k in range(7):
            day = start + dt.timedelta(days=w * 7 + k)
            if day > today:
                continue
            if k == 0 and day.month != seen:
                seen = day.month
                if x - last_x > 28:
                    b += text(f"{x:.1f}", 70, MONTHS[day.month - 1], "m", 12)
                    last_x = x
            v = d["days"].get(day.isoformat(), 0)
            lv = 0 if not v else 1 + sum(v > t for t in q)
            hot = f' stroke="#fff" stroke-opacity=".75"' if best and best[0] <= day <= best[1] else ""
            b += f'<rect class="w" x="{x:.1f}" y="{80 + k * step:.1f}" width="{step - 2.4:.1f}" height="{step - 2.4:.1f}" rx="2.5" fill="{pal[lv]}"{hot} style="animation-delay:{.2 + w * .03 + k * .02:.2f}s,{2 + w * .06 + k * .03:.2f}s"/>'
    for k, n in ((1, "пн"), (3, "ср"), (5, "пт")):
        b += text(28, f"{80 + (k + .72) * step:.1f}", n, "m", 12)
    rng = lambda r: f"{r[0].day} {MONTHS[r[0].month - 1]} - {r[1].day} {MONTHS[r[1].month - 1]}"
    nums = [(num(d["contributions"]), "внесків за рік"),
            (f"{ln(cur)} {plural(ln(cur))}" if cur else "0 днів", "зараз поспіль"),
            (f"{ln(best)} {plural(ln(best))}" if best else "0 днів", "рекорд " + (rng(best) if best else ""))]
    for i, (n, t) in enumerate(nums):
        dl = f"animation-delay:{.6 + i * .15:.2f}s"
        b += text(538, 88 + i * 52, n, "b u" + (" r" if i == 0 else ""), 20, dl) + text(538, 106 + i * 52, t, "m u", 11.5, dl)
    return svg(round(80 + 7 * step + 26) if weeks == 26 else 232, "Внески: " + "; ".join(f"{t}: {n}" for n, t in nums), b, css)


def project(d):
    css = ("@keyframes line{from{stroke-dashoffset:600}}.g{stroke-dasharray:600;animation:line 2.2s .3s ease-out both}"
           "@keyframes scan{to{transform:translateX(250px)}}.s{animation:scan 5s linear infinite}")
    rnd = random.Random(7)
    pts = lambda base, amp: " ".join(f"{436 + i * 8.6:.1f},{base - rnd.uniform(-amp, amp):.1f}" for i in range(30))
    y, m, dd = d["release_date"].split("-")
    b = head("проєкт", "gh repo view optimax") + text(28, 88, "OptimaX", "b u", 34)
    for i, t in enumerate(["Безкоштовний оптимізатор Windows 10/11.", "Заміряє FPS до і після, лишає корисне,", "повертає будь-яку зміну назад."]):
        b += text(28, 118 + i * 22, t, "u", 14, f"animation-delay:{.15 + i * .1:.2f}s")
    facts = [(f"{d['downloads'] / 1000:.1f} тис.".replace(".", ",", 1) if d["downloads"] >= 1000 else str(d["downloads"]), "завантажень"), (d["release"], f"{int(dd)} {MONTHS[int(m) - 1]} {y}"), ("AGPL-3.0", "відкритий код")]
    for i, (n, t) in enumerate(facts):
        dl = f"animation-delay:{.5 + i * .12:.2f}s"
        b += text(28 + i * 134, 204, n, "b u" + (" r" if i == 0 else ""), 18, dl) + text(28 + i * 134, 222, t, "m u", 12, dl)
    b += f'<rect x="424" y="62" width="272" height="160" rx="8" fill="#140809" stroke="{DIM}"/>' + "".join(f'<path d="M436 {y}H684" stroke="{DIM}"/>' for y in (102, 142, 182))
    b += f'<polyline class="g" points="{pts(146, 14)}" fill="none" stroke="{RED}" stroke-width="2.5"/>'
    b += f'<rect class="s" x="434" y="63" width="2" height="158" fill="{HOT}" opacity=".5"/>' + text(438, 84, "час кадру", "b", 13) + text(438, 211, "заміряй, зміни, порівняй", "m", 12)
    return svg(248, f"OptimaX: безкоштовний оптимізатор Windows 10 і 11. Версія {d['release']}, {d['downloads']} завантажень.", b, css)


def button(label, main):
    w = 232
    b = (f'<rect x="1" y="1" width="{w - 2}" height="46" rx="10" fill="{RED if main else BG}" stroke="{RED}" stroke-width="2"/>' + text(w / 2, 30, label, "b c", 16, "" if not main else "fill:#fff"))
    return svg(48, label, b, w=w)


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    f = HERE / "data.json"
    d = fetch() if "--fetch" in sys.argv else json.loads(f.read_text())
    d["today"] = dt.datetime.now(dt.timezone.utc).date().isoformat()
    panels = {"hero": hero(d), "about": about(d), "stack": stack(d), "stats": stats(d), "streak": streak(d), "optimax": project(d),
              "btn-download": button("Завантажити", True), "btn-site": button("Сайт", False), "btn-telegram": button("Telegram", False)}
    for k, v in panels.items():
        (out / f"{k}.svg").write_text(v, encoding="utf-8")
        print(k, len(v) // 1024, "КБ")


if __name__ == "__main__":
    main()
