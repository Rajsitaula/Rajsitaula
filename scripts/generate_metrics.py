#!/usr/bin/env python3
"""
Generate adaptive Dark & Light GitHub Activity & Language Footprint SVG cards.

- When METRICS_TOKEN (recommended, with `read:user` + `repo` scope) or GITHUB_TOKEN
  is provided, queries the GitHub GraphQL API for live contribution momentum,
  repository count, recent commit velocity, and aggregated language mix across
  owned repositories (never exposing private repo names).
- Falls back cleanly to `metricsFallback` in profile.config.json when run offline.

Zero external dependencies — pure Python 3 standard library.
"""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import urllib.error
import urllib.request
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "profile.config.json"
ASSETS_DIR = ROOT / "assets"

FONT_SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
FONT_MONO = "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, 'Liberation Mono', monospace"

THEMES = {
    "dark": {
        "card_bg": "#121822",
        "card_bg_end": "#0e131b",
        "sub_bg": "#161e2b",
        "sub_border": "#243043",
        "border": "#263142",
        "grid": "#202a3a",
        "text_primary": "#f0f6fc",
        "text_secondary": "#9aa6b8",
        "text_muted": "#6e7b8e",
        "accent_1": "#818cf8",
        "accent_2": "#38bdf8",
        "accent_3": "#34d399",
        "bar_track": "#1b2434",
        "chart_fill_opacity": "0.26",
    },
    "light": {
        "card_bg": "#ffffff",
        "card_bg_end": "#f8fafc",
        "sub_bg": "#f8fafc",
        "sub_border": "#e2e8f0",
        "border": "#d8e1ec",
        "grid": "#e8eef5",
        "text_primary": "#0f172a",
        "text_secondary": "#475569",
        "text_muted": "#64748b",
        "accent_1": "#4f46e5",
        "accent_2": "#0284c7",
        "accent_3": "#059669",
        "bar_track": "#e2e8f0",
        "chart_fill_opacity": "0.18",
    },
}

DEFAULT_LANG_COLORS = {
    "TypeScript": "#3178c6",
    "JavaScript": "#f1e05a",
    "HTML": "#e34c26",
    "CSS": "#563d7c",
    "PHP": "#777bb4",
    "Rust": "#dea584",
    "Kotlin": "#a97bff",
    "Python": "#3572a5",
    "C#": "#178600",
    "Java": "#b07219",
    "Go": "#00add8",
    "Shell": "#89e051",
}

GRAPHQL_QUERY = """
query($login: String!, $from30: DateTime!, $toNow: DateTime!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
          }
        }
      }
    }
    recent: contributionsCollection(from: $from30, to: $toNow) {
      totalCommitContributions
      restrictedContributionsCount
      commitContributionsByRepository(maxRepositories: 50) {
        repository { name }
        contributions { totalCount }
      }
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, orderBy: {field: UPDATED_AT, direction: DESC}) {
      totalCount
      nodes {
        languages(first: 8, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node {
              name
              color
            }
          }
        }
      }
    }
  }
}
"""


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def fetch_live_metrics(username: str, token: str) -> dict | None:
    now = dt.datetime.now(dt.timezone.utc)
    from_30 = now - dt.timedelta(days=30)
    payload = json.dumps(
        {
            "query": GRAPHQL_QUERY,
            "variables": {
                "login": username,
                "from30": from_30.isoformat().replace("+00:00", "Z"),
                "toNow": now.isoformat().replace("+00:00", "Z"),
            },
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "profile-metrics-generator",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        print(f"[metrics] GraphQL request skipped ({exc}); using fallback snapshot.")
        return None

    user = (body.get("data") or {}).get("user")
    if not user:
        print(f"[metrics] Unexpected GraphQL response: {body.get('errors')}; using fallback snapshot.")
        return None

    cal = user["contributionsCollection"]["contributionCalendar"]
    total_year = int(cal["totalContributions"])

    # Aggregate into ordered monthly buckets (last 12 months)
    month_totals: dict[str, int] = defaultdict(int)
    for week in cal["weeks"]:
        for day in week["contributionDays"]:
            ym = day["date"][:7]  # YYYY-MM
            month_totals[ym] += int(day["contributionCount"])

    sorted_yms = sorted(month_totals.keys())[-12:]
    monthly = []
    for ym in sorted_yms:
        y_int, m_int = map(int, ym.split("-"))
        label = dt.date(y_int, m_int, 1).strftime("%b")
        monthly.append({"label": label, "count": month_totals[ym]})

    recent = user["recent"]
    recent_commits = int(recent["totalCommitContributions"]) + int(recent["restrictedContributionsCount"])
    active_repos = len(recent.get("commitContributionsByRepository") or [])

    repos_conn = user["repositories"]
    total_repos = int(repos_conn["totalCount"])

    lang_sizes: dict[str, int] = defaultdict(int)
    lang_colors: dict[str, str] = {}
    for repo in repos_conn.get("nodes") or []:
        for edge in (repo.get("languages") or {}).get("edges") or []:
            name = edge["node"]["name"]
            size = int(edge["size"])
            if size <= 0:
                continue
            lang_sizes[name] += size
            if edge["node"].get("color"):
                lang_colors[name] = edge["node"]["color"]

    languages = []
    total_bytes = sum(lang_sizes.values())
    if total_bytes > 0:
        top = sorted(lang_sizes.items(), key=lambda kv: kv[1], reverse=True)[:5]
        top_sum = sum(sz for _, sz in top)
        for name, sz in top:
            pct = max(1, round((sz / top_sum) * 100))
            languages.append(
                {
                    "name": name,
                    "percent": pct,
                    "color": lang_colors.get(name, DEFAULT_LANG_COLORS.get(name, "#64748b")),
                }
            )
        # Normalize rounding drift to 100%
        diff = 100 - sum(item["percent"] for item in languages)
        if languages and diff != 0:
            languages[0]["percent"] = max(1, languages[0]["percent"] + diff)

    return {
        "yearlyContributions": total_year,
        "totalRepos": total_repos,
        "recentCommits30d": recent_commits,
        "activeRepos30d": active_repos,
        "updatedLabel": now.strftime("%b %Y"),
        "monthlyContributions": monthly,
        "languages": languages,
    }


def smooth_path(points: list[tuple[float, float]]) -> str:
    if not points:
        return ""
    if len(points) == 1:
        return f"M {points[0][0]:.1f} {points[0][1]:.1f}"
    d = [f"M {points[0][0]:.1f} {points[0][1]:.1f}"]
    for i in range(len(points) - 1):
        p0 = points[max(0, i - 1)]
        p1 = points[i]
        p2 = points[i + 1]
        p3 = points[min(len(points) - 1, i + 2)]
        cp1x = p1[0] + (p2[0] - p0[0]) / 6.0
        cp1y = p1[1] + (p2[1] - p0[1]) / 6.0
        cp2x = p2[0] - (p3[0] - p1[0]) / 6.0
        cp2y = p2[1] - (p3[1] - p1[1]) / 6.0
        # Clamp control point y to prevent overshoot below baseline
        min_y = min(p1[1], p2[1])
        max_y = max(p1[1], p2[1])
        cp1y = max(min_y, min(max_y, cp1y))
        cp2y = max(min_y, min(max_y, cp2y))
        d.append(f"C {cp1x:.1f} {cp1y:.1f}, {cp2x:.1f} {cp2y:.1f}, {p2[0]:.1f} {p2[1]:.1f}")
    return " ".join(d)


def build_metrics_svg(data: dict, mode: str) -> str:
    t = THEMES[mode]

    yearly = data["yearlyContributions"]
    repos = data["totalRepos"]
    recent_commits = data["recentCommits30d"]
    active_repos = data["activeRepos30d"]
    updated = data["updatedLabel"]
    monthly = data["monthlyContributions"]
    languages = data["languages"]

    # Chart geometry inside left card (x: 24..472, y: 126..204)
    x0, x1 = 26.0, 470.0
    y_top, y_bot = 132.0, 204.0
    max_val = max([m["count"] for m in monthly] + [1])
    step_x = (x1 - x0) / max(1, len(monthly) - 1)

    pts: list[tuple[float, float]] = []
    for idx, item in enumerate(monthly):
        px = x0 + idx * step_x
        ratio = item["count"] / max_val
        py = y_bot - ratio * (y_bot - y_top)
        pts.append((px, py))

    line_d = smooth_path(pts)
    area_d = f"{line_d} L {pts[-1][0]:.1f} {y_bot:.1f} L {pts[0][0]:.1f} {y_bot:.1f} Z"

    peak_idx = max(range(len(monthly)), key=lambda i: monthly[i]["count"])
    latest_idx = len(monthly) - 1

    # Month labels and dots
    month_labels_svg = []
    dots_svg = []
    for idx, (px, py) in enumerate(pts):
        label = monthly[idx]["label"]
        month_labels_svg.append(
            f'<text x="{px:.1f}" y="225" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.5" fill="{t["text_muted"]}">{esc(label)}</text>'
        )
        if idx == peak_idx:
            dots_svg.append(
                f'<circle cx="{px:.1f}" cy="{py:.1f}" r="5.5" fill="{t["accent_3"]}" opacity="0.22"/>'
                f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3" fill="{t["accent_3"]}" stroke="{t["card_bg"]}" stroke-width="1.3"/>'
            )
        elif idx == latest_idx:
            dots_svg.append(
                f'<circle cx="{px:.1f}" cy="{py:.1f}" r="5" fill="{t["accent_2"]}" opacity="0.22"/>'
                f'<circle cx="{px:.1f}" cy="{py:.1f}" r="2.8" fill="{t["accent_2"]}" stroke="{t["card_bg"]}" stroke-width="1.3"/>'
            )

    # Stacked language bar (x=535, y=44, width=292, height=9)
    bar_x = 535.0
    bar_w = 292.0
    cursor_x = bar_x
    seg_svg = []
    for idx, lang in enumerate(languages):
        w = bar_w * (lang["percent"] / 100.0)
        if idx == len(languages) - 1:
            w = max(0.0, (bar_x + bar_w) - cursor_x)
        seg_svg.append(
            f'<rect x="{cursor_x:.2f}" y="44" width="{w:.2f}" height="9" fill="{esc(lang["color"])}"/>'
        )
        cursor_x += w

    # Language rows
    lang_rows_svg = []
    for idx, lang in enumerate(languages[:5]):
        row_y = 78 + idx * 27
        fill_w = max(6.0, 272.0 * (lang["percent"] / 100.0))
        lang_rows_svg.append(
            f'''  <g>
    <circle cx="541" cy="{row_y - 4}" r="4" fill="{esc(lang['color'])}"/>
    <text x="553" y="{row_y}" font-family="{FONT_SANS}" font-size="12" font-weight="600" fill="{t['text_primary']}">{esc(lang['name'])}</text>
    <text x="827" y="{row_y}" text-anchor="end" font-family="{FONT_MONO}" font-size="11" fill="{t['text_muted']}">{lang['percent']}%</text>
    <rect x="553" y="{row_y + 6}" width="274" height="4" rx="2" fill="{t['bar_track']}"/>
    <rect x="553" y="{row_y + 6}" width="{fill_w:.1f}" height="4" rx="2" fill="{esc(lang['color'])}" opacity="0.9"/>
  </g>'''
        )

    commits_sub = f"30d · {active_repos} repos" if active_repos > 0 else "Last 30 days"

    return f'''<svg width="850" height="244" viewBox="0 0 850 244" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="GitHub Activity &amp; Language Footprint">
  <defs>
    <linearGradient id="mCardBg" x1="0" y1="0" x2="0" y2="244" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t['card_bg']}"/>
      <stop offset="100%" stop-color="{t['card_bg_end']}"/>
    </linearGradient>
    <linearGradient id="lineGrad" x1="26" y1="0" x2="470" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t['accent_1']}"/>
      <stop offset="55%" stop-color="{t['accent_2']}"/>
      <stop offset="100%" stop-color="{t['accent_3']}"/>
    </linearGradient>
    <linearGradient id="areaGrad" x1="0" y1="128" x2="0" y2="206" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t['accent_2']}" stop-opacity="{t['chart_fill_opacity']}"/>
      <stop offset="100%" stop-color="{t['accent_2']}" stop-opacity="0.01"/>
    </linearGradient>
    <clipPath id="stackBarClip">
      <rect x="535" y="44" width="292" height="9" rx="4.5"/>
    </clipPath>
  </defs>

  <!-- Left Card: Activity & Momentum -->
  <rect x="1" y="1" width="496" height="242" rx="14" fill="url(#mCardBg)" stroke="{t['border']}" stroke-width="1.15"/>
  <text x="22" y="28" font-family="{FONT_SANS}" font-size="10.5" font-weight="700" letter-spacing="0.9" fill="{t['text_muted']}">ACTIVITY &amp; MOMENTUM</text>
  <text x="474" y="28" text-anchor="end" font-family="{FONT_MONO}" font-size="10.2" fill="{t['text_muted']}">Updated {esc(updated)}</text>

  <!-- 3 KPI Mini-Tiles -->
  <g>
    <rect x="22" y="42" width="144" height="62" rx="10" fill="{t['sub_bg']}" stroke="{t['sub_border']}" stroke-width="1"/>
    <text x="36" y="72" font-family="{FONT_SANS}" font-size="22" font-weight="800" fill="{t['accent_3']}">{yearly:,}</text>
    <text x="36" y="92" font-family="{FONT_SANS}" font-size="10.8" fill="{t['text_secondary']}">Contributions (12m)</text>

    <rect x="176" y="42" width="144" height="62" rx="10" fill="{t['sub_bg']}" stroke="{t['sub_border']}" stroke-width="1"/>
    <text x="190" y="72" font-family="{FONT_SANS}" font-size="22" font-weight="800" fill="{t['text_primary']}">{repos}</text>
    <text x="190" y="92" font-family="{FONT_SANS}" font-size="10.8" fill="{t['text_secondary']}">Total Repositories</text>

    <rect x="330" y="42" width="144" height="62" rx="10" fill="{t['sub_bg']}" stroke="{t['sub_border']}" stroke-width="1"/>
    <text x="344" y="72" font-family="{FONT_SANS}" font-size="22" font-weight="800" fill="{t['accent_2']}">{recent_commits}</text>
    <text x="344" y="92" font-family="{FONT_SANS}" font-size="10.8" fill="{t['text_secondary']}">{esc(commits_sub)}</text>
  </g>

  <!-- 12-Month Momentum Chart -->
  <line x1="22" y1="132" x2="474" y2="132" stroke="{t['grid']}" stroke-width="1" stroke-dasharray="3 4"/>
  <line x1="22" y1="168" x2="474" y2="168" stroke="{t['grid']}" stroke-width="1" stroke-dasharray="3 4"/>
  <line x1="22" y1="204" x2="474" y2="204" stroke="{t['grid']}" stroke-width="1"/>

  <path d="{area_d}" fill="url(#areaGrad)"/>
  <path d="{line_d}" fill="none" stroke="url(#lineGrad)" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
  {"".join(dots_svg)}
  {"".join(month_labels_svg)}

  <!-- Right Card: Language Footprint -->
  <rect x="513" y="1" width="336" height="242" rx="14" fill="url(#mCardBg)" stroke="{t['border']}" stroke-width="1.15"/>
  <text x="535" y="28" font-family="{FONT_SANS}" font-size="10.5" font-weight="700" letter-spacing="0.9" fill="{t['text_muted']}">LANGUAGE FOOTPRINT</text>
  <text x="827" y="28" text-anchor="end" font-family="{FONT_MONO}" font-size="10.2" fill="{t['text_muted']}">Public + Private</text>

  <g clip-path="url(#stackBarClip)">
    {"".join(seg_svg)}
  </g>

{chr(10).join(lang_rows_svg)}

  <text x="535" y="226" font-family="{FONT_SANS}" font-size="10.5" fill="{t['text_muted']}">Auto-synced daily via GitHub Actions</text>
</svg>
'''


def main() -> None:
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    fallback = cfg["metricsFallback"]
    token = os.environ.get("METRICS_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""
    live = fetch_live_metrics(cfg["username"], token) if token else None

    data = dict(fallback)
    if live:
        if live.get("yearlyContributions", 0) > 0:
            data["yearlyContributions"] = live["yearlyContributions"]
        if live.get("totalRepos", 0) > 0:
            data["totalRepos"] = live["totalRepos"]
        if live.get("recentCommits30d", 0) > 0:
            data["recentCommits30d"] = live["recentCommits30d"]
            data["activeRepos30d"] = live["activeRepos30d"]
        if live.get("monthlyContributions"):
            data["monthlyContributions"] = live["monthlyContributions"]
        if live.get("languages") and len(live["languages"]) >= 2:
            # Only overwrite fallback languages if token could see multiple repos/languages
            data["languages"] = live["languages"]
        data["updatedLabel"] = live["updatedLabel"]

    for mode in ("dark", "light"):
        (ASSETS_DIR / f"metrics-{mode}.svg").write_text(
            build_metrics_svg(data, mode),
            encoding="utf-8",
        )

    print(f"Generated adaptive metrics SVGs in {ASSETS_DIR} (live={bool(live)})")


if __name__ == "__main__":
    main()
