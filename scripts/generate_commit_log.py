#!/usr/bin/env python3
"""
Generate a custom Cyber Cyan & Violet Bento Commit Log SVG
from GitHub's GraphQL API (IST timezone-aware).
"""

import json
import os
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))
USERNAME = os.environ.get("GITHUB_USERNAME", "prathaaa8806")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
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
    """Fallback sample calendar matching 130 contributions for offline preview."""
    now_ist = datetime.now(IST).date()
    start = now_ist - timedelta(days=364)
    # align start to Sunday
    start = start - timedelta(days=(start.weekday() + 1) % 7)

    weeks = []
    cur = start
    active_samples = {
        (now_ist - timedelta(days=0)).isoformat(): 6,
        (now_ist - timedelta(days=1)).isoformat(): 14,
        (now_ist - timedelta(days=2)).isoformat(): 15,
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
            cnt = active_samples.get(iso, 0)
            if cur > now_ist:
                cnt = 0
            days.append({"date": iso, "contributionCount": cnt})
            cur += timedelta(days=1)
        weeks.append({"contributionDays": days})

    return {"totalContributions": 130, "weeks": weeks}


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


def color_for_count(count: int) -> str:
    if count <= 0:
        return "#0F172A"
    if count <= 2:
        return "#0E4F6E"
    if count <= 5:
        return "#0891B2"
    if count <= 9:
        return "#38BDF8"
    return "#8B5CF6"


def render_svg(calendar, output_path: str):
    total, active_days, cur_streak, longest, busiest = compute_stats(calendar)
    weeks = calendar["weeks"][-53:]
    now_ist = datetime.now(IST)
    stamp = now_ist.strftime("%d %b %Y · %I:%M %p IST")

    # Build grid squares
    squares = []
    month_labels = []
    last_month = None
    start_x = 46
    start_y = 178
    cell = 11.5
    gap = 4.0
    step = cell + gap

    for wi, week in enumerate(weeks):
        x = start_x + wi * step
        days = week["contributionDays"]
        if days:
            m_name = datetime.strptime(days[0]["date"], "%Y-%m-%d").strftime("%b")
            if m_name != last_month and wi < len(weeks) - 1:
                month_labels.append(
                    f'<text x="{x:.1f}" y="{start_y - 10}" fill="#64748B" font-family="\'Consolas\', monospace" font-size="9.5">{m_name}</text>'
                )
                last_month = m_name

        for di, day in enumerate(days):
            y = start_y + di * step
            cnt = day["contributionCount"]
            fill = color_for_count(cnt)
            stroke = "#1E293B" if cnt == 0 else fill
            stroke_op = "0.8" if cnt == 0 else "0.45"
            squares.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="2.5" fill="{fill}" stroke="{stroke}" stroke-opacity="{stroke_op}" stroke-width="0.8"><title>{day["date"]}: {cnt} contributions</title></rect>'
            )

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 322" width="900" height="322" role="img" aria-label="03 Live GitHub Commit Log">
  <defs>
    <linearGradient id="bg3" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#070B14"/>
      <stop offset="100%" stop-color="#0B1222"/>
    </linearGradient>
    <linearGradient id="line3" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#06B6D4"/>
      <stop offset="100%" stop-color="#8B5CF6"/>
    </linearGradient>
  </defs>

  <rect width="900" height="322" rx="16" fill="url(#bg3)"/>
  <rect x="0.75" y="0.75" width="898.5" height="320.5" rx="15.5" fill="none" stroke="#1E293B" stroke-width="1.5"/>

  <!-- Section Top Bar -->
  <text x="28" y="34" fill="#38BDF8" font-family="'Consolas', monospace" font-size="12" font-weight="bold" letter-spacing="1.4">03 / COMMIT LOG · LIVE GITHUB ACTIVITY</text>
  <text x="872" y="34" text-anchor="end" fill="#64748B" font-family="'Consolas', monospace" font-size="11" letter-spacing="1.2">A YEAR OF BUILDING, ONE SQUARE AT A TIME.</text>
  <line x1="28" y1="48" x2="872" y2="48" stroke="#1E293B" stroke-width="1"/>

  <!-- 4 Stat Bento Tiles -->
  <g transform="translate(28, 64)">
    <rect x="0" y="0" width="198" height="72" rx="12" fill="#0D1527" stroke="#1E293B"/>
    <text x="18" y="35" fill="#38BDF8" font-family="'Segoe UI', sans-serif" font-size="25" font-weight="800">{total}</text>
    <text x="18" y="55" fill="#94A3B8" font-family="'Consolas', monospace" font-size="10">TOTAL CONTRIBUTIONS</text>

    <rect x="215" y="0" width="198" height="72" rx="12" fill="#0D1527" stroke="#1E293B"/>
    <text x="233" y="35" fill="#10B981" font-family="'Segoe UI', sans-serif" font-size="25" font-weight="800">{cur_streak} days</text>
    <text x="233" y="55" fill="#94A3B8" font-family="'Consolas', monospace" font-size="10">CURRENT STREAK (IST)</text>

    <rect x="430" y="0" width="198" height="72" rx="12" fill="#0D1527" stroke="#1E293B"/>
    <text x="448" y="35" fill="#A78BFA" font-family="'Segoe UI', sans-serif" font-size="25" font-weight="800">{longest} days</text>
    <text x="448" y="55" fill="#94A3B8" font-family="'Consolas', monospace" font-size="10">LONGEST STREAK</text>

    <rect x="645" y="0" width="199" height="72" rx="12" fill="#0D1527" stroke="#1E293B"/>
    <text x="663" y="35" fill="#67E8F9" font-family="'Segoe UI', sans-serif" font-size="25" font-weight="800">{active_days}</text>
    <text x="663" y="55" fill="#94A3B8" font-family="'Consolas', monospace" font-size="10">ACTIVE DAYS · MAX {busiest}/DAY</text>
  </g>

  <!-- Heatmap Panel -->
  <rect x="28" y="150" width="844" height="142" rx="12" fill="#0D1527" stroke="#1E293B"/>
  <text x="35" y="203" fill="#64748B" font-family="'Consolas', monospace" font-size="8.5">M</text>
  <text x="35" y="234" fill="#64748B" font-family="'Consolas', monospace" font-size="8.5">W</text>
  <text x="35" y="265" fill="#64748B" font-family="'Consolas', monospace" font-size="8.5">F</text>
  {"".join(month_labels)}
  {"".join(squares)}

  <!-- Footer Legend & Timestamp -->
  <text x="28" y="310" fill="#64748B" font-family="'Consolas', monospace" font-size="10">snapshot {stamp} · auto-refreshed via GitHub GraphQL</text>
  <g transform="translate(730, 300)">
    <text x="-8" y="10" text-anchor="end" fill="#64748B" font-family="'Consolas', monospace" font-size="9.5">Less</text>
    <rect x="0" y="0" width="10" height="10" rx="2" fill="#0F172A" stroke="#1E293B"/>
    <rect x="14" y="0" width="10" height="10" rx="2" fill="#0E4F6E"/>
    <rect x="28" y="0" width="10" height="10" rx="2" fill="#0891B2"/>
    <rect x="42" y="0" width="10" height="10" rx="2" fill="#38BDF8"/>
    <rect x="56" y="0" width="10" height="10" rx="2" fill="#8B5CF6"/>
    <text x="74" y="10" fill="#64748B" font-family="'Consolas', monospace" font-size="9.5">More</text>
  </g>
</svg>
'''
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Generated {output_path}: total={total}, active_days={active_days}, streak={cur_streak}, longest={longest}")


if __name__ == "__main__":
    if "--demo" in sys.argv or not TOKEN:
        cal = build_demo_calendar()
    else:
        cal = fetch_calendar(USERNAME, TOKEN)
    render_svg(cal, OUTPUT_PATH)
