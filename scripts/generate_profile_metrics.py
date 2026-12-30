#!/usr/bin/env python3
"""Generate verified GitHub profile statistics SVGs for Shrenish.

Queries GitHub's GraphQL API using GITHUB_TOKEN (or GH_TOKEN) and writes
three SVG visualizations to assets/stats/:
  - overview.svg
  - languages.svg
  - activity.svg

On API or validation failure, the script exits non-zero without overwriting
existing SVG files.
"""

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
    "bg": "#0D1117",
    "card": "#0D1117",
    "border": "#9D7BFF",
    "text": "#C9D1D9",
    "muted": "#C9D1D9",
    "subtle": "#C9D1D9",
    "teal": "#00E5FF",
    "blue": "#9D7BFF",
    "amber": "#FFD166",
    "rose": "#FF6AD5",
}

LANG_FALLBACK_COLORS = [
    "#FF6AD5",
    "#00E5FF",
    "#FFD166",
    "#7CFF6B",
    "#9D7BFF",
]

QUERY = """
query($login: String!) {
  user(login: $login) {
    followers {
      totalCount
    }
    allPublicRepos: repositories(ownerAffiliations: OWNER, privacy: PUBLIC) {
      totalCount
    }
    originalPublicRepos: repositories(
      first: 100
      ownerAffiliations: OWNER
      isFork: false
      privacy: PUBLIC
    ) {
      totalCount
      nodes {
        name
        stargazerCount
        languages(first: 10, orderBy: { field: SIZE, direction: DESC }) {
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
  }
}
"""


def fetch_github_data(token: str, username: str) -> dict:
    payload = json.dumps({"query": QUERY, "variables": {"login": username}}).encode("utf-8")
    req = urllib.request.Request(
        GRAPHQL_URL,
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "Shrenish-Profile-Metrics/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GitHub GraphQL HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"GitHub GraphQL network error: {exc.reason}") from exc

    if "errors" in body:
        raise RuntimeError(f"GitHub GraphQL errors: {body['errors']}")
    user = body.get("data", {}).get("user")
    if not user:
        raise RuntimeError(f"User '{username}' not found in GitHub GraphQL response.")
    return user


def format_bytes(num_bytes: int) -> str:
    if num_bytes >= 1_000_000:
        return f"{num_bytes / 1_000_000:.1f} MB"
    if num_bytes >= 1_000:
        return f"{num_bytes / 1_000:.1f} KB"
    return f"{num_bytes} B"


def render_overview_svg(
    contributions_365: int,
    total_public_repos: int,
    original_public_repos: int,
    total_stars: int,
    followers: int,
    updated_at: str,
) -> str:
    metrics = [
        ("CONTRIBUTIONS / LAST 365 DAYS", f"{contributions_365:,}", "GitHub-recognized contributions", PALETTE["teal"]),
        ("PUBLIC REPOSITORIES", f"{total_public_repos:,}", f"{original_public_repos} original  /  {total_public_repos - original_public_repos} forks", PALETTE["blue"]),
        ("PUBLIC STARS", f"{total_stars:,}", "Across original public repositories", PALETTE["amber"]),
        ("FOLLOWERS", f"{followers:,}", "GitHub profile followers", PALETTE["rose"]),
    ]
    cards = []
    for idx, (label, value, sub, color) in enumerate(metrics):
        x = 28 + idx * 268
        cards.append(
            f"""  <g transform="translate({x}, 82)">
    <rect width="246" height="148" rx="10" fill="#111922" stroke="{color}" stroke-width="1.8"/>
    <rect width="5" height="148" rx="2.5" fill="{color}"/>
    <text x="19" y="34" fill="{PALETTE['muted']}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="15" font-weight="700" letter-spacing=".6">{html.escape(label)}</text>
    <text x="19" y="96" fill="{PALETTE['text']}" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif" font-size="53" font-weight="800">{html.escape(value)}</text>
    <text x="19" y="126" fill="{PALETTE['subtle']}" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif" font-size="14">{html.escape(sub)}</text>
  </g>"""
        )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1160" height="260" viewBox="0 0 1160 260" role="img" aria-labelledby="title desc">
  <title id="title">GitHub Overview Metrics for {html.escape(USERNAME)}</title>
  <desc id="desc">365-day contributions: {contributions_365}, public repositories: {total_public_repos}, public stars: {total_stars}, followers: {followers}.</desc>
  <rect width="1160" height="260" rx="13" fill="{PALETTE['bg']}" stroke="{PALETTE['border']}" stroke-width="1.5"/>
  <text x="28" y="45" fill="{PALETTE['teal']}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="19" font-weight="700" letter-spacing="1.5">GITHUB OVERVIEW</text>
  <text x="1132" y="45" text-anchor="end" fill="{PALETTE['subtle']}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="13">{html.escape(updated_at)}</text>
{chr(10).join(cards)}
</svg>
"""


def render_languages_svg(lang_bytes: list[tuple[str, int, str]], updated_at: str) -> str:
    total = sum(size for _, size, _ in lang_bytes)
    if total <= 0:
        raise RuntimeError("Total language bytes is zero; refusing to render empty chart.")

    visible = lang_bytes[:8]
    other_size = total - sum(size for _, size, _ in visible)
    plot_items = list(visible)
    if other_size > 0:
        plot_items.append(("Other", other_size, "#7CFF6B"))

    bar_x, bar_y, bar_w, bar_h = 30, 83, 1100, 28
    segments = []
    current_x = float(bar_x)
    for name, size, color in plot_items:
        width = (size / total) * bar_w
        if width > 0:
            segments.append(
                f'    <rect x="{current_x:.2f}" y="{bar_y}" width="{width:.2f}" height="{bar_h}" fill="{html.escape(color)}"/>'
            )
        current_x += width

    legend_items = []
    for idx, (name, size, color) in enumerate(plot_items):
        col = idx % 3
        row = idx // 3
        x = 34 + col * 372
        y = 165 + row * 55
        pct = (size / total) * 100
        legend_items.append(
            f"""  <g transform="translate({x}, {y})">
    <rect x="0" y="-17" width="17" height="17" rx="4" fill="{html.escape(color)}"/>
    <text x="29" y="0" fill="{PALETTE['text']}" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif" font-size="22" font-weight="700">{html.escape(name)}</text>
    <text x="330" y="0" text-anchor="end" fill="{PALETTE['muted']}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="19">{pct:.1f}%</text>
  </g>"""
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1160" height="345" viewBox="0 0 1160 345" role="img" aria-labelledby="title desc">
  <title id="title">Top Languages by Repository Bytes</title>
  <desc id="desc">Top eight languages plus other, calculated from code bytes across public non-fork repositories owned by {html.escape(USERNAME)}.</desc>
  <defs>
    <clipPath id="barClip"><rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="8"/></clipPath>
  </defs>
  <rect width="1160" height="345" rx="13" fill="{PALETTE['bg']}" stroke="{PALETTE['border']}" stroke-width="1.5"/>
  <text x="30" y="47" fill="{PALETTE['blue']}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="19" font-weight="700" letter-spacing="1.5">LANGUAGES BY CODE SIZE</text>
  <text x="1130" y="47" text-anchor="end" fill="{PALETTE['subtle']}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="13">{html.escape(updated_at)}</text>
  <g clip-path="url(#barClip)">
{chr(10).join(segments)}
  </g>
{chr(10).join(legend_items)}
</svg>
"""


def render_activity_svg(monthly_counts: list[tuple[str, int]], updated_at: str) -> str:
    max_val = max((c for _, c in monthly_counts), default=1) or 1
    bars = []
    chart_bottom = 286
    max_bar_h = 170
    chart_left = 54
    step = 88
    for idx, (label, count) in enumerate(monthly_counts):
        x = chart_left + idx * step
        bar_h = max(5, int((count / max_val) * max_bar_h)) if count > 0 else 3
        y = chart_bottom - bar_h
        color = PALETTE["teal"] if count >= max_val * 0.65 else (PALETTE["blue"] if count > 0 else PALETTE["border"])
        bars.append(
            f"""  <g>
    <rect x="{x}" y="{y}" width="54" height="{bar_h}" rx="5" fill="{color}"/>
    <text x="{x + 27}" y="{y - 12}" text-anchor="middle" fill="{PALETTE['text']}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="17" font-weight="700">{count}</text>
    <text x="{x + 27}" y="322" text-anchor="middle" fill="{PALETTE['muted']}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="17">{html.escape(label)}</text>
  </g>"""
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1160" height="360" viewBox="0 0 1160 360" role="img" aria-labelledby="title desc">
  <title id="title">12-Month Contribution Rhythm for {html.escape(USERNAME)}</title>
  <desc id="desc">Monthly GitHub contribution counts over the last 12 months.</desc>
  <rect width="1160" height="360" rx="13" fill="{PALETTE['bg']}" stroke="{PALETTE['border']}" stroke-width="1.5"/>
  <text x="30" y="47" fill="{PALETTE['amber']}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="19" font-weight="700" letter-spacing="1.5">CONTRIBUTION RHYTHM / LAST 12 MONTHS</text>
  <text x="1130" y="47" text-anchor="end" fill="{PALETTE['subtle']}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="13">{html.escape(updated_at)}</text>
  <line x1="30" y1="{chart_bottom}" x2="1130" y2="{chart_bottom}" stroke="{PALETTE['border']}" stroke-width="1.5"/>
{chr(10).join(bars)}
</svg>
"""


def main() -> int:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        print("Error: GITHUB_TOKEN or GH_TOKEN environment variable is required.", file=sys.stderr)
        return 1

    user = fetch_github_data(token, USERNAME)

    followers = user["followers"]["totalCount"]
    total_public_repos = user["allPublicRepos"]["totalCount"]
    orig_repos = user["originalPublicRepos"]["nodes"]
    original_public_repos = user["originalPublicRepos"]["totalCount"]
    total_stars = sum(r.get("stargazerCount", 0) for r in orig_repos)

    lang_totals: dict[str, int] = defaultdict(int)
    for repo in orig_repos:
        for edge in repo.get("languages", {}).get("edges", []):
            name = edge["node"]["name"]
            lang_totals[name] += edge["size"]

    sorted_langs = sorted(lang_totals.items(), key=lambda kv: kv[1], reverse=True)
    lang_list = [
        (name, size, LANG_FALLBACK_COLORS[i % len(LANG_FALLBACK_COLORS)])
        for i, (name, size) in enumerate(sorted_langs)
    ]

    cal = user["contributionsCollection"]["contributionCalendar"]
    contributions_365 = cal["contributionCalendar"]["totalContributions"] if "contributionCalendar" in cal else cal["totalContributions"]

    monthly_map: dict[str, int] = defaultdict(int)
    for week in cal["weeks"]:
        for day in week["contributionDays"]:
            ym = day["date"][:7]
            monthly_map[ym] += day["contributionCount"]

    last_12_keys = sorted(monthly_map.keys())[-12:]
    monthly_counts = [
        (dt.datetime.strptime(ym, "%Y-%m").strftime("%b"), monthly_map[ym])
        for ym in last_12_keys
    ]

    updated_at = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    overview_svg = render_overview_svg(
        contributions_365, total_public_repos, original_public_repos, total_stars, followers, updated_at
    )
    languages_svg = render_languages_svg(lang_list, updated_at)
    activity_svg = render_activity_svg(monthly_counts, updated_at)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "overview.svg").write_text(overview_svg, encoding="utf-8")
    (OUT_DIR / "languages.svg").write_text(languages_svg, encoding="utf-8")
    (OUT_DIR / "activity.svg").write_text(activity_svg, encoding="utf-8")

    print(
        f"Generated SVGs in {OUT_DIR}: "
        f"contributions={contributions_365}, repos={total_public_repos}, stars={total_stars}, followers={followers}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
