#!/usr/bin/env python3
"""Generate real GitHub statistics, activity heatmap, top languages, and featured project cards."""

import json
import math
import os
import subprocess
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "Deepaksuiwal")
ROOT = Path(__file__).resolve().parent.parent / "assets"

THEMES = {
    "light": {
        "surface": "#FFFFFF",
        "bg": "#F8FAFC",
        "surface2": "#F1F5F9",
        "text": "#0F172A",
        "muted": "#475569",
        "subtle": "#64748B",
        "accent": "#2563EB",
        "accent_soft": "#EFF6FF",
        "accent_border": "#BFDBFE",
        "border": "#E2E8F0",
        "green": "#16A34A",
        "green_soft": "#DCFCE7",
        "heat": ["#F1F5F9", "#BBF7D0", "#4ADE80", "#22C55E", "#15803D"],
    },
    "dark": {
        "surface": "#161B22",
        "bg": "#0D1117",
        "surface2": "#1E293B",
        "text": "#F8FAFC",
        "muted": "#94A3B8",
        "subtle": "#64748B",
        "accent": "#60A5FA",
        "accent_soft": "#172554",
        "accent_border": "#1D4ED8",
        "border": "#30363D",
        "green": "#4ADE80",
        "green_soft": "#14532D",
        "heat": ["#1E293B", "#14532D", "#15803D", "#22C55E", "#4ADE80"],
    },
}

FEATURED_META = [
    {
        "repo": "bizvaai-website",
        "category": "Website",
        "status": "Live",
        "desc1": "Official BizvaAi company website showcasing AI",
        "desc2": "agents, automation services, and business systems.",
        "tech": ["HTML", "CSS", "JavaScript", "Vercel"],
        "live": "bizvaai.com",
    },
    {
        "repo": "dpk-assistant",
        "category": "AI Assistant",
        "status": "Active",
        "desc1": "Knowledge-base grounded customer support chatbot",
        "desc2": "with English, Hindi, and Hinglish responses.",
        "tech": ["TypeScript", "React", "Vite", "Grok / Gemini"],
        "live": None,
    },
    {
        "repo": "n8n-workflows",
        "category": "Automation",
        "status": "Active",
        "desc1": "Import-ready n8n workflow templates for payment",
        "desc2": "invites, mail digests, and social publishing.",
        "tech": ["n8n", "JSON", "Webhooks", "REST APIs"],
        "live": None,
    },
    {
        "repo": "deepaksuiwal-website",
        "category": "Portfolio",
        "status": "Live",
        "desc1": "Personal founder website highlighting BizvaAi,",
        "desc2": "AI automation services, and contact channels.",
        "tech": ["HTML", "CSS", "JavaScript", "Vercel"],
        "live": "deepaksuiwal.com",
    },
    {
        "repo": "deepak-portfolio-motion",
        "category": "Web Demo",
        "status": "Active",
        "desc1": "Five-page interactive motion portfolio featuring",
        "desc2": "cross-page transitions and a Postframe demo.",
        "tech": ["HTML", "CSS", "JavaScript"],
        "live": None,
    },
    {
        "repo": "ai-tools-for-creators",
        "category": "Resources",
        "status": "Open Source",
        "desc1": "Curated directory of AI voice, video, and",
        "desc2": "automation tools with practical usage notes.",
        "tech": ["Markdown", "AI Tools", "Automation"],
        "live": None,
    },
]


def esc(s: str) -> str:
    return (
        str(s)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def get_token() -> str:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        return token.strip()
    return subprocess.check_output(["gh", "auth", "token"]).decode().strip()


def fetch_github_data(token: str) -> dict:
    query = """
    query($login: String!) {
      user(login: $login) {
        followers { totalCount }
        following { totalCount }
        repositories(privacy: PUBLIC, ownerAffiliations: OWNER, first: 100) {
          totalCount
          nodes {
            name
            stargazerCount
            forkCount
            primaryLanguage { name color }
            languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
              edges { size node { name color } }
            }
          }
        }
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                contributionCount
                contributionLevel
                date
              }
            }
          }
        }
      }
    }
    """
    payload = json.dumps({"query": query, "variables": {"login": USERNAME}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "Deepaksuiwal-Profile-Updater",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode())
    if "errors" in data:
        raise RuntimeError(f"GraphQL error: {data['errors']}")
    return data["data"]["user"]


def compute_streaks(weeks: list) -> tuple[int, int]:
    days = []
    for w in weeks:
        for d in w["contributionDays"]:
            days.append(d["contributionCount"])
    longest = 0
    cur = 0
    for c in days:
        if c > 0:
            cur += 1
            longest = max(longest, cur)
        else:
            cur = 0
    # Current streak (allow today = 0 if yesterday > 0)
    current_streak = 0
    idx = len(days) - 1
    if idx >= 0 and days[idx] == 0:
        idx -= 1
    while idx >= 0 and days[idx] > 0:
        current_streak += 1
        idx -= 1
    return current_streak, longest


def render_stats_overview(user: dict, t: dict) -> str:
    repos = user["repositories"]["nodes"]
    total_repos = user["repositories"]["totalCount"]
    total_stars = sum(r["stargazerCount"] for r in repos)
    total_forks = sum(r["forkCount"] for r in repos)
    followers = user["followers"]["totalCount"]
    following = user["following"]["totalCount"]
    total_contribs = user["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    cur_streak, best_streak = compute_streaks(
        user["contributionsCollection"]["contributionCalendar"]["weeks"]
    )

    metrics = [
        ("Repositories", str(total_repos)),
        ("Total Stars", str(total_stars)),
        ("Followers", str(followers)),
        ("Following", str(following)),
        ("Contributions (1Y)", str(total_contribs)),
        ("Best Streak", f"{best_streak}d"),
    ]
    cells = []
    for i, (label, val) in enumerate(metrics):
        col = i % 3
        row = i // 3
        x = 22 + col * 120
        y = 66 + row * 68
        cells.append(
            f'<g transform="translate({x}, {y})">'
            f'<rect width="110" height="56" rx="10" fill="{t["bg"]}" stroke="{t["border"]}" stroke-width="1"/>'
            f'<text x="12" y="25" font-family="-apple-system, BlinkMacSystemFont, \'Segoe UI\', Roboto, sans-serif" font-size="18" font-weight="800" fill="{t["text"]}">{esc(val)}</text>'
            f'<text x="12" y="44" font-family="-apple-system, BlinkMacSystemFont, \'Segoe UI\', Roboto, sans-serif" font-size="11" font-weight="600" fill="{t["muted"]}">{esc(label)}</text>'
            f'</g>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="396" height="212" viewBox="0 0 396 212" role="img" aria-label="GitHub Stats Overview for {esc(USERNAME)}">
  <rect x="1" y="1" width="394" height="210" rx="16" fill="{t["surface"]}" stroke="{t["border"]}" stroke-width="1.4"/>
  <text x="22" y="34" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif" font-size="15.5" font-weight="700" fill="{t["text"]}">GitHub Stats</text>
  <text x="374" y="34" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="11" font-weight="600" fill="{t["accent"]}">Live Data</text>
  <line x1="22" y1="48" x2="374" y2="48" stroke="{t["border"]}" stroke-width="1"/>
  {''.join(cells)}
</svg>'''


def render_top_languages(user: dict, t: dict) -> str:
    lang_totals = {}
    lang_colors = {}
    for r in user["repositories"]["nodes"]:
        for edge in r["languages"]["edges"]:
            name = edge["node"]["name"]
            color = edge["node"].get("color") or "#64748B"
            lang_totals[name] = lang_totals.get(name, 0) + edge["size"]
            lang_colors[name] = color

    total_bytes = sum(lang_totals.values()) or 1
    sorted_langs = sorted(lang_totals.items(), key=lambda x: x[1], reverse=True)
    top = sorted_langs[:4]
    other_bytes = sum(v for _, v in sorted_langs[4:])
    if other_bytes > 0:
        top.append(("Other", other_bytes))
        lang_colors["Other"] = "#94A3B8"

    # Donut chart via stroke-dasharray
    radius = 44
    circ = 2 * math.pi * radius
    offset = 0.0
    arcs = []
    legend = []
    for i, (name, size) in enumerate(top):
        pct = (size / total_bytes) * 100
        seg = (size / total_bytes) * circ
        color = lang_colors.get(name, "#64748B")
        arcs.append(
            f'<circle cx="318" cy="126" r="{radius}" fill="none" stroke="{color}" stroke-width="14" '
            f'stroke-dasharray="{seg:.2f} {circ:.2f}" stroke-dashoffset="{-offset:.2f}" '
            f'transform="rotate(-90 318 126)"/>'
        )
        offset += seg
        ly = 74 + i * 26
        legend.append(
            f'<circle cx="28" cy="{ly}" r="5" fill="{color}"/>'
            f'<text x="42" y="{ly+4}" font-family="-apple-system, BlinkMacSystemFont, \'Segoe UI\', Roboto, sans-serif" font-size="12.5" font-weight="600" fill="{t["text"]}">{esc(name)}</text>'
            f'<text x="216" y="{ly+4}" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="12" font-weight="600" fill="{t["muted"]}">{pct:.1f}%</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="396" height="212" viewBox="0 0 396 212" role="img" aria-label="Top Programming Languages for {esc(USERNAME)}">
  <rect x="1" y="1" width="394" height="210" rx="16" fill="{t["surface"]}" stroke="{t["border"]}" stroke-width="1.4"/>
  <text x="22" y="34" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif" font-size="15.5" font-weight="700" fill="{t["text"]}">Top Languages</text>
  <text x="374" y="34" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="11" font-weight="600" fill="{t["muted"]}">By Repo Bytes</text>
  <line x1="22" y1="48" x2="374" y2="48" stroke="{t["border"]}" stroke-width="1"/>
  {''.join(legend)}
  <circle cx="318" cy="126" r="{radius}" fill="none" stroke="{t["surface2"]}" stroke-width="14"/>
  {''.join(arcs)}
  <text x="318" y="130" text-anchor="middle" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="12" font-weight="700" fill="{t["text"]}">Code</text>
</svg>'''


def render_activity_calendar(user: dict, t: dict) -> str:
    cal = user["contributionsCollection"]["contributionCalendar"]
    total = cal["totalContributions"]
    weeks = cal["weeks"][-52:]
    level_map = {
        "NONE": 0,
        "FIRST_QUARTILE": 1,
        "SECOND_QUARTILE": 2,
        "THIRD_QUARTILE": 3,
        "FOURTH_QUARTILE": 4,
    }

    cells = []
    month_labels = []
    last_month = None
    month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    start_x = 46
    start_y = 76
    step = 14

    for wi, w in enumerate(weeks):
        days = w["contributionDays"]
        if days:
            m = int(days[0]["date"].split("-")[1])
            if m != last_month and wi < 50:
                month_labels.append(
                    f'<text x="{start_x + wi * step}" y="66" font-family="-apple-system, BlinkMacSystemFont, \'Segoe UI\', Roboto, sans-serif" font-size="10.5" fill="{t["muted"]}">{month_names[m-1]}</text>'
                )
                last_month = m
        for di, d in enumerate(days):
            lvl = level_map.get(d["contributionLevel"], 0)
            color = t["heat"][lvl]
            cx = start_x + wi * step
            cy = start_y + di * step
            cells.append(
                f'<rect x="{cx}" y="{cy}" width="10.5" height="10.5" rx="2.5" fill="{color}"/>'
            )

    day_labels = [
        (1, "Mon"),
        (3, "Wed"),
        (5, "Fri"),
    ]
    day_svgs = [
        f'<text x="18" y="{start_y + row * step + 9}" font-family="-apple-system, BlinkMacSystemFont, \'Segoe UI\', Roboto, sans-serif" font-size="10" fill="{t["muted"]}">{lbl}</text>'
        for row, lbl in day_labels
    ]

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="800" height="196" viewBox="0 0 800 196" role="img" aria-label="Contribution Activity: {total} contributions in the last 12 months">
  <rect x="1" y="1" width="798" height="194" rx="16" fill="{t["surface"]}" stroke="{t["border"]}" stroke-width="1.4"/>
  <text x="22" y="34" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif" font-size="15.5" font-weight="700" fill="{t["text"]}">Contribution Activity</text>
  <text x="778" y="34" text-anchor="end" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif" font-size="13" font-weight="600" fill="{t["accent"]}">{total} contributions in the last 12 months</text>
  <line x1="22" y1="46" x2="778" y2="46" stroke="{t["border"]}" stroke-width="1"/>
  {''.join(month_labels)}
  {''.join(day_svgs)}
  {''.join(cells)}
</svg>'''


def render_project_card(meta: dict, repo_node: dict, t: dict) -> str:
    stars = repo_node.get("stargazerCount", 0) if repo_node else 0
    forks = repo_node.get("forkCount", 0) if repo_node else 0
    primary = (repo_node.get("primaryLanguage") or {}).get("name") if repo_node else None
    status = meta["status"]
    status_bg = t["green_soft"] if status == "Live" else t["accent_soft"]
    status_fg = t["green"] if status == "Live" else t["accent"]

    tech_chips = []
    tx = 20
    for tech in meta["tech"]:
        tw = len(tech) * 6.8 + 18
        tech_chips.append(
            f'<g transform="translate({tx}, 126)">'
            f'<rect width="{tw:.0f}" height="24" rx="6" fill="{t["surface2"]}" stroke="{t["border"]}" stroke-width="1"/>'
            f'<text x="{tw/2:.1f}" y="16" text-anchor="middle" font-family="-apple-system, BlinkMacSystemFont, \'Segoe UI\', Roboto, sans-serif" font-size="11" font-weight="600" fill="{t["text"]}">{esc(tech)}</text>'
            f'</g>'
        )
        tx += int(tw) + 6

    live_txt = f'Live: {meta["live"]}' if meta["live"] else (primary or "Open Source")

    # Dynamic right-aligned status & category pills
    st_w = max(52, int(len(status) * 6.6 + 18))
    st_x = 376 - st_w
    cat_w = max(62, int(len(meta["category"]) * 6.4 + 18))
    cat_x = st_x - 6 - cat_w
    title_size = "13.5" if len(meta["repo"]) >= 20 else "15.5"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="396" height="206" viewBox="0 0 396 206" role="img" aria-label="{esc(meta["repo"])}: {esc(meta["desc1"])} {esc(meta["desc2"])}">
  <rect x="1" y="1" width="394" height="204" rx="16" fill="{t["surface"]}" stroke="{t["border"]}" stroke-width="1.4"/>

  <!-- Repo Icon + Name -->
  <rect x="20" y="20" width="28" height="28" rx="8" fill="{t["accent_soft"]}" stroke="{t["accent_border"]}" stroke-width="1"/>
  <path d="M28 28h12v12H28z" fill="none" stroke="{t["accent"]}" stroke-width="1.5"/>
  <path d="M31 32h6M31 36h4" stroke="{t["accent"]}" stroke-width="1.5" stroke-linecap="round"/>

  <text x="56" y="39" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif" font-size="{title_size}" font-weight="700" fill="{t["accent"]}">{esc(meta["repo"])}</text>

  <!-- Category & Status Pills -->
  <rect x="{cat_x}" y="23" width="{cat_w}" height="22" rx="11" fill="{t["surface2"]}" stroke="{t["border"]}" stroke-width="1"/>
  <text x="{cat_x + cat_w / 2:.1f}" y="37.5" text-anchor="middle" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif" font-size="10.5" font-weight="600" fill="{t["muted"]}">{esc(meta["category"])}</text>

  <rect x="{st_x}" y="23" width="{st_w}" height="22" rx="11" fill="{status_bg}"/>
  <text x="{st_x + st_w / 2:.1f}" y="37.5" text-anchor="middle" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif" font-size="10.5" font-weight="700" fill="{status_fg}">{esc(status)}</text>

  <!-- Description -->
  <text x="20" y="78" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif" font-size="13.5" fill="{t["muted"]}">{esc(meta["desc1"])}</text>
  <text x="20" y="98" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif" font-size="13.5" fill="{t["muted"]}">{esc(meta["desc2"])}</text>

  <!-- Tech Stack Chips -->
  {''.join(tech_chips)}

  <!-- Footer Stats Row -->
  <line x1="20" y1="166" x2="376" y2="166" stroke="{t["border"]}" stroke-width="1"/>
  <text x="20" y="187" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="11.5" font-weight="600" fill="{t["muted"]}">★ {stars}   ⑂ {forks}</text>
  <text x="376" y="187" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="11.5" font-weight="600" fill="{t["accent"]}">{esc(live_txt)} ↗</text>
</svg>'''


def main():
    token = get_token()
    user = fetch_github_data(token)
    repo_map = {r["name"]: r for r in user["repositories"]["nodes"]}

    (ROOT / "statistics").mkdir(parents=True, exist_ok=True)
    (ROOT / "projects").mkdir(parents=True, exist_ok=True)

    for mode, t in THEMES.items():
        (ROOT / "statistics" / f"stats-overview-{mode}.svg").write_text(render_stats_overview(user, t))
        (ROOT / "statistics" / f"top-languages-{mode}.svg").write_text(render_top_languages(user, t))
        (ROOT / "statistics" / f"activity-calendar-{mode}.svg").write_text(render_activity_calendar(user, t))

        for meta in FEATURED_META:
            slug = meta["repo"]
            (ROOT / "projects" / f"project-{slug}-{mode}.svg").write_text(
                render_project_card(meta, repo_map.get(slug), t)
            )

    print("Updated live GitHub stats & project cards successfully.")


if __name__ == "__main__":
    main()
