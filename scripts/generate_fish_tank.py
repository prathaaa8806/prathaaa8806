#!/usr/bin/env python3
"""
Build the Cyber Cyan & Violet underwater Contribution Aquarium SVG elements.
Active commit days stay intact while an animated Cyber Koi swims along empty
days eating glowing food pellets.
"""

import math
from collections import deque

P = 15.0      # grid pitch
S = 11.2      # cell size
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


def cell_center(col: int, row: int, gx: float, gy: float):
    return gx + col * P + S / 2.0, gy + row * P + S / 2.0


def route_through_empty(empty_cells, gx: float, gy: float, start_xy):
    """Visit every empty day preferring shortest BFS paths through empty neighbors."""
    if not empty_cells:
        return []
    remaining = set(empty_cells)
    cur = min(
        remaining,
        key=lambda cell: math.hypot(
            cell_center(*cell, gx, gy)[0] - start_xy[0],
            cell_center(*cell, gx, gy)[1] - start_xy[1],
        ),
    )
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
            cx, cy = cell_center(*cur, gx, gy)
            found = min(
                remaining,
                key=lambda cell: math.hypot(
                    cell_center(*cell, gx, gy)[0] - cx,
                    cell_center(*cell, gx, gy)[1] - cy,
                ),
            )

        order.append(found)
        remaining.discard(found)
        cur = found

    return order


def build_smooth_path(points):
    """Build a rounded SVG path through waypoints and return (path_d, cum_dists)."""
    if len(points) < 2:
        return "M 28 248 L 872 248", [0.0]

    cum = [0.0]
    for i in range(1, len(points)):
        cum.append(cum[-1] + math.hypot(points[i][0] - points[i - 1][0], points[i][1] - points[i - 1][1]))

    cmds = [f"M {points[0][0]:.1f} {points[0][1]:.1f}"]
    if len(points) == 2:
        cmds.append(f"L {points[1][0]:.1f} {points[1][1]:.1f}")
        return " ".join(cmds), cum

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


def build_aquarium_svg(weeks, today_iso: str, busiest: int, gy: float = 196.0):
    """Return (defs_xml, panel_xml, empty_count) for the underwater tank panel."""
    n_weeks = len(weeks)
    grid_w = n_weeks * P - (P - S)
    gx = (900.0 - grid_w) / 2.0

    active_rects = []
    empty_cells = set()

    for c, week in enumerate(weeks):
        for r, day in enumerate(week["contributionDays"]):
            iso = day["date"]
            if iso > today_iso:
                continue
            cnt = day["contributionCount"]
            x = gx + c * P
            y = gy + r * P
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

    entry_pt = (gx - 28.0, gy + 3.0 * P + S / 2.0)
    exit_pt = (gx + n_weeks * P + 28.0, gy + 3.0 * P + S / 2.0)
    empty_order = route_through_empty(empty_cells, gx, gy, entry_pt)

    waypoints = [entry_pt] + [cell_center(c, r, gx, gy) for c, r in empty_order] + [exit_pt]
    path_d, cum_dists = build_smooth_path(waypoints)
    total_dist = max(cum_dists[-1], 1.0)
    dur = max(22.0, min(65.0, total_dist / SPEED))

    food_dots = []
    for idx, (c, r) in enumerate(empty_order):
        cx, cy = cell_center(c, r, gx, gy)
        t = cum_dists[idx + 1] / total_dist
        t_eat = min(0.955, max(0.008, t))
        t_pre = max(0.002, t_eat - 0.005)
        food_dots.append(
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="1.9" fill="#67E8F9" fill-opacity="0.88">'
            f'<animate attributeName="opacity" values="1;1;0;0;1" keyTimes="0;{t_pre:.4f};{t_eat:.4f};0.975;1" dur="{dur:.2f}s" repeatCount="indefinite"/>'
            f'</circle>'
        )

    bubble_specs = [
        (74, 374, 186, 2.2, 6.2, 0.0),
        (168, 380, 178, 3.0, 7.8, 1.4),
        (252, 376, 182, 1.8, 5.5, 2.8),
        (376, 382, 176, 2.6, 7.1, 0.7),
        (468, 378, 184, 2.1, 6.4, 3.3),
        (562, 380, 180, 3.2, 8.2, 2.1),
        (658, 374, 178, 1.9, 5.8, 4.0),
        (748, 379, 182, 2.7, 7.4, 1.1),
        (826, 376, 186, 2.3, 6.0, 2.5),
    ]
    bubbles_svg = []
    for bx, by_start, by_end, br, bdur, bbegin in bubble_specs:
        bubbles_svg.append(
            f'<circle cx="{bx}" cy="{by_start}" r="{br}" fill="none" stroke="#67E8F9" stroke-width="1" opacity="0">'
            f'<animate attributeName="cy" values="{by_start};{by_end}" dur="{bdur}s" begin="{bbegin}s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0;0.55;0.45;0" keyTimes="0;0.15;0.82;1" dur="{bdur}s" begin="{bbegin}s" repeatCount="indefinite"/>'
            f'</circle>'
        )

    defs_xml = '''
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
      <rect x="29" y="153" width="842" height="234" rx="11"/>
    </clipPath>'''

    panel_xml = f'''
  <!-- Inner Underwater Tank Bento Panel -->
  <rect x="28" y="152" width="844" height="236" rx="12" fill="url(#tankWater)" stroke="#1E3A5F" stroke-width="1.2"/>

  <g clip-path="url(#tankClip)">
    <!-- Swaying Caustic Light Rays -->
    <g>
      <animateTransform attributeName="transform" type="skewX" values="-4;4;-4" dur="9s" repeatCount="indefinite"/>
      <polygon points="150,152 235,152 310,388 195,388" fill="url(#rayCyan)"/>
      <polygon points="410,152 505,152 565,388 445,388" fill="url(#rayViolet)"/>
      <polygon points="665,152 745,152 815,388 705,388" fill="url(#rayCyan)"/>
    </g>

    <!-- Tank Micro-Label + Water Surface Shimmer -->
    <text x="44" y="170" fill="#64748B" font-family="'Consolas', monospace" font-size="9" letter-spacing="1.1">CONTRIBUTION AQUARIUM · FISH TANK</text>
    <text x="856" y="170" text-anchor="end" fill="#38BDF8" font-family="'Consolas', monospace" font-size="9">● LIVE</text>
    <path d="M 28 179 Q 170 174 310 179 T 590 179 T 872 179" fill="none" stroke="#38BDF8" stroke-opacity="0.28" stroke-width="1.4"/>

    <!-- Subtle Cyber Seabed Silhouettes -->
    <path d="M 28 388 L 28 370 Q 115 360 205 372 T 410 368 T 635 374 T 872 367 L 872 388 Z" fill="#040B17" fill-opacity="0.82"/>
    <path d="M 78 376 Q 72 358 81 344 Q 86 360 84 376 Z" fill="#0E7490" fill-opacity="0.35"/>
    <path d="M 90 376 Q 96 356 88 339 Q 82 358 87 376 Z" fill="#06B6D4" fill-opacity="0.28"/>
    <path d="M 806 374 Q 800 356 809 342 Q 814 359 811 374 Z" fill="#7C3AED" fill-opacity="0.32"/>

    <!-- Contribution Grid + Empty Day Food Pellets -->
    {"".join(active_rects)}
    {"".join(food_dots)}

    <!-- Ambient Rising Bubbles -->
    {"".join(bubbles_svg)}

    <!-- Top-Down Cyber Koi Swimming Along Empty Days -->
    <g>
      <animateMotion path="{path_d}" dur="{dur:.2f}s" repeatCount="indefinite" rotate="auto" calcMode="paced"/>
      <g>
        <animateTransform attributeName="transform" type="rotate" values="-20 -8 0;20 -8 0;-20 -8 0" dur="0.46s" repeatCount="indefinite"/>
        <path d="M -8 0 L -18 -6 Q -14 0 -18 6 Z" fill="#67E8F9" fill-opacity="0.85"/>
      </g>
      <path d="M 2 -4 Q -3 -11 -7 -7 Q -3 -4 0 -3 Z" fill="#67E8F9" fill-opacity="0.75"/>
      <path d="M 2 4 Q -3 11 -7 7 Q -3 4 0 3 Z" fill="#67E8F9" fill-opacity="0.75"/>
      <path d="M 12 0 C 12 -5.8 2 -6.2 -9 0 C 2 6.2 12 5.8 12 0 Z" fill="url(#koiBody)"/>
      <path d="M 4 0 L -6 0" stroke="#FEF3C7" stroke-width="1.2" stroke-linecap="round" stroke-opacity="0.75"/>
      <circle cx="6.8" cy="-2.8" r="1.9" fill="#FFFFFF"/>
      <circle cx="6.8" cy="2.8" r="1.9" fill="#FFFFFF"/>
      <circle cx="7.2" cy="-2.8" r="1.05" fill="#070B14"/>
      <circle cx="7.2" cy="2.8" r="1.05" fill="#070B14"/>
      <circle cx="6.5" cy="-3.2" r="0.4" fill="#67E8F9"/>
      <circle cx="6.5" cy="2.4" r="0.4" fill="#67E8F9"/>
    </g>
  </g>'''

    return defs_xml, panel_xml, len(empty_cells)
