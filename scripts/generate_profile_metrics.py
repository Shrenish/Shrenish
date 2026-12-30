#!/usr/bin/env python3
"""Generate compact, verified GitHub profile overview and language SVGs."""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import sys
import urllib.error
import urllib.request
from collections import defaultdict
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "Shrenish")
GRAPHQL_URL = "https://api.github.com/graphql"
OUT_DIR = Path(__file__).resolve().parent.parent / "assets" / "stats"

PALETTE = {
    "bg": "#0D1117", "border": "#344454", "text": "#F1F5F8",
    "muted": "#C9D1D9", "subtle": "#93A3B0", "pink": "#FF6AD5",
    "cyan": "#00E5FF", "amber": "#FFD166", "lime": "#7CFF6B",
    "violet": "#9D7BFF",
}
FALLBACK = [PALETTE["pink"], PALETTE["cyan"], PALETTE["amber"], PALETTE["lime"], PALETTE["violet"]]

QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    allPublicRepos: repositories(ownerAffiliations: OWNER, privacy: PUBLIC) { totalCount }
    originalPublicRepos: repositories(
      first: 100
      ownerAffiliations: OWNER
      isFork: false
      privacy: PUBLIC
    ) {
      totalCount
      nodes {
        languages(first: 10, orderBy: { field: SIZE, direction: DESC }) {
          edges { size node { name color } }
        }
      }
    }
  }
}
"""


def fetch_github_data(token: str) -> dict:
    payload = json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode("utf-8")
    request = urllib.request.Request(
        GRAPHQL_URL,
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "Shrenish-Profile-Metrics/2.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            body = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GitHub GraphQL HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"GitHub GraphQL network error: {exc.reason}") from exc

    if body.get("errors"):
        raise RuntimeError(f"GitHub GraphQL errors: {body['errors']}")
    user = body.get("data", {}).get("user")
    if not user:
        raise RuntimeError(f"GitHub user '{USERNAME}' was not returned.")
    return user


def render_overview_svg(total_repos: int, original_repos: int, followers: int, updated_at: str) -> str:
    cards = [
        ("PUBLIC REPOSITORIES", total_repos, "All public repositories", PALETTE["cyan"]),
        ("ORIGINAL REPOSITORIES", original_repos, "Non-fork public repositories", PALETTE["violet"]),
        ("FOLLOWERS", followers, "GitHub profile network", PALETTE["pink"]),
    ]
    groups = []
    for index, (label, value, note, color) in enumerate(cards):
        x = 25 + index * 380
        groups.append(
            f"""<g transform="translate({x}, 58)">
  <rect width="350" height="116" rx="11" fill="#111922" stroke="{color}" stroke-width="1.7"/>
  <rect width="6" height="116" rx="3" fill="{color}"/>
  <text x="23" y="31" fill="{PALETTE['muted']}" font-family="Arial,sans-serif" font-size="16" font-weight="700" letter-spacing=".4">{html.escape(label)}</text>
  <text x="23" y="83" fill="{PALETTE['text']}" font-family="Arial,sans-serif" font-size="47" font-weight="800">{value:,}</text>
  <text x="23" y="105" fill="{PALETTE['subtle']}" font-family="Arial,sans-serif" font-size="13">{html.escape(note)}</text>
</g>"""
        )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1160" height="194" viewBox="0 0 1160 194" role="img" aria-labelledby="title desc">
<title id="title">GitHub profile snapshot for {html.escape(USERNAME)}</title>
<desc id="desc">Public repositories: {total_repos}; original public repositories: {original_repos}; followers: {followers}.</desc>
<rect width="1160" height="194" rx="13" fill="{PALETTE['bg']}" stroke="{PALETTE['border']}" stroke-width="1.5"/>
<text x="25" y="34" fill="{PALETTE['text']}" font-family="Arial,sans-serif" font-size="19" font-weight="700" letter-spacing="1.2">PROFILE SNAPSHOT</text>
<text x="1135" y="34" text-anchor="end" fill="{PALETTE['subtle']}" font-family="Arial,sans-serif" font-size="12">UPDATED {html.escape(updated_at)}</text>
{chr(10).join(groups)}
</svg>
"""


def render_languages_svg(language_bytes: list[tuple[str, int, str]], updated_at: str) -> str:
    total = sum(size for _, size, _ in language_bytes)
    if total <= 0:
        raise RuntimeError("No language byte data was returned; refusing to overwrite the chart.")

    visible = language_bytes[:8]
    other_bytes = total - sum(size for _, size, _ in visible)
    plot = list(visible)
    if other_bytes:
        plot.append(("Other", other_bytes, PALETTE["lime"]))

    bar_x, bar_y, bar_w, bar_h = 28, 74, 1104, 23
    segments = []
    cursor = float(bar_x)
    for name, size, color in plot:
        width = (size / total) * bar_w
        if width > 0.15:
            segments.append(
                f'<rect x="{cursor:.2f}" y="{bar_y}" width="{width:.2f}" height="{bar_h}" fill="{html.escape(color)}"/>'
            )
        cursor += width

    legends = []
    for index, (name, size, color) in enumerate(plot):
        column, row = index % 4, index // 4
        x = 34 + column * 282
        y = 151 + row * 59
        percentage = size / total * 100
        legends.append(
            f"""<g transform="translate({x}, {y})">
  <rect width="15" height="15" y="-14" rx="3" fill="{html.escape(color)}"/>
  <text x="24" y="0" fill="{PALETTE['text']}" font-family="Arial,sans-serif" font-size="17" font-weight="700">{html.escape(name)}</text>
  <text x="248" y="0" text-anchor="end" fill="{PALETTE['muted']}" font-family="Arial,sans-serif" font-size="16">{percentage:.1f}%</text>
</g>"""
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1160" height="270" viewBox="0 0 1160 270" role="img" aria-labelledby="title desc">
<title id="title">Top languages by repository code bytes</title>
<desc id="desc">Language share across original public repositories owned by {html.escape(USERNAME)}. Percentages describe code bytes, not proficiency.</desc>
<defs><clipPath id="languagesBar"><rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="7"/></clipPath></defs>
<rect width="1160" height="270" rx="13" fill="{PALETTE['bg']}" stroke="{PALETTE['border']}" stroke-width="1.5"/>
<text x="28" y="39" fill="{PALETTE['cyan']}" font-family="Arial,sans-serif" font-size="19" font-weight="700" letter-spacing="1.1">LANGUAGE MIX / CODE BYTES</text>
<text x="1132" y="39" text-anchor="end" fill="{PALETTE['subtle']}" font-family="Arial,sans-serif" font-size="12">UPDATED {html.escape(updated_at)}</text>
<g clip-path="url(#languagesBar)">
{chr(10).join(segments)}
</g>
{chr(10).join(legends)}
</svg>
"""


def main() -> int:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        print("Error: GITHUB_TOKEN or GH_TOKEN is required.", file=sys.stderr)
        return 1

    user = fetch_github_data(token)
    total_repos = user["allPublicRepos"]["totalCount"]
    original = user["originalPublicRepos"]
    original_repos = original["totalCount"]
    followers = user["followers"]["totalCount"]

    totals: dict[str, int] = defaultdict(int)
    colors: dict[str, str] = {}
    for repository in original["nodes"]:
        for edge in repository.get("languages", {}).get("edges", []):
            name = edge["node"]["name"]
            totals[name] += edge["size"]
            colors[name] = edge["node"].get("color") or ""

    sorted_languages = sorted(totals.items(), key=lambda item: item[1], reverse=True)
    languages = []
    for index, (name, size) in enumerate(sorted_languages):
        color = colors.get(name) or FALLBACK[index % len(FALLBACK)]
        languages.append((name, size, color))

    updated_at = dt.datetime.now(dt.timezone.utc).strftime("%d %b %Y · %H:%M UTC")
    overview_svg = render_overview_svg(total_repos, original_repos, followers, updated_at)
    languages_svg = render_languages_svg(languages, updated_at)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "overview.svg").write_text(overview_svg, encoding="utf-8")
    (OUT_DIR / "languages.svg").write_text(languages_svg, encoding="utf-8")

    print(
        f"Updated profile metrics: public_repos={total_repos}, "
        f"original_repos={original_repos}, followers={followers}, languages={len(languages)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
