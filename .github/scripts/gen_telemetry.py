#!/usr/bin/env python3
"""Generate a waya.ink-themed Oven Telemetry SVG card using GitHub GraphQL API."""

import html
import json
import os
import urllib.request

OWNER = os.environ.get("GITHUB_REPOSITORY_OWNER", "Ravomi")
TOKEN = os.environ.get("GITHUB_TOKEN", "")

# Exact waya.ink palette (--night, --panel, --edge, --ink, --lamp, --rose, --muted)
NIGHT = "#21191e"
PANEL = "#30252a"
EDGE = "#513b40"
INK = "#ffede0"
LAMP = "#ffd299"
ROSE = "#ffa2a5"
QUOTE_BAR = "#b65c68"
MUTED = "#d0b6b2"

# Warm harmonious language accents blended with GitHub language identity
WARM_FALLBACKS = ["#ffd299", "#ffa2a5", "#e89a7c", "#d68a98", "#c4a7e7"]

QUERY = """
query($login: String!) {
  user(login: $login) {
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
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
      totalCommitContributions
      restrictedContributionsCount
      totalPullRequestContributions
      totalIssueContributions
    }
  }
}
"""


def fetch_stats():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": OWNER}}).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "waya-bakery-telemetry",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    if "errors" in payload:
        raise RuntimeError(f"GraphQL errors: {payload['errors']}")
    return payload["data"]["user"]


def render_svg(user):
    repos = user["repositories"]["nodes"]
    total_stars = sum(r["stargazerCount"] for r in repos)
    total_repos = user["repositories"]["totalCount"]
    contrib = user["contributionsCollection"]
    commits = contrib["totalCommitContributions"] + contrib["restrictedContributionsCount"]
    prs = contrib["totalPullRequestContributions"]
    issues = contrib["totalIssueContributions"]

    lang_totals = {}
    lang_colors = {}
    for repo in repos:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            color = edge["node"]["color"]
            lang_totals[name] = lang_totals.get(name, 0) + edge["size"]
            if color:
                lang_colors[name] = color

    total_bytes = sum(lang_totals.values()) or 1
    top_langs = sorted(lang_totals.items(), key=lambda x: x[1], reverse=True)[:5]

    font_stack = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Noto Sans CJK SC', sans-serif"
    mono_stack = "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace"

    # Stacked language bar
    bar_x = 488
    bar_y = 68
    bar_w = 372
    bar_segments = []
    cur_x = bar_x
    for idx, (name, size) in enumerate(top_langs):
        w = (size / total_bytes) * bar_w
        if idx == len(top_langs) - 1:
            w = (bar_x + bar_w) - cur_x
        color = lang_colors.get(name) or WARM_FALLBACKS[idx % len(WARM_FALLBACKS)]
        bar_segments.append(
            f'<rect x="{cur_x:.2f}" y="{bar_y}" width="{max(w, 2.0):.2f}" height="10" fill="{color}"/>'
        )
        cur_x += w

    # Language legend (2 columns)
    legend_items = []
    for idx, (name, size) in enumerate(top_langs):
        pct = (size / total_bytes) * 100
        col = idx % 2
        row = idx // 2
        lx = 488 + col * 188
        ly = 105 + row * 26
        color = lang_colors.get(name) or WARM_FALLBACKS[idx % len(WARM_FALLBACKS)]
        safe_name = html.escape(name)
        legend_items.append(
            f'<circle cx="{lx + 5}" cy="{ly - 4}" r="4.5" fill="{color}"/>'
            f'<text x="{lx + 16}" y="{ly}" fill="{INK}" font-family="{font_stack}" font-size="13">'
            f'{safe_name} <tspan fill="{MUTED}">{pct:.1f}%</tspan></text>'
        )

    stats_rows = [
        ("★", "Stars Earned", str(total_stars), LAMP),
        ("✦", "Commits (This Year)", str(commits), ROSE),
        ("⎇", "Pull Requests", str(prs), LAMP),
        ("◈", "Issues / Repositories", f"{issues} / {total_repos}", MUTED),
    ]
    stat_svg = []
    for idx, (icon, label, val, color) in enumerate(stats_rows):
        y = 76 + idx * 27
        stat_svg.append(
            f'<text x="38" y="{y}" fill="{color}" font-family="{font_stack}" font-size="13.5" font-weight="700">{icon}</text>'
            f'<text x="62" y="{y}" fill="{MUTED}" font-family="{font_stack}" font-size="13.5">{label}</text>'
            f'<text x="406" y="{y}" text-anchor="end" fill="{INK}" font-family="{mono_stack}" font-size="14" font-weight="700">{html.escape(val)}</text>'
        )

    return f"""<svg width="900" height="192" viewBox="0 0 900 192" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="wayaCard" x1="0" y1="0" x2="900" y2="192" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{NIGHT}"/>
      <stop offset="100%" stop-color="{PANEL}"/>
    </linearGradient>
    <radialGradient id="lampWarmth" cx="0.92" cy="0.18" r="0.55">
      <stop offset="0%" stop-color="{LAMP}" stop-opacity="0.10"/>
      <stop offset="100%" stop-color="{NIGHT}" stop-opacity="0"/>
    </radialGradient>
    <clipPath id="barClip">
      <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="10" rx="5"/>
    </clipPath>
  </defs>

  <rect width="900" height="192" rx="12" fill="url(#wayaCard)"/>
  <rect width="900" height="192" rx="12" fill="url(#lampWarmth)"/>
  <rect x="0.75" y="0.75" width="898.5" height="190.5" rx="11.25" stroke="{EDGE}" stroke-width="1.5"/>

  <!-- Center Divider -->
  <line x1="448" y1="26" x2="448" y2="166" stroke="{EDGE}" stroke-width="1"/>

  <!-- Left Title with waya.ink blockquote rose bar -->
  <rect x="38" y="27" width="3.5" height="16" rx="1.75" fill="{QUOTE_BAR}"/>
  <text x="50" y="40" fill="{LAMP}" font-family="{font_stack}" font-size="15.5" font-weight="700" letter-spacing="0.4">
    Oven Telemetry · 烤箱读数
  </text>
  {"".join(stat_svg)}

  <!-- Right Title with waya.ink blockquote rose bar -->
  <rect x="488" y="27" width="3.5" height="16" rx="1.75" fill="{QUOTE_BAR}"/>
  <text x="500" y="40" fill="{LAMP}" font-family="{font_stack}" font-size="15.5" font-weight="700" letter-spacing="0.4">
    Ingredients · 常用语言
  </text>
  <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="10" rx="5" fill="#1a1317" stroke="{EDGE}" stroke-width="0.75"/>
  <g clip-path="url(#barClip)">
    {"".join(bar_segments)}
  </g>
  {"".join(legend_items)}
</svg>
"""


def main():
    os.makedirs("/tmp/snake-out", exist_ok=True)
    user = fetch_stats()
    svg = render_svg(user)
    with open("/tmp/snake-out/oven-telemetry.svg", "w", encoding="utf-8") as f:
        f.write(svg)


if __name__ == "__main__":
    main()
