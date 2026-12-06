#!/usr/bin/env python3
"""Génère les cartes SVG (avec polices .woff2 embarquées) et le README.md du profil @gpenessot.

Usage :
  python scripts/build_profile.py                # Régénère tous les SVG + README.md (stats live)
  python scripts/build_profile.py --offline      # Utilise scripts/stats_cache.json sans appel réseau
  python scripts/build_profile.py --stats-only   # Met uniquement à jour assets/github-stats.svg
"""

from __future__ import annotations

import argparse
import base64
import html
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
STATS_CACHE_PATH = ROOT / "scripts" / "stats_cache.json"

GITHUB_USER = "gpenessot"
BADGE_STYLE = "flat"
BADGE_BG = "141417"

FONT_BODY = "'Geist', ui-sans-serif, system-ui, -apple-system, sans-serif"
FONT_SERIF = "'Instrument Serif', Georgia, 'Times New Roman', serif"
FONT_MONO = "'JetBrains Mono', ui-monospace, 'Cascadia Code', Consolas, monospace"

ICON_LINKEDIN = (
    "M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037"
    "-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046"
    "c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286z"
    "M5.337 7.433a2.062 2.062 0 0 1-2.063-2.065 2.064 2.064 0 1 1 2.063 2.065z"
    "m1.782 13.019H3.555V9h3.564v11.452z"
    "M22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24"
    "h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z"
)

ICON_SUBSTACK = (
    "M22.539 8.242H1.46V5.406h21.08v2.836z"
    "M1.46 10.812V24L12 18.11 22.54 24V10.812H1.46z"
    "M22.54 0H1.46v2.836h21.08V0z"
)

MARIMO_LOGO_B64 = (
    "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"
)

STACK_ROWS: list[tuple[str, str, str, list[tuple[str, str, str | None, str | None]]]] = [
    (
        "cat-donnees.svg",
        "Données",
        "#a78bfa",
        [
            ("Python", "Python", "python", "FFD43B"),
            ("Polars", "Polars", "polars", "0075FF"),
            ("DuckDB", "DuckDB", "duckdb", "FFF000"),
            ("SQL", "SQL", None, None),
            ("PostgreSQL", "PostgreSQL", "postgresql", "4169E1"),
        ],
    ),
    (
        "cat-apps.svg",
        "Apps et publication",
        "#e879f9",
        [
            ("Streamlit", "Streamlit", "streamlit", "FF4B4B"),
            ("FastAPI", "FastAPI", "fastapi", "009688"),
            ("Quarto", "Quarto", "quarto", "75AADB"),
            ("marimo", "marimo", "custom-marimo", None),
        ],
    ),
    (
        "cat-qualite.svg",
        "Qualité et prod",
        "#34d399",
        [
            ("uv", "uv", "uv", "DE5FE9"),
            ("Ruff", "Ruff", "ruff", "D7FF64"),
            ("pytest", "pytest", "pytest", "0A9EDC"),
            ("pre-commit", "pre--commit", "precommit", "FAB040"),
            ("Pydantic", "Pydantic", "pydantic", "E92063"),
            ("Git", "Git", "git", "F03C2E"),
            ("Docker", "Docker", "docker", "6172FF"),
            ("GitHub Actions", "GitHub_Actions", "githubactions", "2088FF"),
        ],
    ),
    (
        "cat-ia.svg",
        "IA",
        "#fbbf24",
        [
            ("Claude Code", "Claude_Code", "claude", "D97757"),
        ],
    ),
]

OPEN_SOURCE = [
    {
        "file": "os-streamlitturbo.svg",
        "name": "StreamlitTurbo",
        "sub": "gpenessot/StreamlitTurbo",
        "l1": "Génère un projet Streamlit pro en 30 secondes :",
        "l2": "architecture propre, thème, uv, ruff.",
        "tags": "Streamlit · uv · Ruff",
        "highlight": True,
        "url": "https://github.com/gpenessot/StreamlitTurbo",
    },
    {
        "file": "os-keep-alive.svg",
        "name": "streamlit-keep-alive",
        "sub": "gpenessot/streamlit-keep-alive",
        "l1": "Empêche la mise en veille de tes apps sur",
        "l2": "Streamlit Community Cloud, via GitHub Actions.",
        "tags": "GitHub Actions · Streamlit Cloud",
        "highlight": False,
        "url": "https://github.com/gpenessot/streamlit-keep-alive",
    },
]

RESOURCES = [
    {
        "file": "res-bi-2nd.svg",
        "title": "business-intelligence-with-python-2nd-edition",
        "desc": "Le code de la 2e édition : uv, DuckDB, dbt, Streamlit, Quarto",
        "tag": "2e éd.",
        "accent": "#a78bfa",
        "url": "https://github.com/gpenessot/business-intelligence-with-python-2nd-edition",
        "mono": True,
    },
    {
        "file": "res-bi-1st.svg",
        "title": "business_intelligence_with_python",
        "desc": "Le code de la 1re édition, chapitre par chapitre",
        "tag": "1re éd.",
        "accent": "#a1a1aa",
        "url": "https://github.com/gpenessot/business_intelligence_with_python",
        "mono": True,
    },
    {
        "file": "res-git-survie.svg",
        "title": "Git Survie",
        "desc": "Les 20 % de Git qui couvrent 80 % du travail réel",
        "tag": "Interactif",
        "accent": "#34d399",
        "url": "https://www.mes-formations-data.fr/git-survie",
        "mono": False,
    },
    {
        "file": "res-portfolio.svg",
        "title": "pimp-your-portfolio",
        "desc": "15 idées de projets data pour un portfolio pro",
        "tag": "Portfolio",
        "accent": "#a1a1aa",
        "url": "https://github.com/gpenessot/pimp-your-portfolio",
        "mono": True,
    },
    {
        "file": "res-dirty.svg",
        "title": "awesome-dirty-datasets",
        "desc": "20+ jeux de données volontairement sales pour le nettoyage",
        "tag": "Datasets",
        "accent": "#a1a1aa",
        "url": "https://github.com/gpenessot/awesome-dirty-datasets",
        "mono": True,
    },
    {
        "file": "res-git-starter.svg",
        "title": "git-for-analysts-starter",
        "desc": "Template pour mettre ses analyses sous Git proprement",
        "tag": "Template",
        "accent": "#a1a1aa",
        "url": "https://github.com/gpenessot/git-for-analysts-starter",
        "mono": True,
    },
    {
        "file": "res-api.svg",
        "title": "api-pour-analystes",
        "desc": "Exposer ses données en API avec FastAPI, Polars et Streamlit",
        "tag": "FastAPI",
        "accent": "#a1a1aa",
        "url": "https://github.com/gpenessot/api-pour-analystes",
        "mono": True,
    },
    {
        "file": "res-template.svg",
        "title": "data-analyst-template",
        "desc": "Structure de projet data analyst prête pour la production",
        "tag": "Template",
        "accent": "#a1a1aa",
        "url": "https://github.com/gpenessot/data-analyst-template",
        "mono": True,
    },
]

FORMATIONS = [
    {
        "file": "form-streamlit.svg",
        "title": "Streamlit Unleashed",
        "desc": "Des apps data production-ready, du local au déploiement.",
        "price": "297 €",
        "tag": "Best seller",
        "accent": "#f87171",
        "highlight": True,
        "url": "https://www.mes-formations-data.fr/formation/streamlit-unleashed",
    },
    {
        "file": "form-portfolio.svg",
        "title": "Portfolio Impactant",
        "desc": "Un portfolio data qui ouvre des portes.",
        "price": "249 €",
        "tag": "Carrière",
        "accent": "#e879f9",
        "highlight": False,
        "url": "https://www.mes-formations-data.fr/formation/portfolio-impactant",
    },
    {
        "file": "form-sql.svg",
        "title": "SQL Mastery",
        "desc": "SQL avec DuckDB et Python, 87 exercices, zéro installation.",
        "price": "97 €",
        "tag": "87 exercices",
        "accent": "#fbbf24",
        "highlight": False,
        "url": "https://www.mes-formations-data.fr/formation/sql-mastery-beta",
    },
    {
        "file": "form-shipdata.svg",
        "title": "ShipData",
        "desc": "3 boilerplates Python pour déployer tes premiers projets.",
        "price": "49 €",
        "tag": "Boilerplates",
        "accent": "#34d399",
        "highlight": False,
        "url": "https://www.mes-formations-data.fr/formation/shipdata",
    },
]

SOCIALS = [
    {
        "file": "social-linkedin.svg",
        "k": "LinkedIn",
        "v": "Gaël Penessot",
        "s": "30k+ abonnés",
        "c": "#a78bfa",
        "url": "https://linkedin.com/in/gael-penessot",
        "email": False,
    },
    {
        "file": "social-datagyver.svg",
        "k": "Newsletter",
        "v": "DataGyver",
        "s": "1 500+ abonnés",
        "c": "#e879f9",
        "url": "https://pim.ms/t8Oupvs",
        "email": False,
    },
    {
        "file": "social-email.svg",
        "k": "Contact direct",
        "v": "gael.penessot@data-decision.io",
        "s": "Dijon, France",
        "c": "#34d399",
        "url": "mailto:gael.penessot@data-decision.io",
        "email": True,
    },
]


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def load_font_b64(filename: str) -> str:
    return base64.b64encode((FONTS_DIR / filename).read_bytes()).decode("ascii")


def build_font_css(fonts: dict[str, str], include: tuple[str, ...]) -> str:
    rules: list[str] = []
    if "geist" in include:
        rules.append(
            "@font-face{font-family:'Geist';font-style:normal;font-weight:400 800;"
            f"src:url('data:font/woff2;base64,{fonts['geist']}') format('woff2');}}"
        )
    if "serif" in include:
        rules.append(
            "@font-face{font-family:'Instrument Serif';font-style:italic;font-weight:400;"
            f"src:url('data:font/woff2;base64,{fonts['serif']}') format('woff2');}}"
        )
    if "mono" in include:
        rules.append(
            "@font-face{font-family:'JetBrains Mono';font-style:normal;font-weight:400;"
            f"src:url('data:font/woff2;base64,{fonts['mono']}') format('woff2');}}"
        )
    return "<style>" + "".join(rules) + "</style>"


def fmt_int(n: int) -> str:
    return f"{n:,}".replace(",", " ")


def fetch_graphql_contributions(username: str, token: str) -> dict[str, int] | None:
    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          totalCommitContributions
          totalPullRequestContributions
          totalRepositoriesWithContributedCommits
          contributionCalendar {
            totalContributions
          }
        }
      }
    }
    """
    payload = json.dumps({"query": query, "variables": {"login": username}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "User-Agent": "gpenessot-profile-builder",
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if data.get("errors"):
        return None
    cc = data["data"]["user"]["contributionsCollection"]
    return {
        "commits_12m": int(cc["totalCommitContributions"]),
        "prs_12m": int(cc["totalPullRequestContributions"]),
        "contributions_12m": int(cc["contributionCalendar"]["totalContributions"]),
        "active_repos_12m": int(cc["totalRepositoriesWithContributedCommits"]),
    }


def fetch_github_stats(username: str, cached: dict[str, Any]) -> dict[str, Any]:
    headers = {
        "User-Agent": "gpenessot-profile-builder",
        "Accept": "application/vnd.github+json",
    }
    stats_token = os.environ.get("STATS_TOKEN") or os.environ.get("GH_TOKEN")
    token = stats_token or os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    def get_json(url: str) -> Any:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.loads(resp.read().decode("utf-8"))

    user = get_json(f"https://api.github.com/users/{username}")
    repos: list[dict[str, Any]] = []
    page = 1
    while True:
        batch = get_json(
            f"https://api.github.com/users/{username}/repos?per_page=100&type=owner&page={page}"
        )
        if not batch:
            break
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1

    own_repos = [r for r in repos if not r.get("fork")]
    stars = sum(int(r.get("stargazers_count", 0)) for r in repos)
    forks = sum(int(r.get("forks_count", 0)) for r in repos)
    since_year = int(str(user.get("created_at", "2014"))[:4])

    lang_counts: Counter[str] = Counter()
    for r in own_repos:
        lang = r.get("language")
        if lang:
            lang_counts["Notebooks" if lang == "Jupyter Notebook" else lang] += 1

    total_typed = sum(lang_counts.values()) or 1
    palette = ["#8b5cf6", "#d946ef", "#34d399", "#52525b"]
    top_langs = lang_counts.most_common(3)
    other_count = total_typed - sum(c for _, c in top_langs)

    raw_langs: list[tuple[str, int]] = list(top_langs)
    if other_count > 0:
        raw_langs.append(("Autres", other_count))

    pcts = [round(c * 100 / total_typed) for _, c in raw_langs]
    if pcts:
        diff = 100 - sum(pcts)
        pcts[0] += diff

    languages = [
        {"name": name, "pct": pct, "color": palette[i % len(palette)]}
        for i, ((name, _), pct) in enumerate(zip(raw_langs, pcts))
        if pct > 0
    ]

    top_repos = [
        {
            "name": r["name"],
            "stars": int(r.get("stargazers_count", 0)),
            "forks": int(r.get("forks_count", 0)),
        }
        for r in sorted(
            own_repos,
            key=lambda x: (int(x.get("stargazers_count", 0)), int(x.get("forks_count", 0))),
            reverse=True,
        )[:3]
    ]

    # Les stats commits/PR incluant les repos privés nécessitent un PAT (STATS_TOKEN).
    # Sans STATS_TOKEN, on conserve les compteurs du cache pour ne pas les écraser avec public-only.
    contrib: dict[str, int] = {
        "commits_12m": int(cached.get("commits_12m", 0)),
        "prs_12m": int(cached.get("prs_12m", 0)),
        "contributions_12m": int(cached.get("contributions_12m", 0)),
        "active_repos_12m": int(cached.get("active_repos_12m", 0)),
    }
    if stats_token:
        gql = fetch_graphql_contributions(username, stats_token)
        if gql:
            contrib = gql

    return {
        "username": username,
        "public_repos": int(user.get("public_repos", len(repos))),
        "own_repos": len(own_repos),
        "stars": stars,
        "forks": forks,
        "since_year": since_year,
        **contrib,
        "languages": languages,
        "top_repos": top_repos,
    }


def load_stats(offline: bool) -> dict[str, Any]:
    cached = json.loads(STATS_CACHE_PATH.read_text(encoding="utf-8"))
    if not offline:
        try:
            stats = fetch_github_stats(GITHUB_USER, cached)
            STATS_CACHE_PATH.write_text(
                json.dumps(stats, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            return stats
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            print(f"[warn] GitHub API indisponible ({exc}), repli sur stats_cache.json")
    return cached


def svg_hero_bio(fonts: dict[str, str]) -> str:
    style = build_font_css(fonts, ("geist", "serif"))
    return f"""<svg viewBox="0 0 900 326" width="900" height="326" xmlns="http://www.w3.org/2000/svg">
  <defs>
    {style}
    <pattern id="gGrid" width="48" height="48" patternUnits="userSpaceOnUse">
      <path d="M 48 0 L 0 0 0 48" fill="none" stroke="rgba(139,92,246,0.12)" stroke-width="1"/>
    </pattern>
    <radialGradient id="gGlow" cx="50%" cy="10%" r="65%">
      <stop offset="0%" stop-color="#7c3aed" stop-opacity="0.30"/>
      <stop offset="100%" stop-color="#050508" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="gBrand" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#a78bfa"/>
      <stop offset="100%" stop-color="#d946ef"/>
    </linearGradient>
  </defs>
  <rect x="0.5" y="0.5" width="899" height="325" rx="16" fill="#050508" stroke="#27272a"/>
  <rect x="1" y="1" width="898" height="324" rx="15.5" fill="url(#gGrid)"/>
  <rect x="1" y="1" width="898" height="324" rx="15.5" fill="url(#gGlow)"/>

  <rect x="36" y="28" width="290" height="28" rx="14" fill="rgba(139,92,246,0.12)" stroke="rgba(139,92,246,0.34)"/>
  <circle cx="52" cy="42" r="3.5" fill="#34d399"/>
  <text x="65" y="46" fill="#c4b5fd" font-family="{FONT_BODY}" font-size="12.5" font-weight="500">Gaël Penessot · @gpenessot · Dijon</text>

  <text x="36" y="108" fill="#fafafa" font-family="{FONT_SERIF}" font-style="italic" font-size="48">Mets en prod avec l&apos;IA,</text>
  <text x="36" y="154" fill="url(#gBrand)" font-family="{FONT_BODY}" font-weight="800" font-size="40" letter-spacing="-1.2">sans perdre le contrôle.</text>

  <line x1="36" y1="180" x2="864" y2="180" stroke="#27272a" stroke-width="1"/>

  <text x="36" y="210" fill="#e4e4e7" font-family="{FONT_BODY}" font-size="15.5" font-weight="400">J&apos;aide les data analysts à mettre en prod, avec l&apos;IA, sans perdre le contrôle : du code relu,</text>
  <text x="36" y="234" fill="#e4e4e7" font-family="{FONT_BODY}" font-size="15.5" font-weight="400">des dépôts qu&apos;un autre reprend en dix minutes, des apps qui tournent sans eux.</text>

  <text x="36" y="272" fill="#a1a1aa" font-family="{FONT_BODY}" font-size="13.5" font-weight="400">Formateur Python data (DataScientest, OpenClassrooms, LinkedIn Learning) · Jury chez Simplon</text>
  <text x="36" y="295" fill="#a1a1aa" font-family="{FONT_BODY}" font-size="13.5" font-weight="400">Auteur de <tspan fill="#c4b5fd" font-weight="600">Business Intelligence avec Python</tspan> (ENI Éditions · 600+ ex. · 2e édition mi-décembre 2026)</text>
</svg>
"""


def svg_cta_pill(
    fonts: dict[str, str],
    label: str,
    width: int,
    primary: bool = False,
    icon_path: str | None = None,
    icon_color: str = "#a78bfa",
) -> str:
    style = build_font_css(fonts, ("geist",))
    if primary:
        return f"""<svg viewBox="0 0 {width} 30" width="{width}" height="30" xmlns="http://www.w3.org/2000/svg">
  <defs>
    {style}
    <linearGradient id="ctaV" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#8b5cf6"/>
      <stop offset="100%" stop-color="#7c3aed"/>
    </linearGradient>
  </defs>
  <rect x="0.5" y="0.5" width="{width - 1}" height="29" rx="14.5" fill="url(#ctaV)" stroke="rgba(196,181,253,0.4)"/>
  <text x="{width / 2:g}" y="19" text-anchor="middle" fill="#ffffff" font-family="{FONT_BODY}" font-size="12" font-weight="600">{esc(label)}</text>
</svg>
"""
    icon_svg = (
        f'<svg x="13" y="8.5" width="13" height="13" viewBox="0 0 24 24">'
        f'<path fill="{icon_color}" d="{icon_path}"/></svg>'
        if icon_path
        else ""
    )
    text_x = width / 2 + 8 if icon_path else width / 2
    return f"""<svg viewBox="0 0 {width} 30" width="{width}" height="30" xmlns="http://www.w3.org/2000/svg">
  <defs>{style}</defs>
  <rect x="0.5" y="0.5" width="{width - 1}" height="29" rx="14.5" fill="#0e0e11" stroke="#27272a"/>
  {icon_svg}
  <text x="{text_x:g}" y="19" text-anchor="middle" fill="#e4e4e7" font-family="{FONT_BODY}" font-size="12" font-weight="500">{esc(label)}</text>
</svg>
"""


def svg_github_stats(fonts: dict[str, str], stats: dict[str, Any]) -> str:
    style = build_font_css(fonts, ("geist", "mono"))
    stars = fmt_int(stats["stars"])
    forks = fmt_int(stats["forks"])
    public_repos = fmt_int(stats["public_repos"])
    since_year = stats["since_year"]
    commits_12m = fmt_int(stats["commits_12m"])
    prs_12m = fmt_int(stats["prs_12m"])
    contributions_12m = fmt_int(stats["contributions_12m"])
    active_repos_12m = fmt_int(stats["active_repos_12m"])
    languages = stats["languages"]
    top_repos = stats["top_repos"]

    # Barre segmentée des langages (largeur totale 394px de x=28 à x=422)
    bar_x = 28.0
    total_w = 394.0
    gap = 4.0
    usable_w = total_w - gap * max(len(languages) - 1, 0)
    bar_rects: list[str] = []
    for i, lang in enumerate(languages):
        w = max(8.0, usable_w * lang["pct"] / 100.0)
        if i == len(languages) - 1:
            w = max(8.0, (28.0 + total_w) - bar_x)
        bar_rects.append(
            f'<rect x="{bar_x:.1f}" y="201" width="{w:.1f}" height="7" rx="3.5" fill="{lang["color"]}"/>'
        )
        bar_x += w + gap

    # Légende langages
    legend_x = 32
    legend_parts: list[str] = []
    for lang in languages[:4]:
        legend_parts.append(f'<circle cx="{legend_x}" cy="227" r="3.5" fill="{lang["color"]}"/>')
        legend_parts.append(
            f'<text x="{legend_x + 10}" y="231" fill="#d4d4d8" font-family="{FONT_BODY}" font-size="12">'
            f'{esc(lang["name"])} <tspan fill="#71717a">{lang["pct"]} %</tspan></text>'
        )
        legend_x += max(86, len(lang["name"]) * 8 + 48)

    # Top 3 repos publics les plus étoilés
    max_stars = max((r["stars"] for r in top_repos), default=1) or 1
    repo_colors = ["#8b5cf6", "#a78bfa", "#d946ef"]
    repo_rows: list[str] = []
    for idx, repo in enumerate(top_repos[:3]):
        y_text = 70 + idx * 54
        y_bar = 79 + idx * 54
        display_name = repo["name"]
        if len(display_name) > 29:
            display_name = display_name[:28] + "…"
        fill_w = max(24.0, 402.0 * repo["stars"] / max_stars)
        repo_rows.append(
            f'  <text x="470" y="{y_text}" fill="#fafafa" font-family="{FONT_MONO}" font-size="13" font-weight="600">{esc(display_name)}</text>\n'
            f'  <text x="872" y="{y_text}" text-anchor="end" fill="#fbbf24" font-family="{FONT_MONO}" font-size="12" font-weight="600">{repo["stars"]} étoiles · {repo["forks"]} forks</text>\n'
            f'  <rect x="470" y="{y_bar}" width="402" height="5" rx="2.5" fill="#141417"/>\n'
            f'  <rect x="470" y="{y_bar}" width="{fill_w:.1f}" height="5" rx="2.5" fill="{repo_colors[idx % len(repo_colors)]}"/>'
        )

    return f"""<svg viewBox="0 0 900 250" width="900" height="250" xmlns="http://www.w3.org/2000/svg">
  <defs>{style}</defs>
  <rect x="0.5" y="0.5" width="899" height="249" rx="16" fill="#0e0e11" stroke="#27272a"/>

  <text x="28" y="32" fill="#a78bfa" font-family="{FONT_MONO}" font-size="12">ACTIVITÉ GITHUB · @GPENESSOT</text>

  <rect x="28" y="46" width="192" height="56" rx="10" fill="#141417" stroke="#27272a"/>
  <text x="42" y="71" fill="#fafafa" font-family="{FONT_BODY}" font-size="17" font-weight="800">{stars} étoiles</text>
  <text x="42" y="90" fill="#a1a1aa" font-family="{FONT_BODY}" font-size="12">{forks} forks cumulés</text>

  <rect x="230" y="46" width="192" height="56" rx="10" fill="#141417" stroke="#27272a"/>
  <text x="244" y="71" fill="#fafafa" font-family="{FONT_BODY}" font-size="17" font-weight="800">{public_repos} repos publics</text>
  <text x="244" y="90" fill="#a1a1aa" font-family="{FONT_BODY}" font-size="12">Sur GitHub depuis {since_year}</text>

  <rect x="28" y="110" width="192" height="56" rx="10" fill="#141417" stroke="#27272a"/>
  <text x="42" y="135" fill="#fafafa" font-family="{FONT_BODY}" font-size="17" font-weight="800">{commits_12m} commits</text>
  <text x="42" y="154" fill="#a78bfa" font-family="{FONT_BODY}" font-size="12">Sur les 12 derniers mois</text>

  <rect x="230" y="110" width="192" height="56" rx="10" fill="#141417" stroke="#27272a"/>
  <text x="244" y="135" fill="#fafafa" font-family="{FONT_BODY}" font-size="17" font-weight="800">{prs_12m} pull requests</text>
  <text x="244" y="154" fill="#e879f9" font-family="{FONT_BODY}" font-size="12">{contributions_12m} contributions / an</text>

  <text x="28" y="191" fill="#d4d4d8" font-family="{FONT_BODY}" font-size="12.5" font-weight="600">Langages principaux</text>
  {"".join(bar_rects)}
  {"".join(legend_parts)}

  <line x1="446" y1="22" x2="446" y2="230" stroke="#27272a" stroke-width="1"/>

  <text x="470" y="32" fill="#e879f9" font-family="{FONT_MONO}" font-size="12">REPOS PUBLICS LES PLUS ÉTOILÉS</text>
{chr(10).join(repo_rows)}
  <text x="470" y="231" fill="#71717a" font-family="{FONT_MONO}" font-size="12">{active_repos_12m} dépôts actifs sur les 12 derniers mois</text>
</svg>
"""


def svg_hard_mode(fonts: dict[str, str]) -> str:
    style = build_font_css(fonts, ("geist", "serif", "mono"))
    return f"""<svg viewBox="0 0 900 248" width="900" height="248" xmlns="http://www.w3.org/2000/svg">
  <defs>
    {style}
    <linearGradient id="hmBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#18120e"/>
      <stop offset="100%" stop-color="#0e0e11"/>
    </linearGradient>
  </defs>
  <rect x="0.5" y="0.5" width="899" height="247" rx="16" fill="url(#hmBg)" stroke="#352922"/>

  <rect x="32" y="24" width="214" height="25" rx="12.5" fill="rgba(234,120,43,0.16)" stroke="rgba(234,120,43,0.42)"/>
  <text x="48" y="40.5" fill="#fdba74" font-family="{FONT_BODY}" font-size="11.5" font-weight="700">ANTI-BOOTCAMP · 10 SEMAINES</text>
  <rect x="256" y="24" width="154" height="25" rx="12.5" fill="rgba(255,255,255,0.05)" stroke="#352922"/>
  <text x="272" y="40.5" fill="#d4d4d8" font-family="{FONT_BODY}" font-size="12" font-weight="500">Accompagnement 1:1</text>
  <rect x="420" y="24" width="144" height="25" rx="12.5" fill="rgba(251,191,36,0.10)" stroke="rgba(251,191,36,0.28)"/>
  <text x="436" y="40.5" fill="#fcd34d" font-family="{FONT_BODY}" font-size="12" font-weight="500">2 entrées par mois</text>

  <text x="32" y="88" fill="#fafafa" font-family="{FONT_BODY}" font-size="30" font-weight="800">Hard<tspan fill="#ea782b">·</tspan>Mode</text>
  <text x="204" y="87" fill="#d4d4d8" font-family="{FONT_SERIF}" font-style="italic" font-size="25">— l&apos;anti-bootcamp data, les mains dans le cambouis</text>

  <rect x="32" y="108" width="268" height="72" rx="12" fill="#191411" stroke="#352922"/>
  <text x="46" y="130" fill="#fb923c" font-family="{FONT_MONO}" font-size="11.5">01 · GIT EN ÉQUIPE</text>
  <text x="46" y="150" fill="#e4e4e7" font-family="{FONT_BODY}" font-size="12.5">Branches, pull requests, revues</text>
  <text x="46" y="167" fill="#a1a1aa" font-family="{FONT_BODY}" font-size="12">de code et historique propre.</text>

  <rect x="316" y="108" width="268" height="72" rx="12" fill="#191411" stroke="#352922"/>
  <text x="330" y="130" fill="#fbbf24" font-family="{FONT_MONO}" font-size="11.5">02 · SOFTWARE ENGINEERING</text>
  <text x="330" y="150" fill="#e4e4e7" font-family="{FONT_BODY}" font-size="12.5">Tests, CI, architecture modulaire,</text>
  <text x="330" y="167" fill="#a1a1aa" font-family="{FONT_BODY}" font-size="12">qualité et mise en production.</text>

  <rect x="600" y="108" width="268" height="72" rx="12" fill="#191411" stroke="#352922"/>
  <text x="614" y="130" fill="#c4b5fd" font-family="{FONT_MONO}" font-size="11.5">03 · DEV AGENTIQUE DATA</text>
  <text x="614" y="150" fill="#e4e4e7" font-family="{FONT_BODY}" font-size="12.5">Piloter des agents IA avec méthode,</text>
  <text x="614" y="167" fill="#a1a1aa" font-family="{FONT_BODY}" font-size="12">vérifier et défendre chaque ligne.</text>

  <rect x="32" y="196" width="256" height="32" rx="10" fill="#ea782b"/>
  <text x="50" y="216.5" fill="#120f0d" font-family="{FONT_BODY}" font-size="13" font-weight="700">Voir le programme et candidater</text>
  <svg x="260" y="205" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#120f0d" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">
    <path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>
  </svg>
  <text x="308" y="216.5" fill="#a1a1aa" font-family="{FONT_BODY}" font-size="12.5">1 PR/semaine · revue écrite sous 48h · 2 dépôts publics · CI verte · URL en prod</text>
</svg>
"""


def svg_heading(
    fonts: dict[str, str], serif_part: str, grad_part: str, right_label: str, grad_id: str
) -> str:
    style = build_font_css(fonts, ("geist", "serif", "mono"))
    return f"""<svg viewBox="0 0 900 44" width="900" height="44" xmlns="http://www.w3.org/2000/svg">
  <defs>
    {style}
    <linearGradient id="hg-{grad_id}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#a78bfa"/>
      <stop offset="100%" stop-color="#d946ef"/>
    </linearGradient>
  </defs>
  <text x="0" y="30" fill="#fafafa" font-family="{FONT_SERIF}" font-style="italic" font-size="30">{esc(serif_part)}<tspan fill="url(#hg-{grad_id})" font-family="{FONT_BODY}" font-style="normal" font-weight="700" font-size="25" dx="6">{esc(grad_part)}</tspan></text>
  <text x="900" y="28" text-anchor="end" fill="#71717a" font-family="{FONT_MONO}" font-size="12">{esc(right_label)}</text>
  <line x1="0" y1="42" x2="900" y2="42" stroke="#27272a" stroke-width="1"/>
</svg>
"""


def svg_cat_label(fonts: dict[str, str], text: str, dot_color: str) -> str:
    style = build_font_css(fonts, ("geist",))
    return f"""<svg viewBox="0 0 165 26" width="165" height="26" xmlns="http://www.w3.org/2000/svg">
  <defs>{style}</defs>
  <circle cx="6" cy="13" r="3.5" fill="{dot_color}"/>
  <text x="18" y="17" fill="#e4e4e7" font-family="{FONT_BODY}" font-size="13" font-weight="600">{esc(text)}</text>
</svg>
"""


def svg_open_source_card(fonts: dict[str, str], item: dict[str, Any]) -> str:
    style = build_font_css(fonts, ("geist", "mono"))
    fill = "#12101a" if item["highlight"] else "#0e0e11"
    stroke = "rgba(139,92,246,0.42)" if item["highlight"] else "#27272a"
    return f"""<svg viewBox="0 0 444 134" width="444" height="134" xmlns="http://www.w3.org/2000/svg">
  <defs>{style}</defs>
  <rect x="0.5" y="0.5" width="443" height="133" rx="14" fill="{fill}" stroke="{stroke}"/>
  <text x="22" y="34" fill="#fafafa" font-family="{FONT_BODY}" font-size="16.5" font-weight="700">{esc(item['name'])}</text>
  <svg x="408" y="20" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#a78bfa" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <path d="M7 17 17 7"/><path d="M7 7h10v10"/>
  </svg>
  <text x="22" y="54" fill="#71717a" font-family="{FONT_MONO}" font-size="12">{esc(item['sub'])}</text>
  <text x="22" y="79" fill="#d4d4d8" font-family="{FONT_BODY}" font-size="13">{esc(item['l1'])}</text>
  <text x="22" y="97" fill="#d4d4d8" font-family="{FONT_BODY}" font-size="13">{esc(item['l2'])}</text>
  <text x="22" y="119" fill="#a78bfa" font-family="{FONT_MONO}" font-size="12">{esc(item['tags'])}</text>
</svg>
"""


def svg_resource_card(fonts: dict[str, str], item: dict[str, Any]) -> str:
    include = ("geist", "mono") if item["mono"] else ("geist",)
    style = build_font_css(fonts, include)
    title = item["title"]
    if len(title) > 34:
        title = title[:33] + "…"
    desc = item["desc"]
    if len(desc) > 58:
        desc = desc[:57] + "…"
    title_font = FONT_MONO if item["mono"] else FONT_BODY
    return f"""<svg viewBox="0 0 444 84" width="444" height="84" xmlns="http://www.w3.org/2000/svg">
  <defs>{style}</defs>
  <rect x="0.5" y="0.5" width="443" height="83" rx="12" fill="#0e0e11" stroke="#27272a"/>
  <text x="18" y="32" fill="#fafafa" font-family="{title_font}" font-size="13.5" font-weight="600">{esc(title)}</text>
  <rect x="356" y="15" width="72" height="22" rx="11" fill="#141417" stroke="#27272a"/>
  <text x="392" y="30" text-anchor="middle" fill="{item['accent']}" font-family="{FONT_BODY}" font-size="12" font-weight="500">{esc(item['tag'])}</text>
  <text x="18" y="61" fill="#a1a1aa" font-family="{FONT_BODY}" font-size="13">{esc(desc)}</text>
</svg>
"""


def svg_formation_card(fonts: dict[str, str], item: dict[str, Any]) -> str:
    style = build_font_css(fonts, ("geist",))
    fill = "#12101a" if item["highlight"] else "#0e0e11"
    stroke = "rgba(139,92,246,0.42)" if item["highlight"] else "#27272a"
    return f"""<svg viewBox="0 0 444 112" width="444" height="112" xmlns="http://www.w3.org/2000/svg">
  <defs>{style}</defs>
  <rect x="0.5" y="0.5" width="443" height="111" rx="14" fill="{fill}" stroke="{stroke}"/>
  <rect x="20" y="16" width="98" height="22" rx="11" fill="#141417" stroke="#27272a"/>
  <text x="69" y="31" text-anchor="middle" fill="{item['accent']}" font-family="{FONT_BODY}" font-size="12" font-weight="600">{esc(item['tag'])}</text>
  <text x="422" y="34" text-anchor="end" fill="#fafafa" font-family="{FONT_BODY}" font-size="18" font-weight="700">{esc(item['price'])}</text>
  <text x="20" y="66" fill="#fafafa" font-family="{FONT_BODY}" font-size="16.5" font-weight="700">{esc(item['title'])}</text>
  <text x="20" y="91" fill="#a1a1aa" font-family="{FONT_BODY}" font-size="13">{esc(item['desc'])}</text>
</svg>
"""


def svg_datacraft_card(fonts: dict[str, str]) -> str:
    style = build_font_css(fonts, ("geist",))
    return f"""<svg viewBox="0 0 900 112" width="900" height="112" xmlns="http://www.w3.org/2000/svg">
  <defs>{style}</defs>
  <rect x="0.5" y="0.5" width="899" height="111" rx="14" fill="#0e0e11" stroke="#27272a"/>
  <rect x="20" y="16" width="144" height="22" rx="11" fill="rgba(139,92,246,0.12)" stroke="rgba(139,92,246,0.32)"/>
  <text x="92" y="31" text-anchor="middle" fill="#c4b5fd" font-family="{FONT_BODY}" font-size="12" font-weight="600">Bêta en préparation</text>
  <text x="860" y="32" text-anchor="end" fill="#a78bfa" font-family="{FONT_BODY}" font-size="13" font-weight="600">Découvrir</text>
  <svg x="865" y="21" width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="#a78bfa" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
    <path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>
  </svg>
  <text x="20" y="66" fill="#fafafa" font-family="{FONT_BODY}" font-size="16.5" font-weight="700">DataCraft</text>
  <text x="20" y="91" fill="#a1a1aa" font-family="{FONT_BODY}" font-size="13">Du notebook chaotique au dépôt production-ready, ton code ou celui de l&apos;IA.</text>
</svg>
"""


def svg_social_card(fonts: dict[str, str], item: dict[str, Any]) -> str:
    style = build_font_css(fonts, ("geist",))
    val_size = "14" if item["email"] else "16.5"
    return f"""<svg viewBox="0 0 292 92" width="292" height="92" xmlns="http://www.w3.org/2000/svg">
  <defs>{style}</defs>
  <rect x="0.5" y="0.5" width="291" height="91" rx="14" fill="#0e0e11" stroke="#27272a"/>
  <text x="20" y="27" fill="#71717a" font-family="{FONT_BODY}" font-size="12" font-weight="500">{esc(item['k'])}</text>
  <text x="20" y="53" fill="#fafafa" font-family="{FONT_BODY}" font-size="{val_size}" font-weight="700">{esc(item['v'])}</text>
  <text x="20" y="76" fill="{item['c']}" font-family="{FONT_BODY}" font-size="13" font-weight="500">{esc(item['s'])}</text>
</svg>
"""


def shield_img_tag(label: str, shield_name: str, logo: str | None, logo_color: str | None) -> str:
    if logo == "custom-marimo":
        encoded = urllib.parse.quote(f"data:image/png;base64,{MARIMO_LOGO_B64}", safe="")
        return (
            f'<img src="https://img.shields.io/badge/marimo-{BADGE_BG}'
            f'?style={BADGE_STYLE}&logo={encoded}" alt="marimo" />'
        )
    if not logo:
        return (
            f'<img src="https://img.shields.io/badge/{shield_name}-{BADGE_BG}'
            f'?style={BADGE_STYLE}" alt="{label}" />'
        )
    return (
        f'<img src="https://img.shields.io/badge/{shield_name}-{BADGE_BG}'
        f'?style={BADGE_STYLE}&logo={logo}&logoColor={logo_color}" alt="{label}" />'
    )


def build_readme(stats: dict[str, Any]) -> str:
    stack_rows_html: list[str] = []
    for cat_file, cat_label, _, items in STACK_ROWS:
        badges = "\n      ".join(
            shield_img_tag(lbl, sname, logo, color) for lbl, sname, logo, color in items
        )
        stack_rows_html.append(
            f'  <tr>\n'
            f'    <td width="180"><img src="assets/{cat_file}" alt="{cat_label}" width="165" height="26" /></td>\n'
            f'    <td>\n'
            f'      {badges}\n'
            f'    </td>\n'
            f'  </tr>'
        )

    res_pairs: list[str] = []
    for i in range(0, len(RESOURCES), 2):
        pair = RESOURCES[i : i + 2]
        line = "\n  ".join(
            f'<a href="{r["url"]}"><img src="assets/{r["file"]}" alt="{esc(r["title"])}" width="49%" /></a>'
            for r in pair
        )
        res_pairs.append("  " + line)

    form_pairs: list[str] = []
    for i in range(0, len(FORMATIONS), 2):
        pair = FORMATIONS[i : i + 2]
        line = "\n  ".join(
            f'<a href="{c["url"]}"><img src="assets/{c["file"]}" alt="{esc(c["title"])} - {esc(c["price"])}" width="49%" /></a>'
            for c in pair
        )
        form_pairs.append("  " + line)

    social_links = "\n  ".join(
        f'<a href="{s["url"]}"><img src="assets/{s["file"]}" alt="{esc(s["k"])} - {esc(s["v"])}" width="32%" /></a>'
        for s in SOCIALS
    )

    stats_alt = "Statistiques GitHub de Gaël Penessot (@gpenessot)"

    return f"""<p align="center">
  <a href="https://www.mes-formations-data.fr">
    <img src="assets/hero-bio.svg" alt="Gaël Penessot : mets en prod avec l'IA, sans perdre le contrôle. J'aide les data analysts à mettre en prod : du code relu, des dépôts qu'un autre reprend en dix minutes, des apps qui tournent sans eux." width="100%" />
  </a>
</p>

<p align="center">
  <a href="https://www.mes-formations-data.fr/hard-mode"><img src="assets/cta-hard-mode.svg" alt="Hard Mode 1:1" height="30" /></a>
  <a href="https://pim.ms/fXwQaXx"><img src="assets/cta-livre.svg" alt="Livre ENI · 600+ ex." height="30" /></a>
  <a href="https://www.mes-formations-data.fr/"><img src="assets/cta-site.svg" alt="mes-formations-data.fr" height="30" /></a>
  <a href="https://linkedin.com/in/gael-penessot"><img src="assets/cta-linkedin.svg" alt="LinkedIn · 30k+" height="30" /></a>
  <a href="https://pim.ms/t8Oupvs"><img src="assets/cta-datagyver.svg" alt="DataGyver · 1 500+" height="30" /></a>
</p>

<p align="center">
  <a href="https://github.com/gpenessot?tab=repositories">
    <img src="assets/github-stats.svg" alt="{esc(stats_alt)}" width="100%" />
  </a>
</p>

<p align="center">
  <a href="https://www.mes-formations-data.fr/hard-mode">
    <img src="assets/hard-mode.svg" alt="Hard Mode : l'anti-bootcamp data (Git en équipe, software engineering, dev agentique)" width="100%" />
  </a>
</p>

<p align="center"><img src="assets/heading-stack.svg" alt="Ma stack production-ready" width="100%" /></p>

<table>
{chr(10).join(stack_rows_html)}
</table>

<p align="center"><img src="assets/heading-open-source.svg" alt="Outils open source" width="100%" /></p>

<p align="center">
  <a href="{OPEN_SOURCE[0]['url']}"><img src="assets/{OPEN_SOURCE[0]['file']}" alt="{OPEN_SOURCE[0]['name']}" width="49%" /></a>
  <a href="{OPEN_SOURCE[1]['url']}"><img src="assets/{OPEN_SOURCE[1]['file']}" alt="{OPEN_SOURCE[1]['name']}" width="49%" /></a>
</p>

<p align="center"><img src="assets/heading-ressources.svg" alt="Ressources gratuites" width="100%" /></p>

<p align="center">
{f'{chr(10)}  <br/>{chr(10)}'.join(res_pairs)}
</p>

<p align="center"><img src="assets/heading-formations.svg" alt="Formations en ligne" width="100%" /></p>

<p align="center">
{f'{chr(10)}  <br/>{chr(10)}'.join(form_pairs)}
  <br/>
  <a href="https://www.mes-formations-data.fr/formation/datacraft"><img src="assets/form-datacraft.svg" alt="DataCraft - bêta en préparation" width="99%" /></a>
</p>

<p align="center">
  {social_links}
</p>
"""


def write_svg(name: str, content: str) -> None:
    (ASSETS_DIR / name).write_text(content, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build SVG assets and README.md for @gpenessot")
    parser.add_argument("--offline", action="store_true", help="Use cached stats without network calls")
    parser.add_argument("--stats-only", action="store_true", help="Only regenerate assets/github-stats.svg")
    args = parser.parse_args()

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    fonts = {
        "geist": load_font_b64("geist-latin.woff2"),
        "serif": load_font_b64("instrument-serif-italic-latin.woff2"),
        "mono": load_font_b64("jetbrains-mono-latin.woff2"),
    }

    stats = load_stats(offline=args.offline)
    write_svg("github-stats.svg", svg_github_stats(fonts, stats))

    if args.stats_only:
        print(f"Updated assets/github-stats.svg ({stats['stars']} stars, {stats['public_repos']} public repos)")
        return

    write_svg("hero-bio.svg", svg_hero_bio(fonts))
    write_svg("cta-hard-mode.svg", svg_cta_pill(fonts, "Hard Mode 1:1", 124, primary=True))
    write_svg("cta-livre.svg", svg_cta_pill(fonts, "Livre ENI · 600+ ex.", 150))
    write_svg("cta-site.svg", svg_cta_pill(fonts, "mes-formations-data.fr", 168))
    write_svg(
        "cta-linkedin.svg",
        svg_cta_pill(fonts, "LinkedIn · 30k+", 146, icon_path=ICON_LINKEDIN, icon_color="#a78bfa"),
    )
    write_svg(
        "cta-datagyver.svg",
        svg_cta_pill(fonts, "DataGyver · 1 500+", 162, icon_path=ICON_SUBSTACK, icon_color="#a78bfa"),
    )
    write_svg("hard-mode.svg", svg_hard_mode(fonts))

    write_svg("heading-stack.svg", svg_heading(fonts, "Ma stack", "production-ready.", "100 % open source", "stack"))
    write_svg("heading-open-source.svg", svg_heading(fonts, "Outils", "open source.", "2 dépôts actifs", "os"))
    write_svg("heading-ressources.svg", svg_heading(fonts, "Ressources", "gratuites.", "8 dépôts & scénarios", "res"))
    write_svg("heading-formations.svg", svg_heading(fonts, "Formations", "en ligne.", "mes-formations-data.fr", "form"))

    for cat_file, cat_label, dot_color, _ in STACK_ROWS:
        write_svg(cat_file, svg_cat_label(fonts, cat_label, dot_color))

    for item in OPEN_SOURCE:
        write_svg(item["file"], svg_open_source_card(fonts, item))

    for item in RESOURCES:
        write_svg(item["file"], svg_resource_card(fonts, item))

    for item in FORMATIONS:
        write_svg(item["file"], svg_formation_card(fonts, item))
    write_svg("form-datacraft.svg", svg_datacraft_card(fonts))

    for item in SOCIALS:
        write_svg(item["file"], svg_social_card(fonts, item))

    (ROOT / "README.md").write_text(build_readme(stats), encoding="utf-8")
    print("Generated all SVG assets and README.md successfully.")


if __name__ == "__main__":
    main()
