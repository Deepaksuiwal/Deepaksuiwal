#!/usr/bin/env python3
"""Generate animated Ivory Slate contribution snake SVGs (light & dark) from real GitHub contribution data."""

import json
import os
import subprocess
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "Deepaksuiwal")
OUT_DIR = Path(__file__).resolve().parent.parent / "assets" / "animations"

THEMES = {
    "light": {
        "surface": "#FFFFFF",
        "border": "#E2E8F0",
        "text": "#0F172A",
        "muted": "#475569",
        "snake": "#2563EB",
        "snake_head": "#1D4ED8",
        "heat": ["#F1F5F9", "#BBF7D0", "#4ADE80", "#22C55E", "#16A34A"],
    },
    "dark": {
        "surface": "#161B22",
        "border": "#30363D",
        "text": "#F8FAFC",
        "muted": "#94A3B8",
        "snake": "#3B82F6",
        "snake_head": "#60A5FA",
        "heat": ["#1E293B", "#14532D", "#15803D", "#22C55E", "#4ADE80"],
    },
}


def get_token() -> str:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        return token.strip()
    return subprocess.check_output(["gh", "auth", "token"]).decode().strip()


def fetch_calendar(token: str) -> dict:
    query = """
    query($login: String!) {
      user(login: $login) {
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
            "User-Agent": "Deepaksuiwal-Snake-Generator",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode())
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def build_snake_svg(cal: dict, mode: str, t: dict) -> str:
    weeks = cal["weeks"][-52:]
    total = cal["totalContributions"]
    level_map = {
        "NONE": 0,
        "FIRST_QUARTILE": 1,
        "SECOND_QUARTILE": 2,
        "THIRD_QUARTILE": 3,
        "FOURTH_QUARTILE": 4,
    }

    start_x = 34
    start_y = 50
    step = 14
    size = 10.5
    cols = len(weeks)
    rows = 7

    # Build boustrophedon (serpentine) path across all contribution columns
    path_points = []
    visit_order = []
    for c in range(cols):
        row_iter = range(rows) if c % 2 == 0 else range(rows - 1, -1, -1)
        for r in row_iter:
            px = start_x + c * step + size / 2
            py = start_y + r * step + size / 2
            path_points.append((px, py))
            visit_order.append((c, r))

    total_steps = max(len(visit_order) - 1, 1)
    dur = 26.0  # smooth, calm daily snake loop

    # Render cells (cells with contributions fade gently when the snake passes, then reset on loop)
    cells_svg = []
    for c, w in enumerate(weeks):
        days = w["contributionDays"]
        for r, d in enumerate(days):
            lvl = level_map.get(d["contributionLevel"], 0)
            cx = start_x + c * step
            cy = start_y + r * step
            base_color = t["heat"][lvl]
            if lvl > 0 and (c, r) in visit_order:
                step_idx = visit_order.index((c, r))
                frac = step_idx / total_steps
                t1 = max(0.01, min(0.95, frac))
                t2 = min(0.97, t1 + 0.025)
                cells_svg.append(
                    f'<rect x="{cx}" y="{cy}" width="{size}" height="{size}" rx="2.5" fill="{base_color}">'
                    f'<animate attributeName="fill" values="{base_color};{base_color};{t["heat"][0]};{t["heat"][0]};{base_color}" '
                    f'keyTimes="0;{t1:.4f};{t2:.4f};0.985;1" dur="{dur}s" repeatCount="indefinite"/>'
                    f'</rect>'
                )
            else:
                cells_svg.append(
                    f'<rect x="{cx}" y="{cy}" width="{size}" height="{size}" rx="2.5" fill="{base_color}"/>'
                )

    # Smooth path string
    path_d = "M " + " L ".join(f"{x:.1f} {y:.1f}" for x, y in path_points)
    uid = f"snk_{mode}"

    # 5-segment royal-blue snake following the exact serpentine path with staggered begin offsets
    segments = [
        (0.0, 5.2, t["snake_head"], 1.0),
        (-0.08, 4.6, t["snake"], 0.92),
        (-0.16, 4.1, t["snake"], 0.78),
        (-0.24, 3.6, t["snake"], 0.62),
        (-0.32, 3.0, t["snake"], 0.45),
    ]
    snake_svg = []
    for begin_off, r_seg, col_seg, op in segments:
        begin_attr = f"{dur + begin_off:.2f}s" if begin_off < 0 else "0s"
        # Use negative begin so all segments start visible on frame 0
        neg_begin = f"{begin_off:.2f}s"
        snake_svg.append(
            f'<circle r="{r_seg}" fill="{col_seg}" opacity="{op}">'
            f'<animateMotion dur="{dur}s" begin="{neg_begin}" repeatCount="indefinite">'
            f'<mpath href="#{uid}_path"/>'
            f'</animateMotion>'
            f'</circle>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="800" height="168" viewBox="0 0 800 168" role="img" aria-label="Animated GitHub Contribution Snake for {USERNAME} ({total} contributions)">
  <rect x="1" y="1" width="798" height="166" rx="16" fill="{t["surface"]}" stroke="{t["border"]}" stroke-width="1.4"/>
  <text x="34" y="30" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif" font-size="14" font-weight="700" fill="{t["text"]}">Contribution Snake</text>
  <text x="766" y="30" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="11.5" font-weight="600" fill="{t["snake"]}">Live Graph · {total} Contributions (Auto-Updated Daily)</text>
  <path id="{uid}_path" d="{path_d}" fill="none" stroke="none"/>
  {''.join(cells_svg)}
  {''.join(snake_svg)}
</svg>'''


def main():
    token = get_token()
    cal = fetch_calendar(token)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for mode, t in THEMES.items():
        (OUT_DIR / f"snake-{mode}.svg").write_text(build_snake_svg(cal, mode, t))
    print("Generated animated snake SVGs (light & dark) from live contribution data.")


if __name__ == "__main__":
    main()
