#!/usr/bin/env python3
"""
Generate a Cyber Cyan & Violet Bento Fish Tank SVG (06 / Contribution Aquarium)
from GitHub's GraphQL contribution calendar. Active commit days stay intact while
an animated Cyber Koi swims along empty days eating glowing food pellets.
"""

import math
import os
import sys
from collections import deque
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generate_commit_log import IST, TOKEN, USERNAME, build_demo_calendar, compute_stats, fetch_calendar

FISH_OUT = os.environ.get("FISH_OUT", "output/fish-tank.svg")

P = 15.0   # grid pitch
S = 11.2   # cell size
GY = 100.0 # grid top Y inside tank
SPEED = 95.0  # calm swimming speed in px/s

CELL_COLORS = {
    1: "#0E4F6E",
    2: "#0891B2",
    3: "#38BDF8",
    4: "#8B5CF6",
}


def contribution_level(count: int, max_count: int) -> int:
    if count <= 0 or max_count <= 0:
        return 0
    ratio = count / max_count
    if ratio <= 0.20:
        return 1
    if ratio <= 0.45:
        return 2
    if ratio <= 0.75:
        return 3
    return 4


def cell_center(col: int, row: int, gx: float):
    return gx + col * P + S / 2.0, GY + row * P + S / 2.0


def route_through_empty(empty_cells, gx: float, start_xy):
    """Visit every empty day preferring shortest BFS paths through empty neighbors."""
    if not empty_cells:
        return []
    remaining = set(empty_cells)
    cur = min(remaining, key=lambda cell: math.hypot(cell_center(*cell, gx)[0] - start_xy[0], cell_center(*cell, gx)[1] - start_xy[1]))
    order = [cur]
    remaining.discard(cur)

    while remaining:
        seen = {cur}
        queue = deque([cur])
        found = None
        while queue:
            c, r = queue.popleft()
            for nc, nr in ((c + 1, r), (c, r + 1), (c, r - 1), (c - 1, r)):
                nxt = (nc, nr)
                if nxt in empty_cells and nxt not in seen:
                    if nxt in remaining:
                        found = nxt
                        break
                    seen.add(nxt)
                    queue.append(nxt)
            if found is not None:
                break

        if found is None:
            cx, cy = cell_center(*cur, gx)
            found = min(remaining, key=lambda cell: math.hypot(cell_center(*cell, gx)[0] - cx, cell_center(*cell, gx)[1] - cy))

        order.append(found)
        remaining.discard(found)
        cur = found

    return order


def build_smooth_path(points):
    """Build a rounded SVG path through waypoints and return (path_d, cum_dists)."""
    if len(points) < 2:
        return "M 28 152 L 872 152", [0.0]

    cum = [0.0]
    for i in range(1, len(points)):
        cum.append(cum[-1] + math.hypot(points[i][0] - points[i - 1][0], points[i][1] - points[i - 1][1]))

    cmds = [f"M {points[0][0]:.1f} {points[0][1]:.1f}"]
    if len(points) == 2:
        cmds.append(f"L {points[1][0]:.1f} {points[1][1]:.1f}")
        return " ".join(cmds), cum

    # Midpoint quadratic smoothing keeps turns organic without cutting cells wildly
    first_mx = (points[0][0] + points[1][0]) / 2.0
    first_my = (points[0][1] + points[1][1]) / 2.0
    cmds.append(f"L {first_mx:.1f} {first_my:.1f}")
    for i in range(1, len(points) - 1):
        px, py = points[i]
        nx, ny = points[i + 1]
        mx = (px + nx) / 2.0
        my = (py + ny) / 2.0
        cmds.append(f"Q {px:.1f} {py:.1f} {mx:.1f} {my:.1f}")
    cmds.append(f"L {points[-1][0]:.1f} {points[-1][1]:.1f}")
    return " ".join(cmds), cum


def render_fish_tank(calendar, output_path: str):
    total, active_days, _, _, busiest = compute_stats(calendar)
    weeks = calendar["weeks"]
    n_weeks = len(weeks)
    grid_w = n_weeks * P - (P - S)
    gx = (900.0 - grid_w) / 2.0
    today_iso = datetime.now(IST).date().isoformat()

    active_rects = []
    empty_cells = set()

    for c, week in enumerate(weeks):
        for r, day in enumerate(week["contributionDays"]):
            iso = day["date"]
            if iso > today_iso:
                continue
            cnt = day["contributionCount"]
            x = gx + c * P
            y = GY + r * P
            if cnt > 0:
                lvl = contribution_level(cnt, max(busiest, 4))
                fill = CELL_COLORS[lvl]
                active_rects.append(
                    f'<rect x="{x:.1f}" y="{y:.1f}" width="{S:.1f}" height="{S:.1f}" rx="2.5" '
                    f'fill="{fill}" stroke="#071326" stroke-opacity="0.45" stroke-width="0.6"/>'
                )
            else:
                empty_cells.add((c, r))
                active_rects.append(
                    f'<rect x="{x:.1f}" y="{y:.1f}" width="{S:.1f}" height="{S:.1f}" rx="2.5" '
                    f'fill="#0F172A" fill-opacity="0.55" stroke="#1E3A5F" stroke-opacity="0.35" stroke-width="0.5"/>'
                )

    entry_pt = (gx - 28.0, GY + 3.0 * P + S / 2.0)
    exit_pt = (gx + n_weeks * P + 28.0, GY + 3.0 * P + S / 2.0)
    empty_order = route_through_empty(empty_cells, gx, entry_pt)

    waypoints = [entry_pt] + [cell_center(c, r, gx) for c, r in empty_order] + [exit_pt]
    path_d, cum_dists = build_smooth_path(waypoints)
    total_dist = max(cum_dists[-1], 1.0)
    dur = max(22.0, min(65.0, total_dist / SPEED))

    food_dots = []
    for idx, (c, r) in enumerate(empty_order):
        cx, cy = cell_center(c, r, gx)
        t = cum_dists[idx + 1] / total_dist
        t_eat = min(0.955, max(0.008, t))
        t_pre = max(0.002, t_eat - 0.005)
        food_dots.append(
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="1.9" fill="#67E8F9" fill-opacity="0.88">'
            f'<animate attributeName="opacity" values="1;1;0;0;1" keyTimes="0;{t_pre:.4f};{t_eat:.4f};0.975;1" dur="{dur:.2f}s" repeatCount="indefinite"/>'
            f'</circle>'
        )

    # Ambient rising bubbles across the aquarium
    bubble_specs = [
        (74, 280, 92, 2.2, 6.2, 0.0),
        (168, 286, 84, 3.0, 7.8, 1.4),
        (252, 282, 88, 1.8, 5.5, 2.8),
        (376, 288, 82, 2.6, 7.1, 0.7),
        (468, 284, 90, 2.1, 6.4, 3.3),
        (562, 286, 86, 3.2, 8.2, 2.1),
        (658, 280, 84, 1.9, 5.8, 4.0),
        (748, 285, 88, 2.7, 7.4, 1.1),
        (826, 282, 92, 2.3, 6.0, 2.5),
    ]
    bubbles_svg = []
    for bx, by_start, by_end, br, bdur, bbegin in bubble_specs:
        bubbles_svg.append(
            f'<circle cx="{bx}" cy="{by_start}" r="{br}" fill="none" stroke="#67E8F9" stroke-width="1" opacity="0">'
            f'<animate attributeName="cy" values="{by_start};{by_end}" dur="{bdur}s" begin="{bbegin}s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0;0.55;0.45;0" keyTimes="0;0.15;0.82;1" dur="{bdur}s" begin="{bbegin}s" repeatCount="indefinite"/>'
            f'</circle>'
        )

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 900 336" width="900" height="336" role="img" aria-label="06 Contribution Aquarium Fish Tank">
  <defs>
    <linearGradient id="bg6" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#070B14"/>
      <stop offset="100%" stop-color="#0B1222"/>
    </linearGradient>
    <linearGradient id="tankWater" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#0A1E38"/>
      <stop offset="55%" stop-color="#071326"/>
      <stop offset="100%" stop-color="#050D1C"/>
    </linearGradient>
    <linearGradient id="rayCyan" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#38BDF8" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="#38BDF8" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="rayViolet" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#8B5CF6" stop-opacity="0.11"/>
      <stop offset="100%" stop-color="#8B5CF6" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="koiBody" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#F43F5E"/>
      <stop offset="55%" stop-color="#FB923C"/>
      <stop offset="100%" stop-color="#FBBF24"/>
    </linearGradient>
    <clipPath id="tankClip">
      <rect x="29" y="59" width="842" height="234" rx="11"/>
    </clipPath>
  </defs>

  <!-- Outer Bento Frame -->
  <rect width="900" height="336" rx="16" fill="url(#bg6)"/>
  <rect x="0.75" y="0.75" width="898.5" height="334.5" rx="15.5" fill="none" stroke="#1E293B" stroke-width="1.5"/>

  <!-- Section Top Bar -->
  <text x="28" y="34" fill="#38BDF8" font-family="'Consolas', monospace" font-size="12" font-weight="bold" letter-spacing="1.4">06 / CONTRIBUTION AQUARIUM · FISH TANK</text>
  <text x="872" y="34" text-anchor="end" fill="#64748B" font-family="'Consolas', monospace" font-size="10.5">fish eats empty days · active commits stay</text>
  <line x1="28" y1="48" x2="872" y2="48" stroke="#1E293B" stroke-width="1"/>

  <!-- Inner Underwater Tank Bento Panel -->
  <rect x="28" y="58" width="844" height="236" rx="12" fill="url(#tankWater)" stroke="#1E3A5F" stroke-width="1.2"/>

  <g clip-path="url(#tankClip)">
    <!-- Swaying Caustic Light Rays -->
    <g>
      <animateTransform attributeName="transform" type="skewX" values="-4;4;-4" dur="9s" repeatCount="indefinite"/>
      <polygon points="150,58 235,58 310,294 195,294" fill="url(#rayCyan)"/>
      <polygon points="410,58 505,58 565,294 445,294" fill="url(#rayViolet)"/>
      <polygon points="665,58 745,58 815,294 705,294" fill="url(#rayCyan)"/>
    </g>

    <!-- Water Surface Shimmer -->
    <path d="M 28 73 Q 170 68 310 73 T 590 73 T 872 73" fill="none" stroke="#38BDF8" stroke-opacity="0.28" stroke-width="1.4"/>

    <!-- Subtle Cyber Seabed Silhouettes -->
    <path d="M 28 294 L 28 276 Q 115 266 205 278 T 410 274 T 635 280 T 872 273 L 872 294 Z" fill="#040B17" fill-opacity="0.82"/>
    <path d="M 78 282 Q 72 264 81 250 Q 86 266 84 282 Z" fill="#0E7490" fill-opacity="0.35"/>
    <path d="M 90 282 Q 96 262 88 245 Q 82 264 87 282 Z" fill="#06B6D4" fill-opacity="0.28"/>
    <path d="M 806 280 Q 800 262 809 248 Q 814 265 811 280 Z" fill="#7C3AED" fill-opacity="0.32"/>

    <!-- Contribution Grid + Empty Day Food Pellets -->
    {"".join(active_rects)}
    {"".join(food_dots)}

    <!-- Ambient Rising Bubbles -->
    {"".join(bubbles_svg)}

    <!-- Top-Down Cyber Koi Swimming Along Empty Days -->
    <g>
      <animateMotion path="{path_d}" dur="{dur:.2f}s" repeatCount="indefinite" rotate="auto" calcMode="paced"/>
      <!-- Wagging Tail Fin -->
      <g>
        <animateTransform attributeName="transform" type="rotate" values="-20 -8 0;20 -8 0;-20 -8 0" dur="0.46s" repeatCount="indefinite"/>
        <path d="M -8 0 L -18 -6 Q -14 0 -18 6 Z" fill="#67E8F9" fill-opacity="0.85"/>
      </g>
      <!-- Pectoral Fins -->
      <path d="M 2 -4 Q -3 -11 -7 -7 Q -3 -4 0 -3 Z" fill="#67E8F9" fill-opacity="0.75"/>
      <path d="M 2 4 Q -3 11 -7 7 Q -3 4 0 3 Z" fill="#67E8F9" fill-opacity="0.75"/>
      <!-- Streamlined Body -->
      <path d="M 12 0 C 12 -5.8 2 -6.2 -9 0 C 2 6.2 12 5.8 12 0 Z" fill="url(#koiBody)"/>
      <!-- Cyber Spine Accent -->
      <path d="M 4 0 L -6 0" stroke="#FEF3C7" stroke-width="1.2" stroke-linecap="round" stroke-opacity="0.75"/>
      <!-- Two Cute Eyes -->
      <circle cx="6.8" cy="-2.8" r="1.9" fill="#FFFFFF"/>
      <circle cx="6.8" cy="2.8" r="1.9" fill="#FFFFFF"/>
      <circle cx="7.2" cy="-2.8" r="1.05" fill="#070B14"/>
      <circle cx="7.2" cy="2.8" r="1.05" fill="#070B14"/>
      <circle cx="6.5" cy="-3.2" r="0.4" fill="#67E8F9"/>
      <circle cx="6.5" cy="2.4" r="0.4" fill="#67E8F9"/>
    </g>
  </g>

  <!-- Footer Stats Bar -->
  <text x="28" y="317" fill="#94A3B8" font-family="'Consolas', monospace" font-size="10.5">{active_days} active days · {total:,} contributions · {len(empty_cells)} empty days of fish food</text>
  <text x="872" y="317" text-anchor="end" fill="#10B981" font-family="'Consolas', monospace" font-size="10">● REFILLED EVERY 4H</text>
</svg>
'''
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Generated {output_path}: active_days={active_days}, empty_days={len(empty_cells)}, dur={dur:.1f}s")


if __name__ == "__main__":
    cal = build_demo_calendar() if ("--demo" in sys.argv or not TOKEN) else fetch_calendar(USERNAME, TOKEN)
    render_fish_tank(cal, FISH_OUT)
