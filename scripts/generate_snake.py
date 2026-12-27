#!/usr/bin/env python3
"""Generate Ivory Slate contribution snake SVG, static calendar SVG, and animated GIF from live GitHub data."""

import json
import os
import subprocess
import urllib.request
from pathlib import Path

try:
    from PIL import Image, ImageDraw
except ImportError:
    Image = None
    ImageDraw = None

USERNAME = os.environ.get("GITHUB_USERNAME", "Deepaksuiwal")
OUT_DIR = Path(__file__).resolve().parent.parent / "assets" / "contributions"

BG = "#FFFFFF"
IVORY = "#F8FAFC"
BORDER = "#E2E8F0"
PRIMARY = "#0F172A"
SECONDARY = "#475569"
MUTED = "#64748B"
ACCENT = "#2563EB"
DEEP_BLUE = "#1D4ED8"
NAVY_HEAD = "#1E3A8A"
SOFT_BLUE = "#EFF6FF"
CONN = "#BFDBFE"
GREEN = "#16A34A"
RAMP = ["#F1F5F9", "#DBEAFE", "#93C5FD", "#60A5FA", "#1D4ED8"]

FONT_SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
FONT_MONO = "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace"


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
    if data.get("errors") or not data.get("data", {}).get("user"):
        raise RuntimeError(f"GitHub GraphQL error: {data}")
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def short_month(ym: str) -> str:
    names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    m = int(ym.split("-")[1]) - 1
    return names[m] if 0 <= m < 12 else ym


def build_header_divider():
    header = f'''<svg xmlns="http://www.w3.org/2000/svg" width="860" height="128" viewBox="0 0 860 128" role="img" aria-label="10 / CONTRIBUTION ACTIVITY — Every Contribution Counts.">
  <defs>
    <linearGradient id="conHead_line" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{ACCENT}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{ACCENT}" stop-opacity="1"/>
      <stop offset="100%" stop-color="{ACCENT}" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="conHead_clip"><rect x="24" y="108" width="812" height="3" rx="1.5"/></clipPath>
  </defs>
  <rect x="1" y="1" width="858" height="126" rx="14" fill="{BG}" stroke="{BORDER}" stroke-width="1.3"/>
  <rect x="24" y="16" width="248" height="24" rx="12" fill="{SOFT_BLUE}" stroke="{CONN}" stroke-width="1"/>
  <text x="148" y="32" text-anchor="middle" font-family="{FONT_MONO}" font-size="11.5" font-weight="700" fill="{ACCENT}" letter-spacing="0.9">10 / CONTRIBUTION ACTIVITY</text>
  <text x="24" y="71" font-family="{FONT_SANS}" font-size="27" font-weight="800" fill="{PRIMARY}" letter-spacing="-0.6">Every Contribution Counts.</text>
  <text x="24" y="96" font-family="{FONT_SANS}" font-size="14.5" font-weight="500" fill="{MUTED}">Visualizing daily build momentum across real public repositories.</text>
  <rect x="24" y="108" width="812" height="2.5" rx="1.25" fill="{BORDER}"/>
  <rect x="24" y="108" width="184" height="2.5" rx="1.25" fill="{ACCENT}"/>
  <g clip-path="url(#conHead_clip)">
    <rect x="-220" y="107.5" width="240" height="3.5" rx="1.75" fill="url(#conHead_line)">
      <animate attributeName="x" values="-220;850" dur="9.5s" repeatCount="indefinite"/>
    </rect>
  </g>
</svg>'''
    (OUT_DIR / "contribution-header.svg").write_text(header)

    divider = f'''<svg xmlns="http://www.w3.org/2000/svg" width="860" height="86" viewBox="0 0 860 86" role="img" aria-label="Steady momentum. Meaningful commits. Continuous growth.">
  <defs>
    <linearGradient id="conFoot_g" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{ACCENT}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{ACCENT}" stop-opacity="0.95"/>
      <stop offset="100%" stop-color="{ACCENT}" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="conFoot_c"><rect x="190" y="15" width="480" height="2.5" rx="1.25"/></clipPath>
  </defs>
  <rect x="1" y="1" width="858" height="84" rx="14" fill="{IVORY}" stroke="{BORDER}" stroke-width="1.3"/>
  <rect x="190" y="15" width="480" height="2.5" rx="1.25" fill="{BORDER}"/>
  <g clip-path="url(#conFoot_c)">
    <rect x="40" y="14.5" width="170" height="3.5" rx="1.75" fill="url(#conFoot_g)">
      <animate attributeName="x" values="40;650" dur="8.5s" repeatCount="indefinite"/>
    </rect>
  </g>
  <text x="430" y="46" text-anchor="middle" font-family="{FONT_SANS}" font-size="16.5" font-weight="700" fill="{PRIMARY}" letter-spacing="-0.2">Steady momentum. <tspan fill="{ACCENT}">Meaningful commits.</tspan> Continuous growth.</text>
  <text x="430" y="68" text-anchor="middle" font-family="{FONT_MONO}" font-size="11" font-weight="700" fill="{MUTED}" letter-spacing="1.1">CONTRIBUTION SNAKE AUTO-UPDATED DAILY VIA GITHUB ACTIONS</text>
</svg>'''
    (OUT_DIR / "contribution-divider.svg").write_text(divider)


def build_snake_svg(cal: dict, animated: bool = True) -> str:
    weeks = cal["weeks"][-52:]
    total = cal["totalContributions"]
    level_map = {
        "NONE": 0,
        "FIRST_QUARTILE": 1,
        "SECOND_QUARTILE": 2,
        "THIRD_QUARTILE": 3,
        "FOURTH_QUARTILE": 4,
    }

    start_x = 32
    start_y = 66
    step = 15.3
    size = 12.0
    cols = len(weeks)
    rows = 7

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
    dur = 26.0

    # Month labels with minimum horizontal spacing check
    month_labels = []
    last_m = ""
    last_lx = -100.0
    for c, w in enumerate(weeks):
        if w["contributionDays"]:
            m = short_month(w["contributionDays"][0]["date"][:7])
            lx = start_x + c * step
            if m != last_m:
                last_m = m
                if lx - last_lx >= 34 and c < cols - 1:
                    last_lx = lx
                    month_labels.append(
                        f'<text x="{lx:.1f}" y="{start_y - 9}" font-family="{FONT_MONO}" font-size="10" font-weight="700" fill="{MUTED}">{m}</text>'
                    )

    cells_svg = []
    for c, w in enumerate(weeks):
        days = w["contributionDays"]
        for r, d in enumerate(days):
            lvl = level_map.get(d["contributionLevel"], 0)
            cx = start_x + c * step
            cy = start_y + r * step
            base_color = RAMP[lvl]
            if animated and lvl > 0 and (c, r) in visit_order:
                step_idx = visit_order.index((c, r))
                frac = step_idx / total_steps
                t1 = max(0.01, min(0.95, frac))
                t2 = min(0.97, t1 + 0.022)
                cells_svg.append(
                    f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{size}" height="{size}" rx="2.6" fill="{base_color}">'
                    f'<animate attributeName="fill" values="{base_color};{base_color};{RAMP[0]};{RAMP[0]};{base_color}" '
                    f'keyTimes="0;{t1:.4f};{t2:.4f};0.985;1" dur="{dur}s" repeatCount="indefinite"/>'
                    f"</rect>"
                )
            else:
                cells_svg.append(
                    f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{size}" height="{size}" rx="2.6" fill="{base_color}"/>'
                )

    path_d = "M " + " L ".join(f"{x:.1f} {y:.1f}" for x, y in path_points)
    uid = "snk_ivory"

    snake_svg = []
    if animated:
        segments = [
            (0.0, 5.8, NAVY_HEAD, 1.0),
            (-0.08, 5.2, DEEP_BLUE, 0.96),
            (-0.16, 4.7, ACCENT, 0.9),
            (-0.24, 4.2, ACCENT, 0.78),
            (-0.32, 3.7, "#60A5FA", 0.65),
            (-0.40, 3.1, "#93C5FD", 0.5),
        ]
        for begin_off, r_seg, col_seg, op in segments:
            neg_begin = f"{begin_off:.2f}s"
            snake_svg.append(
                f'<circle r="{r_seg}" fill="{col_seg}" opacity="{op}">'
                f'<animateMotion dur="{dur}s" begin="{neg_begin}" repeatCount="indefinite">'
                f'<mpath href="#{uid}_path"/>'
                f"</animateMotion>"
                f"</circle>"
            )

    legend = (
        f'<text x="32" y="191" font-family="{FONT_MONO}" font-size="10.5" font-weight="600" fill="{MUTED}">Less</text>'
        + "".join(
            f'<rect x="{68 + i * 16}" y="181" width="12" height="12" rx="2.6" fill="{c}"/>'
            for i, c in enumerate(RAMP)
        )
        + f'<text x="152" y="191" font-family="{FONT_MONO}" font-size="10.5" font-weight="600" fill="{MUTED}">More</text>'
    )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="860" height="208" viewBox="0 0 860 208" role="img" aria-label="Ivory Slate Contribution Snake Animation for {USERNAME} ({total} contributions)">
  <rect x="1" y="1" width="858" height="206" rx="16" fill="{BG}" stroke="{BORDER}" stroke-width="1.4"/>
  <rect x="28" y="16" width="12" height="12" rx="3" fill="{ACCENT}"/>
  <text x="48" y="27" font-family="{FONT_SANS}" font-size="15.5" font-weight="800" fill="{PRIMARY}">Contribution Graph Snake</text>
  <rect x="556" y="12" width="274" height="24" rx="12" fill="{SOFT_BLUE}" stroke="{CONN}" stroke-width="1"/>
  <text x="693" y="28" text-anchor="middle" font-family="{FONT_MONO}" font-size="10.5" font-weight="700" fill="{ACCENT}">LIVE · {total} CONTRIBUTIONS (12M)</text>
  <path id="{uid}_path" d="{path_d}" fill="none" stroke="none"/>
  {''.join(month_labels)}
  {''.join(cells_svg)}
  {''.join(snake_svg)}
  {legend}
  <text x="828" y="191" text-anchor="end" font-family="{FONT_MONO}" font-size="10.5" font-weight="600" fill="{SECONDARY}">@{USERNAME} · Auto-Updated Daily</text>
</svg>'''


def hex_rgb(hx: str):
    hx = hx.lstrip("#")
    return tuple(int(hx[i : i + 2], 16) for i in (0, 2, 4))


def build_snake_gif(cal: dict, gif_path: Path):
    if Image is None:
        return
    weeks = cal["weeks"][-52:]
    level_map = {
        "NONE": 0,
        "FIRST_QUARTILE": 1,
        "SECOND_QUARTILE": 2,
        "THIRD_QUARTILE": 3,
        "FOURTH_QUARTILE": 4,
    }
    w, h = 860, 176
    start_x, start_y, step, size = 32, 42, 15, 11
    cols, rows = len(weeks), 7
    visit = []
    for c in range(cols):
        it = range(rows) if c % 2 == 0 else range(rows - 1, -1, -1)
        for r in it:
            visit.append((c, r))

    grid = []
    for c, wk in enumerate(weeks):
        col_lvls = [level_map.get(d["contributionLevel"], 0) for d in wk["contributionDays"]]
        grid.append(col_lvls)

    frames = []
    total_pos = len(visit)
    stride = 6  # ~60 smooth frames across serpentine traversal
    for idx in range(0, total_pos, stride):
        im = Image.new("RGB", (w, h), hex_rgb(BG))
        dr = ImageDraw.Draw(im)
        dr.rounded_rectangle([1, 1, w - 2, h - 2], radius=14, fill=hex_rgb(BG), outline=hex_rgb(BORDER), width=2)
        eaten = set(visit[: idx + 1])
        for c in range(cols):
            for r in range(min(rows, len(grid[c]))):
                lvl = grid[c][r]
                fill_hex = RAMP[0] if (c, r) in eaten else RAMP[lvl]
                x0 = start_x + c * step
                y0 = start_y + r * step
                dr.rounded_rectangle([x0, y0, x0 + size, y0 + size], radius=2, fill=hex_rgb(fill_hex))
        # Snake body segments trailing behind head
        seg_cols = [NAVY_HEAD, DEEP_BLUE, ACCENT, ACCENT, "#60A5FA", "#93C5FD"]
        seg_r = [6, 5, 5, 4, 4, 3]
        for s_i, (scol, sr) in enumerate(zip(seg_cols, seg_r)):
            p_i = idx - s_i * 2
            if 0 <= p_i < total_pos:
                sc, srow = visit[p_i]
                px = start_x + sc * step + size / 2
                py = start_y + srow * step + size / 2
                dr.ellipse([px - sr, py - sr, px + sr, py + sr], fill=hex_rgb(scol))
        frames.append(im.convert("P", palette=Image.ADAPTIVE, colors=48))

    frames[0].save(
        gif_path,
        save_all=True,
        append_images=frames[1:],
        duration=95,
        loop=0,
        optimize=True,
    )


def main():
    token = get_token()
    cal = fetch_calendar(token)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    build_header_divider()
    (OUT_DIR / "contribution-snake.svg").write_text(build_snake_svg(cal, animated=True))
    (OUT_DIR / "contribution-calendar-static.svg").write_text(build_snake_svg(cal, animated=False))
    build_snake_gif(cal, OUT_DIR / "contribution-snake.gif")
    print("Generated Ivory Slate contribution snake assets in assets/contributions/.")


if __name__ == "__main__":
    main()
