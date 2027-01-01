#!/usr/bin/env python3
"""Generate dual-theme (dark & light) architectural monochrome SVGs for
Navdeesh-Official's GitHub profile README.

Usage:
    python scripts/build_profile.py --input path/to/gh_data.json
    python scripts/build_profile.py --fetch   # uses authenticated `gh` CLI
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import math
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

FONT_SANS = '-apple-system, BlinkMacSystemFont, "Segoe UI", "Inter", Helvetica, Arial, sans-serif'
FONT_MONO = 'ui-monospace, SFMono-Regular, "JetBrains Mono", Menlo, Monaco, Consolas, monospace'

THEMES: dict[str, dict[str, Any]] = {
    "dark": {
        "bg": "#07080a",
        "bg_alt": "#0b0d11",
        "surface": "#0e1015",
        "surface_hi": "#141820",
        "border": "#22262e",
        "border_strong": "#363c48",
        "border_soft": "#191c23",
        "grid_dot": "#1e222b",
        "ink": "#f4f4f5",
        "ink2": "#b4b9c4",
        "ink3": "#828996",
        "muted": "#555c6a",
        "accent": "#f4f4f5",
        "accent_inv": "#07080a",
        "signal": "#34d399",
        "signal_dim": "rgba(52,211,153,0.16)",
        "sheen": "#ffffff",
        "ring": "#2c313b",
        "ring_hi": "#4b5363",
        "chip_bg": "#12151c",
        "chip_border": "#262b35",
        "heat": ["#12151b", "#2a303b", "#505968", "#98a1b2", "#f4f4f5"],
        "lang_colors": [
            "#f4f4f5",
            "#a7aebc",
            "#78808f",
            "#5a6270",
            "#414753",
            "#2f343e",
        ],
        "bar_track": "#151921",
        "curve_fill_top": "#f4f4f5",
    },
    "light": {
        "bg": "#fafafa",
        "bg_alt": "#f4f5f7",
        "surface": "#ffffff",
        "surface_hi": "#f3f4f6",
        "border": "#dcdfe5",
        "border_strong": "#bcc2cc",
        "border_soft": "#e9ecf0",
        "grid_dot": "#d9dde4",
        "ink": "#09090b",
        "ink2": "#3f444e",
        "ink3": "#616875",
        "muted": "#8a919e",
        "accent": "#09090b",
        "accent_inv": "#fafafa",
        "signal": "#059669",
        "signal_dim": "rgba(5,150,105,0.12)",
        "sheen": "#09090b",
        "ring": "#d8dce3",
        "ring_hi": "#aeb6c3",
        "chip_bg": "#f1f3f6",
        "chip_border": "#d6dae2",
        "heat": ["#eceef2", "#c8cdd6", "#8c95a3", "#4b5260", "#09090b"],
        "lang_colors": [
            "#09090b",
            "#404652",
            "#6b7280",
            "#8f96a3",
            "#b1b7c2",
            "#cfd4dc",
        ],
        "bar_track": "#e6e9ef",
        "curve_fill_top": "#09090b",
    },
}

GRAPHQL_QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    login
    name
    createdAt
    followers { totalCount }
    repositories(first: 50, ownerAffiliations: OWNER, privacy: PUBLIC, orderBy: {field: PUSHED_AT, direction: DESC}) {
      nodes {
        name
        isPrivate
        isFork
        stargazerCount
        forkCount
        latestRelease { tagName publishedAt }
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
        defaultBranchRef {
          target { ... on Commit { history { totalCount } } }
        }
      }
    }
    contributionsCollection(from: $from, to: $to) {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      totalRepositoryContributions
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays { date contributionCount color }
        }
      }
    }
    pullRequests(first: 100, orderBy: {field: CREATED_AT, direction: DESC}) {
      totalCount
      nodes { state repository { nameWithOwner isPrivate } }
    }
    issues(first: 100, orderBy: {field: CREATED_AT, direction: DESC}) {
      totalCount
      nodes { state repository { nameWithOwner isPrivate } }
    }
  }
}
"""


def esc(text: Any) -> str:
    return html.escape(str(text), quote=True)


def write_svg(name: str, theme: str, content: str) -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    path = ASSETS / f"{name}-{theme}.svg"
    path.write_text(content.strip() + "\n", encoding="utf-8", newline="\n")


def corner_marks(w: int, h: int, color: str, size: int = 8, inset: int = 1) -> str:
    x0, y0 = inset, inset
    x1, y1 = w - inset, h - inset
    return "\n".join(
        [
            f'<path d="M {x0} {y0 + size} L {x0} {y0} L {x0 + size} {y0}" fill="none" stroke="{color}" stroke-width="1.2"/>',
            f'<path d="M {x1 - size} {y0} L {x1} {y0} L {x1} {y0 + size}" fill="none" stroke="{color}" stroke-width="1.2"/>',
            f'<path d="M {x0} {y1 - size} L {x0} {y1} L {x0 + size} {y1}" fill="none" stroke="{color}" stroke-width="1.2"/>',
            f'<path d="M {x1 - size} {y1} L {x1} {y1} L {x1} {y1 - size}" fill="none" stroke="{color}" stroke-width="1.2"/>',
        ]
    )


def fetch_live_data(nothing_downloads: int | None = None) -> tuple[dict[str, Any], dict[str, Any]]:
    now = dt.datetime.now(dt.timezone.utc)
    frm = (now - dt.timedelta(days=365)).replace(hour=0, minute=0, second=0, microsecond=0)
    to = now.replace(hour=23, minute=59, second=59, microsecond=0)
    payload = json.dumps(
        {
            "query": GRAPHQL_QUERY,
            "variables": {
                "login": "Navdeesh-Official",
                "from": frm.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "to": to.strftime("%Y-%m-%dT%H:%M:%SZ"),
            },
        }
    )
    proc = subprocess.run(
        ["gh", "api", "graphql", "--input", "-"],
        input=payload,
        text=True,
        capture_output=True,
        check=True,
    )
    data = json.loads(proc.stdout)
    rel_proc = subprocess.run(
        ["gh", "api", "repos/Navdeesh-Official/Nothing/releases"],
        text=True,
        capture_output=True,
        check=True,
    )
    releases = json.loads(rel_proc.stdout)
    dl = sum(
        asset.get("download_count", 0)
        for rel in releases
        for asset in rel.get("assets", [])
    )
    meta = {
        "nothing_downloads": nothing_downloads if nothing_downloads is not None else dl,
        "nothing_release_count": len(releases),
        "nothing_latest_tag": releases[0]["tag_name"] if releases else "v2.6.0",
    }
    return data, meta


def extract_stats(data: dict[str, Any], meta: dict[str, Any]) -> dict[str, Any]:
    viewer = data["data"].get("user") or data["data"]["viewer"]
    repos = [r for r in viewer["repositories"]["nodes"] if not r["isPrivate"] and not r["isFork"]]
    nothing = next((r for r in repos if r["name"] == "Nothing"), None)

    lang_bytes: dict[str, int] = {}
    for r in repos:
        for edge in r["languages"]["edges"]:
            name = edge["node"]["name"]
            lang_bytes[name] = lang_bytes.get(name, 0) + int(edge["size"])
    total_bytes = sum(lang_bytes.values()) or 1
    sorted_langs = sorted(lang_bytes.items(), key=lambda kv: kv[1], reverse=True)

    # Group tiny tail into "Other" for clean visual bar
    top_langs: list[tuple[str, int, float]] = []
    other_bytes = 0
    for idx, (name, b) in enumerate(sorted_langs):
        if idx < 5:
            top_langs.append((name, b, (b / total_bytes) * 100.0))
        else:
            other_bytes += b
    if other_bytes > 0:
        top_langs.append(("Other", other_bytes, (other_bytes / total_bytes) * 100.0))

    cc = viewer["contributionsCollection"]
    cal = cc["contributionCalendar"]
    weeks = cal["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    peak_day = max(days, key=lambda d: d["contributionCount"]) if days else {"date": "2026-12-26", "contributionCount": 0}
    active_days = sum(1 for d in days if d["contributionCount"] > 0)

    monthly: dict[str, int] = {}
    for d in days:
        ym = d["date"][:7]
        monthly[ym] = monthly.get(ym, 0) + d["contributionCount"]

    prs = [p for p in viewer["pullRequests"]["nodes"] if not p["repository"]["isPrivate"]]
    merged_prs = sum(1 for p in prs if p["state"] == "MERGED")
    open_prs = sum(1 for p in prs if p["state"] == "OPEN")

    issues = [i for i in viewer["issues"]["nodes"] if not i["repository"]["isPrivate"]]
    hex_issues = [i for i in issues if i["repository"]["nameWithOwner"] == "anomalyco/hex"]
    hex_closed = sum(1 for i in hex_issues if i["state"] == "CLOSED")

    nothing_commits = (
        nothing["defaultBranchRef"]["target"]["history"]["totalCount"]
        if nothing and nothing.get("defaultBranchRef")
        else 89
    )
    nothing_stars = nothing["stargazerCount"] if nothing else 2
    nothing_tag = (
        nothing["latestRelease"]["tagName"]
        if nothing and nothing.get("latestRelease")
        else meta.get("nothing_latest_tag", "v2.6.0")
    )

    last_date = days[-1]["date"] if days else "2027-01-01"
    return {
        "login": viewer["login"],
        "name": viewer["name"] or "Navdeesh",
        "total_contributions": cal["totalContributions"],
        "commits": cc["totalCommitContributions"],
        "prs_created": cc["totalPullRequestContributions"],
        "issues_created": cc["totalIssueContributions"],
        "repos_created": cc["totalRepositoryContributions"],
        "public_repos_own": len(repos),
        "merged_prs": merged_prs,
        "open_prs": open_prs,
        "total_issues": len(issues),
        "hex_issues": len(hex_issues),
        "hex_closed": hex_closed,
        "nothing_tag": nothing_tag,
        "nothing_commits": nothing_commits,
        "nothing_stars": nothing_stars,
        "nothing_downloads": meta["nothing_downloads"],
        "nothing_releases": meta["nothing_release_count"],
        "top_langs": top_langs,
        "weeks": weeks,
        "days": days,
        "active_days": active_days,
        "peak_day": peak_day,
        "monthly": monthly,
        "last_date": last_date,
        "dec_total": monthly.get("2026-12", 0),
    }


def render_hero(stats: dict[str, Any], theme: str) -> str:
    t = THEMES[theme]
    w, h = 848, 276
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Navdeesh — Local AI Systems, Windows Engineering and Competitive CTFs">
  <defs>
    <pattern id="dots-{theme}" width="20" height="20" patternUnits="userSpaceOnUse">
      <circle cx="1" cy="1" r="0.85" fill="{t['grid_dot']}" opacity="0.65"/>
    </pattern>
    <radialGradient id="glow-{theme}" cx="78%" cy="38%" r="48%">
      <stop offset="0%" stop-color="{t['ink']}" stop-opacity="0.065"/>
      <stop offset="100%" stop-color="{t['ink']}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="sheen-{theme}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['sheen']}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{t['sheen']}" stop-opacity="0.55"/>
      <stop offset="100%" stop-color="{t['sheen']}" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="card-clip-{theme}">
      <rect x="1" y="1" width="{w-2}" height="{h-2}" rx="6"/>
    </clipPath>
    <style>
      .sans {{ font-family: {FONT_SANS}; }}
      .mono {{ font-family: {FONT_MONO}; }}
      @media (prefers-reduced-motion: no-preference) {{
        .pulse-dot {{ animation: pulse 2.6s ease-in-out infinite; }}
        .pulse-ring {{ transform-origin: 36px 26px; animation: ring 2.6s ease-out infinite; }}
        .cursor {{ animation: blink 1.1s steps(1, end) infinite; }}
        .sweep {{ animation: sweep 7.5s ease-in-out infinite; }}
        .spin-slow {{ transform-origin: 704px 113px; animation: spin 56s linear infinite; }}
        .spin-rev {{ transform-origin: 704px 113px; animation: spinRev 38s linear infinite; }}
      }}
      @keyframes pulse {{ 0%,100% {{ opacity: 1; }} 50% {{ opacity: 0.45; }} }}
      @keyframes ring {{ 0% {{ transform: scale(1); opacity: 0.65; }} 100% {{ transform: scale(2.8); opacity: 0; }} }}
      @keyframes blink {{ 0%,49% {{ opacity: 1; }} 50%,100% {{ opacity: 0; }} }}
      @keyframes sweep {{ 0% {{ transform: translateX(-280px); opacity: 0; }} 20% {{ opacity: 1; }} 80% {{ opacity: 1; }} 100% {{ transform: translateX(920px); opacity: 0; }} }}
      @keyframes spin {{ from {{ transform: rotate(0deg); }} to {{ transform: rotate(360deg); }} }}
      @keyframes spinRev {{ from {{ transform: rotate(360deg); }} to {{ transform: rotate(0deg); }} }}
    </style>
  </defs>

  <g clip-path="url(#card-clip-{theme})">
    <rect x="0" y="0" width="{w}" height="{h}" fill="{t['bg']}"/>
    <rect x="0" y="0" width="{w}" height="{h}" fill="url(#dots-{theme})"/>
    <rect x="0" y="0" width="{w}" height="{h}" fill="url(#glow-{theme})"/>

    <!-- Top specular sweep -->
    <rect class="sweep" x="0" y="0" width="220" height="2" fill="url(#sheen-{theme})"/>

    <!-- Geometric architectural reticle motif (right side, clear of top & bottom rails) -->
    <g opacity="0.9">
      <line x1="704" y1="53" x2="704" y2="171" stroke="{t['border_soft']}" stroke-width="1"/>
      <line x1="636" y1="113" x2="772" y2="113" stroke="{t['border_soft']}" stroke-width="1"/>
      <g class="spin-slow">
        <circle cx="704" cy="113" r="54" fill="none" stroke="{t['ring']}" stroke-width="1" stroke-dasharray="4 5"/>
        <circle cx="704" cy="59" r="2.2" fill="{t['ink3']}"/>
        <circle cx="704" cy="167" r="1.8" fill="{t['muted']}"/>
      </g>
      <g class="spin-rev">
        <circle cx="704" cy="113" r="37" fill="none" stroke="{t['ring_hi']}" stroke-width="1" stroke-dasharray="18 11 2 11"/>
      </g>
      <circle cx="704" cy="113" r="20" fill="{t['surface']}" stroke="{t['border_strong']}" stroke-width="1"/>
      <rect x="695" y="104" width="18" height="18" rx="1.5" fill="none" stroke="{t['ink3']}" stroke-width="1" transform="rotate(45 704 113)"/>
      <circle cx="704" cy="113" r="2.6" fill="{t['ink']}"/>
      <text x="704" y="182" text-anchor="middle" class="mono" font-size="8.6" letter-spacing="0.9" fill="{t['muted']}">28.6139° N · 77.2090° E</text>
      <text x="704" y="51" text-anchor="middle" class="mono" font-size="8.4" letter-spacing="1.0" fill="{t['muted']}">IST · UTC+05:30</text>
    </g>

    <!-- Top status bar -->
    <rect x="0" y="0" width="{w}" height="40" fill="{t['bg_alt']}" fill-opacity="0.72"/>
    <line x1="0" y1="40" x2="{w}" y2="40" stroke="{t['border']}" stroke-width="1"/>
    <circle cx="36" cy="20" r="3.5" fill="{t['signal']}" class="pulse-ring" transform-origin="36 20" style="transform-origin:36px 20px"/>
    <circle cx="36" cy="20" r="3.2" fill="{t['signal']}" class="pulse-dot"/>
    <text x="48" y="23.5" class="mono" font-size="10" font-weight="600" letter-spacing="1.1" fill="{t['ink']}">ACTIVE</text>
    <text x="98" y="23.5" class="mono" font-size="10" letter-spacing="0.8" fill="{t['muted']}">/</text>
    <text x="110" y="23.5" class="mono" font-size="10" letter-spacing="0.9" fill="{t['ink3']}">DELHI, INDIA</text>
    <text x="820" y="23.5" text-anchor="end" class="mono" font-size="10" letter-spacing="1" fill="{t['muted']}">PROFILE // 2027.01 · EST. JUN 2025</text>

    <!-- Monogram N square badge matching navdeesh-official.github.io/favicon.svg -->
    <g transform="translate(28, 66)">
      <rect x="0" y="0" width="52" height="52" rx="4" fill="{t['surface']}" stroke="{t['border_strong']}" stroke-width="1.2"/>
      <rect x="4" y="4" width="44" height="44" rx="2" fill="none" stroke="{t['border_soft']}" stroke-width="1"/>
      <text x="26" y="34" text-anchor="middle" class="mono" font-size="25" font-weight="600" fill="{t['ink']}">N</text>
    </g>

    <!-- Name + handle -->
    <text x="96" y="96" class="sans" font-size="38" font-weight="700" letter-spacing="-1.2" fill="{t['ink']}">Navdeesh</text>
    <text x="282" y="95" class="mono" font-size="13" letter-spacing="-0.1" fill="{t['ink3']}">@Navdeesh-Official</text>
    <text x="96" y="119" class="mono" font-size="12" letter-spacing="0.1" fill="{t['ink2']}">Local AI Systems · Windows Engineering · Competitive CTFs</text>

    <!-- Concise editorial summary -->
    <text x="28" y="150" class="sans" font-size="13" fill="{t['ink3']}">15-year-old builder shipping offline-first desktop AI agents, SymPy-verified math video</text>
    <text x="28" y="169" class="sans" font-size="13" fill="{t['ink3']}">pipelines, and competitive cybersecurity tooling from first principles.</text>

    <!-- Metadata 4-column rail -->
    <line x1="0" y1="190" x2="{w}" y2="190" stroke="{t['border']}" stroke-width="1"/>
    <rect x="0" y="191" width="{w}" height="48" fill="{t['surface']}" fill-opacity="0.72"/>
    <line x1="212" y1="190" x2="212" y2="239" stroke="{t['border']}" stroke-width="1"/>
    <line x1="424" y1="190" x2="424" y2="239" stroke="{t['border']}" stroke-width="1"/>
    <line x1="636" y1="190" x2="636" y2="239" stroke="{t['border']}" stroke-width="1"/>

    <text x="28" y="209" class="mono" font-size="9" letter-spacing="1.1" fill="{t['muted']}">01 // ROLE</text>
    <text x="28" y="226" class="sans" font-size="11.5" font-weight="600" fill="{t['ink']}">Class 10 · Tech Head, DevX</text>

    <text x="232" y="209" class="mono" font-size="9" letter-spacing="1.1" fill="{t['muted']}">02 // FLAGSHIP</text>
    <text x="232" y="226" class="sans" font-size="11.5" font-weight="600" fill="{t['ink']}">Nothing {esc(stats['nothing_tag'])} · MIT</text>

    <text x="444" y="209" class="mono" font-size="9" letter-spacing="1.1" fill="{t['muted']}">03 // COLLECTIVE</text>
    <text x="444" y="226" class="sans" font-size="11.5" font-weight="600" fill="{t['ink']}">Null Authority · VoidKernel</text>

    <text x="656" y="209" class="mono" font-size="9" letter-spacing="1.1" fill="{t['muted']}">04 // TARGET</text>
    <text x="656" y="226" class="sans" font-size="11.5" font-weight="600" fill="{t['ink']}">IIT Delhi · CSE · JEE 2029</text>

    <!-- Bottom terminal rail -->
    <line x1="0" y1="239" x2="{w}" y2="239" stroke="{t['border']}" stroke-width="1"/>
    <rect x="0" y="240" width="{w}" height="36" fill="{t['bg']}"/>
    <text x="28" y="262" class="mono" font-size="11" fill="{t['muted']}">$</text>
    <text x="42" y="262" class="mono" font-size="11" fill="{t['ink2']}">cat /etc/focus</text>
    <text x="148" y="262" class="mono" font-size="11" fill="{t['muted']}">→</text>
    <text x="164" y="262" class="mono" font-size="11" fill="{t['ink3']}">llama.cpp · UIA3/CDP Computer Use · Manim CE · CTFs</text>
    <rect x="514" y="252" width="7" height="12" fill="{t['ink']}" class="cursor"/>
    <text x="820" y="262" text-anchor="end" class="mono" font-size="9.5" letter-spacing="0.8" fill="{t['muted']}">ZERO TELEMETRY</text>
  </g>

  <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="6" fill="none" stroke="{t['border']}" stroke-width="1"/>
  {corner_marks(w, h, t['border_strong'], size=10, inset=1)}
</svg>"""


def render_nav_pill(label: str, icon_path: str, width: int, theme: str, primary: bool = False) -> str:
    t = THEMES[theme]
    h = 30
    bg = t["accent"] if primary else t["surface"]
    fg = t["accent_inv"] if primary else t["ink"]
    border = t["accent"] if primary else t["border_strong"]
    icon_stroke = t["accent_inv"] if primary else t["ink3"]
    text_x = 30
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{h}" viewBox="0 0 {width} {h}" role="img" aria-label="{esc(label)}">
  <rect x="0.5" y="0.5" width="{width-1}" height="{h-1}" rx="5" fill="{bg}" stroke="{border}" stroke-width="1"/>
  <g transform="translate(12, 8.5)" fill="none" stroke="{icon_stroke}" stroke-width="1.35" stroke-linecap="round" stroke-linejoin="round">
    {icon_path}
  </g>
  <text x="{text_x}" y="19" font-family="{esc(FONT_MONO)}" font-size="10.5" font-weight="600" letter-spacing="0.2" fill="{fg}">{esc(label)}</text>
</svg>"""


NAV_PILLS = [
    (
        "nav-portfolio",
        "Portfolio",
        104,
        True,
        '<circle cx="6.5" cy="6.5" r="5.2"/><path d="M1.3 6.5h10.4M6.5 1.3c1.6 1.5 2.4 3.2 2.4 5.2s-.8 3.7-2.4 5.2c-1.6-1.5-2.4-3.2-2.4-5.2s.8-3.7 2.4-5.2Z"/>',
    ),
    (
        "nav-nothing",
        "Nothing v2.6",
        126,
        False,
        '<rect x="1.5" y="2" width="10" height="7.5" rx="1.2"/><path d="M4.5 12h4M6.5 9.5V12"/>',
    ),
    (
        "nav-nullauth",
        "Null Authority",
        138,
        False,
        '<path d="M6.5 1.3L11.5 3.3V6.8C11.5 9.7 9.4 11.4 6.5 12.4C3.6 11.4 1.5 9.7 1.5 6.8V3.3L6.5 1.3Z"/>',
    ),
    (
        "nav-cv",
        "Living CV",
        104,
        False,
        '<path d="M3 1.5h5l3 3v7a1 1 0 0 1-1 1H3a1 1 0 0 1-1-1v-9a1 1 0 0 1 1-1Z"/><path d="M4.5 7h4M4.5 9.5h4"/>',
    ),
    (
        "nav-linkedin",
        "LinkedIn",
        98,
        False,
        '<rect x="1.5" y="1.5" width="10" height="10" rx="1.5"/><path d="M4.2 5.6V9.2M4.2 3.8V3.9M6.6 9.2V5.6M6.6 6.8C6.6 5.4 9.2 5.4 9.2 7V9.2"/>',
    ),
    (
        "nav-email",
        "Email",
        80,
        False,
        '<rect x="1.3" y="2.5" width="10.4" height="8" rx="1.2"/><path d="M1.8 3.2L6.5 7L11.2 3.2"/>',
    ),
]


def render_telemetry(stats: dict[str, Any], theme: str) -> str:
    t = THEMES[theme]
    w, h = 848, 224
    cols = [
        (
            "2026 CONTRIBUTIONS",
            f"{stats['total_contributions']}",
            f"{stats['commits']} commits · {stats['prs_created']} PRs · {stats['issues_created']} iss.",
            f"{stats['active_days']} active days · {stats['repos_created']} repos",
        ),
        (
            "NOTHING SHIPPED",
            stats["nothing_tag"],
            f"{stats['nothing_releases']} releases · {stats['nothing_downloads']} dl",
            f"{stats['nothing_commits']} commits · {stats['nothing_stars']}★ · MIT",
        ),
        (
            "UPSTREAM OSS",
            f"{stats['merged_prs']} + {stats['open_prs']}",
            f"{stats['merged_prs']} merged · {stats['open_prs']} open PR" if stats["open_prs"] == 1 else f"{stats['merged_prs']} merged · {stats['open_prs']} open PRs",
            f"{stats['hex_issues']} hex issues ({stats['hex_closed']} closed)",
        ),
        (
            "CTF RECORD (2026)",
            "5 Podiums",
            "2× 1st · 1× 2nd · 2× 3rd",
            "TallDwarf #1 · WATCHLIST #3",
        ),
    ]

    kpi_svg = []
    cw = w / 4
    for idx, (label, big, sub1, sub2) in enumerate(cols):
        x = idx * cw
        if idx > 0:
            kpi_svg.append(f'<line x1="{x:.1f}" y1="36" x2="{x:.1f}" y2="148" stroke="{t["border"]}" stroke-width="1"/>')
        kpi_svg.append(f'<text x="{x + 22:.1f}" y="58" class="mono" font-size="9.2" letter-spacing="0.95" fill="{t["muted"]}">{esc(label)}</text>')
        kpi_svg.append(f'<text x="{x + 22:.1f}" y="98" class="sans" font-size="31" font-weight="700" letter-spacing="-1.0" fill="{t["ink"]}">{esc(big)}</text>')
        kpi_svg.append(f'<text x="{x + 22:.1f}" y="120" class="mono" font-size="9.6" fill="{t["ink2"]}">{esc(sub1)}</text>')
        kpi_svg.append(f'<text x="{x + 22:.1f}" y="136" class="mono" font-size="9.2" fill="{t["muted"]}">{esc(sub2)}</text>')

    # Language bar across own public repos
    bar_x, bar_y, bar_w, bar_h = 24, 174, 800, 10
    cur_x = bar_x
    segs = []
    legend = []
    leg_x = 24
    for idx, (lname, _b, pct) in enumerate(stats["top_langs"]):
        color = t["lang_colors"][idx % len(t["lang_colors"])]
        seg_w = max((pct / 100.0) * bar_w, 6.0 if pct > 0 else 0.0)
        if idx == len(stats["top_langs"]) - 1:
            seg_w = (bar_x + bar_w) - cur_x
        segs.append(
            f'<rect x="{cur_x:.2f}" y="{bar_y}" width="{max(seg_w - 1.5, 1.5):.2f}" height="{bar_h}" rx="1.5" fill="{color}"/>'
        )
        cur_x += seg_w

        pct_txt = f"{pct:.1f}%"
        legend.append(
            f'<rect x="{leg_x}" y="196" width="8" height="8" rx="1.5" fill="{color}"/>'
            f'<text x="{leg_x + 13}" y="203.5" class="mono" font-size="9.8" fill="{t["ink2"]}">{esc(lname)}</text>'
            f'<text x="{leg_x + 13 + len(lname) * 6.3 + 5}" y="203.5" class="mono" font-size="9.8" fill="{t["muted"]}">{pct_txt}</text>'
        )
        leg_x += int(13 + (len(lname) + len(pct_txt)) * 6.3 + 28)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="GitHub engineering telemetry and repository language distribution">
  <defs>
    <style>
      .sans {{ font-family: {FONT_SANS}; }}
      .mono {{ font-family: {FONT_MONO}; }}
    </style>
  </defs>
  <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="6" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1"/>
  <rect x="1" y="1" width="{w-2}" height="34" rx="5" fill="{t['bg_alt']}"/>
  <line x1="0" y1="35" x2="{w}" y2="35" stroke="{t['border']}" stroke-width="1"/>
  <text x="24" y="21.5" class="mono" font-size="9.5" font-weight="600" letter-spacing="1.2" fill="{t['ink3']}">00 // TELEMETRY SNAPSHOT</text>
  <text x="824" y="21.5" text-anchor="end" class="mono" font-size="9.5" letter-spacing="0.8" fill="{t['muted']}">PUBLIC ORIGINAL REPOS · LIVE GRAPHQL · {esc(stats['last_date'])}</text>

  {''.join(kpi_svg)}

  <line x1="0" y1="149" x2="{w}" y2="149" stroke="{t['border']}" stroke-width="1"/>
  <text x="24" y="166" class="mono" font-size="9.2" letter-spacing="1.0" fill="{t['muted']}">CODEBASE BYTE COMPOSITION (PUBLIC ORIGINAL REPOS)</text>
  <text x="824" y="166" text-anchor="end" class="mono" font-size="9.2" letter-spacing="0.6" fill="{t['muted']}">PRIMARY: C# / .NET 10 · ASTRO · JS/TS · PYTHON</text>
  <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="1.5" fill="{t['bar_track']}"/>
  {''.join(segs)}
  {''.join(legend)}
  {corner_marks(w, h, t['border_strong'], size=8, inset=1)}
</svg>"""


def render_chip_row(chips: list[str], x_start: float, y: float, t: dict[str, str], font_size: float = 9.2, max_x: float = 999.0) -> str:
    cx = x_start
    out = []
    char_w = font_size * 0.61
    for label in chips:
        cw = round(len(label) * char_w + 13, 1)
        if cx + cw > max_x:
            raise ValueError(f"Chip row overflows max_x={max_x} at chip '{label}' (end={cx + cw:.1f})")
        out.append(
            f'<rect x="{cx:.1f}" y="{y:.1f}" width="{cw}" height="20" rx="3" fill="{t["chip_bg"]}" stroke="{t["chip_border"]}" stroke-width="1"/>'
            f'<text x="{cx + cw/2:.1f}" y="{y + 13.4:.1f}" text-anchor="middle" class="mono" font-size="{font_size}" fill="{t["ink2"]}">{esc(label)}</text>'
        )
        cx += cw + 5.5
    return "".join(out)


def render_card_nothing(stats: dict[str, Any], theme: str) -> str:
    t = THEMES[theme]
    w, h = 848, 214
    chips = ["C#/.NET 10", "WPF", "llama.cpp", "UIA3/CDP", "Whisper", "SD Vulkan", "MCP"]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Nothing v2.6.0 — Open-source Windows 10/11 desktop AI assistant">
  <defs>
    <pattern id="ngrid-{theme}" width="16" height="16" patternUnits="userSpaceOnUse">
      <path d="M 16 0 L 0 0 0 16" fill="none" stroke="{t['border_soft']}" stroke-width="0.6"/>
    </pattern>
    <style>
      .sans {{ font-family: {FONT_SANS}; }}
      .mono {{ font-family: {FONT_MONO}; }}
      @media (prefers-reduced-motion: no-preference) {{
        .flow {{ stroke-dasharray: 4 4; animation: flow 2.4s linear infinite; }}
        .n1 {{ animation: nodePulse 3.6s ease-in-out infinite 0s; }}
        .n2 {{ animation: nodePulse 3.6s ease-in-out infinite 0.9s; }}
        .n3 {{ animation: nodePulse 3.6s ease-in-out infinite 1.8s; }}
        .n4 {{ animation: nodePulse 3.6s ease-in-out infinite 2.7s; }}
      }}
      @keyframes flow {{ to {{ stroke-dashoffset: -16; }} }}
      @keyframes nodePulse {{ 0%,100% {{ opacity: 0.35; }} 50% {{ opacity: 1; }} }}
    </style>
  </defs>

  <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="6" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1"/>
  <!-- Right architectural diagram panel -->
  <rect x="526" y="1" width="321" height="{h-2}" rx="5" fill="{t['bg_alt']}"/>
  <rect x="526" y="1" width="321" height="{h-2}" rx="5" fill="url(#ngrid-{theme})" opacity="0.65"/>
  <line x1="526" y1="0" x2="526" y2="{h}" stroke="{t['border']}" stroke-width="1"/>

  <!-- Left copy -->
  <rect x="26" y="22" width="128" height="20" rx="3" fill="{t['accent']}"/>
  <text x="90" y="35.5" text-anchor="middle" class="mono" font-size="9.5" font-weight="700" letter-spacing="0.9" fill="{t['accent_inv']}">FLAGSHIP · SHIPPED</text>
  <text x="166" y="35.5" class="mono" font-size="10" letter-spacing="0.6" fill="{t['muted']}">MIT · {esc(stats['nothing_tag'])} · {stats['nothing_releases']} RELEASES</text>

  <text x="26" y="76" class="sans" font-size="29" font-weight="700" letter-spacing="-0.8" fill="{t['ink']}">Nothing</text>
  <text x="148" y="74" class="mono" font-size="11.5" fill="{t['muted']}">↗ github.com/Navdeesh-Official/Nothing</text>

  <text x="26" y="102" class="sans" font-size="12.5" fill="{t['ink2']}">Open-source Windows 10/11 desktop AI suite: offline llama.cpp GGUF on 4 GB VRAM,</text>
  <text x="26" y="120" class="sans" font-size="12.5" fill="{t['ink2']}">4-tier Computer Use, ChatGPT OAuth PKCE, 250-page docs, editable Office decks,</text>
  <text x="26" y="138" class="sans" font-size="12.5" fill="{t['ink2']}">bundled Whisper voice, local Stable Diffusion &amp; loopback MCP server.</text>

  <!-- Tech chips -->
  {render_chip_row(chips, 26, 152, t, font_size=9.1, max_x=504)}

  <!-- Verified metrics strip -->
  <line x1="26" y1="184" x2="500" y2="184" stroke="{t['border_soft']}" stroke-width="1"/>
  <text x="26" y="200" class="mono" font-size="9.8" fill="{t['ink3']}"><tspan fill="{t['ink']}" font-weight="600">{stats['nothing_downloads']}</tspan> downloads  ·  <tspan fill="{t['ink']}" font-weight="600">{stats['nothing_commits']}</tspan> commits  ·  <tspan fill="{t['ink']}" font-weight="600">143/143</tspan> checks  ·  <tspan fill="{t['ink']}" font-weight="600">0</tspan> telemetry</text>

  <!-- Right 4-tier architecture diagram -->
  <text x="548" y="26" class="mono" font-size="9" letter-spacing="1.0" fill="{t['muted']}">4-TIER EXECUTION PIPELINE</text>
  <circle cx="820" cy="22.5" r="2.8" fill="{t['signal']}"/>

  <!-- Connectors -->
  <line x1="686" y1="70" x2="686" y2="82" stroke="{t['border_strong']}" stroke-width="1.2" class="flow"/>
  <line x1="686" y1="112" x2="686" y2="124" stroke="{t['border_strong']}" stroke-width="1.2" class="flow"/>
  <line x1="686" y1="154" x2="686" y2="166" stroke="{t['border_strong']}" stroke-width="1.2" class="flow"/>

  <!-- Nodes -->
  <g>
    <rect x="548" y="40" width="276" height="30" rx="4" fill="{t['surface']}" stroke="{t['border_strong']}" stroke-width="1"/>
    <circle cx="561" cy="55" r="2.6" fill="{t['ink']}" class="n1"/>
    <text x="572" y="58.5" class="mono" font-size="9.5" font-weight="600" fill="{t['ink']}">01 PERCEPTION</text>
    <text x="812" y="58.5" text-anchor="end" class="mono" font-size="9.2" fill="{t['ink3']}">UIA3 · CDP · OCR · SoM</text>
  </g>
  <g>
    <rect x="548" y="82" width="276" height="30" rx="4" fill="{t['surface']}" stroke="{t['border_strong']}" stroke-width="1"/>
    <circle cx="561" cy="97" r="2.6" fill="{t['ink']}" class="n2"/>
    <text x="572" y="100.5" class="mono" font-size="9.5" font-weight="600" fill="{t['ink']}">02 GUARD</text>
    <text x="812" y="100.5" text-anchor="end" class="mono" font-size="9.2" fill="{t['ink3']}">Blackout · &lt;untrusted&gt;</text>
  </g>
  <g>
    <rect x="548" y="124" width="276" height="30" rx="4" fill="{t['surface']}" stroke="{t['border_strong']}" stroke-width="1"/>
    <circle cx="561" cy="139" r="2.6" fill="{t['ink']}" class="n3"/>
    <text x="572" y="142.5" class="mono" font-size="9.5" font-weight="600" fill="{t['ink']}">03 INFERENCE</text>
    <text x="812" y="142.5" text-anchor="end" class="mono" font-size="9.2" fill="{t['ink3']}">llama.cpp · OAuth · SD</text>
  </g>
  <g>
    <rect x="548" y="166" width="276" height="30" rx="4" fill="{t['surface']}" stroke="{t['border_strong']}" stroke-width="1"/>
    <circle cx="561" cy="181" r="2.6" fill="{t['signal']}" class="n4"/>
    <text x="572" y="184.5" class="mono" font-size="9.5" font-weight="600" fill="{t['ink']}">04 LOOPBACK</text>
    <text x="812" y="184.5" text-anchor="end" class="mono" font-size="9.2" fill="{t['ink3']}">/v1 · /mcp · /mcp/cu</text>
  </g>

  {corner_marks(w, h, t['border_strong'], size=8, inset=1)}
</svg>"""


def render_card_jee(theme: str) -> str:
    t = THEMES[theme]
    w, h = 412, 212
    # Beat-sync stylized waveform bars
    heights = [8, 16, 26, 14, 30, 22, 12, 28, 34, 18, 24, 10, 26, 20, 14, 28, 16, 10, 22, 12]
    bars = []
    bx = 22
    for i, bh in enumerate(heights):
        by = 148 + (34 - bh) / 2
        dur = 1.6 + (i % 5) * 0.28
        fill = t["ink"] if i % 4 == 0 else (t["ink3"] if i % 2 == 0 else t["border_strong"])
        bars.append(
            f'<rect class="eq" x="{bx}" y="{by:.1f}" width="4" height="{bh}" rx="1.5" fill="{fill}" style="animation-duration:{dur:.2f}s; animation-delay:{(i*0.09):.2f}s;"/>'
        )
        bx += 7.5
    chips = ["Electron", "Python", "Manim CE", "SymPy", "FTS5", "MCP"]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="JEE Visualizer v0.3.0 — Electron + Python verified explainer video pipeline">
  <defs>
    <style>
      .sans {{ font-family: {FONT_SANS}; }}
      .mono {{ font-family: {FONT_MONO}; }}
      @media (prefers-reduced-motion: no-preference) {{
        .eq {{ transform-box: fill-box; transform-origin: center; animation: eqPulse 2s ease-in-out infinite; }}
      }}
      @keyframes eqPulse {{ 0%,100% {{ transform: scaleY(1); }} 50% {{ transform: scaleY(0.55); }} }}
    </style>
  </defs>
  <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="6" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1"/>
  <text x="22" y="27" class="mono" font-size="9.2" font-weight="600" letter-spacing="0.9" fill="{t['muted']}">SYSTEM 02 // MEDIA PIPELINE · v0.3.0</text>
  <text x="390" y="27" text-anchor="end" class="mono" font-size="11" fill="{t['muted']}">↗</text>

  <text x="22" y="57" class="sans" font-size="22" font-weight="700" letter-spacing="-0.6" fill="{t['ink']}">JEE Visualizer</text>
  <text x="22" y="79" class="sans" font-size="12" fill="{t['ink2']}">Turns JEE problems into SymPy-verified, beat-synced</text>
  <text x="22" y="96" class="sans" font-size="12" fill="{t['ink2']}">1080p30 Manim CE &amp; HyperFrames explainer videos.</text>

  {render_chip_row(chips, 22, 110, t, font_size=9.0, max_x=390)}

  <!-- Beat-sync visual strip -->
  <line x1="22" y1="142" x2="390" y2="142" stroke="{t['border_soft']}" stroke-width="1"/>
  {''.join(bars)}
  <text x="390" y="162" text-anchor="end" class="mono" font-size="9.8" font-weight="600" fill="{t['ink']}">48 kHz · ≤ 40 ms</text>
  <text x="390" y="176" text-anchor="end" class="mono" font-size="9" fill="{t['muted']}">1,600 samples / frame</text>

  <text x="22" y="198" class="mono" font-size="9.2" fill="{t['ink3']}">edge-tts · FFmpeg · DPAPI · stdio MCP</text>
  {corner_marks(w, h, t['border_strong'], size=8, inset=1)}
</svg>"""


def render_card_nullauth(theme: str) -> str:
    t = THEMES[theme]
    w, h = 412, 212
    podiums = [
        ("#1", "TallDwarf", 34, True),
        ("#1", "Xenium", 30, True),
        ("#2", "Breach@trix", 24, False),
        ("#3", "WATCHLIST", 19, False),
        ("#3", "MythX", 19, False),
    ]
    bars = []
    bx = 22
    for rank, label, bh, top in podiums:
        by = 149 + (34 - bh)
        fill = t["ink"] if top else t["chip_bg"]
        stroke = t["ink"] if top else t["border_strong"]
        txt_fill = t["accent_inv"] if top else t["ink"]
        bars.append(
            f'<rect x="{bx}" y="{by}" width="64" height="{bh}" rx="2" fill="{fill}" stroke="{stroke}" stroke-width="1"/>'
            f'<text x="{bx + 32}" y="{by + bh - 6}" text-anchor="middle" class="mono" font-size="9.3" font-weight="700" fill="{txt_fill}">{rank}</text>'
            f'<text x="{bx + 32}" y="198" text-anchor="middle" class="mono" font-size="8.6" fill="{t["muted"]}">{esc(label)}</text>'
        )
        bx += 76
    chips = ["Next.js", "TS", "Prisma", "Playwright", "OSINT", "Web"]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Null Authority — Two-operator CTF collective and writeup archive">
  <defs>
    <style>
      .sans {{ font-family: {FONT_SANS}; }}
      .mono {{ font-family: {FONT_MONO}; }}
    </style>
  </defs>
  <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="6" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1"/>
  <text x="22" y="27" class="mono" font-size="9.2" font-weight="600" letter-spacing="0.9" fill="{t['muted']}">SYSTEM 03 // CTF COLLECTIVE · VOIDKERNEL</text>
  <text x="390" y="27" text-anchor="end" class="mono" font-size="11" fill="{t['muted']}">↗</text>

  <text x="22" y="57" class="sans" font-size="22" font-weight="700" letter-spacing="-0.6" fill="{t['ink']}">Null Authority</text>
  <text x="22" y="79" class="sans" font-size="12" fill="{t['ink2']}">Two-operator CTF squad with Nabeel (RootGenius).</text>
  <text x="22" y="96" class="sans" font-size="12" fill="{t['ink2']}">30-flag TallDwarf archive live at nullauthority.live.</text>

  {render_chip_row(chips, 22, 110, t, font_size=9.0, max_x=390)}

  <!-- Podium bars -->
  <line x1="22" y1="142" x2="390" y2="142" stroke="{t['border_soft']}" stroke-width="1"/>
  {''.join(bars)}
  {corner_marks(w, h, t['border_strong'], size=8, inset=1)}
</svg>"""


def render_activity(stats: dict[str, Any], theme: str) -> str:
    t = THEMES[theme]
    w, h = 848, 250
    weeks = stats["weeks"]
    n_weeks = len(weeks)
    pitch = 13.8
    cell = 11.0
    grid_w = n_weeks * pitch - (pitch - cell)
    x0 = (w - grid_w) / 2 + 12
    y0 = 60

    def bucket(cnt: int) -> int:
        if cnt == 0:
            return 0
        if cnt <= 2:
            return 1
        if cnt <= 6:
            return 2
        if cnt <= 19:
            return 3
        return 4

    cells = []
    month_labels = []
    seen_months: set[str] = set()
    last_month_x = 0.0
    latest_pos = (x0, y0)
    for wi, week in enumerate(weeks):
        wx = x0 + wi * pitch
        for di, day in enumerate(week["contributionDays"]):
            date_str = day["date"]
            dt_obj = dt.date.fromisoformat(date_str)
            row = (dt_obj.weekday() + 1) % 7  # Sun=0..Sat=6 matching GitHub calendar
            cy = y0 + row * pitch
            cnt = int(day["contributionCount"])
            lvl = bucket(cnt)
            fill = t["heat"][lvl]
            stroke = f' stroke="{t["border_soft"]}" stroke-width="0.6"' if lvl == 0 else ""
            cells.append(
                f'<rect x="{wx:.1f}" y="{cy:.1f}" width="{cell}" height="{cell}" rx="2" fill="{fill}"{stroke}>'
                f'<title>{esc(date_str)}: {cnt} contributions</title></rect>'
            )
            if date_str == stats["last_date"]:
                latest_pos = (wx + cell / 2, cy + cell / 2)
            ym = date_str[:7]
            if dt_obj.day <= 7 and ym not in seen_months and (not last_month_x or wx - last_month_x >= 32):
                seen_months.add(ym)
                last_month_x = wx
                month_labels.append(
                    f'<text x="{wx:.1f}" y="{y0 - 9}" class="mono" font-size="8.8" fill="{t["muted"]}">{dt_obj.strftime("%b").upper()}</text>'
                )

    day_ticks = [
        (1, "M"),
        (3, "W"),
        (5, "F"),
    ]
    tick_svg = [
        f'<text x="{x0 - 9:.1f}" y="{y0 + row * pitch + 8.5:.1f}" text-anchor="end" class="mono" font-size="8.5" fill="{t["muted"]}">{lbl}</text>'
        for row, lbl in day_ticks
    ]

    # Dynamic month labels from contribution calendar
    months_order = sorted(stats["monthly"].keys())
    if len(months_order) < 2:
        months_order = [f"2026-{m:02d}" for m in range(1, 13)] + ["2027-01"]
    m_vals = [stats["monthly"].get(m, 0) for m in months_order]
    m_max = max(m_vals) or 1
    chart_x, chart_w, chart_base, chart_h = 24.0, 800.0, 224.0, 34.0
    step_x = chart_w / (len(months_order) - 1)
    pts = []
    for i, val in enumerate(m_vals):
        px = chart_x + i * step_x
        py = chart_base - (val / m_max) * chart_h
        pts.append((px, py, val, months_order[i]))
    line_d = "M " + " L ".join(f"{p[0]:.1f} {p[1]:.1f}" for p in pts)
    area_d = line_d + f" L {pts[-1][0]:.1f} {chart_base:.1f} L {pts[0][0]:.1f} {chart_base:.1f} Z"
    peak_pt = max(pts, key=lambda p: p[2])

    def fmt_ym(ym: str) -> str:
        y_s, m_s = ym.split("-")
        return dt.date(int(y_s), int(m_s), 1).strftime("%b '%y").upper()

    first_lbl = fmt_ym(months_order[0])
    mid_idx = len(months_order) // 2 - 1
    mid_lbl = fmt_ym(months_order[mid_idx])
    peak_lbl = fmt_ym(peak_pt[3])
    last_lbl = fmt_ym(months_order[-1])
    peak_month_name = dt.date(int(peak_pt[3][:4]), int(peak_pt[3][5:7]), 1).strftime("%b").upper()

    # Legend swatches
    leg_svg = []
    lx = w - 24 - 5 * 14 - 30
    leg_svg.append(f'<text x="{lx - 6}" y="22" text-anchor="end" class="mono" font-size="8.8" fill="{t["muted"]}">LESS</text>')
    for i, c in enumerate(t["heat"]):
        leg_svg.append(f'<rect x="{lx + i*14}" y="13.5" width="10" height="10" rx="2" fill="{c}" stroke="{t["border_soft"]}" stroke-width="0.6"/>')
    leg_svg.append(f'<text x="{lx + 5*14 + 4}" y="22" class="mono" font-size="8.8" fill="{t["muted"]}">MORE</text>')

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="2026 to 2027 GitHub contribution heatmap and monthly momentum">
  <defs>
    <linearGradient id="area-{theme}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{t['curve_fill_top']}" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="{t['curve_fill_top']}" stop-opacity="0.01"/>
    </linearGradient>
    <style>
      .mono {{ font-family: {FONT_MONO}; }}
      @media (prefers-reduced-motion: no-preference) {{
        .live-ring {{ transform-origin: {latest_pos[0]:.1f}px {latest_pos[1]:.1f}px; animation: beat 2.4s ease-out infinite; }}
      }}
      @keyframes beat {{ 0% {{ transform: scale(1); opacity: 0.85; }} 100% {{ transform: scale(2.4); opacity: 0; }} }}
    </style>
  </defs>

  <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="6" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1"/>
  <rect x="1" y="1" width="{w-2}" height="34" rx="5" fill="{t['bg_alt']}"/>
  <line x1="0" y1="35" x2="{w}" y2="35" stroke="{t['border']}" stroke-width="1"/>
  <text x="24" y="21.5" class="mono" font-size="9.5" font-weight="600" letter-spacing="1.2" fill="{t['ink3']}">02 // CONTRIBUTION LANDSCAPE</text>
  {''.join(leg_svg)}

  <!-- Heatmap -->
  {''.join(month_labels)}
  {''.join(tick_svg)}
  {''.join(cells)}
  <circle cx="{latest_pos[0]:.1f}" cy="{latest_pos[1]:.1f}" r="5.5" fill="none" stroke="{t['signal']}" stroke-width="1.3" class="live-ring"/>

  <!-- Divider + momentum curve -->
  <line x1="24" y1="169" x2="824" y2="169" stroke="{t['border_soft']}" stroke-width="1"/>
  <text x="24" y="185" class="mono" font-size="9" letter-spacing="0.9" fill="{t['muted']}">MONTHLY VELOCITY · {first_lbl} → {last_lbl}</text>
  <text x="824" y="185" text-anchor="end" class="mono" font-size="9.2" fill="{t['ink2']}">{peak_month_name} SPRINT: <tspan fill="{t['ink']}" font-weight="600">{peak_pt[2]}</tspan> contributions · PEAK DAY: <tspan fill="{t['ink']}" font-weight="600">{stats['peak_day']['contributionCount']}</tspan> ({esc(stats['peak_day']['date'])})</text>
  <line x1="{chart_x}" y1="{chart_base}" x2="{chart_x + chart_w}" y2="{chart_base}" stroke="{t['border']}" stroke-width="1"/>
  <path d="{area_d}" fill="url(#area-{theme})"/>
  <path d="{line_d}" fill="none" stroke="{t['ink']}" stroke-width="1.6" stroke-linejoin="round"/>
  <circle cx="{peak_pt[0]:.1f}" cy="{peak_pt[1]:.1f}" r="3.2" fill="{t['ink']}"/>
  <circle cx="{pts[-1][0]:.1f}" cy="{pts[-1][1]:.1f}" r="2.8" fill="{t['signal']}"/>
  <text x="24" y="238" class="mono" font-size="8.6" fill="{t['muted']}">{first_lbl}</text>
  <text x="{pts[mid_idx][0]:.1f}" y="238" text-anchor="middle" class="mono" font-size="8.6" fill="{t['muted']}">{mid_lbl}</text>
  <text x="{peak_pt[0]:.1f}" y="238" text-anchor="middle" class="mono" font-size="8.6" fill="{t['ink2']}">{peak_lbl}</text>
  <text x="824" y="238" text-anchor="end" class="mono" font-size="8.6" fill="{t['muted']}">{last_lbl}</text>
  {corner_marks(w, h, t['border_strong'], size=8, inset=1)}
</svg>"""


def render_stack(theme: str) -> str:
    t = THEMES[theme]
    w, h = 848, 228
    groups = [
        (
            "01 // LOCAL AI, MEDIA & DATA",
            [
                "llama.cpp / llama-server",
                "Quantized GGUF Inference",
                "Whisper & Parakeet TDT",
                "Model Context Protocol (MCP)",
                "Manim CE & SymPy",
                "FFmpeg & edge-tts",
                "NumPy · Pandas · Matplotlib",
            ],
        ),
        (
            "02 // LANGUAGES & SYSTEMS",
            [
                "C# / .NET 10 (WPF)",
                "Python",
                "TypeScript / JavaScript",
                "Electron · Vite · Astro",
                "Next.js · Prisma · Tailwind",
                "SQLite + FTS5 · Playwright",
                "Three.js / WebGL 2",
            ],
        ),
        (
            "03 // PLATFORMS & SECURITY",
            [
                "Windows UIA3 · WinRT OCR",
                "Windows DPAPI · Blackout",
                "Chrome DevTools Protocol",
                "OAuth 2.0 PKCE",
                "Linux & Automation",
                "Web Exploitation · OSINT",
                "Forensics · Reverse Eng.",
            ],
        ),
    ]
    cw = w / 3
    cols_svg = []
    for idx, (title, items) in enumerate(groups):
        x = idx * cw
        if idx > 0:
            cols_svg.append(f'<line x1="{x:.1f}" y1="35" x2="{x:.1f}" y2="{h}" stroke="{t["border"]}" stroke-width="1"/>')
        cols_svg.append(f'<text x="{x + 22:.1f}" y="58" class="mono" font-size="9.5" font-weight="600" letter-spacing="0.8" fill="{t["ink"]}">{esc(title)}</text>')
        cols_svg.append(f'<line x1="{x + 22:.1f}" y1="67" x2="{x + cw - 22:.1f}" y2="67" stroke="{t["border_soft"]}" stroke-width="1"/>')
        iy = 89
        for item in items:
            cols_svg.append(
                f'<rect x="{x + 22:.1f}" y="{iy - 6.5:.1f}" width="4" height="4" rx="0.5" fill="{t["ink3"]}"/>'
                f'<text x="{x + 34:.1f}" y="{iy:.1f}" class="mono" font-size="10.4" fill="{t["ink2"]}">{esc(item)}</text>'
            )
            iy += 21.5

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Technical stack and capability specification matrix">
  <defs>
    <style>
      .mono {{ font-family: {FONT_MONO}; }}
    </style>
  </defs>
  <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="6" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1"/>
  <rect x="1" y="1" width="{w-2}" height="34" rx="5" fill="{t['bg_alt']}"/>
  <line x1="0" y1="35" x2="{w}" y2="35" stroke="{t['border']}" stroke-width="1"/>
  <text x="22" y="21.5" class="mono" font-size="9.5" font-weight="600" letter-spacing="1.2" fill="{t['ink3']}">05 // STACK &amp; CAPABILITY SPEC</text>
  <text x="826" y="21.5" text-anchor="end" class="mono" font-size="9.5" letter-spacing="0.8" fill="{t['muted']}">SYNCED WITH NAVDEESH-OFFICIAL.GITHUB.IO</text>
  {''.join(cols_svg)}
  {corner_marks(w, h, t['border_strong'], size=8, inset=1)}
</svg>"""


def render_footer(stats: dict[str, Any], theme: str) -> str:
    t = THEMES[theme]
    w, h = 848, 60
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Colophon and contact signature">
  <defs>
    <style>
      .mono {{ font-family: {FONT_MONO}; }}
      @media (prefers-reduced-motion: no-preference) {{
        .fpulse {{ animation: fp 2.8s ease-in-out infinite; }}
      }}
      @keyframes fp {{ 0%,100% {{ opacity: 1; }} 50% {{ opacity: 0.4; }} }}
    </style>
  </defs>
  <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="6" fill="{t['bg_alt']}" stroke="{t['border']}" stroke-width="1"/>
  <circle cx="28" cy="30" r="3" fill="{t['signal']}" class="fpulse"/>
  <text x="40" y="33.5" class="mono" font-size="10.2" fill="{t['ink2']}">navdeesh-official.github.io  ·  nullauthority.live  ·  navdeesh.official@gmail.com</text>
  <text x="824" y="33.5" text-anchor="end" class="mono" font-size="9.5" letter-spacing="0.6" fill="{t['muted']}">SELF-HOSTED SVGS · {esc(stats['last_date'])}</text>
  {corner_marks(w, h, t['border_strong'], size=7, inset=1)}
</svg>"""


def build_all(stats: dict[str, Any]) -> None:
    for theme in ("dark", "light"):
        write_svg("hero", theme, render_hero(stats, theme))
        for slug, label, width, primary, icon in NAV_PILLS:
            write_svg(slug, theme, render_nav_pill(label, icon, width, theme, primary=primary))
        write_svg("telemetry", theme, render_telemetry(stats, theme))
        write_svg("card-nothing", theme, render_card_nothing(stats, theme))
        write_svg("card-jee", theme, render_card_jee(theme))
        write_svg("card-nullauth", theme, render_card_nullauth(theme))
        write_svg("activity", theme, render_activity(stats, theme))
        write_svg("stack", theme, render_stack(theme))
        write_svg("footer", theme, render_footer(stats, theme))
    print(f"Generated {len(list(ASSETS.glob('*.svg')))} SVG assets in {ASSETS}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build GitHub profile SVGs")
    parser.add_argument("--input", type=Path, help="Path to saved GitHub GraphQL JSON")
    parser.add_argument("--fetch", action="store_true", help="Fetch live data via gh CLI")
    parser.add_argument("--nothing-downloads", type=int, default=113)
    parser.add_argument("--nothing-releases", type=int, default=11)
    args = parser.parse_args()

    if args.fetch:
        data, meta = fetch_live_data()
    elif args.input:
        data = json.loads(args.input.read_text(encoding="utf-8-sig"))
        meta = {
            "nothing_downloads": args.nothing_downloads,
            "nothing_release_count": args.nothing_releases,
            "nothing_latest_tag": "v2.6.0",
        }
    else:
        print("Pass --fetch or --input <file.json>", file=sys.stderr)
        return 1

    stats = extract_stats(data, meta)
    build_all(stats)
    print(
        json.dumps(
            {
                "total_contributions": stats["total_contributions"],
                "commits": stats["commits"],
                "nothing_tag": stats["nothing_tag"],
                "nothing_downloads": stats["nothing_downloads"],
                "nothing_commits": stats["nothing_commits"],
                "merged_prs": stats["merged_prs"],
                "open_prs": stats["open_prs"],
                "hex_issues": stats["hex_issues"],
                "hex_closed": stats["hex_closed"],
                "top_langs": [(n, round(p, 2)) for n, _, p in stats["top_langs"]],
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
