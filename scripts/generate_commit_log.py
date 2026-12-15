#!/usr/bin/env python3
"""
Generate a unified Cyber Cyan & Violet Bento Commit Log + Fish Tank Aquarium SVG
from GitHub's GraphQL API (IST timezone-aware).
"""

import json
import os
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generate_fish_tank import build_aquarium_svg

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

    return {"totalContributions": 143, "weeks": weeks}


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


def render_svg(calendar, output_path: str):
    total, active_days, cur_streak, longest, busiest = compute_stats(calendar)
    now_ist = datetime.now(IST)
    stamp = now_ist.strftime("%d %b %Y · %I:%M %p IST")
    today_iso = now_ist.date().isoformat()
    tank_defs, tank_panel, empty_count = build_aquarium_svg(calendar["weeks"], today_iso, busiest, gy=196.0)

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 900 424" width="900" height="424" role="img" aria-label="03 Live GitHub Commit Log and Aquarium Fish Tank">
  <defs>
    <linearGradient id="bg3" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#070B14"/>
      <stop offset="100%" stop-color="#0B1222"/>
    </linearGradient>{tank_defs}
  </defs>

  <!-- Outer Bento Frame -->
  <rect width="900" height="424" rx="16" fill="url(#bg3)"/>
  <rect x="0.75" y="0.75" width="898.5" height="422.5" rx="15.5" fill="none" stroke="#1E293B" stroke-width="1.5"/>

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
{tank_panel}

  <!-- Bottom Footer -->
  <text x="28" y="408" fill="#94A3B8" font-family="'Consolas', monospace" font-size="10">{active_days} active days · {total:,} contributions · {empty_count} empty days of fish food</text>
  <text x="872" y="408" text-anchor="end" fill="#10B981" font-family="'Consolas', monospace" font-size="9.5">FISH EATS EMPTY DAYS · COMMITS STAY</text>
</svg>
'''
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Generated {output_path}: total={total}, active_days={active_days}, streak={cur_streak}, empty_days={empty_count}")


if __name__ == "__main__":
    cal = build_demo_calendar() if ("--demo" in sys.argv or not TOKEN) else fetch_calendar(USERNAME, TOKEN)
    render_svg(cal, OUTPUT_PATH)
