#!/usr/bin/env python3
"""Generate a custom Oven Telemetry SVG card using GitHub GraphQL API."""

import html
import json
import os
import urllib.request

OWNER = os.environ.get("GITHUB_REPOSITORY_OWNER", "Ravomi")
TOKEN = os.environ.get("GITHUB_TOKEN", "")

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
            "User-Agent": "ravomi-telemetry-gen",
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
            color = edge["node"]["color"] or "#94a3b8"
            lang_totals[name] = lang_totals.get(name, 0) + edge["size"]
            lang_colors[name] = color

    total_bytes = sum(lang_totals.values()) or 1
    top_langs = sorted(lang_totals.items(), key=lambda x: x[1], reverse=True)[:5]

    # Build stacked language bar (width = 360)
    bar_x = 492
    bar_y = 66
    bar_w = 360
    bar_segments = []
    cur_x = bar_x
    for idx, (name, size) in enumerate(top_langs):
        w = (size / total_bytes) * bar_w
        if idx == len(top_langs) - 1:
            w = (bar_x + bar_w) - cur_x
        color = lang_colors.get(name, "#94a3b8")
        bar_segments.append(
            f'<rect x="{cur_x:.2f}" y="{bar_y}" width="{max(w, 1.5):.2f}" height="10" fill="{color}"/>'
        )
        cur_x += w

    # Build language legend items (2 columns)
    legend_items = []
    for idx, (name, size) in enumerate(top_langs):
        pct = (size / total_bytes) * 100
        col = idx % 2
        row = idx // 2
        lx = 492 + col * 185
        ly = 102 + row * 26
        color = lang_colors.get(name, "#94a3b8")
        safe_name = html.escape(name)
        legend_items.append(
            f'<circle cx="{lx + 5}" cy="{ly - 4}" r="4.5" fill="{color}"/>'
            f'<text x="{lx + 16}" y="{ly}" fill="#e2e8f0" font-family="-apple-system, BlinkMacSystemFont, \'Segoe UI\', Helvetica, Arial, sans-serif" font-size="13">'
            f'{safe_name} <tspan fill="#94a3b8">{pct:.1f}%</tspan></text>'
        )

    stats_rows = [
        ("★", "Total Stars Earned", str(total_stars), "#fbbf24"),
        ("⚡", "Commits (This Year)", str(commits), "#34d399"),
        ("⎇", "Pull Requests", str(prs), "#a78bfa"),
        ("◈", "Issues &amp; Repos", f"{issues} / {total_repos}", "#f472b6"),
    ]
    stat_svg = []
    for idx, (icon, label, val, color) in enumerate(stats_rows):
        y = 74 + idx * 27
        stat_svg.append(
            f'<text x="36" y="{y}" fill="{color}" font-family="-apple-system, BlinkMacSystemFont, \'Segoe UI\', Helvetica, Arial, sans-serif" font-size="14" font-weight="700">{icon}</text>'
            f'<text x="60" y="{y}" fill="#cbd5e1" font-family="-apple-system, BlinkMacSystemFont, \'Segoe UI\', Helvetica, Arial, sans-serif" font-size="13.5">{label}</text>'
            f'<text x="395" y="{y}" text-anchor="end" fill="#fef3c7" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="14" font-weight="700">{html.escape(val)}</text>'
        )

    return f"""<svg width="900" height="190" viewBox="0 0 900 190" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="cardBg" x1="0" y1="0" x2="900" y2="190" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#14101f"/>
      <stop offset="100%" stop-color="#1f172d"/>
    </linearGradient>
    <clipPath id="barClip">
      <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="10" rx="5"/>
    </clipPath>
  </defs>

  <rect width="900" height="190" rx="16" fill="url(#cardBg)"/>
  <rect x="0.75" y="0.75" width="898.5" height="188.5" rx="15.25" stroke="#ffffff" stroke-opacity="0.1" stroke-width="1.5"/>

  <!-- Divider -->
  <line x1="445" y1="26" x2="445" y2="164" stroke="#ffffff" stroke-opacity="0.08" stroke-width="1"/>

  <!-- Left: GitHub Telemetry -->
  <text x="36" y="40" fill="#fbbf24" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="16" font-weight="700">
    {html.escape(OWNER)}'s Oven Telemetry
  </text>
  {"".join(stat_svg)}

  <!-- Right: Top Languages -->
  <text x="492" y="40" fill="#fbbf24" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="16" font-weight="700">
    Most Used Languages
  </text>
  <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="10" rx="5" fill="#ffffff" fill-opacity="0.08"/>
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
