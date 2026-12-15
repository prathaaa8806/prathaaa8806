#!/usr/bin/env python3
"""
Generate a unified Cyber Cyan & Violet Bento Commit Log + Animated Snake SVG
from GitHub's GraphQL API (IST timezone-aware) and Platane/snk output.
"""

import json
import os
import re
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))
USERNAME = os.environ.get("GITHUB_USERNAME", "prathaaa8806")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
SNAKE_PATH = os.environ.get("SNAKE_PATH", "output/github-snake-dark.svg")
OUTPUT_PATH = os.environ.get("OUTPUT_PATH", "output/commit-log.svg")

GRAPHQL_QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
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


def fetch_calendar(username: str, token: str):
    now_ist = datetime.now(IST)
    to_dt = now_ist.replace(hour=23, minute=59, second=59)
    from_dt = to_dt - timedelta(days=364)

    payload = json.dumps({
        "query": GRAPHQL_QUERY,
        "variables": {
            "login": username,
            "from": from_dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "to": to_dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        },
    }).encode("utf-8")

    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "prathaaa8806-profile-builder",
        },
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    if "errors" in data:
        raise RuntimeError(f"GraphQL errors: {data['errors']}")

    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def build_demo_calendar():
    now_ist = datetime.now(IST).date()
    start = now_ist - timedelta(days=364)
    start = start - timedelta(days=(start.weekday() + 1) % 7)

    weeks = []
    cur = start
    active_samples = {
        (now_ist - timedelta(days=0)).isoformat(): 6,
        (now_ist - timedelta(days=1)).isoformat(): 14,
        (now_ist - timedelta(days=2)).isoformat(): 27,
        (now_ist - timedelta(days=3)).isoformat(): 4,
        (now_ist - timedelta(days=9)).isoformat(): 12,
        (now_ist - timedelta(days=12)).isoformat(): 3,
        (now_ist - timedelta(days=25)).isoformat(): 8,
        (now_ist - timedelta(days=26)).isoformat(): 9,
        (now_ist - timedelta(days=27)).isoformat(): 11,
        (now_ist - timedelta(days=28)).isoformat(): 5,
    }
    while cur <= now_ist:
        days = []
        for _ in range(7):
            iso = cur.isoformat()
            cnt = active_samples.get(iso, 0) if cur <= now_ist else 0
            days.append({"date": iso, "contributionCount": cnt})
            cur += timedelta(days=1)
        weeks.append({"contributionDays": days})

    return {"totalContributions": 138, "weeks": weeks}


def compute_stats(calendar):
    weeks = calendar["weeks"]
    day_map = {}
    for w in weeks:
        for d in w["contributionDays"]:
            day_map[d["date"]] = d["contributionCount"]

    total = calendar.get("totalContributions", sum(day_map.values()))
    active_days = sum(1 for c in day_map.values() if c > 0)
    busiest = max(day_map.values()) if day_map else 0

    sorted_dates = sorted(day_map.keys())
    longest = 0
    run = 0
    for dt in sorted_dates:
        if day_map[dt] > 0:
            run += 1
            if run > longest:
                longest = run
        else:
            run = 0

    today_ist = datetime.now(IST).date()
    cur_streak = 0
    check_day = today_ist if day_map.get(today_ist.isoformat(), 0) > 0 else today_ist - timedelta(days=1)
    while day_map.get(check_day.isoformat(), 0) > 0:
        cur_streak += 1
        check_day -= timedelta(days=1)

    return total, active_days, cur_streak, longest, busiest


def add_snake_eyes(svg_xml: str) -> str:
    """Wrap the Platane/snk snake head (.s0) in a <g class='s s0'> with two glowing eyes."""
    def _wrap_head(match):
        attrs = match.group(1)
        def _get_float(name, default):
            m = re.search(rf'\b{name}=["\']([^"\']+)["\']', attrs)
            return float(m.group(1)) if m else default

        cls_m = re.search(r'\bclass=["\']([^"\']+)["\']', attrs)
        cls_val = cls_m.group(1) if cls_m else "s s0"
        x = _get_float("x", 0.8)
        y = _get_float("y", 0.8)
        w = _get_float("width", 14.4)
        h = _get_float("height", 14.4)
        rx = _get_float("rx", 4.5)
        ry = _get_float("ry", 4.5)

        return (
            f'<g class="{cls_val}">'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" ry="{ry}" fill="#8B5CF6"/>'
            f'<circle cx="{x + w * 0.30:.2f}" cy="{y + h * 0.38:.2f}" r="{w * 0.17:.2f}" style="fill:#FFFFFF"/>'
            f'<circle cx="{x + w * 0.70:.2f}" cy="{y + h * 0.38:.2f}" r="{w * 0.17:.2f}" style="fill:#FFFFFF"/>'
            f'<circle cx="{x + w * 0.32:.2f}" cy="{y + h * 0.40:.2f}" r="{w * 0.095:.2f}" style="fill:#070B14"/>'
            f'<circle cx="{x + w * 0.72:.2f}" cy="{y + h * 0.40:.2f}" r="{w * 0.095:.2f}" style="fill:#070B14"/>'
            f'<circle cx="{x + w * 0.27:.2f}" cy="{y + h * 0.33:.2f}" r="{w * 0.038:.2f}" style="fill:#67E8F9"/>'
            f'<circle cx="{x + w * 0.67:.2f}" cy="{y + h * 0.33:.2f}" r="{w * 0.038:.2f}" style="fill:#67E8F9"/>'
            f'</g>'
        )

    return re.sub(
        r'<rect\b([^>]*\bclass=["\'][^"\']*\bs0\b[^"\']*["\'][^>]*)/>',
        _wrap_head,
        svg_xml,
        count=1,
    )


def embed_svg_into_box(raw_svg: str, box_x: float, box_y: float, box_w: float, box_h: float, default_vb: str):
    """Extract namespaces, styles & inner XML from an SVG and fit it into a target box via <g transform>."""
    svg_open_m = re.search(r"<svg\b[^>]*>", raw_svg, flags=re.DOTALL)
    svg_open = svg_open_m.group(0) if svg_open_m else ""
    extra_ns_list = [
        f'xmlns:{p}="{u}"'
        for p, u in re.findall(r'xmlns:(\w+)=["\']([^"\']+)["\']', svg_open)
        if p != "xlink"
    ]
    extra_ns = (" " + " ".join(extra_ns_list)) if extra_ns_list else ""

    vb_m = re.search(r'\bviewBox=["\']([^"\']+)["\']', svg_open)
    viewbox = vb_m.group(1) if vb_m else default_vb
    nums = [float(v) for v in re.split(r"[\s,]+", viewbox.strip()) if v]
    vx, vy, vw, vh = nums[:4] if len(nums) >= 4 else (0.0, 0.0, 880.0, 192.0)

    body_m = re.search(r"<svg\b[^>]*>(.*)</svg>", raw_svg, flags=re.DOTALL)
    inner = body_m.group(1) if body_m else ""

    styles = re.findall(r"<style\b[^>]*>.*?</style>", inner, flags=re.DOTALL)
    inner_clean = re.sub(r"<style\b[^>]*>.*?</style>", "", inner, flags=re.DOTALL)

    scale = min(box_w / vw, box_h / vh)
    tx = box_x + (box_w - vw * scale) / 2.0 - vx * scale
    ty = box_y + (box_h - vh * scale) / 2.0 - vy * scale

    style_block = "\n  ".join(styles)
    group_block = f'<g transform="translate({tx:.2f}, {ty:.2f}) scale({scale:.6f})">{inner_clean}</g>'
    return extra_ns, style_block, group_block


def extract_snake_inner(snake_path: str):
    """Read Platane/snk SVG (or build offline demo grid) and return (extra_ns, styles, transformed <g>)."""
    if not os.path.exists(snake_path):
        rects = []
        for c in range(52):
            for r in range(7):
                x = 12 + c * 15.6
                y = 8 + r * 15.6
                fill = "#0F172A"
                if c >= 49 and r <= 3:
                    fill = "#06B6D4"
                elif c == 12 and r == 3:
                    fill = "#8B5CF6"
                rects.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="11" height="11" rx="2" fill="{fill}"/>')
        rects.append('<rect x="105" y="101" width="44" height="11" rx="4" fill="#8B5CF6"/>')
        rects.append('<rect class="s s0" x="148" y="99" width="14.4" height="14.4" rx="4.5" ry="4.5"/>')
        raw_demo = add_snake_eyes(f'<svg viewBox="0 0 830 130">{"".join(rects)}</svg>')
        return embed_svg_into_box(raw_demo, 38, 178, 824, 162, "0 0 830 130")

    with open(snake_path, "r", encoding="utf-8") as f:
        raw = add_snake_eyes(f.read())

    return embed_svg_into_box(raw, 38, 178, 824, 162, "-16 -32 880 192")


def render_svg(calendar, snake_path: str, output_path: str):
    total, active_days, cur_streak, longest, busiest = compute_stats(calendar)
    now_ist = datetime.now(IST)
    stamp = now_ist.strftime("%d %b %Y · %I:%M %p IST")
    snake_ns, snake_styles, snake_group = extract_snake_inner(snake_path)

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"{snake_ns} viewBox="0 0 900 374" width="900" height="374" role="img" aria-label="03 Live GitHub Commit Log and Snake">
  <defs>
    <linearGradient id="bg3" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#070B14"/>
      <stop offset="100%" stop-color="#0B1222"/>
    </linearGradient>
    <clipPath id="snakePanelClip">
      <rect x="29" y="153" width="842" height="194" rx="11"/>
    </clipPath>
  </defs>
  {snake_styles}

  <!-- Outer Bento Frame -->
  <rect width="900" height="374" rx="16" fill="url(#bg3)"/>
  <rect x="0.75" y="0.75" width="898.5" height="372.5" rx="15.5" fill="none" stroke="#1E293B" stroke-width="1.5"/>

  <!-- Section Top Bar -->
  <text x="28" y="34" fill="#38BDF8" font-family="'Consolas', monospace" font-size="12" font-weight="bold" letter-spacing="1.4">03 / COMMIT LOG · LIVE GITHUB ACTIVITY</text>
  <text x="872" y="34" text-anchor="end" fill="#64748B" font-family="'Consolas', monospace" font-size="10.5">snapshot {stamp}</text>
  <line x1="28" y1="48" x2="872" y2="48" stroke="#1E293B" stroke-width="1"/>

  <!-- 4 Stat Bento Tiles -->
  <g transform="translate(28, 62)">
    <rect x="0" y="0" width="198" height="74" rx="12" fill="#0D1527" stroke="#1E293B"/>
    <text x="18" y="36" fill="#38BDF8" font-family="'Segoe UI', sans-serif" font-size="25" font-weight="800">{total}</text>
    <text x="18" y="56" fill="#94A3B8" font-family="'Consolas', monospace" font-size="10">TOTAL CONTRIBUTIONS</text>

    <rect x="215" y="0" width="198" height="74" rx="12" fill="#0D1527" stroke="#1E293B"/>
    <text x="233" y="36" fill="#10B981" font-family="'Segoe UI', sans-serif" font-size="25" font-weight="800">{cur_streak} days</text>
    <text x="233" y="56" fill="#94A3B8" font-family="'Consolas', monospace" font-size="10">CURRENT STREAK (IST)</text>

    <rect x="430" y="0" width="198" height="74" rx="12" fill="#0D1527" stroke="#1E293B"/>
    <text x="448" y="36" fill="#A78BFA" font-family="'Segoe UI', sans-serif" font-size="25" font-weight="800">{longest} days</text>
    <text x="448" y="56" fill="#94A3B8" font-family="'Consolas', monospace" font-size="10">LONGEST STREAK</text>

    <rect x="645" y="0" width="199" height="74" rx="12" fill="#0D1527" stroke="#1E293B"/>
    <text x="663" y="36" fill="#67E8F9" font-family="'Segoe UI', sans-serif" font-size="25" font-weight="800">{active_days}</text>
    <text x="663" y="56" fill="#94A3B8" font-family="'Consolas', monospace" font-size="10">ACTIVE DAYS · MAX {busiest}/DAY</text>
  </g>

  <!-- Inner Snake Bento Panel -->
  <rect x="28" y="152" width="844" height="196" rx="12" fill="#0D1527" stroke="#1E293B"/>
  <text x="44" y="173" fill="#64748B" font-family="'Consolas', monospace" font-size="9.5" letter-spacing="1.2">CONTRIBUTION SNAKE · AUTO-PATH LOOP</text>
  <text x="856" y="173" text-anchor="end" fill="#8B5CF6" font-family="'Consolas', monospace" font-size="9.5">● LIVE</text>

  <g clip-path="url(#snakePanelClip)">
    {snake_group}
  </g>
</svg>
'''
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Generated {output_path}: total={total}, active_days={active_days}, streak={cur_streak}, longest={longest}")


if __name__ == "__main__":
    cal = build_demo_calendar() if ("--demo" in sys.argv or not TOKEN) else fetch_calendar(USERNAME, TOKEN)
    render_svg(cal, SNAKE_PATH, OUTPUT_PATH)
