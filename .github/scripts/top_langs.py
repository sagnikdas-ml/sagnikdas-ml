"""Render a "Top languages" card as SVG from the GitHub API.

Self-hosted replacement for the github-readme-stats card, which is often
rate-limited and then shows up on the profile as a bare link.

Usage: GITHUB_TOKEN=... python top_langs.py <username> <output.svg>
"""

import json
import os
import sys
import urllib.request
from html import escape

TOP_N = 6
EXCLUDE = {"Jupyter Notebook", "HTML", "CSS", "TeX", "Makefile", "Dockerfile"}

# Tokyo Night palette, to match the streak card.
BG, TITLE, TEXT = "#1a1b27", "#70a5fd", "#38bdae"
COLORS = {
    "Python": "#3572A5", "Scala": "#c22d40", "Java": "#b07219",
    "JavaScript": "#f1e05a", "TypeScript": "#3178c6", "Shell": "#89e051",
    "Go": "#00ADD8", "Rust": "#dea584", "C++": "#f34b7d", "C": "#555555",
    "R": "#198CE7", "SQL": "#e38c00", "PLpgSQL": "#336790", "HCL": "#844FBA",
    "Kotlin": "#A97BFF", "Julia": "#a270ba", "MATLAB": "#e16737",
    "Cuda": "#3A4E3A", "Dart": "#00B4AB", "Swift": "#F05138",
}
FALLBACK = "#7aa2f7"


def get(url, token):
    req = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "User-Agent": "profile-top-langs",
    })
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def language_bytes(user, token):
    totals, page = {}, 1
    while True:
        repos = get(f"https://api.github.com/users/{user}/repos"
                    f"?type=owner&per_page=100&page={page}", token)
        if not repos:
            break
        for repo in repos:
            if repo["fork"] or repo["archived"]:
                continue
            for lang, size in get(repo["languages_url"], token).items():
                if lang not in EXCLUDE:
                    totals[lang] = totals.get(lang, 0) + size
        page += 1
    return totals


def render(totals):
    top = sorted(totals.items(), key=lambda kv: kv[1], reverse=True)[:TOP_N]
    total = sum(size for _, size in top) or 1
    width, bar_w, x0 = 300, 250, 25

    # Stacked progress bar.
    segments, x = [], x0
    for lang, size in top:
        w = bar_w * size / total
        segments.append(f'<rect x="{x:.2f}" y="0" width="{w:.2f}" height="8" '
                        f'fill="{COLORS.get(lang, FALLBACK)}"/>')
        x += w

    # Two-column legend.
    legend = []
    for i, (lang, size) in enumerate(top):
        cx = x0 + (i % 2) * 140
        cy = 95 + (i // 2) * 25
        legend.append(
            f'<g transform="translate({cx},{cy})">'
            f'<circle cx="5" cy="-4" r="5" fill="{COLORS.get(lang, FALLBACK)}"/>'
            f'<text x="16" y="0" class="lang">{escape(lang)} '
            f'{100 * size / total:.1f}%</text></g>')

    rows = (len(top) + 1) // 2
    height = 95 + rows * 25
    body = "".join(legend) if top else \
        f'<text x="{x0}" y="95" class="lang">No public code yet</text>'
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Top languages">
<style>
  .title {{ font: 600 18px 'Segoe UI', Ubuntu, Sans-Serif; fill: {TITLE}; }}
  .lang {{ font: 400 12px 'Segoe UI', Ubuntu, Sans-Serif; fill: {TEXT}; }}
</style>
<rect width="{width}" height="{height}" rx="4.5" fill="{BG}"/>
<text x="{x0}" y="35" class="title">Most Used Languages</text>
<mask id="bar"><rect x="{x0}" y="0" width="{bar_w}" height="8" rx="5" fill="white"/></mask>
<g transform="translate(0,55)" mask="url(#bar)">{"".join(segments)}</g>
{body}
</svg>
"""


def main():
    user, out = sys.argv[1], sys.argv[2]
    svg = render(language_bytes(user, os.environ["GITHUB_TOKEN"]))
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(svg)


if __name__ == "__main__":
    main()
