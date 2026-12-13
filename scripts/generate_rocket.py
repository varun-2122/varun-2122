#!/usr/bin/env python3
"""
Generate pure SVG + CSS animated Rocket-Fire contribution graph visualizations
(dark and light themes) from GitHub GraphQL contribution data.

No JavaScript is emitted so GitHub's SVG sanitizer preserves all animations.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any

GRAPHQL_QUERY = """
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
            weekday
          }
        }
      }
    }
  }
}
"""

THEMES: dict[str, dict[str, Any]] = {
    "dark": {
        "card_bg": "#0d1117",
        "card_border": "#30363d",
        "empty_fill": "#161b22",
        "empty_stroke": "#21262d",
        "levels": {
            "FIRST_QUARTILE": "#0e4429",
            "SECOND_QUARTILE": "#006d32",
            "THIRD_QUARTILE": "#26a641",
            "FOURTH_QUARTILE": "#39d353",
        },
        "hud_text": "#8b949e",
        "hud_bright": "#e6edf3",
        "hud_accent": "#58a6ff",
        "month_text": "#7d8590",
        "star": "#30363d",
        "rail": "#21262d",
        "rail_active": "#58a6ff",
        "rocket_body": "#e6edf3",
        "rocket_shade": "#8b949e",
        "rocket_nose": "#58a6ff",
        "rocket_wing": "#f78166",
        "rocket_cockpit": "#79c0ff",
        "flame_outer": "#ff7b72",
        "flame_inner": "#ffd33d",
        "bullet_glow": "#ff7b72",
        "bullet_core": "#ffa657",
        "bullet_tip": "#ffffff",
        "exp_ring": "#58a6ff",
        "exp_sparks": "#ffa657",
    },
    "light": {
        "card_bg": "#ffffff",
        "card_border": "#d0d7de",
        "empty_fill": "#ebedf0",
        "empty_stroke": "#d0d7de",
        "levels": {
            "FIRST_QUARTILE": "#9be9a8",
            "SECOND_QUARTILE": "#40c463",
            "THIRD_QUARTILE": "#30a14e",
            "FOURTH_QUARTILE": "#216e39",
        },
        "hud_text": "#57606a",
        "hud_bright": "#1f2328",
        "hud_accent": "#0969da",
        "month_text": "#656d76",
        "star": "#d0d7de",
        "rail": "#d0d7de",
        "rail_active": "#0969da",
        "rocket_body": "#24292f",
        "rocket_shade": "#57606a",
        "rocket_nose": "#0969da",
        "rocket_wing": "#cf222e",
        "rocket_cockpit": "#54aeff",
        "flame_outer": "#fb8500",
        "flame_inner": "#ffd166",
        "bullet_glow": "#fb8500",
        "bullet_core": "#ffb703",
        "bullet_tip": "#ffffff",
        "exp_ring": "#0969da",
        "exp_sparks": "#fb8500",
    },
}


def fetch_calendar(username: str, token: str) -> dict[str, Any]:
    """Fetch contribution calendar from GitHub GraphQL API."""
    payload = json.dumps({"query": GRAPHQL_QUERY, "variables": {"login": username}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "contribution-rocket-generator",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GitHub GraphQL error {exc.code}: {detail}") from exc

    if "errors" in data:
        raise RuntimeError(f"GraphQL returned errors: {data['errors']}")

    user_node = data.get("data", {}).get("user")
    if not user_node:
        raise RuntimeError(f"User '{username}' not found in GraphQL response")

    return user_node["contributionsCollection"]["contributionCalendar"]


def fmt_pct(t: float, total: float) -> str:
    pct = max(0.0, min(100.0, (t / total) * 100.0))
    return f"{pct:.3f}%"


def compute_streaks(weeks: list[dict[str, Any]]) -> tuple[int, int]:
    """Compute (current_streak, longest_streak) in days from calendar weeks."""
    days = sorted(
        (d for w in weeks for d in w.get("contributionDays", []) if d.get("date")),
        key=lambda d: d["date"],
    )
    if not days:
        return 0, 0

    longest = 0
    running = 0
    for d in days:
        if d.get("contributionCount", 0) > 0:
            running += 1
            longest = max(longest, running)
        else:
            running = 0

    # Current streak: allow today's count to still be 0 if yesterday had contributions
    idx = len(days) - 1
    if days[idx].get("contributionCount", 0) == 0 and idx > 0 and days[idx - 1].get("contributionCount", 0) > 0:
        idx -= 1

    current = 0
    while idx >= 0 and days[idx].get("contributionCount", 0) > 0:
        current += 1
        idx -= 1

    return current, longest


def build_timeline(weeks: list[dict[str, Any]], x0: float, y0: float, cell: float, pitch: float, rocket_y: float):
    """Simulate smooth rocket traversal and bottom-to-top column shooting."""
    rocket_tip_y = rocket_y - 20.0
    bullet_speed = 760.0  # px / sec
    fire_cadence = 0.10   # sec between shots in a column

    def col_cx(col_idx: int) -> float:
        return x0 + col_idx * pitch + cell / 2.0

    def row_cy(row_idx: int) -> float:
        return y0 + row_idx * pitch + cell / 2.0

    active_cols: list[tuple[int, list[dict[str, Any]]]] = []
    for col_idx, week in enumerate(weeks):
        days = sorted(
            (d for d in week.get("contributionDays", []) if d.get("contributionCount", 0) > 0),
            key=lambda d: d.get("weekday", 0),
            reverse=True,
        )
        if days:
            active_cols.append((col_idx, days))

    if not active_cols:
        mid_x = col_cx(max(0, len(weeks) // 2))
        left_x = col_cx(2)
        right_x = col_cx(max(3, len(weeks) - 3))
        total_t = 12.0
        rocket_kf = [(0.0, mid_x), (3.0, left_x), (9.0, right_x), (12.0, mid_x)]
        tilt_kf = [(0.0, 0.0), (0.4, -4.5), (2.8, -4.5), (3.2, 4.5), (8.8, 4.5), (9.2, -4.5), (11.7, -4.5), (12.0, 0.0)]
        return rocket_kf, tilt_kf, [], total_t

    start_col = active_cols[0][0]
    start_x = col_cx(start_col)
    current_col = start_col
    current_x = start_x
    t = 0.25

    rocket_kf: list[tuple[float, float]] = [(0.0, start_x), (t, start_x)]
    tilt_kf: list[tuple[float, float]] = [(0.0, 0.0), (t, 0.0)]
    shots: list[dict[str, Any]] = []
    max_hit = t

    for col_idx, days in active_cols:
        target_x = col_cx(col_idx)
        if col_idx != current_col:
            dx = target_x - current_x
            dt_move = min(0.45, 0.09 + abs(col_idx - current_col) * 0.028)
            bank_angle = 4.5 if dx > 0 else -4.5
            tilt_kf.append((t + 0.02, bank_angle))
            t += dt_move
            rocket_kf.append((t, target_x))
            tilt_kf.append((max(0.0, t - 0.03), bank_angle))
            tilt_kf.append((t + 0.02, 0.0))
            current_col = col_idx
            current_x = target_x

        t += 0.03
        col_last_hit = t
        for day in days:
            row_idx = int(day["weekday"])
            cy = row_cy(row_idx)
            flight = max(0.055, (rocket_tip_y - cy) / bullet_speed)
            t_fire = t
            t_hit = t_fire + flight
            col_last_hit = max(col_last_hit, t_hit)
            max_hit = max(max_hit, t_hit)
            shots.append({
                "id": len(shots),
                "col": col_idx,
                "row": row_idx,
                "cx": target_x,
                "cy": cy,
                "y_start": rocket_tip_y,
                "t_fire": t_fire,
                "t_hit": t_hit,
                "level": day.get("contributionLevel", "FIRST_QUARTILE"),
            })
            t += fire_cadence

        t = max(t, col_last_hit + 0.04)
        rocket_kf.append((t, target_x))

    t_clear = max(t + 0.25, max_hit + 0.65)
    rocket_kf.append((t_clear, current_x))
    tilt_kf.append((t_clear, 0.0))

    t_return = t_clear + 0.85
    if current_x != start_x:
        tilt_kf.append((t_clear + 0.05, -5.0))
        tilt_kf.append((t_return - 0.06, -5.0))
    rocket_kf.append((t_return, start_x))
    tilt_kf.append((t_return, 0.0))

    total_t = t_return + 0.55
    rocket_kf.append((total_t, start_x))
    tilt_kf.append((total_t, 0.0))

    return rocket_kf, tilt_kf, shots, total_t


def month_labels(weeks: list[dict[str, Any]], x0: float, pitch: float) -> list[tuple[float, str]]:
    """Extract evenly spaced month labels from calendar weeks."""
    labels: list[tuple[float, str]] = []
    last_month = ""
    for col_idx, week in enumerate(weeks):
        days = week.get("contributionDays", [])
        if not days:
            continue
        date_str = days[0].get("date", "")
        if not date_str:
            continue
        try:
            m_str = datetime.strptime(date_str, "%Y-%m-%d").strftime("%b")
        except ValueError:
            continue
        if m_str != last_month:
            if col_idx == 0 and len(weeks) > 2:
                next_days = weeks[1].get("contributionDays", [])
                if next_days and next_days[0].get("date", "")[:7] != date_str[:7]:
                    last_month = m_str
                    continue
            labels.append((x0 + col_idx * pitch, m_str))
            last_month = m_str
    return labels


def dedupe_keyframes(kf_list: list[tuple[float, float]], total_t: float) -> list[tuple[str, float]]:
    """Convert (time, val) pairs to strictly increasing percentage keyframes."""
    out: list[tuple[str, float]] = []
    seen: set[str] = set()
    for t_val, v in sorted(kf_list, key=lambda item: item[0]):
        p = fmt_pct(t_val, total_t)
        if p in seen:
            continue
        seen.add(p)
        out.append((p, v))
    return out


def render_svg(calendar: dict[str, Any], theme_name: str, username: str) -> str:
    """Render the self-contained animated SVG string."""
    theme = THEMES[theme_name]
    weeks = calendar.get("weeks", [])
    total_contributions = calendar.get("totalContributions", 0)
    num_weeks = max(1, len(weeks))

    width = 880
    height = 240
    cell = 12.0
    gap = 3.0
    pitch = cell + gap
    grid_w = num_weeks * pitch - gap
    x0 = (width - grid_w) / 2.0
    y0 = 46.0
    rocket_y = 192.0
    rail_y = 222.0

    rocket_kf, tilt_kf, shots, total_t = build_timeline(weeks, x0, y0, cell, pitch, rocket_y)

    last_hit = max((s["t_hit"] for s in shots), default=total_t * 0.8)
    respawn_start = min(total_t - 0.55, last_hit + 0.55)
    respawn_end = total_t - 0.08
    respawn_start_pct = fmt_pct(respawn_start, total_t)
    respawn_end_pct = fmt_pct(respawn_end, total_t)
    exp_peak_pct = fmt_pct(0.06, total_t)
    exp_end_pct = fmt_pct(0.36, total_t)
    safe_user = html.escape(username)

    css_lines: list[str] = [
        f".hud {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; font-size: 10px; letter-spacing: 0.6px; fill: {theme['hud_text']}; }}",
        f".hud-bright {{ fill: {theme['hud_bright']}; font-weight: 600; }}",
        f".hud-accent {{ fill: {theme['hud_accent']}; font-weight: 700; }}",
        f".month {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif; font-size: 9.5px; fill: {theme['month_text']}; }}",
        f".rocket {{ animation: rocket-move {total_t:.3f}s linear infinite; }}",
        f".rocket-tilt {{ animation: rocket-tilt {total_t:.3f}s linear infinite; }}",
        ".thruster { animation: flame-flicker 0.18s ease-in-out infinite alternate; }",
        f".exp {{ opacity: 0; animation: explode {total_t:.3f}s linear infinite; }}",
        f".progress-bar {{ transform-origin: 0 0; animation: wave-progress {total_t:.3f}s linear infinite; }}",
        "@keyframes flame-flicker { 0% { transform: scaleY(0.86) scaleX(0.95); opacity: 0.85; } 100% { transform: scaleY(1.14) scaleX(1.04); opacity: 1; } }",
        "@keyframes explode {",
        "  0% { opacity: 0; transform: scale(0.3); }",
        f"  {exp_peak_pct} {{ opacity: 1; transform: scale(1.0); }}",
        f"  {exp_end_pct} {{ opacity: 0; transform: scale(2.0); }}",
        "  100% { opacity: 0; transform: scale(2.0); }",
        "}",
        "@keyframes wave-progress {",
        "  0% { transform: scaleX(0.015); opacity: 0.8; }",
        f"  {fmt_pct(last_hit, total_t)} {{ transform: scaleX(1.0); opacity: 0.95; }}",
        f"  {respawn_start_pct} {{ transform: scaleX(1.0); opacity: 0.9; }}",
        f"  {respawn_end_pct} {{ transform: scaleX(0.015); opacity: 0.4; }}",
        "  100% { transform: scaleX(0.015); opacity: 0.8; }",
        "}",
    ]

    rocket_stops = [f"  {p} {{ transform: translateX({v:.2f}px); }}" for p, v in dedupe_keyframes(rocket_kf, total_t)]
    css_lines.append("@keyframes rocket-move {\n" + "\n".join(rocket_stops) + "\n}")

    tilt_stops = [f"  {p} {{ transform: rotate({v:.2f}deg); }}" for p, v in dedupe_keyframes(tilt_kf, total_t)]
    css_lines.append("@keyframes rocket-tilt {\n" + "\n".join(tilt_stops) + "\n}")

    for s in shots:
        sid = s["id"]
        hit_t = s["t_hit"]
        pre_pct = fmt_pct(max(0.0, hit_t - 0.015), total_t)
        hit_pct = fmt_pct(hit_t + 0.03, total_t)
        css_lines.append(
            f".t{sid} {{ animation: d{sid} {total_t:.3f}s linear infinite; }}\n"
            f"@keyframes d{sid} {{ 0%,{pre_pct} {{ opacity: 1; transform: scale(1); }} "
            f"{hit_pct},{respawn_start_pct} {{ opacity: 0; transform: scale(0.35); }} "
            f"{respawn_end_pct},100% {{ opacity: 1; transform: scale(1); }} }}"
        )

    pool_size = 10
    bullet_pools: list[list[dict[str, Any]]] = [[] for _ in range(pool_size)]
    for idx, s in enumerate(shots):
        bullet_pools[idx % pool_size].append(s)

    bullet_elements: list[str] = []
    for b_idx, pool_shots in enumerate(bullet_pools):
        if not pool_shots:
            continue
        stops: list[tuple[float, str]] = [
            (0.0, f"opacity: 0; transform: translate({pool_shots[0]['cx']:.2f}px, {pool_shots[0]['y_start']:.2f}px);")
        ]
        for s in pool_shots:
            t_prep = max(0.002, s["t_fire"] - 0.018)
            t_fire = s["t_fire"]
            t_hit = s["t_hit"]
            t_end = min(total_t - 0.002, t_hit + 0.018)
            cx_s = f"{s['cx']:.2f}px"
            ys_s = f"{s['y_start']:.2f}px"
            ye_s = f"{s['cy']:.2f}px"
            stops.append((t_prep, f"opacity: 0; transform: translate({cx_s}, {ys_s});"))
            stops.append((t_fire, f"opacity: 1; transform: translate({cx_s}, {ys_s});"))
            stops.append((t_hit, f"opacity: 1; transform: translate({cx_s}, {ye_s});"))
            stops.append((t_end, f"opacity: 0; transform: translate({cx_s}, {ye_s});"))
        stops.append((total_t, f"opacity: 0; transform: translate({pool_shots[-1]['cx']:.2f}px, {pool_shots[-1]['y_start']:.2f}px);"))

        kf_lines = []
        used_p: set[str] = set()
        for st_t, st_css in stops:
            p_str = fmt_pct(st_t, total_t)
            if p_str in used_p:
                continue
            used_p.add(p_str)
            kf_lines.append(f"  {p_str} {{ {st_css} }}")
        css_lines.append(f".b{b_idx} {{ opacity: 0; animation: bmove{b_idx} {total_t:.3f}s linear infinite; }}")
        css_lines.append("@keyframes bmove" + str(b_idx) + " {\n" + "\n".join(kf_lines) + "\n}")

        bullet_elements.append(
            f'<g class="b{b_idx}">'
            f'<circle cx="0" cy="0" r="5" fill="{theme["bullet_glow"]}" opacity="0.28"/>'
            f'<rect x="-2" y="-6.5" width="4" height="11" rx="2" fill="{theme["bullet_core"]}"/>'
            f'<circle cx="0" cy="-4.5" r="1.6" fill="{theme["bullet_tip"]}"/>'
            f"</g>"
        )

    # Subtle static stars (no distraction)
    stars = [
        (48, 162, 1.0), (132, 178, 0.9), (218, 160, 1.1), (318, 182, 0.9),
        (430, 165, 1.0), (542, 180, 0.9), (656, 162, 1.1), (772, 176, 0.9),
        (838, 158, 1.0), (88, 202, 0.9), (274, 204, 1.0), (610, 202, 0.9),
    ]
    star_svg = "\n    ".join(
        f'<circle cx="{sx}" cy="{sy}" r="{sr}" fill="{theme["star"]}" opacity="0.45"/>'
        for sx, sy, sr in stars
    )

    months_svg = "".join(
        f'<text x="{mx:.1f}" y="39" class="month">{ml}</text>'
        for mx, ml in month_labels(weeks, x0, pitch)
    )

    empty_rects: list[str] = []
    for col_idx, week in enumerate(weeks):
        for day in week.get("contributionDays", []):
            row_idx = int(day["weekday"])
            rx = x0 + col_idx * pitch
            ry = y0 + row_idx * pitch
            empty_rects.append(
                f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{cell:.0f}" height="{cell:.0f}" '
                f'rx="2.5" fill="{theme["empty_fill"]}" stroke="{theme["empty_stroke"]}" stroke-width="0.6"/>'
            )

    target_groups: list[str] = []
    explosion_groups: list[str] = []
    half = cell / 2.0
    for s in shots:
        sid = s["id"]
        cx = s["cx"]
        cy = s["cy"]
        fill = theme["levels"].get(s["level"], theme["levels"]["FIRST_QUARTILE"])
        target_groups.append(
            f'<g transform="translate({cx:.2f}, {cy:.2f})">'
            f'<rect class="t{sid}" x="-{half:.1f}" y="-{half:.1f}" width="{cell:.0f}" height="{cell:.0f}" '
            f'rx="2.5" fill="{fill}"/>'
            f"</g>"
        )
        delay = s["t_hit"]
        explosion_groups.append(
            f'<g transform="translate({cx:.2f}, {cy:.2f})">'
            f'<g class="exp" style="animation-delay: {delay:.3f}s;">'
            f'<circle cx="0" cy="0" r="6" fill="none" stroke="{theme["exp_ring"]}" stroke-width="1.4"/>'
            f'<path d="M-4.5,-4.5 L-7,-7 M4.5,-4.5 L7,-7 M-4.5,4.5 L-7,7 M4.5,4.5 L7,7" '
            f'stroke="{theme["exp_sparks"]}" stroke-width="1.5" stroke-linecap="round"/>'
            f"</g></g>"
        )

    style_block = "\n    ".join(css_lines)
    targets_count = len(shots)
    current_streak, longest_streak = compute_streaks(weeks)

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="100%" role="img" aria-label="Contribution Rocket Invaders for {safe_user}">
  <title>Contribution Rocket Invaders - {safe_user}</title>
  <style>
    {style_block}
  </style>

  <!-- Card Frame -->
  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="10" fill="{theme['card_bg']}" stroke="{theme['card_border']}" stroke-width="1"/>

  <!-- Subtle Starfield -->
  <g>
    {star_svg}
  </g>

  <!-- Minimal Header -->
  <text x="{x0:.1f}" y="22" class="hud"><tspan class="hud-accent">▲</tspan> <tspan class="hud-bright">CONTRIBUTION INVADERS</tspan> · @{safe_user}</text>
  <text x="{x0 + grid_w:.1f}" y="22" text-anchor="end" class="hud"><tspan class="hud-bright">{total_contributions}</tspan> COMMITS · <tspan class="hud-accent">{targets_count}</tspan> DAYS · <tspan class="hud-bright">{current_streak}D</tspan> STREAK · BEST {longest_streak}D</text>

  <!-- Month Labels -->
  <g>
    {months_svg}
  </g>

  <!-- Base Contribution Grid -->
  <g>
    {"".join(empty_rects)}
  </g>

  <!-- Active Contribution Targets -->
  <g>
    {"".join(target_groups)}
  </g>

  <!-- Fireballs -->
  <g>
    {"".join(bullet_elements)}
  </g>

  <!-- Small Explosions -->
  <g>
    {"".join(explosion_groups)}
  </g>

  <!-- Launch Rail & Progress -->
  <g transform="translate({x0:.1f}, {rail_y:.1f})">
    <rect x="0" y="0" width="{grid_w:.1f}" height="2.5" rx="1.25" fill="{theme['rail']}"/>
    <rect class="progress-bar" x="0" y="0" width="{grid_w:.1f}" height="2.5" rx="1.25" fill="{theme['rail_active']}"/>
  </g>

  <!-- Sleek Rocket -->
  <g transform="translate(0, {rocket_y:.1f})">
    <g class="rocket">
      <g class="rocket-tilt">
        <!-- Main Thruster Flame -->
        <g transform="translate(0, 10.5)">
          <g class="thruster">
            <polygon points="-4.2,0 4.2,0 0,14" fill="{theme['flame_outer']}"/>
            <polygon points="-2,0 2,0 0,8.5" fill="{theme['flame_inner']}"/>
          </g>
        </g>
        <!-- Swept Wings -->
        <polygon points="-13,9.5 -5.5,-3 -5.5,8.5" fill="{theme['rocket_wing']}"/>
        <polygon points="13,9.5 5.5,-3 5.5,8.5" fill="{theme['rocket_wing']}"/>
        <!-- Fuselage -->
        <path d="M0,-19 C4,-12 6,-4 6,9 L-6,9 C-6,-4 -4,-12 0,-19 Z" fill="{theme['rocket_body']}"/>
        <!-- Nose Tip -->
        <path d="M0,-19 C2.4,-14 3.8,-10 4.2,-7.5 L-4.2,-7.5 C-3.8,-10 -2.4,-14 0,-19 Z" fill="{theme['rocket_nose']}"/>
        <!-- Cockpit -->
        <ellipse cx="0" cy="-2" rx="2.6" ry="4.2" fill="{theme['rocket_cockpit']}"/>
        <!-- Engine Nozzle -->
        <rect x="-4" y="8.5" width="8" height="2.5" rx="1" fill="{theme['rocket_shade']}"/>
      </g>
    </g>
  </g>
</svg>
"""
    return svg


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate animated Contribution Rocket SVGs.")
    parser.add_argument("--username", default=os.environ.get("GITHUB_USERNAME", "varun-2122"))
    parser.add_argument("--out-dir", default="dist")
    parser.add_argument("--sample-json", help="Optional local JSON file (for offline testing)")
    args = parser.parse_args()

    if args.sample_json:
        raw = json.loads(Path(args.sample_json).read_text(encoding="utf-8"))
        if "calendar_data" in raw:
            calendar = raw["calendar_data"]["data"]["user"]["contributionsCollection"]["contributionCalendar"]
        elif "data" in raw:
            calendar = raw["data"]["user"]["contributionsCollection"]["contributionCalendar"]
        else:
            calendar = raw
    else:
        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            print("Error: GITHUB_TOKEN environment variable is required.", file=sys.stderr)
            return 1
        calendar = fetch_calendar(args.username, token)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    for theme_name in ("dark", "light"):
        svg_content = render_svg(calendar, theme_name, args.username)
        out_path = out_dir / f"rocket-{theme_name}.svg"
        out_path.write_text(svg_content, encoding="utf-8")
        print(f"Generated {out_path} ({len(svg_content)} bytes)")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
