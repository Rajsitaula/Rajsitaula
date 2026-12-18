#!/usr/bin/env python3
"""
Generate adaptive Dark & Light SVG assets for the GitHub Profile README
from profile.config.json.

Zero external dependencies — pure Python 3 standard library.
"""

from __future__ import annotations

import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "profile.config.json"
ASSETS_DIR = ROOT / "assets"

THEMES = {
    "dark": {
        "bg_start": "#131924",
        "bg_end": "#0d1117",
        "card_bg": "#121822",
        "card_bg_end": "#0e131b",
        "border": "#263142",
        "border_subtle": "#1d2635",
        "text_primary": "#f0f6fc",
        "text_secondary": "#9aa6b8",
        "text_muted": "#6e7b8e",
        "accent_1": "#818cf8",
        "accent_2": "#38bdf8",
        "accent_3": "#34d399",
        "grid_dot": "#303d52",
        "grid_opacity": "0.35",
        "glow_opacity": "0.18",
        "pill_bg": "#0f2922",
        "pill_border": "#1b4d3e",
        "pill_dot": "#34d399",
        "pill_text": "#6ee7b7",
        "tag_bg": "#182130",
        "tag_border": "#293548",
        "tag_text": "#cbd5e1",
        "code_bg": "#0b1017",
        "code_header": "#111722",
        "code_border": "#232e3f",
        "tok_kw": "#c084fc",
        "tok_key": "#7dd3fc",
        "tok_str": "#86efac",
        "tok_bool": "#fbbf24",
        "tok_punc": "#94a3b8",
        "tok_cmt": "#64748b",
        "icon_indigo_bg": "#1e2040",
        "icon_indigo_fg": "#818cf8",
        "icon_sky_bg": "#12293d",
        "icon_sky_fg": "#38bdf8",
        "icon_emerald_bg": "#102b24",
        "icon_emerald_fg": "#34d399",
        "badge_bg": "#1a2332",
        "badge_border": "#2b374b",
        "badge_text": "#cbd5e1",
    },
    "light": {
        "bg_start": "#ffffff",
        "bg_end": "#f6f8fc",
        "card_bg": "#ffffff",
        "card_bg_end": "#f8fafc",
        "border": "#d8e1ec",
        "border_subtle": "#e6edf5",
        "text_primary": "#0f172a",
        "text_secondary": "#475569",
        "text_muted": "#64748b",
        "accent_1": "#4f46e5",
        "accent_2": "#0284c7",
        "accent_3": "#059669",
        "grid_dot": "#cbd5e1",
        "grid_opacity": "0.55",
        "glow_opacity": "0.11",
        "pill_bg": "#ecfdf5",
        "pill_border": "#a7f3d0",
        "pill_dot": "#10b981",
        "pill_text": "#047857",
        "tag_bg": "#f1f5f9",
        "tag_border": "#dbe3ee",
        "tag_text": "#334155",
        "code_bg": "#f8fafc",
        "code_header": "#f1f5f9",
        "code_border": "#dbe3ee",
        "tok_kw": "#7c3aed",
        "tok_key": "#0369a1",
        "tok_str": "#059669",
        "tok_bool": "#d97706",
        "tok_punc": "#64748b",
        "tok_cmt": "#94a3b8",
        "icon_indigo_bg": "#eef2ff",
        "icon_indigo_fg": "#4f46e5",
        "icon_sky_bg": "#e0f2fe",
        "icon_sky_fg": "#0284c7",
        "icon_emerald_bg": "#ecfdf5",
        "icon_emerald_fg": "#059669",
        "badge_bg": "#f1f5f9",
        "badge_border": "#dbe3ee",
        "badge_text": "#334155",
    },
}

FONT_SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
FONT_MONO = "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, 'Liberation Mono', monospace"


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def approx_width(text: str, font_size: float, mono: bool = False, uppercase: bool = False, letter_spacing: float = 0.0) -> float:
    if mono:
        factor = 0.62
    elif uppercase:
        factor = 0.72
    else:
        factor = 0.58
    return len(text) * (font_size * factor + letter_spacing)


def build_hero_svg(cfg: dict, mode: str) -> str:
    t = THEMES[mode]
    status_text = cfg["statusBadge"]
    pill_w = max(230, int(approx_width(status_text, 10.2, uppercase=True, letter_spacing=0.55) + 40))

    # Build hero tags
    tag_x = 36
    tags_svg = []
    for tag in cfg["heroTags"]:
        tw = int(approx_width(tag, 11) + 26)
        tags_svg.append(
            f'''<g transform="translate({tag_x}, 186)">
      <rect width="{tw}" height="24" rx="7" fill="{t['tag_bg']}" stroke="{t['tag_border']}" stroke-width="1"/>
      <text x="{tw / 2:.1f}" y="15.5" text-anchor="middle" font-family="{FONT_SANS}" font-size="11" font-weight="600" fill="{t['tag_text']}">{esc(tag)}</text>
    </g>'''
        )
        tag_x += tw + 8

    # Build code snippet lines
    tok_colors = {
        "kw": t["tok_kw"],
        "key": t["tok_key"],
        "str": t["tok_str"],
        "bool": t["tok_bool"],
        "punc": t["tok_punc"],
        "cmt": t["tok_cmt"],
    }
    code_lines_svg = []
    start_y = 73.0
    line_h = 18.0
    for idx, line in enumerate(cfg["codeCard"]["lines"]):
        y = start_y + idx * line_h
        tspans = "".join(
            f'<tspan fill="{tok_colors[kind]}">{esc(val)}</tspan>'
            for kind, val in line["tokens"]
        )
        line_num = f'<text x="515" y="{y:.1f}" font-family="{FONT_MONO}" font-size="10.5" fill="{t["text_muted"]}" opacity="0.55" text-anchor="end">{idx + 1}</text>'
        code_text = f'<text x="526" y="{y:.1f}" font-family="{FONT_MONO}" font-size="11.2" xml:space="preserve">{tspans}</text>'
        code_lines_svg.append(line_num + "\n    " + code_text)

    # Cursor position after final closing brace line
    last_y = start_y + (len(cfg["codeCard"]["lines"]) - 1) * line_h
    cursor_svg = f'<rect class="cursor" x="537" y="{last_y - 10:.1f}" width="6.5" height="12.5" rx="1.5" fill="{t["accent_2"]}"/>'

    return f'''<svg width="850" height="236" viewBox="0 0 850 236" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{esc(cfg['name'])} — {esc(cfg['role'])}">
  <defs>
    <linearGradient id="heroBg" x1="0" y1="0" x2="850" y2="236" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t['bg_start']}"/>
      <stop offset="100%" stop-color="{t['bg_end']}"/>
    </linearGradient>
    <linearGradient id="nameGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{t['accent_1']}"/>
      <stop offset="55%" stop-color="{t['accent_2']}"/>
      <stop offset="100%" stop-color="{t['accent_3']}"/>
    </linearGradient>
    <linearGradient id="topBar" x1="0" y1="0" x2="850" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t['accent_1']}" stop-opacity="0.9"/>
      <stop offset="50%" stop-color="{t['accent_2']}" stop-opacity="0.9"/>
      <stop offset="100%" stop-color="{t['accent_3']}" stop-opacity="0.7"/>
    </linearGradient>
    <radialGradient id="glowA" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate(760 28) rotate(135) scale(340 220)">
      <stop offset="0%" stop-color="{t['accent_2']}" stop-opacity="{t['glow_opacity']}"/>
      <stop offset="55%" stop-color="{t['accent_1']}" stop-opacity="0.06"/>
      <stop offset="100%" stop-color="{t['accent_1']}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="glowB" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate(110 220) rotate(-20) scale(260 150)">
      <stop offset="0%" stop-color="{t['accent_3']}" stop-opacity="0.08"/>
      <stop offset="100%" stop-color="{t['accent_3']}" stop-opacity="0"/>
    </radialGradient>
    <pattern id="dotGrid" x="0" y="0" width="22" height="22" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="1" fill="{t['grid_dot']}" opacity="{t['grid_opacity']}"/>
    </pattern>
    <clipPath id="heroClip">
      <rect x="1" y="1" width="848" height="234" rx="16"/>
    </clipPath>
    <clipPath id="codeClip">
      <rect x="492" y="24" width="326" height="188" rx="12"/>
    </clipPath>
  </defs>

  <style>
    @keyframes pulseDot {{
      0%, 100% {{ opacity: 1; }}
      50% {{ opacity: 0.35; }}
    }}
    @keyframes blink {{
      0%, 49% {{ opacity: 1; }}
      50%, 100% {{ opacity: 0; }}
    }}
    .pulse-dot {{ animation: pulseDot 2.4s ease-in-out infinite; }}
    .cursor {{ animation: blink 1.15s step-end infinite; }}
    @media (prefers-reduced-motion: reduce) {{
      .pulse-dot, .cursor {{ animation: none; }}
    }}
  </style>

  <g clip-path="url(#heroClip)">
    <rect x="1" y="1" width="848" height="234" rx="16" fill="url(#heroBg)"/>
    <rect x="1" y="1" width="848" height="234" fill="url(#dotGrid)"/>
    <rect x="1" y="1" width="848" height="234" fill="url(#glowA)"/>
    <rect x="1" y="1" width="848" height="234" fill="url(#glowB)"/>
    <rect x="1" y="1" width="848" height="3" fill="url(#topBar)"/>
  </g>
  <rect x="1" y="1" width="848" height="234" rx="16" stroke="{t['border']}" stroke-width="1.2"/>

  <!-- Left Column: Intro -->
  <g>
    <rect x="36" y="26" width="{pill_w}" height="25" rx="12.5" fill="{t['pill_bg']}" stroke="{t['pill_border']}" stroke-width="1"/>
    <circle class="pulse-dot" cx="50" cy="38.5" r="3.6" fill="{t['pill_dot']}"/>
    <text x="61" y="42.2" font-family="{FONT_SANS}" font-size="10.2" font-weight="700" letter-spacing="0.55" fill="{t['pill_text']}">{esc(status_text)}</text>

    <text x="36" y="92" font-family="{FONT_SANS}" font-size="33" font-weight="800" letter-spacing="-0.8" fill="{t['text_primary']}">Hi, I'm <tspan fill="url(#nameGrad)">{esc(cfg['name'])}</tspan></text>
    <text x="36" y="120" font-family="{FONT_SANS}" font-size="15.5" font-weight="600" fill="{t['text_primary']}" opacity="0.92">{esc(cfg['role'])}</text>
    <text x="36" y="146" font-family="{FONT_SANS}" font-size="12.8" fill="{t['text_secondary']}">{esc(cfg['bioLine1'])}</text>
    <text x="36" y="165" font-family="{FONT_SANS}" font-size="12.8" fill="{t['text_secondary']}">{esc(cfg['bioLine2'])}</text>

    {"".join(tags_svg)}
  </g>

  <!-- Right Column: Code Config Card -->
  <g clip-path="url(#codeClip)">
    <rect x="492" y="24" width="326" height="188" fill="{t['code_bg']}"/>
    <rect x="492" y="24" width="326" height="30" fill="{t['code_header']}"/>
    <line x1="492" y1="54" x2="818" y2="54" stroke="{t['code_border']}" stroke-width="1"/>
    <circle cx="509" cy="39" r="4" fill="#f87171" opacity="0.85"/>
    <circle cx="523" cy="39" r="4" fill="#fbbf24" opacity="0.85"/>
    <circle cx="537" cy="39" r="4" fill="#34d399" opacity="0.85"/>
    <text x="804" y="42.5" text-anchor="end" font-family="{FONT_MONO}" font-size="10.5" fill="{t['text_muted']}">{esc(cfg['codeCard']['filename'])}</text>

    {"".join(code_lines_svg)}
    {cursor_svg}
  </g>
  <rect x="492" y="24" width="326" height="188" rx="12" stroke="{t['code_border']}" stroke-width="1"/>
</svg>
'''


def focus_icon_path(kind: str, fg: str) -> str:
    if kind == "web":
        return (
            f'<path d="M9 10.5L5.5 14L9 17.5M19 10.5L22.5 14L19 17.5M15.5 8.5L12.5 19.5" '
            f'stroke="{fg}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/>'
        )
    if kind == "cs":
        return (
            f'<rect x="7.5" y="7.5" width="13" height="13" rx="2.5" stroke="{fg}" stroke-width="1.8"/>'
            f'<path d="M11 11.5H17M11 15H15M14 4.5V7.5M14 20.5V23.5M4.5 14H7.5M20.5 14H23.5" '
            f'stroke="{fg}" stroke-width="1.7" stroke-linecap="round"/>'
        )
    return (
        f'<path d="M14 6.5L21 10.5V18L14 22L7 18V10.5L14 6.5Z" stroke="{fg}" stroke-width="1.8" stroke-linejoin="round"/>'
        f'<path d="M14 14.5L21 10.5M14 14.5L7 10.5M14 14.5V22" stroke="{fg}" stroke-width="1.6" stroke-linecap="round"/>'
    )


def build_focus_svg(cfg: dict, mode: str) -> str:
    t = THEMES[mode]
    card_w = 272
    gap = 16
    cards = []
    for idx, item in enumerate(cfg["focusAreas"]):
        x = 1 + idx * (card_w + gap)
        accent = item["accent"]
        icon_bg = t[f"icon_{accent}_bg"]
        icon_fg = t[f"icon_{accent}_fg"]
        cards.append(
            f'''  <g transform="translate({x}, 1)">
    <rect width="{card_w}" height="138" rx="14" fill="url(#cardGrad)" stroke="{t['border']}" stroke-width="1.1"/>
    <rect x="20" y="18" width="34" height="34" rx="9" fill="{icon_bg}"/>
    <g transform="translate(23, 21)">
      {focus_icon_path(item['icon'], icon_fg)}
    </g>
    <text x="20" y="74" font-family="{FONT_SANS}" font-size="14.5" font-weight="700" fill="{t['text_primary']}">{esc(item['title'])}</text>
    <text x="20" y="97" font-family="{FONT_SANS}" font-size="12.2" fill="{t['text_secondary']}">{esc(item['line1'])}</text>
    <text x="20" y="116" font-family="{FONT_SANS}" font-size="12.2" fill="{t['text_secondary']}">{esc(item['line2'])}</text>
  </g>'''
        )

    return f'''<svg width="850" height="140" viewBox="0 0 850 140" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Core Focus Areas">
  <defs>
    <linearGradient id="cardGrad" x1="0" y1="0" x2="272" y2="138" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t['card_bg']}"/>
      <stop offset="100%" stop-color="{t['card_bg_end']}"/>
    </linearGradient>
  </defs>
{chr(10).join(cards)}
</svg>
'''


def build_project_card_svg(project: dict, mode: str) -> str:
    t = THEMES[mode]
    badge_text = project["badge"]
    badge_w = max(68, int(approx_width(badge_text, 10.5) + 22))
    badge_x = 416 - 20 - badge_w
    lang_color = project["langColor"]

    return f'''<svg width="418" height="148" viewBox="0 0 418 148" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{esc(project['title'])} — {esc(project['line1'])}">
  <defs>
    <linearGradient id="pBg" x1="0" y1="0" x2="418" y2="148" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t['card_bg']}"/>
      <stop offset="100%" stop-color="{t['card_bg_end']}"/>
    </linearGradient>
    <radialGradient id="pGlow" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate(24 18) rotate(25) scale(180 95)">
      <stop offset="0%" stop-color="{lang_color}" stop-opacity="{0.15 if mode == 'dark' else 0.10}"/>
      <stop offset="100%" stop-color="{lang_color}" stop-opacity="0"/>
    </radialGradient>
    <clipPath id="pClip">
      <rect x="1" y="1" width="416" height="146" rx="14"/>
    </clipPath>
  </defs>

  <g clip-path="url(#pClip)">
    <rect x="1" y="1" width="416" height="146" rx="14" fill="url(#pBg)"/>
    <rect x="1" y="1" width="416" height="146" fill="url(#pGlow)"/>
  </g>
  <rect x="1" y="1" width="416" height="146" rx="14" stroke="{t['border']}" stroke-width="1.15"/>

  <!-- Header Row -->
  <rect x="20" y="21" width="10" height="10" rx="3" fill="{lang_color}"/>
  <text x="38" y="31" font-family="{FONT_SANS}" font-size="15.5" font-weight="700" fill="{t['text_primary']}">{esc(project['title'])}</text>

  <rect x="{badge_x}" y="16" width="{badge_w}" height="22" rx="11" fill="{t['badge_bg']}" stroke="{t['badge_border']}" stroke-width="1"/>
  <text x="{badge_x + badge_w / 2:.1f}" y="30.5" text-anchor="middle" font-family="{FONT_SANS}" font-size="10.2" font-weight="600" fill="{t['badge_text']}">{esc(badge_text)}</text>

  <!-- Description -->
  <text x="20" y="62" font-family="{FONT_SANS}" font-size="12.5" fill="{t['text_secondary']}">{esc(project['line1'])}</text>
  <text x="20" y="81" font-family="{FONT_SANS}" font-size="12.5" fill="{t['text_secondary']}">{esc(project['line2'])}</text>

  <!-- Divider -->
  <line x1="20" y1="104" x2="398" y2="104" stroke="{t['border_subtle']}" stroke-width="1"/>

  <!-- Footer Metadata -->
  <circle cx="25" cy="124" r="4.2" fill="{lang_color}"/>
  <text x="36" y="128" font-family="{FONT_SANS}" font-size="11.5" font-weight="600" fill="{t['text_primary']}" opacity="0.9">{esc(project['language'])}</text>
  <text x="396" y="128" text-anchor="end" font-family="{FONT_SANS}" font-size="11.5" fill="{t['text_muted']}">{esc(project['meta'])}  ↗</text>
</svg>
'''


def build_footer_svg(cfg: dict, mode: str) -> str:
    t = THEMES[mode]
    return f'''<svg width="850" height="58" viewBox="0 0 850 58" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{esc(cfg['footerText'])}">
  <defs>
    <linearGradient id="fBg" x1="0" y1="0" x2="850" y2="58" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t['card_bg']}"/>
      <stop offset="100%" stop-color="{t['card_bg_end']}"/>
    </linearGradient>
    <linearGradient id="fLine" x1="0" y1="0" x2="850" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t['accent_1']}" stop-opacity="0"/>
      <stop offset="30%" stop-color="{t['accent_1']}" stop-opacity="0.7"/>
      <stop offset="50%" stop-color="{t['accent_2']}" stop-opacity="0.8"/>
      <stop offset="70%" stop-color="{t['accent_3']}" stop-opacity="0.7"/>
      <stop offset="100%" stop-color="{t['accent_3']}" stop-opacity="0"/>
    </linearGradient>
  </defs>
  <rect x="1" y="1" width="848" height="56" rx="12" fill="url(#fBg)" stroke="{t['border']}" stroke-width="1"/>
  <rect x="1" y="1" width="848" height="2" rx="1" fill="url(#fLine)"/>
  <text x="425" y="34" text-anchor="middle" font-family="{FONT_SANS}" font-size="12.5" font-weight="500" fill="{t['text_secondary']}">{esc(cfg['footerText'])}</text>
</svg>
'''


def main() -> None:
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    for mode in ("dark", "light"):
        (ASSETS_DIR / f"hero-{mode}.svg").write_text(build_hero_svg(cfg, mode), encoding="utf-8")
        (ASSETS_DIR / f"focus-{mode}.svg").write_text(build_focus_svg(cfg, mode), encoding="utf-8")
        (ASSETS_DIR / f"footer-{mode}.svg").write_text(build_footer_svg(cfg, mode), encoding="utf-8")
        for project in cfg["projects"]:
            slug = project["slug"]
            (ASSETS_DIR / f"project-{slug}-{mode}.svg").write_text(
                build_project_card_svg(project, mode),
                encoding="utf-8",
            )

    print(f"Generated adaptive SVG assets in {ASSETS_DIR}")


if __name__ == "__main__":
    main()
