#!/usr/bin/env python3
"""
Draws every SVG used by the profile README, in dark and light.

  hero      sky, ridgelines and a Romanized-to-Devanagari typing loop
  akshar    banner for the Nepali keyboard
  glass     banner for the Windows dock
  range     the last 53 weeks of contributions drawn as a mountain range
  keys      the tech stack laid out as a keyboard

Live numbers come from the GitHub GraphQL API when METRICS_TOKEN or
GITHUB_TOKEN is set, otherwise from data/snapshot.json. Standard library only.
"""

from __future__ import annotations

import datetime as dt
import json
import math
import os
import random
import urllib.request
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
SNAPSHOT = ROOT / "data" / "snapshot.json"
USER = "Rajsitaula"

SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"
NEPALI = "'Noto Sans Devanagari','Kohinoor Devanagari','Nirmala UI',Mangal,sans-serif"

CRIMSON = "#dc143c"

THEMES = {
    # Night over the Himalaya
    "dark": dict(
        sky=("#070a1a", "#141b3d", "#3a2350"),
        ink="#f5f1e8", soft="#b9bdd6", muted="#7d83a6",
        ridge=("#2b2d5c", "#1b1e45", "#0d1029"), snow="#dfe6ff",
        orb="#f4ecd0", star="#ffffff",
        panel="#0f1330", edge="#2c3260",
        key="#1a1f45", keyside="#090c22", accent="#ff4d6d", gold="#f6c453",
    ),
    # Dawn on rice paper
    "light": dict(
        sky=("#fdf6ec", "#fbe3d3", "#f4c9c4"),
        ink="#1b1a33", soft="#494866", muted="#77748f",
        ridge=("#b9b3d6", "#8a86b8", "#4b4a80"), snow="#ffffff",
        orb="#ff9d5c", star="#c98a8a",
        panel="#fffaf2", edge="#e4d6c6",
        key="#ffffff", keyside="#d6c6b4", accent="#c8102e", gold="#b7791f",
    ),
}


# ------------------------------------------------------------------ data

def load_data() -> dict:
    data = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    token = os.environ.get("METRICS_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        return data
    query = """query {
      user(login: "%s") { contributionsCollection { contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } } } } }
      akshar: repository(owner: "%s", name: "akshar") { stargazerCount }
      glass: repository(owner: "%s", name: "glassdrift-oss") { stargazerCount }
    }""" % (USER, USER, USER)
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query}).encode(),
        headers={"Authorization": f"Bearer {token}", "User-Agent": "profile-art"},
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            body = json.load(response)["data"]
        calendar = body["user"]["contributionsCollection"]["contributionCalendar"]
        live = {
            "total": calendar["totalContributions"],
            "weeks": [
                {
                    "date": week["contributionDays"][0]["date"],
                    "count": sum(d["contributionCount"] for d in week["contributionDays"]),
                }
                for week in calendar["weeks"]
            ],
            "stars": {
                "akshar": body["akshar"]["stargazerCount"],
                "glassdrift-oss": body["glass"]["stargazerCount"],
            },
        }
    except Exception as error:  # keep the last good picture
        print(f"live data unavailable ({error}); using snapshot")
        return data
    # The default Actions token can see less than a personal one; don't shrink.
    if not os.environ.get("METRICS_TOKEN") and live["total"] < data["total"] * 0.5:
        live["total"], live["weeks"] = data["total"], data["weeks"]
    return live


# ------------------------------------------------------------------ helpers

def text(x, y, content, size, fill, family=SANS, weight=400, anchor="start", extra=""):
    return (
        f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" '
        f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" {extra}>'
        f"{escape(content)}</text>"
    )


def svg(width, height, label, body, style=""):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" role="img" aria-label="{escape(label)}">'
        f"<style>{style}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>"
        f"{body}</svg>\n"
    )


def ridge(seed, base, amp, width, bottom, step=60):
    """A jagged skyline; returns (path, points)."""
    rng = random.Random(seed)
    points = []
    x = 0
    up = True
    while x < width:
        points.append((x, base - (rng.uniform(.55, 1) if up else rng.uniform(0, .35)) * amp))
        x += rng.uniform(step * .6, step * 1.4)
        up = not up
    points.append((width, base - amp * .3))
    path = f"M0 {bottom} " + " ".join(f"L{px:.0f} {py:.0f}" for px, py in points) + f" L{width} {bottom} Z"
    return path, points


def stars(theme, count, width, height, seed):
    rng = random.Random(seed)
    return "".join(
        f'<circle class="tw" style="animation-delay:{rng.uniform(0, 5):.1f}s" '
        f'cx="{rng.uniform(0, width):.0f}" cy="{rng.uniform(0, height):.0f}" '
        f'r="{rng.uniform(.6, 1.8):.1f}" fill="{theme["star"]}"/>'
        for _ in range(count)
    )


# ------------------------------------------------------------------ hero

PHRASES = [
    ("namaste", "नमस्ते"),
    ("mero desh nepal", "मेरो देश नेपाल"),
    ("hamro akshar", "हाम्रो अक्षर"),
]


def typing_loop(theme, x, y):
    slot = 4.0
    cycle = slot * len(PHRASES)
    css, body = [], []
    pct = lambda seconds: f"{seconds / cycle * 100:.2f}%"

    def window(name, start, end, prop):
        before = f"0%,{pct(max(start - .01, 0))}{{{prop}:0}}" if start else ""
        css.append(
            f"@keyframes {name}{{{before}{pct(start)},{pct(end)}{{{prop}:1}}"
            f"{pct(end + .01)},100%{{{prop}:0}}}}.{name}{{animation:{name} {cycle}s linear infinite}}"
        )

    for p, (latin, nepali) in enumerate(PHRASES):
        t0 = p * slot
        resting = 1 if p == 0 else 0  # what shows when animation is off
        spans = []
        for i, char in enumerate(latin):
            name = f"c{p}_{i}"
            window(name, t0 + .2 + i * .11, t0 + slot - .25, "fill-opacity")
            spans.append(f'<tspan class="{name}" fill-opacity="{resting}">{escape(char)}</tspan>')
        body.append(
            f'<text x="{x}" y="{y}" font-family="{MONO}" font-size="30" fill="{theme["soft"]}" '
            f'xml:space="preserve">{"".join(spans)}</text>'
        )
        name = f"d{p}"
        window(name, t0 + .4 + len(latin) * .11, t0 + slot - .25, "opacity")
        body.append(
            f'<g class="{name}" opacity="{resting}">'
            + text(x, y + 66, nepali, 50, theme["gold"], NEPALI, 700)
            + "</g>"
        )
    return "".join(css), "".join(body)


def hero(theme, data):
    w, h = 1200, 520
    css, typed = typing_loop(theme, 70, 276)
    css += (
        ".tw{animation:tw 5s ease-in-out infinite}@keyframes tw{50%{opacity:.15}}"
        ".orb{animation:float 9s ease-in-out infinite}@keyframes float{50%{transform:translateY(-10px)}}"
    )
    far, _ = ridge(7, 450, 190, w, h, 90)
    mid, mid_pts = ridge(21, 480, 140, w, h, 80)
    near, _ = ridge(4, 520, 95, w, h, 55)

    # snow caps on the middle ridge
    caps = []
    for i in range(1, len(mid_pts) - 1):
        (ax, ay), (px, py), (bx, by) = mid_pts[i - 1], mid_pts[i], mid_pts[i + 1]
        if py < ay and py < by:
            lx, ly = px + (ax - px) * .28, py + (ay - py) * .28
            rx, ry = px + (bx - px) * .28, py + (by - py) * .28
            caps.append(
                f'<path d="M{lx:.0f} {ly:.0f} L{px:.0f} {py:.0f} L{rx:.0f} {ry:.0f} '
                f'L{(px + rx) / 2:.0f} {ry - 7:.0f} L{px:.0f} {max(ly, ry):.0f} '
                f'L{(px + lx) / 2:.0f} {ly - 7:.0f} Z" fill="{theme["snow"]}" opacity=".85"/>'
            )

    sky = theme["sky"]
    body = f"""
<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="{sky[0]}"/><stop offset=".62" stop-color="{sky[1]}"/><stop offset="1" stop-color="{sky[2]}"/>
</linearGradient><clipPath id="frame"><rect width="{w}" height="{h}" rx="28"/></clipPath></defs>
<g clip-path="url(#frame)">
<rect width="{w}" height="{h}" fill="url(#sky)"/>
{stars(theme, 70, w, 300, 3)}
<g class="orb"><circle cx="985" cy="145" r="92" fill="{theme["orb"]}" opacity=".12"/>
<circle cx="985" cy="145" r="58" fill="{theme["orb"]}"/>
{text(985, 166, "अ", 62, CRIMSON, NEPALI, 700, "middle")}</g>
<path d="{far}" fill="{theme["ridge"][0]}" opacity=".75"/>
<path d="{mid}" fill="{theme["ridge"][1]}"/>{"".join(caps)}
<path d="{near}" fill="{theme["ridge"][2]}"/>
{text(70, 78, "RAJ SITAULA  ·  NEPAL  UTC+05:45", 19, theme["accent"], MONO, 700, extra='letter-spacing="4"')}
{text(66, 158, "Building without", 68, theme["ink"], weight=800, extra='letter-spacing="-2"')}
{text(66, 226, "permission.", 68, theme["accent"], weight=800, extra='letter-spacing="-2"')}
{typed}
</g>"""
    return svg(w, h, "Raj Sitaula, Nepal. Building without permission.", body, css)


# ------------------------------------------------------------------ project banners

def pill(theme, x, y, label):
    width = len(label) * 11 + 34
    return (
        f'<rect x="{x}" y="{y}" width="{width}" height="38" rx="19" fill="{theme["key"]}" stroke="{theme["edge"]}"/>'
        + text(x + width / 2, y + 25, label, 17, theme["ink"], MONO, 600, "middle"),
        width,
    )


def banner(theme, index, title, subtitle, line, tags, stars_count, mark, mark_family, hue):
    w, h = 1200, 250
    body = [
        f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="24" fill="{theme["panel"]}" stroke="{theme["edge"]}" stroke-width="2"/>',
        f'<rect x="34" y="34" width="182" height="182" rx="38" fill="{hue}"/>',
        f'<rect x="34" y="34" width="182" height="91" rx="38" fill="#fff" opacity=".12"/>',
        text(125, 162, mark, 100, "#ffffff", mark_family, 800, "middle"),
        text(254, 66, index, 17, theme["accent"], MONO, 700, extra='letter-spacing="3"'),
        text(252, 118, title, 48, theme["ink"], weight=800, extra='letter-spacing="-1"'),
        text(254, 156, line, 22, theme["soft"]),
    ]
    x = 254
    for tag in tags:
        part, width = pill(theme, x, 178, tag)
        body.append(part)
        x += width + 12
    body.append(text(1160, 72, f"★ {stars_count}", 34, theme["gold"], MONO, 700, "end"))
    body.append(text(1160, 112, subtitle, 30, theme["muted"], NEPALI, 600, "end"))
    return svg(w, h, f"{title}. {line}", "".join(body))


# ------------------------------------------------------------------ project cards

CARDS = [
    # slug, title, kind, two lines of description, made with, accent, link
    ("plagcheckr", "PlagCheckr", "SAAS · NEPAL", "AI-content and plagiarism detection", "built for Nepal.", "Next.js · NestJS · PostgreSQL", "#7c3aed", "https://plagcheckr.com"),
    ("edupost", "EduPostNepal", "COMMUNITY", "A hub for schools and colleges:", "directory, news, events, literature.", "SvelteKit · Prisma", "#0891b2", "https://edupostnepal.com"),
    ("mehek", "Indian Mehek", "RESTAURANT · BRISBANE", "Menu, takeaway, table reservations", "and an admin to run it all.", "SvelteKit · MySQL", "#ea580c", ""),
    ("nfc", "NFC Stuttgart", "FOOTBALL CLUB", "Club website with its own CMS", "and tournament management.", "PHP · MariaDB", "#16a34a", ""),
    ("listmyslop", "ListMySlop", "DIRECTORY", "A free showcase for AI-built", "websites, apps and tools.", "Next.js · Supabase", "#db2777", "https://list-my-slop.vercel.app"),
    ("acaxia", "Acaxia Studios", "STUDIO SITE", "Hand-coded site and CMS for a", "studio and its games.", "Node.js · Fastify · SQLite", "#4f46e5", "https://acaxiastudios.com"),
    ("convox", "ConvoX", "SUPPORT CHAT", "One support backend and chat widget", "serving many websites.", "Go · SvelteKit", "#0d9488", ""),
    ("fitness", "FitnessTracker", "ANDROID", "Offline workout tracker: sets, reps,", "progress. No account needed.", "Kotlin", "#dc143c", ""),
]


def card(theme, title, kind, first, second, made, hue):
    w, h = 590, 250
    body = (
        f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="22" fill="{theme["panel"]}" stroke="{theme["edge"]}" stroke-width="2"/>'
        f'<path d="M{w - 230} {h - 2} L{w - 150} {h - 80} L{w - 115} {h - 48} L{w - 62} {h - 104} L{w - 2} {h - 40} V{h - 22} Q{w - 2} {h - 2} {w - 22} {h - 2} Z" fill="{hue}" opacity=".16"/>'
        f'<rect x="30" y="30" width="44" height="6" rx="3" fill="{hue}"/>'
        + text(30, 66, kind, 16, theme["muted"], MONO, 700, extra='letter-spacing="2"')
        + text(28, 112, title, 38, theme["ink"], weight=800)
        + text(30, 150, first, 22, theme["soft"])
        + text(30, 180, second, 22, theme["soft"])
        + text(30, 222, made, 18, theme["ink"], MONO, 600)
    )
    return svg(w, h, f"{title}. {first} {second}", body)


# ------------------------------------------------------------------ contribution range

def contribution_range(theme, data):
    w, h = 1200, 400
    weeks = data["weeks"]
    peak = max((wk["count"] for wk in weeks), default=0) or 1
    left, right, base, tall = 40, 1160, 338, 200
    step = (right - left) / max(len(weeks) - 1, 1)

    summits = []
    for i, wk in enumerate(weeks):
        x = left + i * step
        height = math.sqrt(wk["count"] / peak) * tall
        summits.append((x, base - height - 4, wk))

    outline = [f"M{left} {base}"]
    for i, (x, y, _) in enumerate(summits):
        outline.append(f"L{x:.1f} {y:.1f}")
        if i + 1 < len(summits):
            nx, ny, _ = summits[i + 1]
            outline.append(f"L{x + step / 2:.1f} {min(base - 2, max(y, ny) + 8):.1f}")
    outline.append(f"L{right} {base} Z")

    months, last, last_x = [], None, -100
    for i, wk in enumerate(weeks):
        month = dt.date.fromisoformat(wk["date"]).strftime("%b")
        x = left + i * step
        if month != last and x - last_x > 60:
            months.append(text(f"{x:.0f}", base + 30, month, 16, theme["muted"], MONO, anchor="middle"))
            last_x = x
        last = month

    top_x, top_y, top = min(summits, key=lambda s: s[1])
    top_day = dt.date.fromisoformat(top["date"]).strftime("%d %b")
    side = -1 if top_x > w / 2 else 1
    anchor = "end" if side < 0 else "start"

    # prayer flags strung from the highest summit
    colours = ["#2563eb", "#f8fafc", "#dc143c", "#16a34a", "#facc15"]
    pole_y = top_y - 34
    end_x = top_x + side * 330
    end_y = pole_y + 66
    flags = [
        f'<path d="M{top_x:.0f} {pole_y:.0f} Q{(top_x + end_x) / 2:.0f} {end_y + 26:.0f} {end_x:.0f} {end_y:.0f}" '
        f'fill="none" stroke="{theme["muted"]}" stroke-width="1.5"/>',
        f'<path d="M{top_x:.0f} {top_y:.0f} V{pole_y:.0f}" stroke="{theme["ink"]}" stroke-width="3"/>',
    ]
    for n in range(1, 11):
        t = n / 11
        fx = (1 - t) ** 2 * top_x + 2 * (1 - t) * t * (top_x + end_x) / 2 + t * t * end_x
        fy = (1 - t) ** 2 * pole_y + 2 * (1 - t) * t * (end_y + 26) + t * t * end_y
        flags.append(
            f'<path class="fl" style="animation-delay:{n * .17:.2f}s;transform-origin:{fx:.0f}px {fy:.0f}px" '
            f'd="M{fx - 10:.0f} {fy:.0f} h20 v24 l-10 -5 l-10 5 Z" fill="{colours[(n - 1) % 5]}" '
            f'stroke="{theme["edge"]}" stroke-width=".7"/>'
        )

    body = f"""
<defs><linearGradient id="m" x1="0" y1="{base - tall}" x2="0" y2="{base}" gradientUnits="userSpaceOnUse">
<stop offset="0" stop-color="{theme["snow"]}"/><stop offset=".45" stop-color="{theme["muted"]}"/>
<stop offset="1" stop-color="{theme["ridge"][0]}"/></linearGradient></defs>
<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="24" fill="{theme["panel"]}" stroke="{theme["edge"]}" stroke-width="2"/>
{text(40, 56, "THE YEAR, AS A MOUNTAIN RANGE", 18, theme["accent"], MONO, 700, extra='letter-spacing="3"')}
{text(40, 96, f"{data['total']:,} contributions · one peak per week", 27, theme["ink"], weight=700)}
<path d="{" ".join(outline)}" fill="url(#m)" stroke="{theme["soft"]}" stroke-width="1.8" stroke-linejoin="round"/>
{"".join(flags)}
{text(f"{top_x + side * 14:.0f}", f"{pole_y - 12:.0f}", f"summit: {top['count']} in week of {top_day}", 17, theme["gold"], MONO, 700, anchor)}
{"".join(months)}"""
    css = ".fl{animation:fl 2.6s ease-in-out infinite}@keyframes fl{50%{transform:skewX(12deg)}}"
    return svg(w, h, f"{data['total']} GitHub contributions in the last year", body, css)


# ------------------------------------------------------------------ keyboard stack

ROWS = [
    ["Rust", "Go", "Kotlin", "TypeScript", "JavaScript", "Python", "PHP"],
    ["Svelte", "React", "Next.js", "Tailwind", "Vite", "Node.js"],
    ["Win32", "Android", "Tauri", "Prisma", "Supabase", "Docker", "Linux"],
]


def keyboard(theme):
    w, h = 1200, 420
    gap = 14
    body = [
        f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="24" fill="{theme["panel"]}" stroke="{theme["edge"]}" stroke-width="2"/>'
    ]
    order = 0

    def key(x, y, width, label, fill, colour, size=21):
        nonlocal order
        order += 1
        return (
            f'<rect x="{x:.1f}" y="{y + 8}" width="{width:.1f}" height="70" rx="14" fill="{theme["keyside"]}"/>'
            f'<g class="k" style="animation-delay:{(order * .37) % 7:.2f}s">'
            f'<rect x="{x:.1f}" y="{y}" width="{width:.1f}" height="70" rx="14" fill="{fill}" stroke="{theme["edge"]}"/>'
            + text(f"{x + width / 2:.1f}", y + 43, label, size, colour, MONO, 700, "middle")
            + "</g>"
        )

    for r, row in enumerate(ROWS):
        inset = 30 + r * 22
        width = (w - inset * 2 - gap * (len(row) - 1)) / len(row)
        for i, label in enumerate(row):
            body.append(key(inset + i * (width + gap), 30 + r * 92, width, label, theme["key"], theme["ink"]))
    y = 30 + 3 * 92
    body.append(key(96, y, 150, "ने / EN", theme["key"], theme["gold"]))
    body.append(key(260, y, 680, "ship it", theme["key"], theme["muted"]))
    body.append(key(954, y, 150, "enter ↵", CRIMSON, "#ffffff"))
    css = ".k{animation:k 7s ease-in-out infinite}@keyframes k{0%,6%,100%{transform:translateY(0)}3%{transform:translateY(7px)}}"
    return svg(w, h, "Tech stack: " + ", ".join(sum(ROWS, [])), "".join(body), css)


# ------------------------------------------------------------------ main

def main():
    ASSETS.mkdir(exist_ok=True)
    data = load_data()
    SNAPSHOT.write_text(json.dumps(data, separators=(",", ":")) + "\n", encoding="utf-8")
    for mode, theme in THEMES.items():
        files = {
            "hero": hero(theme, data),
            "akshar": banner(
                theme, "01  ·  ANDROID  ·  OPEN SOURCE", "Akshar", "अक्षर",
                "A free, private, offline-first Nepali keyboard. No ads, no accounts.",
                ["Kotlin", "Apache-2.0", "Android 8+"], data["stars"]["akshar"], "अ", NEPALI, CRIMSON,
            ),
            "glass": banner(
                theme, "02  ·  WINDOWS 10 & 11  ·  OPEN SOURCE", "GlassDrift", "115 widgets",
                "A liquid-glass dock and keyboard launcher, in one native program.",
                ["Rust", "Win32", "No telemetry"], data["stars"]["glassdrift-oss"], "G", SANS, "#2563eb",
            ),
            "range": contribution_range(theme, data),
            "keys": keyboard(theme),
        }
        for slug, title, kind, first, second, made, hue, _link in CARDS:
            files[f"card-{slug}"] = card(theme, title, kind, first, second, made, hue)
        for name, content in files.items():
            (ASSETS / f"{name}-{mode}.svg").write_text(content, encoding="utf-8")
    print(f"wrote {len(files) * 2} files to {ASSETS}")


if __name__ == "__main__":
    main()
