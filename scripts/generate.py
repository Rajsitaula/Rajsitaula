#!/usr/bin/env python3
"""
Draws the whole profile README: every SVG, dark and light, in a Material 3
Expressive style with Poppins embedded, plus README.md itself.

Live numbers come from the GitHub GraphQL API when METRICS_TOKEN or
GITHUB_TOKEN is set, otherwise from data/snapshot.json. Standard library only.
"""

from __future__ import annotations

import datetime as dt
import json
import math
import os
import random
import re
import urllib.request
from html import escape, unescape
from pathlib import Path

from fonts import face

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
SNAPSHOT = ROOT / "data" / "snapshot.json"
USER = "Rajsitaula"

# Material 3 colour roles from a crimson seed: night and dawn.
THEMES = {
    "dark": dict(
        surface="#191120", high="#2a1f33", on="#f3e9f4", variant="#cfc0d4", outline="#4c3d57",
        primary="#ffb2bc", on_primary="#660023", pc="#8f1237", on_pc="#ffd9dd",
        secondary="#c9bfff", sc="#433a7a", on_sc="#e6deff",
        tertiary="#ffc46b", tc="#614000", on_tc="#ffddaf",
        sky=("#0d0918", "#241640", "#5a2348"), ridge=("#3d2f66", "#2a1f4c", "#150f2b"), glass=.10, rim=.38,
    ),
    "light": dict(
        surface="#fff4f3", high="#fbe4e6", on="#231820", variant="#584550", outline="#dcc3c9",
        primary="#b4123f", on_primary="#ffffff", pc="#ffd9dd", on_pc="#40000f",
        secondary="#5b51a3", sc="#e6deff", on_sc="#180b5c",
        tertiary="#815600", tc="#ffddaf", on_tc="#291800",
        sky=("#fff4ec", "#ffdccc", "#ffc2cb"), ridge=("#c8bdec", "#9a8ccc", "#574a94"), glass=.46, rim=.9,
    ),
}

SPRING = "cubic-bezier(.34,1.56,.64,1)"
GAP = 8  # clear margin built into buttons and cards, since GitHub strips CSS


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


# ------------------------------------------------------------------ drawing kit

def text(x, y, content, size, fill, weight=400, anchor="start", extra=""):
    return (
        f'<text x="{x:g}" y="{y:g}" font-size="{size}" font-weight="{weight}" fill="{fill}" '
        f'text-anchor="{anchor}" {extra}>{escape(content)}</text>'
    )


def rect(x, y, w, h, r, fill, extra=""):
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{r:g}" fill="{fill}" {extra}/>'


def svg(w, h, label, body, css=""):
    used = {}
    for attrs, content in re.findall(r"<(?:text|tspan)([^>]*)>([^<]*)", body):
        found = re.search(r'font-weight="(\d+)"', attrs)
        used.setdefault(int(found.group(1)) if found else 400, set()).update(unescape(content))
    faces = "".join(face(weight, chars | {" "}) for weight, chars in sorted(used.items()))
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-label="{escape(label)}">'
        f"<style>{faces}text{{font-family:P,Poppins,sans-serif}}{css}"
        f"@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>{body}</svg>\n"
    )


def blob(cx, cy, r, lobes, depth, fill, extra=""):
    """Material 3 Expressive 'cookie' shape."""
    points = []
    for i in range(lobes * 12):
        a = math.tau * i / (lobes * 12)
        radius = r * (1 + depth * math.cos(lobes * a))
        points.append(f"{cx + radius * math.cos(a):.1f} {cy + radius * math.sin(a):.1f}")
    return f'<path d="M{" L".join(points)}Z" fill="{fill}" {extra}/>'


def spin(cx, cy, seconds):
    return f'style="transform-origin:{cx}px {cy}px;animation:spin {seconds}s linear infinite"'


SPIN = "@keyframes spin{to{transform:rotate(360deg)}}"


def glass(t, x, y, w, h, uid):
    """A liquid-glass pill: tinted body, top sheen, bright rim."""
    return (
        rect(x, y, w, h, h / 2, "#fff", f'fill-opacity="{t["glass"]}"')
        + rect(x + 10, y + 4, w - 20, h * .42, h * .21, f"url(#sheen{uid})")
        + rect(x + .75, y + .75, w - 1.5, h - 1.5, h / 2, "none", f'stroke="url(#rim{uid})" stroke-width="1.5"')
    )


def glass_defs(t, uid):
    return (
        f'<linearGradient id="sheen{uid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="{t["rim"]}"/>'
        f'<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
        f'<linearGradient id="rim{uid}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="{t["rim"]}"/>'
        f'<stop offset=".5" stop-color="{t["outline"]}" stop-opacity=".7"/><stop offset="1" stop-color="#fff" stop-opacity="{t["rim"]}"/></linearGradient>'
    )


# ------------------------------------------------------------------ hero

PHRASES = [("namaste", "नमस्ते"), ("mero desh nepal", "मेरो देश नेपाल"), ("hamro akshar", "हाम्रो अक्षर")]


def typing_loop(t, x, y):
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
        resting = 1 if p == 0 else 0
        spans = []
        for i, char in enumerate(latin):
            name = f"c{p}_{i}"
            window(name, t0 + .2 + i * .11, t0 + slot - .25, "fill-opacity")
            spans.append(f'<tspan class="{name}" fill-opacity="{resting}">{escape(char)}</tspan>')
        body.append(
            f'<text x="{x}" y="{y}" font-size="30" font-weight="400" fill="{t["variant"]}" '
            f'xml:space="preserve">{"".join(spans)}</text>'
        )
        name = f"d{p}"
        window(name, t0 + .4 + len(latin) * .11, t0 + slot - .25, "opacity")
        body.append(f'<g class="{name}" opacity="{resting}">{text(x, y + 66, nepali, 48, t["tertiary"], 600)}</g>')
    return "".join(css), "".join(body)


def ridge(seed, base, amp, width, bottom, step):
    rng = random.Random(seed)
    points, x, up = [], 0, True
    while x < width:
        points.append((x, base - (rng.uniform(.6, 1) if up else rng.uniform(0, .3)) * amp))
        x += rng.uniform(step * .7, step * 1.3)
        up = not up
    points.append((width, base - amp * .3))
    d = f"M0 {bottom} L0 {points[0][1]:.0f}"
    for (ax, ay), (bx, by) in zip(points, points[1:]):  # soft, rounded crests
        d += f" Q{ax:.0f} {ay:.0f} {(ax + bx) / 2:.0f} {(ay + by) / 2:.0f}"
    return d + f" L{width} {points[-1][1]:.0f} L{width} {bottom} Z"


def hero(t, data):
    w, h = 1200, 540
    css, typed = typing_loop(t, 72, 302)
    css += SPIN + (
        ".tw{animation:tw 5s ease-in-out infinite}@keyframes tw{50%{opacity:.15}}"
        ".l1{animation:bob 11s ease-in-out infinite}.l2{animation:bob 8s ease-in-out -3s infinite}"
        "@keyframes bob{50%{transform:translateY(9px)}}"
    )
    rng = random.Random(3)
    stars = "".join(
        f'<circle class="tw" style="animation-delay:{rng.uniform(0, 5):.1f}s" cx="{rng.uniform(0, w):.0f}" '
        f'cy="{rng.uniform(0, 300):.0f}" r="{rng.uniform(.8, 2):.1f}" fill="{t["secondary"]}"/>'
        for _ in range(55)
    )
    sky = t["sky"]
    body = f"""<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="{sky[0]}"/><stop offset=".62" stop-color="{sky[1]}"/><stop offset="1" stop-color="{sky[2]}"/>
</linearGradient><clipPath id="frame">{rect(0, 0, w, h, 48, "#000")}</clipPath>{glass_defs(t, "h")}</defs>
<g clip-path="url(#frame)">{rect(0, 0, w, h, 0, "url(#sky)")}{stars}
{blob(975, 175, 124, 12, .07, t["pc"], 'opacity=".55" ' + spin(975, 175, 40))}
{blob(975, 175, 90, 8, .09, t["primary"], spin(975, 175, 26))}
{text(975, 203, "अ", 82, t["on_primary"], 800, "middle")}
<path class="l1" d="{ridge(7, 478, 170, w, h + 20, 110)}" fill="{t["ridge"][0]}"/>
<path class="l2" d="{ridge(21, 505, 125, w, h + 20, 95)}" fill="{t["ridge"][1]}"/>
<path d="{ridge(4, 540, 85, w, h, 70)}" fill="{t["ridge"][2]}"/>
{glass(t, 68, 48, 420, 48, "h")}
{text(278, 79, "RAJ SITAULA  ·  NEPAL  UTC+05:45", 18, t["on"], 600, "middle")}
{text(68, 178, "Building without", 68, t["on"], 800)}
{text(68, 250, "permission.", 68, t["primary"], 800)}
{typed}</g>"""
    return svg(w, h, "Raj Sitaula, Nepal. Building without permission.", body, css)


# ------------------------------------------------------------------ about, headings, buttons

ABOUT = [
    ("pc", "on_pc", "Now", ["Growing Akshar and", "GlassDrift, both", "open source."]),
    ("sc", "on_sc", "Range", ["Web and SaaS, Android", "apps, native Windows", "software, games."]),
    ("tc", "on_tc", "I care about", ["Privacy, offline-first", "tools, no ads and", "no tracking."]),
]


def about(t, data):
    w, h = 1200, 520
    body = [rect(0, 0, w, h, 48, t["surface"])]
    body.append(text(56, 92, "नमस्ते, I'm Raj", 52, t["on"], 800))
    for i, line in enumerate([
        "A developer in Nepal, studying Computer Science at University of the People.",
        "I like taking something people here use every day and building it properly:",
        "typing in Nepali, checking a thesis, finding a school, keeping a gym log.",
    ]):
        body.append(text(58, 146 + i * 38, line, 24, t["variant"]))
    body.append(blob(1100, 82, 52, 9, .1, t["pc"], spin(1100, 82, 24)))
    body.append(blob(1100, 82, 26, 4, .16, t["primary"], spin(1100, 82, 12)))
    for i, (bg, fg, title, lines) in enumerate(ABOUT):
        x = 40 + i * 378
        part = rect(x, 262, 364, 218, 44, t[bg])
        part += text(x + 34, 320, title, 28, t[fg], 800)
        part += "".join(text(x + 34, 366 + n * 34, s, 21, t[fg]) for n, s in enumerate(lines))
        body.append(f'<g class="in" style="animation-delay:{i * .6}s">{part}</g>')
    css = SPIN + ".in{animation:lift 6s ease-in-out infinite}@keyframes lift{0%,30%,100%{transform:translateY(0)}12%{transform:translateY(-10px)}}"
    return svg(w, h, "About Raj: a developer in Nepal, studying Computer Science at University of the People.", "".join(body), css)


def heading(t, title, shape):
    w, h = 1200, 100
    lobes, depth = shape
    size = 38
    half = len(title) * size * .31
    body = (
        blob(w / 2 - half - 50, 50, 26, lobes, depth, t["primary"], spin(w / 2 - half - 50, 50, 14))
        + text(w / 2, 64, title, size, t["primary"], 800, "middle")
        + blob(w / 2 + half + 50, 50, 26, lobes, depth, t["primary"], spin(w / 2 + half + 50, 50, 14))
    )
    return svg(w, h, title, body, SPIN)


def button(t, label, filled):
    w, h = int(len(label) * 8.8 + 36), 48
    bg, fg = (t["primary"], t["on_primary"]) if filled else (t["sc"], t["on_sc"])
    body = rect(GAP, GAP, w, h, h / 2, bg) + text(GAP + w / 2, GAP + 30, label, 15, fg, 600, "middle")
    return svg(w + 2 * GAP, h + 2 * GAP, label, body), w + 2 * GAP


# ------------------------------------------------------------------ flagship banners

def banner(t, kicker, title, corner, line, tags, stars, mark, shape):
    w, h = 1200, 260
    body = [rect(0, 0, w, h, 48, t["surface"])]
    body.append(blob(128, 130, 88, shape[0], shape[1], t["primary"], spin(128, 130, 30)))
    body.append(text(128, 165, mark, 92, t["on_primary"], 800, "middle"))
    body.append(text(254, 66, kicker, 17, t["primary"], 600))
    body.append(text(252, 120, title, 50, t["on"], 800))
    body.append(text(254, 160, line, 22, t["variant"]))
    x = 254
    for tag in tags:
        width = len(tag) * 11 + 38
        body.append(rect(x, 184, width, 42, 21, t["sc"]) + text(x + width / 2, 212, tag, 17, t["on_sc"], 600, "middle"))
        x += width + 12
    body.append(rect(1040, 34, 128, 56, 28, t["tc"]) + text(1104, 72, f"★ {stars}", 28, t["on_tc"], 800, "middle"))
    body.append(text(1168, 128, corner, 26, t["variant"], 600, "end"))
    return svg(w, h, f"{title}. {line}", "".join(body), SPIN)


# ------------------------------------------------------------------ project cards

CARDS = [
    # slug, title, kind, two lines, made with, tonal role, shape, link
    ("plagcheckr", "PlagCheckr", "SaaS · Nepal", "AI-content and plagiarism", "detection built for Nepal.", "Next.js · NestJS · PostgreSQL", "pc", (8, .09), "https://plagcheckr.com"),
    ("edupost", "EduPostNepal", "Community", "Schools and colleges: directory,", "news, events, literature.", "SvelteKit · Prisma", "sc", (4, .15), "https://edupostnepal.com"),
    ("mehek", "Indian Mehek", "Restaurant · Brisbane", "Menu, takeaway, reservations", "and an admin to run it all.", "SvelteKit · MySQL", "tc", (12, .07), ""),
    ("nfc", "NFC Stuttgart", "Football club", "Club website with its own CMS", "and tournament management.", "PHP · MariaDB", "sc", (5, .12), ""),
    ("listmyslop", "ListMySlop", "Directory", "A free showcase for AI-built", "websites, apps and tools.", "Next.js · Supabase", "tc", (6, .13), "https://list-my-slop.vercel.app"),
    ("acaxia", "Acaxia Studios", "Studio site", "Hand-coded site and CMS for", "a studio and its games.", "Node.js · Fastify · SQLite", "pc", (10, .08), "https://acaxiastudios.com"),
    ("convox", "ConvoX", "Support chat", "One support backend and chat", "widget for many websites.", "Go · SvelteKit", "pc", (7, .1), ""),
    ("fitness", "FitnessTracker", "Android", "Offline workout tracker.", "No account needed.", "Kotlin", "sc", (9, .09), ""),
]


def card(t, index, title, kind, first, second, made, role, shape):
    w, h = 590, 290
    bg, fg = t[role], t["on_" + role]
    delay = index * .55
    chip = len(kind) * 9 + 36
    stack = len(made) * 9.3 + 36
    body = f"""<clipPath id="c">{rect(0, 0, w, h, 48, "#000")}</clipPath><g clip-path="url(#c)">
{rect(0, 0, w, h, 48, bg)}
<g class="pulse" style="animation-delay:-{delay}s">{blob(500, 88, 56, shape[0], shape[1], fg, 'opacity=".9" ' + spin(500, 88, 16 + index % 3 * 4))}</g>
{text(500, 104, title[0], 44, bg, 800, "middle")}
{rect(32, 30, chip, 36, 18, fg, 'fill-opacity=".14"')}{text(32 + chip / 2, 54, kind, 15, fg, 600, "middle")}
{text(32, 128, title, 38, fg, 800)}
{text(34, 168, first, 21, fg)}{text(34, 198, second, 21, fg)}
{rect(32, 224, stack, 40, 20, fg)}{text(32 + stack / 2, 250, made, 15, bg, 600, "middle")}
<g transform="skewX(-18)"><rect class="shine" style="animation-delay:{delay}s" x="-160" y="0" width="90" height="{h}" fill="#fff" opacity=".13"/></g></g>"""
    css = SPIN + (
        f".pulse{{transform-origin:500px 88px;animation:pulse 4s {SPRING} infinite}}@keyframes pulse{{0%,60%,100%{{transform:scale(1)}}75%{{transform:scale(1.18)}}}}"
        ".shine{animation:shine 6s ease-in-out infinite}@keyframes shine{0%,55%{transform:translateX(0)}90%,100%{transform:translateX(900px)}}"
    )
    pad = GAP + 2
    return svg(w + 2 * pad, h + 2 * pad, f"{title}. {first} {second}", f'<g transform="translate({pad} {pad})">{body}</g>', css)


# ------------------------------------------------------------------ mountain range

def months_of(data):
    totals = {}
    for week in data["weeks"]:
        key = week["date"][:7]
        totals[key] = totals.get(key, 0) + week["count"]
    return [(dt.date.fromisoformat(k + "-01").strftime("%b"), v) for k, v in sorted(totals.items())[-12:]]


def mountain(cx, top, base, half):
    r = 14
    return (
        f"M{cx - half:.0f} {base} C{cx - half * .55:.0f} {base - (base - top) * .25:.0f} {cx - half * .32:.0f} {top + r * 2:.0f} {cx - r:.0f} {top + r * .6:.0f} "
        f"Q{cx:.0f} {top - r * .5:.0f} {cx + r:.0f} {top + r * .6:.0f} "
        f"C{cx + half * .32:.0f} {top + r * 2:.0f} {cx + half * .55:.0f} {base - (base - top) * .25:.0f} {cx + half:.0f} {base}Z"
    )


def contribution_range(t, data):
    w, h = 1200, 600
    months = months_of(data)
    peak = max(c for _, c in months) or 1
    base, tall = 524, 270
    step = 1060 / max(len(months) - 1, 1)
    peaks = [(70 + i * step, base - 46 - (count / peak) ** .42 * tall if count else base - 46, name, count)
             for i, (name, count) in enumerate(months)]

    body = [
        f'<clipPath id="f">{rect(0, 0, w, h, 48, "#000")}</clipPath><g clip-path="url(#f)">',
        f'<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{t["sky"][0]}"/>'
        f'<stop offset="1" stop-color="{t["sky"][2]}"/></linearGradient></defs>',
        rect(0, 0, w, h, 0, "url(#sky)"),
        blob(1090, 90, 46, 8, .1, t["tertiary"], spin(1090, 90, 30)),
        text(48, 74, "My year as a mountain range", 34, t["on"], 800),
        text(50, 112, f"{data['total']:,} contributions · one summit per month", 21, t["variant"]),
        f'<path class="drift" d="{ridge(11, 500, 190, w + 80, h, 120)}" fill="{t["ridge"][0]}" opacity=".5"/>',
    ]
    # shorter mountains go in front so every summit stays visible
    order = sorted(range(len(peaks)), key=lambda i: peaks[i][1])
    body.append(f'<g class="rise" style="transform-origin:600px {base}px">')
    for i in order:
        x, y, name, count = peaks[i]
        fill = t["ridge"][1] if i % 2 else t["ridge"][2]
        if count == peak:
            fill = t["primary"]
        cap = (f"M{x - 24:.0f} {y + 30:.0f} L{x - 12:.0f} {y + 8:.0f} Q{x:.0f} {y - 7:.0f} {x + 12:.0f} {y + 8:.0f} "
               f"L{x + 24:.0f} {y + 30:.0f} L{x + 10:.0f} {y + 22:.0f} L{x:.0f} {y + 34:.0f} L{x - 11:.0f} {y + 22:.0f}Z")
        body.append(
            f'<g><path d="{mountain(x, y, base, 104)}" fill="{fill}"/><path d="{cap}" fill="#fff" opacity=".92"/></g>'
        )

    # a complete garland: tallest summit to the tallest one at least three months away
    a = order[0]
    b = next((i for i in order[1:] if abs(i - a) >= 3), order[-1])
    (x1, y1), (x2, y2) = sorted([peaks[a][:2], peaks[b][:2]])
    p1, p2 = (x1, y1 - 44), (x2, y2 - 44)
    ctrl = ((p1[0] + p2[0]) / 2, max(p1[1], p2[1]) + 30)
    for (px, py), (qx, qy) in zip((p1, p2), ((x1, y1), (x2, y2))):
        body.append(f'<path d="M{qx:.0f} {qy:.0f} V{py:.0f}" stroke="{t["on"]}" stroke-width="4" stroke-linecap="round"/>')
        body.append(f'<circle cx="{px:.0f}" cy="{py:.0f}" r="6" fill="{t["tertiary"]}"/>')
    body.append(f'<path d="M{p1[0]:.0f} {p1[1]:.0f} Q{ctrl[0]:.0f} {ctrl[1]:.0f} {p2[0]:.0f} {p2[1]:.0f}" fill="none" stroke="{t["on"]}" stroke-width="2"/>')
    colours = ["#3b82f6", "#a855f7", "#ef4444", "#22c55e", "#facc15"]
    flags = max(6, int((x2 - x1) / 36))
    for n in range(1, flags):
        u = n / flags
        fx, fy = ((1 - u) ** 2 * p1[k] + 2 * (1 - u) * u * ctrl[k] + u * u * p2[k] for k in (0, 1))
        body.append(
            f'<path class="flag" style="transform-origin:{fx:.0f}px {fy:.0f}px;animation-delay:-{n * .23:.2f}s" '
            f'd="M{fx - 12:.0f} {fy:.0f} h24 v24 q0 5 -5 4 l-7 -3 l-7 3 q-5 1 -5 -4Z" fill="{colours[(n - 1) % 5]}"/>'
        )
    body.append("</g>")
    body.append(rect(0, base - 2, w, h - base + 2, 0, t["surface"]))
    for x, y, name, count in peaks:
        body.append(text(x, base + 30, name, 18, t["on"], 600, "middle"))
        body.append(text(x, base + 56, f"{count:,}", 16, t["variant"], 400, "middle"))
    body.append("</g>")
    css = SPIN + (
        f".rise{{animation:rise 10s {SPRING} infinite backwards}}@keyframes rise{{0%{{transform:scaleY(.15)}}12%,92%{{transform:scaleY(1)}}100%{{transform:scaleY(.15)}}}}"
        ".flag{animation:wave 2.2s ease-in-out infinite}@keyframes wave{50%{transform:skewX(14deg) scaleY(.9)}}"
        ".drift{animation:drift 14s ease-in-out infinite}@keyframes drift{50%{transform:translateX(-70px)}}"
    )
    return svg(w, h, f"{data['total']} GitHub contributions in the last year, one mountain per month", "".join(body), css)


# ------------------------------------------------------------------ liquid-glass stack

STACK = [
    [("Rust", "#f97316"), ("Go", "#06b6d4"), ("Kotlin", "#a855f7"), ("TypeScript", "#3b82f6"), ("JavaScript", "#eab308")],
    [("Python", "#22c55e"), ("PHP", "#6366f1"), ("Svelte", "#ef4444"), ("React", "#22d3ee"), ("Next.js", "#94a3b8")],
    [("Tailwind", "#14b8a6"), ("Node.js", "#65a30d"), ("Win32", "#0ea5e9"), ("Android", "#4ade80"), ("Tauri", "#f59e0b")],
    [("Vite", "#d946ef"), ("Prisma", "#818cf8"), ("Supabase", "#10b981"), ("Docker", "#2563eb"), ("Linux", "#f43f5e")],
]
NAMES = [name for row in STACK for name, _ in row]


def stack(t, data):
    w, h = 1200, 440
    pw, ph, gx, gy = 204, 70, 20, 22
    left = (w - (5 * pw + 4 * gx)) / 2
    body = [f'<defs>{glass_defs(t, "k")}<filter id="soft" x="-60%" y="-120%" width="220%" height="340%"><feGaussianBlur stdDeviation="13"/></filter></defs>',
            rect(0, 0, w, h, 48, t["surface"])]
    for r, row in enumerate(STACK):
        for c, (label, accent) in enumerate(row):
            x, y = left + c * (pw + gx), 42 + r * (ph + gy)
            delay = (c + r) * .22
            body.append(
                f'<g class="k" style="animation-delay:{delay:.2f}s">'
                + rect(x + 14, y + 16, pw - 28, ph - 18, (ph - 18) / 2, accent, 'class="glow" opacity=".7" filter="url(#soft)" '
                       f'style="animation-delay:-{delay * 2:.2f}s"')
                + rect(x, y, pw, ph, ph / 2, t["surface"], 'fill-opacity=".45"')
                + rect(x, y, pw, ph, ph / 2, accent, 'fill-opacity=".34"')
                + glass(t, x, y, pw, ph, "k")
                + rect(x + .75, y + .75, pw - 1.5, ph - 1.5, ph / 2, "none", f'stroke="{accent}" stroke-opacity=".8" stroke-width="1.5"')
                + text(x + pw / 2, y + 43, label, 22, t["on"], 600, "middle")
                + "</g>"
            )
    css = (
        ".glow{animation:glow 4s ease-in-out infinite}@keyframes glow{50%{opacity:.25}}"
        f".k{{animation:hop 6s {SPRING} infinite}}@keyframes hop{{0%,12%,100%{{transform:translateY(0)}}6%{{transform:translateY(-9px)}}}}"
    )
    return svg(w, h, "Tech stack: " + ", ".join(NAMES), "".join(body), css)


# ------------------------------------------------------------------ README

BUTTONS = {
    "links": [("Akshar", "https://projectakshar.org", True), ("GlassDrift", "https://github.com/Rajsitaula/glassdrift-oss/releases/latest", True),
              ("Instagram", "https://instagram.com/adhidaivam", False), ("Facebook", "https://facebook.com/Adhidaivam", False),
              ("Buy me a momo", "https://buymemomo.com/rajsitaula", False)],
    "akshar": [("Try it in your browser", "https://projectakshar.org", True), ("Download the alpha", "https://github.com/Rajsitaula/akshar/releases", False),
               ("Source", "https://github.com/Rajsitaula/akshar", False), ("Wiki · EN / नेपाली", "https://github.com/Rajsitaula/akshar/wiki", False)],
    "glass": [("Download for Windows", "https://github.com/Rajsitaula/glassdrift-oss/releases/latest", True),
              ("Source", "https://github.com/Rajsitaula/glassdrift-oss", False)],
    "small": [("Ultimate Maze Paint", "https://github.com/Rajsitaula/ultimate-maze-paint-privacy", False),
              ("License Print Check", "https://github.com/Rajsitaula/license-print-check", False),
              ("PCRPro · PHP platform", "", False)],
}


def slug(label):
    return re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-")


def picture(name, alt, width, link=""):
    tag = (f'<picture><source media="(prefers-color-scheme: dark)" srcset="./assets/{name}-dark.svg" />'
           f'<img alt="{escape(alt)}" src="./assets/{name}-light.svg" width="{width}" /></picture>')
    return f'<a href="{link}">{tag}</a>' if link else tag


def readme(widths):
    def row(group):
        return '<p align="center">\n' + "\n".join(
            picture(f"btn-{group}-{slug(label)}", label, widths[group, label], link) for label, link, _ in BUTTONS[group]
        ) + "\n</p>"

    ak = "https://raw.githubusercontent.com/Rajsitaula/akshar/HEAD/docs/assets/readme"
    gd = "https://raw.githubusercontent.com/Rajsitaula/glassdrift-oss/HEAD/docs/previews"
    parts = [
        '<div align="center">',
        picture("hero", "Raj Sitaula, Nepal. Building without permission.", "100%"),
        row("links"),
        picture("about", "About Raj: a developer in Nepal studying Computer Science at University of the People. "
                "Growing Akshar and GlassDrift; web, Android, Windows and games; cares about privacy and offline-first tools.", "100%"),
        picture("h-flagship", "Flagship projects", "100%"),
        picture("akshar", "Akshar, an open-source Nepali keyboard", "100%", "https://github.com/Rajsitaula/akshar"),
        f'<img src="{ak}/typing.gif" alt="Typing in Romanized Nepali and getting Devanagari" width="49%" /> <img src="{ak}/layouts.gif" alt="Switching between Nepali and English layouts" width="49%" />',
        f'<img src="{ak}/themes.webp" alt="Nepali themes: Everest, Dashain, Dhaka, Tihar and more" width="100%" />',
        row("akshar"),
        picture("glass", "GlassDrift, a liquid-glass dock for Windows", "100%", "https://github.com/Rajsitaula/glassdrift-oss"),
        f'<img src="{gd}/dock-complete-in-motion.gif" alt="The GlassDrift dock with live widgets" width="100%" />',
        f'<img src="{gd}/launcher.gif" alt="The GlassDrift launcher" width="49%" /> <img src="{gd}/quick-settings.gif" alt="GlassDrift quick settings" width="36%" />',
        row("glass"),
        picture("h-built", "Also built", "100%"),
        "\n".join(picture(f"card-{s}", title, "49.4%", link) for s, title, *_, link in CARDS),
        row("small"),
        picture("range", "A year of GitHub contributions as a mountain range, one summit per month", "100%"),
        picture("h-stack", "What I build with", "100%"),
        picture("stack", "Tech stack: " + ", ".join(NAMES), "100%"),
        "</div>",
    ]
    return "\n\n".join(parts) + "\n"


# ------------------------------------------------------------------ main

def main():
    ASSETS.mkdir(exist_ok=True)
    for old in ASSETS.glob("*.svg"):
        old.unlink()
    data = load_data()
    SNAPSHOT.write_text(json.dumps(data, separators=(",", ":")) + "\n", encoding="utf-8")
    widths = {}
    for mode, t in THEMES.items():
        files = {
            "hero": hero(t, data),
            "about": about(t, data),
            "h-flagship": heading(t, "Flagship projects", (8, .12)),
            "h-built": heading(t, "Also built", (4, .18)),
            "h-stack": heading(t, "What I build with", (12, .09)),
            "akshar": banner(t, "01  ·  ANDROID  ·  OPEN SOURCE", "Akshar", "अक्षर",
                             "A free, private, offline-first Nepali keyboard. No ads, no accounts.",
                             ["Kotlin", "Apache-2.0", "Android 8+"], data["stars"]["akshar"], "अ", (8, .08)),
            "glass": banner(t, "02  ·  WINDOWS 10 & 11  ·  OPEN SOURCE", "GlassDrift", "115 widgets",
                            "A liquid-glass dock and keyboard launcher, in one native program.",
                            ["Rust", "Win32", "No telemetry"], data["stars"]["glassdrift-oss"], "G", (4, .12)),
            "range": contribution_range(t, data),
            "stack": stack(t, data),
        }
        for i, (s, title, kind, first, second, made, role, shape, _link) in enumerate(CARDS):
            files[f"card-{s}"] = card(t, i, title, kind, first, second, made, role, shape)
        for group, items in BUTTONS.items():
            for label, _link, filled in items:
                files[f"btn-{group}-{slug(label)}"], widths[group, label] = button(t, label, filled)
        for name, content in files.items():
            (ASSETS / f"{name}-{mode}.svg").write_text(content, encoding="utf-8")
    (ROOT / "README.md").write_text(readme(widths), encoding="utf-8", newline="\n")
    print(f"wrote {len(files) * 2} SVGs and README.md")


if __name__ == "__main__":
    main()
