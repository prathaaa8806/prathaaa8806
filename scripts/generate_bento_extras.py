#!/usr/bin/env python3
"""
Generate matching Cyber Cyan & Violet Bento SVG wrappers for:
  04 / COMMIT METRO (wrapping GitSkins metro-map SVG cleanly inside a Bento card)
  05 / EARNED ACHIEVEMENTS & BADGES (auto-fetched + base64 PNG tiles + Holopin)
"""

import base64
import html
import os
import re
import sys
import urllib.request

USERNAME = os.environ.get("GITHUB_USERNAME", "prathaaa8806")
METRO_OUT = os.environ.get("METRO_OUT", "output/commit-metro.svg")
ACH_OUT = os.environ.get("ACH_OUT", "output/achievements.svg")

HOLOPIN_URL = (
    "https://assets.holopin.io/"
    "eyJidWNrZXQiOiJob2xvcGluLWFzc2V0cyIsImtleSI6ImFzc2V0cy9jbDd0ZDhncDUwMTMyMDlrMHd1OHFlNHg5IiwiZWRpdHMiOnsicm90YXRlIjpudWxsfX0="
)


def http_get(url: str, timeout: int = 25):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        ctype = resp.headers.get("Content-Type", "")
        return resp.read(), ctype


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
    vx, vy, vw, vh = nums[:4] if len(nums) >= 4 else (0.0, 0.0, 880.0, 500.0)

    body_m = re.search(r"<svg\b[^>]*>(.*)</svg>", raw_svg, flags=re.DOTALL)
    inner = body_m.group(1) if body_m else ""

    styles = re.findall(r"<style\b[^>]*>.*?</style>", inner, flags=re.DOTALL)
    inner_clean = re.sub(r"<style\b[^>]*>.*?</style>", "", inner, flags=re.DOTALL)

    # Make any full-bleed GitSkins background rect transparent so #0D1527 Bento panel shows cleanly
    inner_clean = re.sub(
        r'(<rect\b[^>]*width=["\'](?:100%|880(?:\.0+)?)["\'][^>]*?)fill=["\']#[0-9a-fA-F]{3,8}["\']',
        r'\1fill="none"',
        inner_clean,
        count=1,
    )
    inner_clean = re.sub(
        r'(<rect\b[^>]*)fill=["\']#[0-9a-fA-F]{3,8}["\']([^>]*width=["\'](?:100%|880(?:\.0+)?)["\'])',
        r'\1fill="none"\2',
        inner_clean,
        count=1,
    )

    scale = min(box_w / vw, box_h / vh)
    tx = box_x + (box_w - vw * scale) / 2.0 - vx * scale
    ty = box_y + (box_h - vh * scale) / 2.0 - vy * scale

    style_block = "\n  ".join(styles)
    group_block = f'<g transform="translate({tx:.2f}, {ty:.2f}) scale({scale:.6f})">{inner_clean}</g>'
    return extra_ns, style_block, group_block


def generate_commit_metro(username: str, out_path: str, demo: bool = False):
    extra_ns = ""
    style_block = ""
    inner_block = ""

    if not demo:
        try:
            url = f"https://www.gitskins.com/api/section/metro-map?username={username}&mode=dark"
            data, ctype = http_get(url, timeout=25)
            text = data.decode("utf-8", errors="ignore")
            if "<svg" in text:
                extra_ns, style_block, inner_block = embed_svg_into_box(text, 36, 72, 828, 456, "0 0 880 500")
            else:
                b64 = base64.b64encode(data).decode("ascii")
                mime = ctype.split(";")[0].strip() or "image/png"
                inner_block = f'<image x="36" y="72" width="828" height="456" href="data:{mime};base64,{b64}" preserveAspectRatio="xMidYMid meet"/>'
        except Exception as exc:
            print(f"Warning: failed to fetch GitSkins metro-map ({exc}); using fallback.")

    if not inner_block:
        demo_svg = '''<svg viewBox="0 0 880 500">
          <path d="M 80 140 L 290 140 L 380 230 L 760 230" fill="none" stroke="#38BDF8" stroke-width="6" stroke-linecap="round"/>
          <path d="M 80 260 L 260 260 L 360 350 L 760 350" fill="none" stroke="#8B5CF6" stroke-width="6" stroke-linecap="round"/>
          <path d="M 140 390 L 320 390 L 440 230 L 680 140" fill="none" stroke="#10B981" stroke-width="5" stroke-linecap="round"/>
          <circle cx="140" cy="140" r="8" fill="#0D1527" stroke="#38BDF8" stroke-width="3"/>
          <circle cx="380" cy="230" r="10" fill="#0D1527" stroke="#E2E8F0" stroke-width="3"/>
          <circle cx="580" cy="230" r="8" fill="#0D1527" stroke="#38BDF8" stroke-width="3"/>
          <circle cx="260" cy="260" r="8" fill="#0D1527" stroke="#8B5CF6" stroke-width="3"/>
          <circle cx="540" cy="350" r="8" fill="#0D1527" stroke="#8B5CF6" stroke-width="3"/>
          <circle cx="680" cy="140" r="8" fill="#0D1527" stroke="#10B981" stroke-width="3"/>
          <text x="440" y="455" text-anchor="middle" fill="#64748B" font-family="Consolas, monospace" font-size="13">COMMIT METRO · LIVE GITSKINS VECTOR SYNC READY</text>
        </svg>'''
        extra_ns, style_block, inner_block = embed_svg_into_box(demo_svg, 36, 72, 828, 456, "0 0 880 500")

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"{extra_ns} viewBox="0 0 900 546" width="900" height="546" role="img" aria-label="04 Commit Metro Language and Repository Map">
  <defs>
    <linearGradient id="bg4" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#070B14"/>
      <stop offset="100%" stop-color="#0B1222"/>
    </linearGradient>
    <clipPath id="metroClip">
      <rect x="29" y="65" width="842" height="456" rx="11"/>
    </clipPath>
  </defs>
  {style_block}

  <rect width="900" height="546" rx="16" fill="url(#bg4)"/>
  <rect x="0.75" y="0.75" width="898.5" height="544.5" rx="15.5" fill="none" stroke="#1E293B" stroke-width="1.5"/>

  <text x="28" y="34" fill="#38BDF8" font-family="'Consolas', monospace" font-size="12" font-weight="bold" letter-spacing="1.4">04 / COMMIT METRO · REPO &amp; LANGUAGE MAP</text>
  <text x="872" y="34" text-anchor="end" fill="#64748B" font-family="'Consolas', monospace" font-size="10.5" letter-spacing="1.1">EVERY LINE IS A LANGUAGE, EVERY STOP A PROJECT.</text>
  <line x1="28" y1="48" x2="872" y2="48" stroke="#1E293B" stroke-width="1"/>

  <!-- Inner Bento Panel -->
  <rect x="28" y="64" width="844" height="458" rx="12" fill="#0D1527" stroke="#1E293B"/>
  <g clip-path="url(#metroClip)">
    {inner_block}
  </g>
</svg>
'''
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Generated {out_path}")


def generate_achievements(username: str, out_path: str, demo: bool = False):
    badges = []
    if not demo:
        try:
            html_bytes, _ = http_get(f"https://github.com/{username}?tab=achievements", timeout=20)
            page_html = html_bytes.decode("utf-8", errors="ignore")
            seen = set()
            for tag in re.findall(r"<img\b[^>]*achievement-badge-card[^>]*>", page_html):
                src_m = re.search(r'src=["\']([^"\']+)["\']', tag)
                alt_m = re.search(r'alt=["\']Achievement:\s*([^"\']+)["\']', tag)
                if src_m and alt_m:
                    name = html.unescape(alt_m.group(1)).strip()
                    src = html.unescape(src_m.group(1)).strip()
                    if name not in seen:
                        seen.add(name)
                        badges.append((name, src, "GITHUB"))
        except Exception as exc:
            print(f"Warning: failed scraping achievements ({exc})")

    if not badges:
        badges = [
            ("Starstruck", "https://github.githubassets.com/assets/starstruck-default--light-medium-65b31ef2251e.png", "GITHUB"),
            ("Pull Shark", "https://github.githubassets.com/assets/pull-shark-default-498c279a747d.png", "GITHUB"),
            ("YOLO", "https://github.githubassets.com/assets/yolo-default-be0bbff04951.png", "GITHUB"),
            ("Quickdraw", "https://github.githubassets.com/assets/quickdraw-default--light-medium-5450fadcbe37.png", "GITHUB"),
        ]

    badges.append(("Holopin Early Bird", HOLOPIN_URL, "HOLOPIN"))
    badges.append(("WOCS Contributor", "assets/wocs-contributor.jpg", "WOCS"))

    # Download icons (or load local assets) and embed as inline base64 data URIs (required by GitHub Camo CSP)
    resolved = []
    for name, url, source in badges:
        data_uri = ""
        if not demo:
            try:
                if os.path.isfile(url):
                    with open(url, "rb") as img_f:
                        img_bytes = img_f.read()
                    ext = os.path.splitext(url)[1].lower()
                    mime = "image/jpeg" if ext in (".jpg", ".jpeg") else "image/png"
                else:
                    img_bytes, ctype = http_get(url, timeout=20)
                    mime = ctype.split(";")[0].strip() or "image/png"
                b64 = base64.b64encode(img_bytes).decode("ascii")
                data_uri = f"data:{mime};base64,{b64}"
            except Exception as exc:
                print(f"Warning: couldn't fetch {name} icon ({exc})")
        resolved.append((name, data_uri, source))

    cols = 5
    rows_count = (len(resolved) + cols - 1) // cols
    tile_h = 136
    gap_y = 14
    total_h = 84 + rows_count * tile_h + (rows_count - 1) * gap_y + 20

    tiles_svg = []
    for idx, (name, data_uri, source) in enumerate(resolved):
        r = idx // cols
        c = idx % cols
        row_items = min(cols, len(resolved) - r * cols)
        tile_w = 158
        gap_x = 13.5
        row_total_w = row_items * tile_w + (row_items - 1) * gap_x
        start_x = (900 - row_total_w) / 2
        tx = start_x + c * (tile_w + gap_x)
        ty = 66 + r * (tile_h + gap_y)

        if source == "GITHUB":
            accent, pill_bg, pill_txt = "#38BDF8", "#083344", "#67E8F9"
        elif source == "WOCS":
            accent, pill_bg, pill_txt = "#F59E0B", "#451A03", "#FCD34D"
        else:
            accent, pill_bg, pill_txt = "#10B981", "#064E3B", "#6EE7B7"

        if data_uri:
            icon_el = f'<image x="45" y="14" width="68" height="68" href="{data_uri}" preserveAspectRatio="xMidYMid meet"/>'
        else:
            initials = "".join(w[0] for w in name.split()[:2]).upper()
            icon_el = (
                f'<circle cx="79" cy="48" r="30" fill="#111C33" stroke="{accent}" stroke-width="2"/>'
                f'<text x="79" y="54" text-anchor="middle" fill="#F8FAFC" font-family="\'Segoe UI\', sans-serif" font-size="16" font-weight="800">{initials}</text>'
            )

        tiles_svg.append(
            f'<g transform="translate({tx:.1f}, {ty:.1f})">\n'
            f'  <rect width="{tile_w}" height="{tile_h}" rx="12" fill="#0D1527" stroke="#1E293B" stroke-width="1.2"/>\n'
            f'  <circle cx="79" cy="48" r="35" fill="none" stroke="{accent}" stroke-opacity="0.25" stroke-width="1.2" stroke-dasharray="3 3"/>\n'
            f'  {icon_el}\n'
            f'  <text x="79" y="102" text-anchor="middle" fill="#F1F5F9" font-family="\'Segoe UI\', sans-serif" font-size="12" font-weight="700">{html.escape(name)}</text>\n'
            f'  <rect x="46" y="110" width="66" height="17" rx="8.5" fill="{pill_bg}" stroke="{accent}" stroke-opacity="0.45"/>\n'
            f'  <text x="79" y="121.5" text-anchor="middle" fill="{pill_txt}" font-family="\'Consolas\', monospace" font-size="8.5" font-weight="bold">{source}</text>\n'
            f'</g>'
        )

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 900 {total_h}" width="900" height="{total_h}" role="img" aria-label="05 Earned Achievements and Badges">
  <defs>
    <linearGradient id="bg5" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#070B14"/>
      <stop offset="100%" stop-color="#0B1222"/>
    </linearGradient>
  </defs>

  <rect width="900" height="{total_h}" rx="16" fill="url(#bg5)"/>
  <rect x="0.75" y="0.75" width="898.5" height="{total_h - 1.5}" rx="15.5" fill="none" stroke="#1E293B" stroke-width="1.5"/>

  <text x="28" y="34" fill="#38BDF8" font-family="'Consolas', monospace" font-size="12" font-weight="bold" letter-spacing="1.4">05 / EARNED ACHIEVEMENTS &amp; BADGES</text>
  <text x="872" y="34" text-anchor="end" fill="#64748B" font-family="'Consolas', monospace" font-size="10.5">{len(resolved)} UNLOCKED · AUTO-SYNCED</text>
  <line x1="28" y1="48" x2="872" y2="48" stroke="#1E293B" stroke-width="1"/>

  {"".join(tiles_svg)}
</svg>
'''
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Generated {out_path} with {len(resolved)} badges.")


if __name__ == "__main__":
    demo_mode = "--demo" in sys.argv
    generate_commit_metro(USERNAME, METRO_OUT, demo=demo_mode)
    generate_achievements(USERNAME, ACH_OUT, demo=demo_mode)
