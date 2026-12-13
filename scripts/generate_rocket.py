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
        "nebula_inner": "#162844",
        "nebula_outer": "#0d1117",
        "grid_line": "#1f2937",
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
        "hud_gold": "#ffd33d",
        "month_text": "#7d8590",
        "star_a": "#8b949e",
        "star_b": "#58a6ff",
        "rail": "#21262d",
        "rail_active": "#58a6ff",
        "rocket_body": "#f0f6fc",
        "rocket_shade": "#8b949e",
        "rocket_nose": "#58a6ff",
        "rocket_wing": "#f78166",
        "rocket_wing_dark": "#da3633",
        "rocket_cockpit": "#79c0ff",
        "flame_outer": "#ff7b72",
        "flame_mid": "#ffa657",
        "flame_inner": "#ffd33d",
        "bullet_aura": "#ff7b72",
        "bullet_mid": "#ffa657",
        "bullet_core": "#ffd33d",
        "super_aura": "#58a6ff",
        "super_core": "#79c0ff",
        "bullet_tip": "#ffffff",
        "exp_ring_outer": "#58a6ff",
        "exp_ring_inner": "#ffd33d",
        "exp_sparks": "#ffa657",
        "exp_flash": "#ffffff",
    },
    "light": {
        "card_bg": "#ffffff",
        "card_border": "#d0d7de",
        "nebula_inner": "#ddf4ff",
        "nebula_outer": "#ffffff",
        "grid_line": "#eaeef2",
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
        "hud_gold": "#bf8700",
        "month_text": "#656d76",
        "star_a": "#afb8c1",
        "star_b": "#54aeff",
        "rail": "#d0d7de",
        "rail_active": "#0969da",
        "rocket_body": "#24292f",
        "rocket_shade": "#57606a",
        "rocket_nose": "#0969da",
        "rocket_wing": "#cf222e",
        "rocket_wing_dark": "#a40e26",
        "rocket_cockpit": "#54aeff",
        "flame_outer": "#fb8500",
        "flame_mid": "#ff9f1c",
        "flame_inner": "#ffd166",
        "bullet_aura": "#fb8500",
        "bullet_mid": "#ff9f1c",
        "bullet_core": "#ffb703",
        "super_aura": "#0969da",
        "super_core": "#54aeff",
        "bullet_tip": "#ffffff",
        "exp_ring_outer": "#0969da",
        "exp_ring_inner": "#fb8500",
        "exp_sparks": "#fb8500",
        "exp_flash": "#ffffff",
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


def build_timeline(weeks: list[dict[str, Any]], x0: float, y0: float, cell: float, pitch: float, rocket_y: float):
    """Simulate starfighter horizontal glide, wing banking, firing recoil, and bottom-to-top column clearing."""
    rocket_tip_y = rocket_y - 24.0
    bullet_speed = 900.0  # px / sec
    fire_cadence = 0.085  # sec between shots in a column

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
        tilt_kf = [(0.0, 0.0), (0.5, -9.0), (2.8, -9.0), (3.2, 9.0), (8.8, 9.0), (9.2, -9.0), (11.7, -9.0), (12.0, 0.0)]
        recoil_kf = [(0.0, 0.0), (12.0, 0.0)]
        return rocket_kf, tilt_kf, recoil_kf, [], total_t

    launch_x = col_cx(0)
    current_col = 0
    current_x = launch_x
    t = 0.12

    rocket_kf: list[tuple[float, float]] = [(0.0, launch_x), (t, launch_x)]
    tilt_kf: list[tuple[float, float]] = [(0.0, 0.0), (t, 0.0)]
    recoil_kf: list[tuple[float, float]] = [(0.0, 0.0)]
    shots: list[dict[str, Any]] = []
    max_hit = t

    for col_idx, days in active_cols:
        target_x = col_cx(col_idx)
        if col_idx != current_col:
            dx = target_x - current_x
            dt_move = min(0.45, 0.08 + abs(col_idx - current_col) * 0.024)
            bank_angle = 10.0 if dx > 0 else -10.0
            tilt_kf.append((t + 0.015, bank_angle))
            t += dt_move
            rocket_kf.append((t, target_x))
            tilt_kf.append((max(0.0, t - 0.03), bank_angle))
            tilt_kf.append((t + 0.015, 0.0))
            current_col = col_idx
            current_x = target_x

        t += 0.025
        col_last_hit = t
        for day in days:
            row_idx = int(day["weekday"])
            cy = row_cy(row_idx)
            flight = max(0.045, (rocket_tip_y - cy) / bullet_speed)
            t_fire = t
            t_hit = t_fire + flight
            col_last_hit = max(col_last_hit, t_hit)
            max_hit = max(max_hit, t_hit)

            # Crisp recoil kick on each blast
            recoil_kf.append((max(0.0, t_fire - 0.012), 0.0))
            recoil_kf.append((t_fire + 0.014, 3.2))
            recoil_kf.append((t_fire + 0.070, 0.0))

            level = day.get("contributionLevel", "FIRST_QUARTILE")
            shots.append({
                "id": len(shots),
                "col": col_idx,
                "row": row_idx,
                "cx": target_x,
                "cy": cy,
                "y_start": rocket_tip_y,
                "t_fire": t_fire,
                "t_hit": t_hit,
                "level": level,
                "is_super": level in ("THIRD_QUARTILE", "FOURTH_QUARTILE"),
                "count": day.get("contributionCount", 0),
                "date": day.get("date", ""),
            })
            t += fire_cadence

        t = max(t, col_last_hit + 0.03)
        rocket_kf.append((t, target_x))

    t_clear = max(t + 0.15, max_hit + 0.55)
    rocket_kf.append((t_clear, current_x))
    tilt_kf.append((t_clear, 0.0))

    t_return = t_clear + 0.80
    if current_x != launch_x:
        tilt_kf.append((t_clear + 0.04, -11.0))
        tilt_kf.append((t_return - 0.06, -11.0))
    rocket_kf.append((t_return, launch_x))
    tilt_kf.append((t_return, 0.0))

    total_t = t_return + 0.45
    rocket_kf.append((total_t, launch_x))
    tilt_kf.append((total_t, 0.0))
    recoil_kf.append((total_t, 0.0))

    return rocket_kf, tilt_kf, recoil_kf, shots, total_t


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
    height = 256
    cell = 12.0
    gap = 3.0
    pitch = cell + gap
    grid_w = num_weeks * pitch - gap
    x0 = (width - grid_w) / 2.0
    y0 = 48.0
    rocket_y = 204.0
    rail_y = 236.0

    rocket_kf, tilt_kf, recoil_kf, shots, total_t = build_timeline(weeks, x0, y0, cell, pitch, rocket_y)

    last_hit = max((s["t_hit"] for s in shots), default=total_t * 0.8)
    respawn_start = min(total_t - 0.55, last_hit + 0.50)
    respawn_end = total_t - 0.08
    respawn_start_pct = fmt_pct(respawn_start, total_t)
    respawn_end_pct = fmt_pct(respawn_end, total_t)
    exp_peak_pct = fmt_pct(0.05, total_t)
    exp_mid_pct = fmt_pct(0.20, total_t)
    exp_end_pct = fmt_pct(0.40, total_t)
    safe_user = html.escape(username)

    css_lines: list[str] = [
        f".hud {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; font-size: 10.5px; letter-spacing: 0.7px; fill: {theme['hud_text']}; }}",
        f".hud-bright {{ fill: {theme['hud_bright']}; font-weight: 700; }}",
        f".hud-accent {{ fill: {theme['hud_accent']}; font-weight: 700; }}",
        f".hud-gold {{ fill: {theme['hud_gold']}; font-weight: 700; }}",
        f".month {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif; font-size: 9.5px; fill: {theme['month_text']}; }}",
        f".rocket {{ animation: rocket-move {total_t:.3f}s linear infinite; }}",
        f".rocket-tilt {{ animation: rocket-tilt {total_t:.3f}s linear infinite; }}",
        f".rocket-recoil {{ animation: rocket-recoil {total_t:.3f}s linear infinite; }}",
        ".thruster-main { animation: flame-flicker 0.13s ease-in-out infinite alternate; }",
        ".thruster-side { animation: flame-flicker 0.10s ease-in-out 0.04s infinite alternate; }",
        ".twinkle-a { animation: twinkle 2.6s ease-in-out infinite alternate; }",
        ".twinkle-b { animation: twinkle 3.5s ease-in-out 1.1s infinite alternate; }",
        f".exp {{ opacity: 0; animation: explode {total_t:.3f}s linear infinite; }}",
        f".progress-bar {{ transform-origin: 0 0; animation: wave-progress {total_t:.3f}s linear infinite; }}",
        "@keyframes twinkle { 0% { opacity: 0.22; } 100% { opacity: 0.92; } }",
        "@keyframes flame-flicker { 0% { transform: scaleY(0.80) scaleX(0.90); opacity: 0.86; } 100% { transform: scaleY(1.24) scaleX(1.10); opacity: 1; } }",
        "@keyframes explode {",
        "  0% { opacity: 0; transform: scale(0.20) rotate(0deg); }",
        f"  {exp_peak_pct} {{ opacity: 1; transform: scale(1.08) rotate(14deg); }}",
        f"  {exp_mid_pct} {{ opacity: 0.85; transform: scale(1.80) rotate(28deg); }}",
        f"  {exp_end_pct} {{ opacity: 0; transform: scale(2.45) rotate(42deg); }}",
        "  100% { opacity: 0; transform: scale(2.45) rotate(42deg); }",
        "}",
        "@keyframes wave-progress {",
        "  0% { transform: scaleX(0.015); opacity: 0.9; }",
        f"  {fmt_pct(last_hit, total_t)} {{ transform: scaleX(1.0); opacity: 1; }}",
        f"  {respawn_start_pct} {{ transform: scaleX(1.0); opacity: 0.95; }}",
        f"  {respawn_end_pct} {{ transform: scaleX(0.015); opacity: 0.45; }}",
        "  100% { transform: scaleX(0.015); opacity: 0.9; }",
        "}",
    ]

    rocket_stops = [f"  {p} {{ transform: translateX({v:.2f}px); }}" for p, v in dedupe_keyframes(rocket_kf, total_t)]
    css_lines.append("@keyframes rocket-move {\n" + "\n".join(rocket_stops) + "\n}")

    tilt_stops = [f"  {p} {{ transform: rotate({v:.2f}deg); }}" for p, v in dedupe_keyframes(tilt_kf, total_t)]
    css_lines.append("@keyframes rocket-tilt {\n" + "\n".join(tilt_stops) + "\n}")

    recoil_stops = [f"  {p} {{ transform: translateY({v:.2f}px); }}" for p, v in dedupe_keyframes(recoil_kf, total_t)]
    css_lines.append("@keyframes rocket-recoil {\n" + "\n".join(recoil_stops) + "\n}")

    muzzle_stops: list[tuple[float, float]] = [(0.0, 0.0)]
    for s in shots:
        tf = s["t_fire"]
        muzzle_stops.append((max(0.0, tf - 0.012), 0.0))
        muzzle_stops.append((tf + 0.008, 1.0))
        muzzle_stops.append((tf + 0.055, 0.0))
    muzzle_stops.append((total_t, 0.0))
    css_lines.append(
        ".muzzle { opacity: 0; animation: muzzle-flash " + f"{total_t:.3f}s linear infinite; }}\n"
        "@keyframes muzzle-flash {\n"
        + "\n".join(f"  {p} {{ opacity: {v:.2f}; }}" for p, v in dedupe_keyframes(muzzle_stops, total_t))
        + "\n}"
    )

    for s in shots:
        sid = s["id"]
        hit_t = s["t_hit"]
        pre_pct = fmt_pct(max(0.0, hit_t - 0.012), total_t)
        hit_pct = fmt_pct(hit_t + 0.025, total_t)
        css_lines.append(
            f".t{sid} {{ animation: d{sid} {total_t:.3f}s linear infinite; }}\n"
            f"@keyframes d{sid} {{ 0%,{pre_pct} {{ opacity: 1; transform: scale(1); }} "
            f"{hit_pct},{respawn_start_pct} {{ opacity: 0; transform: scale(0.25); }} "
            f"{respawn_end_pct},100% {{ opacity: 1; transform: scale(1); }} }}"
        )

    # Separate pools for normal fireballs (pool 0..7) and twin super-plasma bolts (pool 8..13)
    normal_shots = [s for s in shots if not s["is_super"]]
    super_shots = [s for s in shots if s["is_super"]]

    def build_bullet_pool(pool_list: list[dict[str, Any]], pool_count: int, prefix: str, is_twin: bool) -> list[str]:
        buckets: list[list[dict[str, Any]]] = [[] for _ in range(pool_count)]
        for idx, sh in enumerate(pool_list):
            buckets[idx % pool_count].append(sh)

        elems: list[str] = []
        for b_idx, pool_shots in enumerate(buckets):
            if not pool_shots:
                continue
            stops: list[tuple[float, str]] = [
                (0.0, f"opacity: 0; transform: translate({pool_shots[0]['cx']:.2f}px, {pool_shots[0]['y_start']:.2f}px);")
            ]
            for sh in pool_shots:
                t_prep = max(0.002, sh["t_fire"] - 0.015)
                t_fire = sh["t_fire"]
                t_hit = sh["t_hit"]
                t_end = min(total_t - 0.002, t_hit + 0.015)
                cx_s = f"{sh['cx']:.2f}px"
                ys_s = f"{sh['y_start']:.2f}px"
                ye_s = f"{sh['cy']:.2f}px"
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
            cls = f"{prefix}{b_idx}"
            css_lines.append(f".{cls} {{ opacity: 0; animation: {cls}m {total_t:.3f}s linear infinite; }}")
            css_lines.append(f"@keyframes {cls}m {{\n" + "\n".join(kf_lines) + "\n}")

            if is_twin:
                elems.append(
                    f'<g class="{cls}">'
                    f'<ellipse cx="-4" cy="2" rx="3.2" ry="10" fill="{theme["super_aura"]}" opacity="0.32"/>'
                    f'<ellipse cx="4" cy="2" rx="3.2" ry="10" fill="{theme["super_aura"]}" opacity="0.32"/>'
                    f'<rect x="-5.3" y="-6.5" width="2.6" height="12" rx="1.3" fill="{theme["super_core"]}"/>'
                    f'<rect x="2.7" y="-6.5" width="2.6" height="12" rx="1.3" fill="{theme["super_core"]}"/>'
                    f'<circle cx="-4" cy="-5" r="1.4" fill="{theme["bullet_tip"]}"/>'
                    f'<circle cx="4" cy="-5" r="1.4" fill="{theme["bullet_tip"]}"/>'
                    f"</g>"
                )
            else:
                elems.append(
                    f'<g class="{cls}">'
                    f'<ellipse cx="0" cy="2" rx="5.5" ry="11" fill="{theme["bullet_aura"]}" opacity="0.30"/>'
                    f'<ellipse cx="0" cy="1" rx="3.0" ry="7.5" fill="{theme["bullet_mid"]}" opacity="0.80"/>'
                    f'<rect x="-1.8" y="-6.5" width="3.6" height="11" rx="1.8" fill="{theme["bullet_core"]}"/>'
                    f'<circle cx="0" cy="-4.5" r="1.8" fill="{theme["bullet_tip"]}"/>'
                    f'<circle cx="0" cy="9.5" r="1.2" fill="{theme["bullet_mid"]}" opacity="0.85"/>'
                    f"</g>"
                )
        return elems

    bullet_elements = build_bullet_pool(normal_shots, 8, "bn", False) + build_bullet_pool(super_shots, 8, "bs", True)

    stars_a = [
        (38, 62, 1.0), (112, 165, 1.2), (186, 84, 0.9), (264, 178, 1.3),
        (352, 56, 1.1), (428, 174, 0.9), (512, 72, 1.2), (608, 166, 1.0),
        (694, 58, 1.3), (776, 172, 1.1), (842, 92, 0.9), (74, 212, 1.0),
        (222, 218, 1.1), (470, 215, 0.9), (660, 218, 1.2), (812, 208, 1.0),
    ]
    stars_b = [
        (26, 134, 1.1), (96, 98, 0.9), (158, 198, 1.3), (308, 166, 1.0),
        (392, 206, 1.1), (560, 202, 1.2), (642, 180, 0.9), (738, 196, 1.1),
        (854, 152, 1.2), (24, 192, 0.9), (860, 48, 1.0), (446, 36, 0.9),
    ]
    star_svg = "\n    ".join(
        [f'<circle cx="{sx}" cy="{sy}" r="{sr}" fill="{theme["star_a"]}" class="twinkle-a"/>' for sx, sy, sr in stars_a]
        + [f'<circle cx="{sx}" cy="{sy}" r="{sr}" fill="{theme["star_b"]}" class="twinkle-b"/>' for sx, sy, sr in stars_b]
    )

    # Subtle perspective horizon lines in lower combat zone
    horizon_lines = [
        f'<line x1="{x0:.1f}" y1="168" x2="{x0 + grid_w:.1f}" y2="168" stroke="{theme["grid_line"]}" stroke-width="0.6" stroke-dasharray="2 6" opacity="0.65"/>',
        f'<line x1="{x0:.1f}" y1="192" x2="{x0 + grid_w:.1f}" y2="192" stroke="{theme["grid_line"]}" stroke-width="0.6" stroke-dasharray="2 8" opacity="0.5"/>',
    ]

    months_svg = "".join(
        f'<text x="{mx:.1f}" y="41" class="month">{ml}</text>'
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
        elite_core = (
            f'<rect x="-2" y="-2" width="4" height="4" rx="1" fill="#ffffff" opacity="0.28"/>'
            if s["level"] == "FOURTH_QUARTILE"
            else ""
        )
        target_groups.append(
            f'<g transform="translate({cx:.2f}, {cy:.2f})">'
            f'<g class="t{sid}">'
            f'<rect x="-{half:.1f}" y="-{half:.1f}" width="{cell:.0f}" height="{cell:.0f}" rx="2.5" fill="{fill}"/>'
            f'<rect x="-{half - 1.5:.1f}" y="-{half - 1.2:.1f}" width="{cell - 3:.0f}" height="2" rx="1" fill="#ffffff" opacity="0.20"/>'
            f"{elite_core}"
            f"</g></g>"
        )
        delay = s["t_hit"]
        ring_color = theme["super_core"] if s["is_super"] else theme["exp_ring_outer"]
        explosion_groups.append(
            f'<g transform="translate({cx:.2f}, {cy:.2f})">'
            f'<g class="exp" style="animation-delay: {delay:.3f}s;">'
            f'<circle cx="0" cy="0" r="8.5" fill="none" stroke="{ring_color}" stroke-width="1.3" opacity="0.85"/>'
            f'<circle cx="0" cy="0" r="5" fill="none" stroke="{theme["exp_ring_inner"]}" stroke-width="1.6"/>'
            f'<polygon points="0,-6.5 1.8,-1.8 6.5,0 1.8,1.8 0,6.5 -1.8,1.8 -6.5,0 -1.8,-1.8" fill="{theme["exp_flash"]}"/>'
            f'<rect x="-6.5" y="-6.5" width="2.5" height="2.5" rx="0.6" fill="{fill}"/>'
            f'<rect x="4.0" y="-6.5" width="2.5" height="2.5" rx="0.6" fill="{theme["exp_sparks"]}"/>'
            f'<rect x="-6.5" y="4.0" width="2.5" height="2.5" rx="0.6" fill="{theme["exp_sparks"]}"/>'
            f'<rect x="4.0" y="4.0" width="2.5" height="2.5" rx="0.6" fill="{fill}"/>'
            f'<path d="M0,-5 L0,-9.5 M0,5 L0,9.5 M-5,0 L-9.5,0 M5,0 L9.5,0" stroke="{theme["exp_sparks"]}" stroke-width="1.5" stroke-linecap="round"/>'
            f"</g></g>"
        )

    style_block = "\n    ".join(css_lines)
    targets_count = len(shots)

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="100%" role="img" aria-label="Contribution Rocket Invaders for {safe_user}">
  <title>Contribution Rocket Invaders - {safe_user}</title>
  <defs>
    <radialGradient id="spaceGlow" cx="50%" cy="95%" r="75%">
      <stop offset="0%" stop-color="{theme['nebula_inner']}" stop-opacity="0.85"/>
      <stop offset="100%" stop-color="{theme['nebula_outer']}" stop-opacity="1"/>
    </radialGradient>
    <radialGradient id="engineHalo" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{theme['hud_accent']}" stop-opacity="0.42"/>
      <stop offset="55%" stop-color="{theme['flame_outer']}" stop-opacity="0.18"/>
      <stop offset="100%" stop-color="{theme['flame_outer']}" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <style>
    {style_block}
  </style>

  <!-- Space Viewport Card -->
  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="12" fill="url(#spaceGlow)" stroke="{theme['card_border']}" stroke-width="1"/>

  <!-- Arcade Corner Brackets -->
  <path d="M12,24 L12,12 L24,12 M{width - 24},12 L{width - 12},12 L{width - 12},24 M12,{height - 24} L12,{height - 12} L24,{height - 12} M{width - 24},{height - 12} L{width - 12},{height - 12} L{width - 12},{height - 24}" fill="none" stroke="{theme['hud_accent']}" stroke-width="1.2" opacity="0.45"/>

  <!-- Starfield & Combat Grid Horizon -->
  <g>
    {star_svg}
    {"".join(horizon_lines)}
  </g>

  <!-- Arcade HUD Header -->
  <text x="{x0:.1f}" y="23" class="hud">
    <tspan class="hud-accent">▲</tspan> <tspan class="hud-bright">CONTRIBUTION INVADERS</tspan> · @{safe_user}
  </text>
  <text x="{x0 + grid_w:.1f}" y="23" text-anchor="end" class="hud">
    <tspan class="hud-gold">WAVE 01</tspan> · <tspan class="hud-bright">{total_contributions}</tspan> COMMITS · <tspan class="hud-accent">{targets_count}</tspan> TARGETS
  </text>

  <!-- Month Labels -->
  <g>
    {months_svg}
  </g>

  <!-- Base Contribution Grid -->
  <g>
    {"".join(empty_rects)}
  </g>

  <!-- Active Invader Cells -->
  <g>
    {"".join(target_groups)}
  </g>

  <!-- Plasma Fireballs -->
  <g>
    {"".join(bullet_elements)}
  </g>

  <!-- Particle Explosions -->
  <g>
    {"".join(explosion_groups)}
  </g>

  <!-- Launch Rail & Wave Progress -->
  <g transform="translate({x0:.1f}, {rail_y:.1f})">
    <rect x="0" y="0" width="{grid_w:.1f}" height="3" rx="1.5" fill="{theme['rail']}"/>
    <rect class="progress-bar" x="0" y="0" width="{grid_w:.1f}" height="3" rx="1.5" fill="{theme['rail_active']}"/>
  </g>

  <!-- Starfighter Rocket Ship -->
  <g transform="translate(0, {rocket_y:.1f})">
    <g class="rocket">
      <g class="rocket-tilt">
        <g class="rocket-recoil">
          <!-- Under-ship Engine Aura & Nose Shield Arc -->
          <ellipse cx="0" cy="19" rx="24" ry="11" fill="url(#engineHalo)"/>
          <path d="M-15,-14 Q0,-29 15,-14" fill="none" stroke="{theme['hud_accent']}" stroke-width="1" stroke-dasharray="3 3" opacity="0.45"/>

          <!-- Muzzle Flash at Cannon Tip -->
          <g class="muzzle" transform="translate(0, -25)">
            <circle cx="0" cy="0" r="6.5" fill="{theme['bullet_core']}" opacity="0.48"/>
            <polygon points="0,-9 2.2,-2.2 9,0 2.2,2.2 0,9 -2.2,2.2 -9,0 -2.2,-2.2" fill="{theme['bullet_tip']}"/>
          </g>

          <!-- Twin Side Thrusters + Main Booster Flame -->
          <g transform="translate(-8.5, 11.5)">
            <g class="thruster-side">
              <polygon points="-2.6,0 2.6,0 0,11" fill="{theme['flame_outer']}"/>
              <polygon points="-1.2,0 1.2,0 0,6.5" fill="{theme['flame_inner']}"/>
            </g>
          </g>
          <g transform="translate(8.5, 11.5)">
            <g class="thruster-side">
              <polygon points="-2.6,0 2.6,0 0,11" fill="{theme['flame_outer']}"/>
              <polygon points="-1.2,0 1.2,0 0,6.5" fill="{theme['flame_inner']}"/>
            </g>
          </g>
          <g transform="translate(0, 12.5)">
            <g class="thruster-main">
              <polygon points="-5.5,0 5.5,0 0,19" fill="{theme['flame_outer']}"/>
              <polygon points="-3.4,0 3.4,0 0,14" fill="{theme['flame_mid']}"/>
              <polygon points="-1.6,0 1.6,0 0,8.5" fill="{theme['flame_inner']}"/>
            </g>
          </g>

          <!-- Wingtip Laser Cannons -->
          <rect x="-18.5" y="-6" width="3.2" height="15" rx="1.6" fill="{theme['rocket_shade']}"/>
          <circle cx="-16.9" cy="-6.5" r="1.8" fill="{theme['rocket_nose']}"/>
          <rect x="15.3" y="-6" width="3.2" height="15" rx="1.6" fill="{theme['rocket_shade']}"/>
          <circle cx="16.9" cy="-6.5" r="1.8" fill="{theme['rocket_nose']}"/>

          <!-- Swept Delta Wings -->
          <polygon points="-17,11 -6,-6 -6,9.5" fill="{theme['rocket_wing']}"/>
          <polygon points="-17,11 -10.5,11 -6,6 -6,9.5" fill="{theme['rocket_wing_dark']}"/>
          <polygon points="17,11 6,-6 6,9.5" fill="{theme['rocket_wing']}"/>
          <polygon points="17,11 10.5,11 6,6 6,9.5" fill="{theme['rocket_wing_dark']}"/>

          <!-- Twin Booster Pods -->
          <rect x="-10.5" y="3" width="4" height="8.5" rx="1.5" fill="{theme['rocket_shade']}"/>
          <rect x="6.5" y="3" width="4" height="8.5" rx="1.5" fill="{theme['rocket_shade']}"/>

          <!-- Main Sculpted Fuselage -->
          <path d="M0,-23 C4.8,-14.5 7.2,-5 7.2,10.5 L-7.2,10.5 C-7.2,-5 -4.8,-14.5 0,-23 Z" fill="{theme['rocket_body']}"/>
          <path d="M0,-23 C2.6,-15.5 4.2,-7 4.2,10.5 L0,10.5 Z" fill="{theme['rocket_shade']}" opacity="0.18"/>

          <!-- Nose Plasma Cannon -->
          <path d="M0,-23 C2.4,-17.5 3.8,-13.5 4.2,-10.5 L-4.2,-10.5 C-3.8,-13.5 -2.4,-17.5 0,-23 Z" fill="{theme['rocket_nose']}"/>
          <rect x="-1" y="-25.5" width="2" height="4.5" rx="1" fill="{theme['bullet_tip']}"/>

          <!-- Reactor Core Accent & Cockpit Canopy -->
          <rect x="-2.2" y="4.5" width="4.4" height="2" rx="1" fill="{theme['rocket_nose']}" opacity="0.85"/>
          <ellipse cx="0" cy="-3.2" rx="3" ry="5.2" fill="{theme['rocket_cockpit']}"/>
          <ellipse cx="-0.8" cy="-4.8" rx="0.9" ry="2.2" fill="#ffffff" opacity="0.72"/>

          <!-- Main Engine Nozzle -->
          <rect x="-5.2" y="10" width="10.4" height="3" rx="1" fill="{theme['rocket_shade']}"/>
        </g>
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
