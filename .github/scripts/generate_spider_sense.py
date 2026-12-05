import datetime
import html
import json
import os
import urllib.request
import urllib.error

USERNAME = os.environ.get("GITHUB_USERNAME", "prathaaa8806")
TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()
OUT_PATH = os.environ.get(
    "OUT_PATH",
    os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "assets", "spider-sense-dashboard.svg"),
)

C_BG = "#08090D"
C_RED = "#D71930"
C_CRIMSON = "#8B101D"
C_WHITE = "#F2F0EC"
C_CHARCOAL = "#17191F"
C_MUTED = "#8B8D98"


def api_get(url):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "spider-sense-profile-generator",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def graphql_contributions(username):
    if not TOKEN:
        return None
    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          totalCommitContributions
          totalPullRequestContributions
          totalIssueContributions
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                contributionCount
                date
              }
            }
          }
        }
      }
    }
    """
    payload = json.dumps({"query": query, "variables": {"login": username}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "spider-sense-profile-generator",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        return data.get("data", {}).get("user", {}).get("contributionsCollection")


def fetch_metrics():
    user = api_get(f"https://api.github.com/users/{USERNAME}")
    repos = api_get(f"https://api.github.com/users/{USERNAME}/repos?per_page=100&type=owner&sort=pushed")

    own_repos = [r for r in repos if not r.get("fork")]
    total_stars = sum(r.get("stargazers_count", 0) for r in own_repos)
    total_forks = sum(r.get("forks_count", 0) for r in own_repos)

    lang_totals = {}
    for r in own_repos:
        lang_url = r.get("languages_url")
        if not lang_url:
            continue
        try:
            langs = api_get(lang_url)
            for k, v in langs.items():
                lang_totals[k] = lang_totals.get(k, 0) + v
        except Exception:
            pass

    total_bytes = sum(lang_totals.values()) or 1
    top_langs = sorted(lang_totals.items(), key=lambda kv: kv[1], reverse=True)[:5]
    top_langs_pct = [(k, (v / total_bytes) * 100.0) for k, v in top_langs]

    contrib = None
    try:
        contrib = graphql_contributions(USERNAME)
    except Exception:
        contrib = None

    weekly_counts = []
    contrib_label = "RECENT PUBLIC PUSH ACTIVITY (REST)"
    total_contrib_text = None

    if contrib and contrib.get("contributionCalendar"):
        cal = contrib["contributionCalendar"]
        total_contrib_text = str(cal.get("totalContributions", 0))
        weeks = cal.get("weeks", [])[-14:]
        weekly_counts = [sum(d.get("contributionCount", 0) for d in w.get("contributionDays", [])) for w in weeks]
        contrib_label = "14-WEEK CONTRIBUTION ACTIVITY (GRAPHQL)"
    else:
        # Fallback: genuine recent public events via REST API (no invented numbers)
        try:
            events = api_get(f"https://api.github.com/users/{USERNAME}/events/public?per_page=100")
        except Exception:
            events = []
        buckets = {}
        today = datetime.datetime.utcnow().date()
        for w in range(13, -1, -1):
            buckets[w] = 0
        for ev in events:
            created = ev.get("created_at", "")
            if len(created) >= 10:
                dt = datetime.date.fromisoformat(created[:10])
                diff_weeks = (today - dt).days // 7
                if 0 <= diff_weeks <= 13:
                    buckets[diff_weeks] += 1
        weekly_counts = [buckets[w] for w in range(13, -1, -1)]
        total_contrib_text = f"{sum(weekly_counts)} events"

    display_aliases = {"EDITH": "QAdapt"}
    recent_repos = [
        {
            "name": display_aliases.get(r.get("name", ""), r.get("name", "")),
            "lang": r.get("language") or "Multi",
            "pushed": (r.get("pushed_at") or "")[:10],
            "stars": r.get("stargazers_count", 0),
        }
        for r in own_repos
        if r.get("name") != USERNAME
    ][:4]

    return {
        "public_repos": user.get("public_repos", len(repos)),
        "followers": user.get("followers", 0),
        "total_stars": total_stars,
        "total_forks": total_forks,
        "top_langs": top_langs_pct,
        "weekly_counts": weekly_counts,
        "contrib_label": contrib_label,
        "total_contrib_text": total_contrib_text,
        "recent_repos": recent_repos,
        "timestamp": datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
    }


def render_svg(m):
    stat_cards = [
        ("PUBLIC REPOS", str(m["public_repos"]), C_RED),
        ("FOLLOWERS", str(m["followers"]), C_WHITE),
        ("OWN REPO STARS", str(m["total_stars"]), C_RED),
        ("RECENT / 1YR ACTIVITY", str(m["total_contrib_text"]), C_WHITE),
    ]

    cards_svg = []
    for idx, (lbl, val, accent) in enumerate(stat_cards):
        x = 36 + idx * 304
        cards_svg.append(f'''
        <g transform="translate({x},102)">
          <rect width="286" height="86" rx="10" fill="{C_BG}" stroke="{accent}" stroke-width="2"/>
          <rect x="0" y="0" width="6" height="86" rx="3" fill="{C_RED}"/>
          <text x="20" y="28" fill="{C_MUTED}" class="mono" font-size="11.5" font-weight="700" letter-spacing="1.4">{html.escape(lbl)}</text>
          <text x="20" y="66" fill="{C_WHITE}" class="sans" font-size="30" font-weight="900">{html.escape(val)}</text>
        </g>''')

    # Language Bars
    lang_colors = [C_RED, C_WHITE, "#B5172A", C_MUTED, "#525563"]
    langs_svg = []
    for idx, (lname, pct) in enumerate(m["top_langs"]):
        ly = 258 + idx * 30
        bw = max(8.0, (pct / 100.0) * 330.0)
        col = lang_colors[idx % len(lang_colors)]
        langs_svg.append(f'''
        <text x="56" y="{ly}" fill="{C_WHITE}" class="mono" font-size="12.5" font-weight="700">{html.escape(lname)}</text>
        <rect x="180" y="{ly - 11}" width="330" height="12" rx="6" fill="{C_CHARCOAL}"/>
        <rect x="180" y="{ly - 11}" width="{bw:.1f}" height="12" rx="6" fill="{col}"/>
        <text x="566" y="{ly}" text-anchor="end" fill="{C_MUTED}" class="mono" font-size="12">{pct:.1f}%</text>''')

    # Activity Bars (14 weeks)
    counts = m["weekly_counts"] or [0] * 14
    max_c = max(counts) if max(counts) > 0 else 1
    bars_svg = []
    for idx, cnt in enumerate(counts):
        bx = 636 + idx * 24
        bh = max(6, int((cnt / max_c) * 100))
        by = 365 - bh
        col = C_RED if cnt > 0 else C_CHARCOAL
        bars_svg.append(f'<rect x="{bx}" y="{by}" width="16" height="{bh}" rx="3" fill="{col}"/>')

    # Repo Overview Rows
    repos_svg = []
    for idx, r in enumerate(m["recent_repos"]):
        ry = 264 + idx * 32
        repos_svg.append(f'''
        <text x="1006" y="{ry}" fill="{C_WHITE}" class="mono" font-size="12" font-weight="700">{html.escape(r["name"][:14])}</text>
        <text x="1122" y="{ry}" fill="{C_RED}" class="mono" font-size="11">{html.escape(r["lang"][:8])}</text>
        <text x="1228" y="{ry}" text-anchor="end" fill="{C_MUTED}" class="mono" font-size="11">{html.escape(r["pushed"])}</text>''')

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 420" width="100%" role="img" aria-label="Spider-Sense Activated — Live GitHub Dashboard">
  <title>Spider-Sense Activated — Dynamic GitHub Dashboard</title>
  <desc>Automated Spider-Sense dashboard generated via GitHub Actions for {html.escape(USERNAME)}.</desc>
  <defs>
    <style>
      .sans {{ font-family: 'Segoe UI', 'Inter', system-ui, sans-serif; }}
      .mono {{ font-family: 'Cascadia Code', 'Consolas', ui-monospace, monospace; }}
      @keyframes scanBeam {{ 0% {{ transform: translateX(-120px); opacity: 0; }} 15%, 85% {{ opacity: .8; }} 100% {{ transform: translateX(1300px); opacity: 0; }} }}
      @keyframes pulseDot {{ 0%, 100% {{ opacity: .35; }} 50% {{ opacity: 1; }} }}
      .beam {{ animation: scanBeam 4.4s ease-in-out infinite; }}
      .pdot {{ animation: pulseDot 2s ease-in-out infinite; }}
      @media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} }}
    </style>
    <linearGradient id="dashBg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{C_BG}"/>
      <stop offset="100%" stop-color="{C_CHARCOAL}"/>
    </linearGradient>
    <pattern id="dashDots" width="16" height="16" patternUnits="userSpaceOnUse">
      <circle cx="8" cy="8" r="1.4" fill="{C_RED}" fill-opacity="0.12"/>
    </pattern>
    <clipPath id="dashClip"><rect width="1280" height="420" rx="18"/></clipPath>
  </defs>
  <g clip-path="url(#dashClip)">
    <rect width="1280" height="420" rx="18" fill="url(#dashBg)"/>
    <rect width="1280" height="420" rx="18" fill="url(#dashDots)"/>

    <!-- Spider-Sense Zig-Zag Signal Header -->
    <polyline points="36,42 54,28 64,46 82,26 94,48 112,30 122,42" fill="none" stroke="{C_RED}" stroke-width="2.6" stroke-linejoin="round"/>
    <text x="140" y="42" fill="{C_RED}" class="mono" font-size="13" font-weight="700" letter-spacing="2">SCENE 04 // SPIDER-SENSE ACTIVATED</text>
    <text x="36" y="78" fill="{C_WHITE}" class="sans" font-size="30" font-weight="900" letter-spacing="1.4">GITHUB TELEMETRY SCANNER</text>

    <!-- Honest Sync Badge -->
    <rect x="976" y="28" width="268" height="30" rx="15" fill="{C_BG}" stroke="{C_RED}" stroke-width="1.6"/>
    <circle cx="996" cy="43" r="4.5" fill="{C_RED}" class="pdot"/>
    <text x="1010" y="47" fill="{C_WHITE}" class="mono" font-size="11" font-weight="700">SYNCED · {html.escape(m["timestamp"])}</text>

    {"".join(cards_svg)}

    <!-- Left Panel: Top Languages -->
    <rect x="36" y="208" width="552" height="184" rx="12" fill="{C_BG}" stroke="{C_CRIMSON}" stroke-width="2"/>
    <text x="56" y="234" fill="{C_RED}" class="mono" font-size="12" font-weight="700" letter-spacing="1.6">MOST-USED LANGUAGES (OWNED REPOS)</text>
    {"".join(langs_svg)}

    <!-- Middle Panel: Contribution Activity -->
    <rect x="610" y="208" width="360" height="184" rx="12" fill="{C_BG}" stroke="{C_WHITE}" stroke-opacity="0.55" stroke-width="1.8"/>
    <text x="630" y="234" fill="{C_WHITE}" class="mono" font-size="11.5" font-weight="700" letter-spacing="1.2">{html.escape(m["contrib_label"])}</text>
    <line x1="630" y1="366" x2="954" y2="366" stroke="{C_CHARCOAL}" stroke-width="2"/>
    {"".join(bars_svg)}

    <!-- Right Panel: Repo Overview -->
    <rect x="988" y="208" width="256" height="184" rx="12" fill="{C_BG}" stroke="{C_CRIMSON}" stroke-width="2"/>
    <text x="1008" y="234" fill="{C_RED}" class="mono" font-size="12" font-weight="700" letter-spacing="1.4">RECENTLY PUSHED REPOS</text>
    {"".join(repos_svg)}

    <!-- Spider-Sense Scanner Beam -->
    <rect x="0" y="0" width="90" height="420" fill="{C_RED}" fill-opacity="0.06" class="beam"/>
    <rect x="2" y="2" width="1276" height="416" rx="16" fill="none" stroke="{C_RED}" stroke-width="3"/>
  </g>
</svg>'''


def main():
    metrics = fetch_metrics()
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    svg = render_svg(metrics)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Wrote {OUT_PATH} ({len(svg)} bytes)")


if __name__ == "__main__":
    main()
