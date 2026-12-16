#!/usr/bin/env python3
"""
Pixel Studio GitHub Profile Generator for AllyNav (Arunav Ghosh).
Zero external dependencies — runs cleanly in GitHub Actions or locally.
Fetches live GitHub GraphQL/REST stats, commits, active PRs, and merged PRs,
renders dark & light Pixel Studio SVGs, and updates README.md.
"""

from __future__ import annotations

import datetime as dt
import html
import json
import math
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "profile_config.json"
ASSETS_DIR = ROOT / "assets"
README_PATH = ROOT / "README.md"

# ---------------------------------------------------------------------------
# 5x7 Pixel Bitmap Font (for nameplate, > SECTION headers, and HUD numerals)
# ---------------------------------------------------------------------------
FONT_5X7: dict[str, list[str]] = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "J": ["00111", "00010", "00010", "00010", "10010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["01110", "10000", "11110", "10001", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    ">": ["10000", "01000", "00100", "00010", "00100", "01000", "10000"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    ",": ["00000", "00000", "00000", "00000", "00100", "00100", "01000"],
    "+": ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
    "&": ["01100", "10010", "10100", "01000", "10101", "10010", "01101"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    "#": ["01010", "01010", "11111", "01010", "11111", "01010", "01010"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}

# Language badge colors (GitHub standard)
LANG_COLORS: dict[str, tuple[str, str]] = {
    "Python": ("#3572A5", "PY"),
    "TypeScript": ("#3178C6", "TS"),
    "JavaScript": ("#F1E05A", "JS"),
    "Jupyter Notebook": ("#DA5B0B", "NB"),
    "HTML": ("#E34C26", "HT"),
    "SQL": ("#E38C00", "SQ"),
    "Shell": ("#89E051", "SH"),
}

# Pixel sprites (8x8) for project cards
SPRITES: dict[str, list[str]] = {
    "invader": [
        "00100100",
        "00011000",
        "00111100",
        "01100110",
        "11111111",
        "10111101",
        "10100101",
        "00011000",
    ],
    "bot": [
        "00011000",
        "00111100",
        "01111110",
        "01011010",
        "01111110",
        "00100100",
        "01111110",
        "01000010",
    ],
    "globe": [
        "00111100",
        "01011010",
        "10111101",
        "11100111",
        "11100111",
        "10111101",
        "01011010",
        "00111100",
    ],
    "chart": [
        "00000010",
        "00000110",
        "00001010",
        "00100010",
        "01101010",
        "00101010",
        "10101010",
        "11111111",
    ],
}

THEMES: dict[str, dict[str, Any]] = {
    "dark": {
        "card_bg": "#151b23",
        "card_border": "#262c36",
        "surface_alt": "#0d1117",
        "pill_bg": "#1c2330",
        "pill_border": "#30363d",
        "row_bg": "#0f141b",
        "text_primary": "#f0f6fc",
        "text_secondary": "#9198a1",
        "text_muted": "#6e7681",
        "accent_green": "#3fb950",
        "accent_green_soft": "#7ee787",
        "accent_green_bg": "#12261e",
        "accent_green_border": "#1f5132",
        "accent_purple": "#a371f7",
        "accent_purple_bg": "#211936",
        "accent_purple_border": "#4c2f7a",
        "accent_blue": "#58a6ff",
        "sprite_bg": "#163659",
        "sprite_fg": "#388bfd",
        "sprite_hi": "#79c0ff",
        "divider_rule": "#262c36",
        "heatmap": ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"],
        "is_dark": True,
    },
    "light": {
        "card_bg": "#ffffff",
        "card_border": "#d0d7de",
        "surface_alt": "#f6f8fa",
        "pill_bg": "#eff2f5",
        "pill_border": "#d0d7de",
        "row_bg": "#f6f8fa",
        "text_primary": "#1f2328",
        "text_secondary": "#59636e",
        "text_muted": "#6e7781",
        "accent_green": "#1a7f37",
        "accent_green_soft": "#2da44e",
        "accent_green_bg": "#dafbe1",
        "accent_green_border": "#4ac26b",
        "accent_purple": "#8250df",
        "accent_purple_bg": "#fbefff",
        "accent_purple_border": "#c297ff",
        "accent_blue": "#0969da",
        "sprite_bg": "#ddf4ff",
        "sprite_fg": "#0969da",
        "sprite_hi": "#218bff",
        "divider_rule": "#d0d7de",
        "heatmap": ["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"],
        "is_dark": False,
    },
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def esc(s: str) -> str:
    return html.escape(str(s), quote=True)


def truncate(s: str, max_len: int) -> str:
    s = " ".join(s.split())
    if len(s) <= max_len:
        return s
    return s[: max_len - 1].rstrip() + "…"


def fmt_compact(n: int) -> str:
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M".replace(".0M", "M")
    if n >= 1_000:
        return f"{n / 1_000:.1f}K".replace(".0K", "K")
    return str(n)


def fmt_date(iso_str: str) -> str:
    if not iso_str:
        return ""
    try:
        d = dt.datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        return d.strftime("%b %d, %Y")
    except ValueError:
        return iso_str[:10]


def pixel_text(text: str, x: float, y: float, scale: float, fill: str) -> str:
    """Render uppercase string in crisp 5x7 pixel-bitmap SVG <rect> blocks."""
    rects: list[str] = []
    cx = x
    for ch in text.upper():
        glyph = FONT_5X7.get(ch, FONT_5X7[" "])
        for row_i, row in enumerate(glyph):
            col_i = 0
            while col_i < len(row):
                if row[col_i] == "1":
                    run = 1
                    while col_i + run < len(row) and row[col_i + run] == "1":
                        run += 1
                    rx = cx + col_i * scale
                    ry = y + row_i * scale
                    rw = run * scale
                    rects.append(
                        f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{rw:.1f}" height="{scale:.1f}" fill="{fill}"/>'
                    )
                    col_i += run
                else:
                    col_i += 1
        cx += 6 * scale
    return "".join(rects)


def pixel_text_width(text: str, scale: float) -> float:
    if not text:
        return 0.0
    return (len(text) * 6 - 1) * scale


# ---------------------------------------------------------------------------
# GitHub API Client
# ---------------------------------------------------------------------------
def gh_request(url: str, token: str, payload: dict[str, Any] | None = None) -> Any:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "AllyNav-Pixel-Studio-Profile",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_github_data(username: str, token: str, exclude_own: bool) -> dict[str, Any]:
    # 1. GraphQL: user info, repos, contribution calendar
    gql = """
    query($login: String!) {
      user(login: $login) {
        name
        login
        bio
        location
        followers { totalCount }
        repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
          totalCount
          nodes {
            name
            nameWithOwner
            description
            url
            stargazerCount
            primaryLanguage { name color }
            pushedAt
          }
        }
        contributionsCollection {
          totalCommitContributions
          totalPullRequestContributions
          totalIssueContributions
          restrictedContributionsCount
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                date
                contributionCount
                color
              }
            }
          }
        }
      }
    }
    """
    gql_resp = gh_request(
        "https://api.github.com/graphql",
        token,
        {"query": gql, "variables": {"login": username}},
    )
    if "errors" in gql_resp:
        raise RuntimeError(f"GraphQL error: {gql_resp['errors']}")
    user = gql_resp["data"]["user"]

    # 2. Search Open PRs (public)
    q_open = urllib.parse.quote(f"is:pr author:{username} is:open is:public")
    open_resp = gh_request(
        f"https://api.github.com/search/issues?q={q_open}&sort=updated&order=desc&per_page=50",
        token,
    )
    # 3. Search Merged PRs (public)
    q_merged = urllib.parse.quote(f"is:pr author:{username} is:merged is:public")
    merged_resp = gh_request(
        f"https://api.github.com/search/issues?q={q_merged}&sort=updated&order=desc&per_page=50",
        token,
    )

    def parse_prs(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for it in items:
            repo_url = it.get("repository_url", "")
            repo_full = "/".join(repo_url.rstrip("/").split("/")[-2:])
            owner = repo_full.split("/")[0] if "/" in repo_full else ""
            if exclude_own and owner.lower() == username.lower():
                continue
            pr_info = it.get("pull_request") or {}
            out.append(
                {
                    "repo": repo_full,
                    "repo_name": repo_full.split("/")[-1],
                    "owner": owner,
                    "number": it["number"],
                    "title": it["title"],
                    "url": it["html_url"],
                    "created_at": it.get("created_at", ""),
                    "updated_at": it.get("updated_at", ""),
                    "closed_at": it.get("closed_at") or pr_info.get("merged_at") or it.get("updated_at", ""),
                    "draft": bool(it.get("draft", False)),
                }
            )
        return out

    active_prs = parse_prs(open_resp.get("items", []))
    merged_prs = parse_prs(merged_resp.get("items", []))

    # 3b. Include closed-but-internally-landed PRs (e.g. Meta Phabricator / meta-codesync,
    # Google Copybara) where GitHub marks the PR closed rather than merged, even though
    # a commit authored by the user closed the PR on the default branch.
    try:
        q_closed = urllib.parse.quote(f"is:pr author:{username} is:closed is:unmerged is:public")
        closed_resp = gh_request(
            f"https://api.github.com/search/issues?q={q_closed}&sort=updated&order=desc&per_page=30",
            token,
        )
        seen_urls = {pr["url"] for pr in merged_prs}
        for pr in parse_prs(closed_resp.get("items", [])):
            if pr["url"] in seen_urls:
                continue
            try:
                ev_list = gh_request(
                    f"https://api.github.com/repos/{pr['repo']}/issues/{pr['number']}/events?per_page=50",
                    token,
                )
            except Exception:
                continue
            landed_commits = [
                ev.get("commit_id")
                for ev in ev_list
                if isinstance(ev, dict) and ev.get("event") == "closed" and ev.get("commit_id")
            ]
            if not landed_commits:
                continue
            landed = False
            for sha in landed_commits:
                try:
                    c_info = gh_request(
                        f"https://api.github.com/repos/{pr['repo']}/commits/{sha}",
                        token,
                    )
                except Exception:
                    continue
                c_author = ((c_info.get("author") or {}).get("login") or "").lower()
                if c_author == username.lower():
                    landed = True
                    break
            if landed:
                merged_prs.append(pr)
                seen_urls.add(pr["url"])
        merged_prs.sort(key=lambda p: p.get("closed_at") or p.get("updated_at") or "", reverse=True)
    except Exception:
        pass

    # 4. Recent public events for CRT monitor lines
    terminal_lines: list[str] = []
    try:
        events = gh_request(
            f"https://api.github.com/users/{username}/events/public?per_page=30",
            token,
        )
        for ev in events:
            if ev.get("type") == "PushEvent":
                rname = ev["repo"]["name"].split("/")[-1]
                for c in ev.get("payload", {}).get("commits", []):
                    msg = c.get("message", "").splitlines()[0].strip()
                    if msg:
                        terminal_lines.append(f"{rname}: {msg}")
            elif ev.get("type") == "PullRequestEvent":
                rname = ev["repo"]["name"].split("/")[-1]
                pr = ev.get("payload", {}).get("pull_request", {})
                title = pr.get("title", "").strip()
                if title:
                    terminal_lines.append(f"{rname}: {title}")
    except Exception:
        pass

    # Enrich terminal lines with active PRs so the monitor always shows rich OSS work
    for pr in active_prs:
        line = f"{pr['repo_name']}: {pr['title']}"
        if line not in terminal_lines:
            terminal_lines.append(line)
    for pr in merged_prs[:4]:
        line = f"{pr['repo_name']}: {pr['title']}"
        if line not in terminal_lines:
            terminal_lines.append(line)

    # Calculate streaks from contributionCalendar
    weeks = user["contributionsCollection"]["contributionCalendar"]["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    best_streak = 0
    run = 0
    for d in days:
        if d["contributionCount"] > 0:
            run += 1
            best_streak = max(best_streak, run)
        else:
            run = 0

    # Current streak (allow today to have 0 if yesterday had >0)
    current_streak = 0
    idx = len(days) - 1
    if idx >= 0 and days[idx]["contributionCount"] == 0:
        idx -= 1
    while idx >= 0 and days[idx]["contributionCount"] > 0:
        current_streak += 1
        idx -= 1

    repos_by_name = {
        r["nameWithOwner"].lower(): r
        for r in user["repositories"]["nodes"]
    }
    total_stars = sum(r["stargazerCount"] for r in user["repositories"]["nodes"])

    return {
        "user": user,
        "active_prs": active_prs,
        "merged_prs": merged_prs,
        "terminal_lines": terminal_lines[:7],
        "weeks": weeks,
        "total_contributions": user["contributionsCollection"]["contributionCalendar"]["totalContributions"],
        "total_commits": user["contributionsCollection"]["totalCommitContributions"]
        + user["contributionsCollection"]["restrictedContributionsCount"],
        "total_prs": user["contributionsCollection"]["totalPullRequestContributions"],
        "best_streak": best_streak,
        "current_streak": current_streak,
        "total_stars": total_stars,
        "public_repos": user["repositories"]["totalCount"],
        "followers": user["followers"]["totalCount"],
        "repos_by_name": repos_by_name,
    }


# ---------------------------------------------------------------------------
# SVG Renderers
# ---------------------------------------------------------------------------
def render_pixel_room(cfg: dict[str, Any], data: dict[str, Any], mode: str) -> str:
    """880x448 animated Pixel Studio developer room SVG."""
    is_dark = mode == "dark"
    # Room palette
    wall_a = "#1c2130" if is_dark else "#273147"
    wall_b = "#232a3b" if is_dark else "#2f3b54"
    sky_bg = "#0d1629" if is_dark else "#7cc4fa"
    sky_accent = "#162442" if is_dark else "#a8dcff"
    frame_border = "#262c36" if is_dark else "#d0d7de"

    # IST time for wall clock
    now_ist = dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30)))
    hr_angle = ((now_ist.hour % 12) + now_ist.minute / 60.0) * 30.0 - 90.0
    min_angle = now_ist.minute * 6.0 - 90.0
    cx_clk, cy_clk = 708, 92
    hx = cx_clk + 13 * math.cos(math.radians(hr_angle))
    hy = cy_clk + 13 * math.sin(math.radians(hr_angle))
    mx = cx_clk + 19 * math.cos(math.radians(min_angle))
    my = cy_clk + 19 * math.sin(math.radians(min_angle))

    # Striped wallpaper
    stripes = []
    for i in range(0, 880, 32):
        stripes.append(f'<rect x="{i}" y="0" width="16" height="360" fill="{wall_a}"/>')
        stripes.append(f'<rect x="{i+16}" y="0" width="16" height="360" fill="{wall_b}"/>')

    # Window sky details
    if is_dark:
        window_sky = """
        <rect x="84" y="88" width="144" height="128" fill="#0d1629"/>
        <rect x="84" y="176" width="144" height="40" fill="#13203b"/>
        <!-- Crescent moon -->
        <rect x="184" y="104" width="16" height="16" fill="#f2cc60"/>
        <rect x="192" y="104" width="12" height="12" fill="#0d1629"/>
        <!-- Twinkling stars -->
        <rect class="twinkle" x="104" y="108" width="4" height="4" fill="#f0f6fc"/>
        <rect class="twinkle2" x="136" y="120" width="4" height="4" fill="#f2cc60"/>
        <rect class="twinkle" x="116" y="144" width="4" height="4" fill="#a5d6ff"/>
        <rect class="twinkle2" x="172" y="136" width="4" height="4" fill="#f0f6fc"/>
        <rect class="twinkle" x="196" y="156" width="4" height="4" fill="#a5d6ff"/>
        """
    else:
        window_sky = f"""
        <rect x="84" y="88" width="144" height="128" fill="{sky_bg}"/>
        <rect x="84" y="176" width="144" height="40" fill="{sky_accent}"/>
        <!-- Sun -->
        <rect x="184" y="100" width="20" height="20" fill="#f2cc60"/>
        <!-- Pixel clouds -->
        <rect x="96" y="112" width="32" height="12" fill="#ffffff"/>
        <rect x="104" y="104" width="16" height="8" fill="#ffffff"/>
        <rect x="148" y="140" width="40" height="12" fill="#ffffff"/>
        <rect x="156" y="132" width="20" height="8" fill="#ffffff"/>
        """

    # Nameplate pixel text centered in plaque x=292..588, y=56..112
    nameplate = cfg.get("nameplate", "ARUNAV GHOSH")
    np_scale = 3.5
    np_w = pixel_text_width(nameplate, np_scale)
    if np_w > 268:
        np_scale = 3.0
        np_w = pixel_text_width(nameplate, np_scale)
    np_x = 440 - np_w / 2.0
    np_y = 84 - (7 * np_scale) / 2.0
    nameplate_rects = pixel_text(nameplate, np_x, np_y, np_scale, "#11151d")

    # Monitor terminal lines
    lines = data["terminal_lines"] or [
        "iceberg-python: feat(io): gcs.user-project",
        "sktime: [ENH] Vectorize Bartlett corrections",
        "dlt: fix(typing): __exit__ annotations",
        "multi-harness-transition: phase switcher",
    ]
    term_svg = []
    # Header prompt
    term_svg.append(
        '<text x="336" y="182" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" '
        'font-size="11" fill="#3fb950">$ git log --oneline -n 6</text>'
    )
    for idx, line in enumerate(lines[:6]):
        short = truncate(line, 33)
        color = "#7ee787" if idx % 2 == 0 else "#c9d1d9"
        term_svg.append(
            f'<text x="336" y="{200 + idx * 16}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" '
            f'font-size="10.5" fill="{color}">{esc(short)}</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="880" height="448" viewBox="0 0 880 448" role="img" aria-label="Pixel Studio Room for {esc(cfg['display_name'])}">
  <defs>
    <clipPath id="room-clip">
      <rect x="0.5" y="0.5" width="879" height="447" rx="12"/>
    </clipPath>
    <style>
      @keyframes steamRise {{
        0% {{ opacity: 0.1; transform: translateY(0px); }}
        50% {{ opacity: 0.75; transform: translateY(-6px); }}
        100% {{ opacity: 0; transform: translateY(-14px); }}
      }}
      @keyframes lampGlow {{
        0%, 100% {{ opacity: 0.22; }}
        50% {{ opacity: 0.34; }}
      }}
      @keyframes plantSway {{
        0%, 100% {{ transform: rotate(0deg); }}
        50% {{ transform: rotate(2.5deg); }}
      }}
      @keyframes catBreathe {{
        0%, 100% {{ transform: scaleY(1); }}
        50% {{ transform: scaleY(1.06); }}
      }}
      @keyframes zzzFloat {{
        0% {{ opacity: 0; transform: translate(0px, 0px); }}
        40% {{ opacity: 0.85; }}
        100% {{ opacity: 0; transform: translate(8px, -16px); }}
      }}
      @keyframes blinkCursor {{
        0%, 49% {{ opacity: 1; }}
        50%, 100% {{ opacity: 0; }}
      }}
      @keyframes twinkle {{
        0%, 100% {{ opacity: 0.9; }}
        50% {{ opacity: 0.25; }}
      }}
      .steam1 {{ animation: steamRise 2.6s ease-in-out infinite; }}
      .steam2 {{ animation: steamRise 2.6s ease-in-out 1.2s infinite; }}
      .glow {{ animation: lampGlow 3.2s ease-in-out infinite; }}
      .plant {{ transform-origin: 184px 312px; animation: plantSway 4.2s ease-in-out infinite; }}
      .cat {{ transform-origin: 732px 396px; animation: catBreathe 3.4s ease-in-out infinite; }}
      .zzz1 {{ animation: zzzFloat 3.4s ease-in-out infinite; }}
      .zzz2 {{ animation: zzzFloat 3.4s ease-in-out 1.5s infinite; }}
      .cursor {{ animation: blinkCursor 1.1s step-end infinite; }}
      .twinkle {{ animation: twinkle 2.8s ease-in-out infinite; }}
      .twinkle2 {{ animation: twinkle 3.6s ease-in-out 1.1s infinite; }}
    </style>
  </defs>
  <g clip-path="url(#room-clip)">
    <!-- Striped wallpaper -->
    <g shape-rendering="crispEdges">
      {"".join(stripes)}
      <!-- Baseboard -->
      <rect x="0" y="348" width="880" height="12" fill="#2b2118"/>
      <!-- Wooden floorboards -->
      <rect x="0" y="360" width="880" height="88" fill="#3a2c24"/>
      <rect x="0" y="384" width="880" height="4" fill="#2b2118"/>
      <rect x="0" y="412" width="880" height="4" fill="#2b2118"/>
      <rect x="180" y="360" width="4" height="24" fill="#2b2118"/>
      <rect x="520" y="360" width="4" height="24" fill="#2b2118"/>
      <rect x="340" y="388" width="4" height="24" fill="#2b2118"/>
      <rect x="680" y="388" width="4" height="24" fill="#2b2118"/>

      <!-- Window -->
      <rect x="76" y="80" width="160" height="144" fill="#30363d"/>
      {window_sky}
      <!-- Window crossbars -->
      <rect x="152" y="88" width="8" height="128" fill="#30363d"/>
      <rect x="84" y="148" width="144" height="8" fill="#30363d"/>
      <!-- Window sill -->
      <rect x="68" y="224" width="176" height="12" fill="#563a27"/>
      <rect x="68" y="236" width="176" height="4" fill="#33261f"/>

      <!-- Wall Nameplate -->
      <rect x="292" y="56" width="296" height="56" fill="#11151d"/>
      <rect x="296" y="60" width="288" height="48" fill="#f4e9d4"/>
      <rect x="300" y="64" width="280" height="40" fill="#efe2c8"/>
      {nameplate_rects}

      <!-- Wall Clock -->
      <circle cx="{cx_clk}" cy="{cy_clk}" r="30" fill="#11151d"/>
      <circle cx="{cx_clk}" cy="{cy_clk}" r="26" fill="#f4e9d4"/>
      <rect x="{cx_clk-2}" y="{cy_clk-22}" width="4" height="4" fill="#11151d"/>
      <rect x="{cx_clk-2}" y="{cy_clk+18}" width="4" height="4" fill="#11151d"/>
      <rect x="{cx_clk-22}" y="{cy_clk-2}" width="4" height="4" fill="#11151d"/>
      <rect x="{cx_clk+18}" y="{cy_clk-2}" width="4" height="4" fill="#11151d"/>
      <line x1="{cx_clk}" y1="{cy_clk}" x2="{hx:.1f}" y2="{hy:.1f}" stroke="#11151d" stroke-width="3.5" stroke-linecap="square"/>
      <line x1="{cx_clk}" y1="{cy_clk}" x2="{mx:.1f}" y2="{my:.1f}" stroke="#3fb950" stroke-width="2.5" stroke-linecap="square"/>
      <rect x="{cx_clk-2}" y="{cy_clk-2}" width="4" height="4" fill="#11151d"/>

      <!-- Bookshelf 1 (Coding language books) -->
      <rect x="644" y="196" width="172" height="10" fill="#563a27"/>
      <rect x="644" y="206" width="172" height="4" fill="#33261f"/>
      <!-- Python -->
      <rect x="656" y="152" width="22" height="44" fill="#3572A5"/>
      <rect x="660" y="160" width="14" height="4" fill="#f2cc60"/>
      <!-- TypeScript -->
      <rect x="682" y="158" width="20" height="38" fill="#3178c6"/>
      <rect x="686" y="166" width="12" height="4" fill="#f0f6fc"/>
      <!-- JavaScript -->
      <rect x="706" y="162" width="18" height="34" fill="#f1e05a"/>
      <rect x="710" y="170" width="10" height="4" fill="#11151d"/>
      <!-- Data / Green -->
      <rect x="728" y="154" width="22" height="42" fill="#2ea043"/>
      <rect x="732" y="162" width="14" height="4" fill="#dcfce7"/>
      <!-- SQL / Orange -->
      <rect x="754" y="164" width="16" height="32" fill="#e38c00"/>
      <!-- HTML / Red -->
      <rect x="774" y="160" width="14" height="36" fill="#e34c26"/>

      <!-- Bookshelf 2 (Golden Pixel Trophies) -->
      <rect x="644" y="276" width="172" height="10" fill="#563a27"/>
      <rect x="644" y="286" width="172" height="4" fill="#33261f"/>
      <!-- Trophy 1 -->
      <rect x="684" y="252" width="16" height="12" fill="#f2cc60"/>
      <rect x="688" y="264" width="8" height="6" fill="#e3b341"/>
      <rect x="684" y="270" width="16" height="6" fill="#9e6a03"/>
      <!-- Trophy 2 -->
      <rect x="718" y="248" width="18" height="16" fill="#f2cc60"/>
      <rect x="723" y="264" width="8" height="6" fill="#e3b341"/>
      <rect x="718" y="270" width="18" height="6" fill="#9e6a03"/>
      <!-- Trophy 3 -->
      <rect x="754" y="252" width="16" height="12" fill="#f2cc60"/>
      <rect x="758" y="264" width="8" height="6" fill="#e3b341"/>
      <rect x="754" y="270" width="16" height="6" fill="#9e6a03"/>

      <!-- Desk Lamp -->
      <polygon class="glow" points="256,220 320,220 344,320 228,320" fill="#f2cc60"/>
      <rect x="272" y="308" width="32" height="8" fill="#3b4252"/>
      <rect x="284" y="232" width="6" height="76" fill="#626875"/>
      <rect x="262" y="208" width="44" height="20" fill="#f2cc60"/>
      <rect x="262" y="204" width="44" height="6" fill="#e3b341"/>

      <!-- Retro Monitor / CRT -->
      <rect x="318" y="152" width="260" height="156" fill="#3b4252"/>
      <rect x="322" y="156" width="252" height="148" fill="#11151d"/>
      <rect x="326" y="160" width="244" height="140" fill="#0b1220"/>
      <!-- Monitor stand -->
      <rect x="434" y="308" width="28" height="12" fill="#30363d"/>
      <rect x="412" y="316" width="72" height="6" fill="#3b4252"/>
      <!-- Monitor power LED -->
      <rect x="560" y="302" width="6" height="4" fill="#3fb950"/>

      <!-- Wooden Desk -->
      <rect x="236" y="320" width="400" height="16" fill="#6b4a32"/>
      <rect x="236" y="336" width="400" height="6" fill="#563a27"/>
      <rect x="252" y="342" width="16" height="66" fill="#3a2c24"/>
      <rect x="604" y="342" width="16" height="66" fill="#3a2c24"/>
      <!-- Keyboard -->
      <rect x="394" y="314" width="108" height="6" fill="#30363d"/>
      <rect x="400" y="315" width="96" height="2" fill="#626875"/>

      <!-- Coffee Mug + Steam -->
      <rect x="556" y="298" width="20" height="22" fill="#f4e9d4"/>
      <rect x="576" y="304" width="6" height="10" fill="#d9d2c3"/>
      <rect x="560" y="300" width="12" height="4" fill="#563a27"/>
      <rect class="steam1" x="560" y="284" width="4" height="8" fill="#c9d1d9"/>
      <rect class="steam2" x="568" y="280" width="4" height="8" fill="#c9d1d9"/>

      <!-- Potted Plant (left) -->
      <rect x="164" y="340" width="40" height="44" fill="#9a5b3a"/>
      <rect x="158" y="332" width="52" height="10" fill="#7b492e"/>
      <g class="plant">
        <rect x="180" y="276" width="8" height="56" fill="#2ea043"/>
        <rect x="158" y="294" width="24" height="12" fill="#3fb950"/>
        <rect x="188" y="282" width="26" height="12" fill="#3fb950"/>
        <rect x="166" y="268" width="16" height="10" fill="#2ea043"/>
        <rect x="188" y="304" width="20" height="10" fill="#2ea043"/>
      </g>

      <!-- Sleeping Orange Cat (bottom-right) -->
      <g class="cat">
        <rect x="688" y="376" width="68" height="24" fill="#e8a65d"/>
        <rect x="744" y="366" width="24" height="22" fill="#e8a65d"/>
        <rect x="746" y="360" width="6" height="6" fill="#c47f3a"/>
        <rect x="760" y="360" width="6" height="6" fill="#c47f3a"/>
        <rect x="750" y="376" width="6" height="3" fill="#11151d"/>
        <rect x="760" y="376" width="6" height="3" fill="#11151d"/>
        <rect x="672" y="388" width="20" height="8" fill="#c47f3a"/>
      </g>
      <text class="zzz1" x="772" y="354" font-family="ui-monospace,monospace" font-size="13" font-weight="bold" fill="#9198a1">z</text>
      <text class="zzz2" x="784" y="342" font-family="ui-monospace,monospace" font-size="16" font-weight="bold" fill="#9198a1">Z</text>
    </g>

    <!-- Live CRT Terminal Output -->
    {"".join(term_svg)}
    <rect class="cursor" x="336" y="292" width="7" height="10" fill="#3fb950"/>

    <!-- Subtle footer tag -->
    <text x="860" y="436" text-anchor="end" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="10.5" fill="#9198a1" opacity="0.8">pixel studio · @{esc(cfg['username'])}</text>
  </g>
  <rect x="0.5" y="0.5" width="879" height="447" rx="12" fill="none" stroke="{frame_border}"/>
</svg>'''


def render_pixel_avatar(x: int, y: int) -> str:
    """Crisp 16x16 pixel-art developer portrait in a warm frame."""
    # Palette map for 16x16 developer portrait
    pal = {
        ".": "#1e293b",  # dark studio bg
        "b": "#172030",  # bg shadow
        "h": "#1c1917",  # dark hair
        "H": "#292524",  # hair highlight
        "s": "#e8b48a",  # skin
        "S": "#d49a6a",  # skin shadow
        "e": "#0f172a",  # eyes/glasses frame
        "g": "#38bdf8",  # glasses lens reflection
        "m": "#9a3412",  # smile
        "c": "#3fb950",  # green hoodie / accent
        "C": "#238636",  # hoodie shadow
        "t": "#0d1117",  # inner tee
    }
    grid = [
        "................",
        "....hhhhhhhh....",
        "...hHHhhhhhhH...",
        "...hhhhhhhhhh...",
        "...hhsssssshh...",
        "...hsssssssss...",
        "...hseeeseesh...",
        "...hsgsssgssh...",
        "...hssssssssS...",
        "...hhssmmssSh...",
        "....hssssssS....",
        "....CCssssCC....",
        "...CCCcttcCCC...",
        "..CCCCcttcCCCC..",
        "..CCCCccccCCCC..",
        "..bbbbbbbbbbbb..",
    ]
    px = 7
    parts = [
        f'<rect x="{x-6}" y="{y-6}" width="{16*px+12}" height="{16*px+12}" rx="8" fill="#f4e9d4"/>',
        f'<rect x="{x-2}" y="{y-2}" width="{16*px+4}" height="{16*px+4}" rx="4" fill="#11151d"/>',
    ]
    for r, row in enumerate(grid):
        for c, ch in enumerate(row):
            parts.append(
                f'<rect x="{x + c*px}" y="{y + r*px}" width="{px}" height="{px}" fill="{pal[ch]}"/>'
            )
    return f'<g shape-rendering="crispEdges">{"".join(parts)}</g>'


def render_about_card(cfg: dict[str, Any], data: dict[str, Any], mode: str) -> str:
    """880x252 Pixel Studio > ABOUT card."""
    t = THEMES[mode]
    hdr = pixel_text("> ABOUT", 32, 26, 2.2, t["accent_green"])

    # Tech stack pills
    pills = []
    px = 32
    py = 196
    for skill in cfg.get("skills", [])[:8]:
        w = len(skill) * 7.6 + 22
        if px + w > 690:
            break
        pills.append(
            f'<rect x="{px:.1f}" y="{py}" width="{w:.1f}" height="26" rx="6" '
            f'fill="{t["pill_bg"]}" stroke="{t["pill_border"]}"/>'
            f'<text x="{px + w/2:.1f}" y="{py + 17}" text-anchor="middle" '
            f'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" '
            f'font-size="11.5" font-weight="600" fill="{t["text_primary"]}">{esc(skill)}</text>'
        )
        px += w + 8

    active_cnt = len(data["active_prs"])
    merged_cnt = len(data["merged_prs"])
    active_lbl = "active OSS PR" if active_cnt == 1 else "active OSS PRs"
    merged_lbl = "merged PR" if merged_cnt == 1 else "merged PRs"
    meta = (
        f"{cfg.get('location', 'India')} · IIT Madras · "
        f"{data['public_repos']} repositories · "
        f"{active_cnt} {active_lbl} · "
        f"{merged_cnt} {merged_lbl}"
    )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="880" height="252" viewBox="0 0 880 252" role="img" aria-label="About {esc(cfg['display_name'])}">
  <rect x="0.5" y="0.5" width="879" height="251" rx="12" fill="{t['card_bg']}" stroke="{t['card_border']}"/>
  <g shape-rendering="crispEdges">{hdr}</g>

  <text x="32" y="78" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif" font-size="26" font-weight="700" fill="{t['text_primary']}">{esc(cfg['display_name'])}</text>
  <text x="232" y="77" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="14" fill="{t['accent_green']}">@{esc(cfg['username'])}</text>

  <text x="32" y="106" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif" font-size="14.5" font-weight="600" fill="{t['text_primary']}">{esc(cfg['headline'])}</text>
  <text x="32" y="130" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="12.5" fill="{t['accent_blue']}">{esc(cfg['tagline'])}</text>
  <text x="32" y="156" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif" font-size="13.5" fill="{t['text_secondary']}">{esc(truncate(cfg['bio'], 92))}</text>
  <text x="32" y="180" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="11.5" fill="{t['text_muted']}">{esc(meta)}</text>

  {"".join(pills)}
  {render_pixel_avatar(724, 68)}
</svg>'''


def render_stats_hud(data: dict[str, Any], mode: str) -> str:
    """880x96 Pixel Studio 4-column KPI HUD."""
    t = THEMES[mode]
    metrics = [
        (fmt_compact(data["total_commits"]), "COMMITS (1Y)"),
        (str(len(data["active_prs"])), "ACTIVE PRS"),
        (str(len(data["merged_prs"])), "MERGED PRS"),
        (f"{data['best_streak']}D", "BEST STREAK"),
    ]
    blocks = []
    col_w = 880 / 4.0
    for i, (val, label) in enumerate(metrics):
        cx = i * col_w + 36
        if i > 0:
            blocks.append(
                f'<line x1="{i*col_w:.1f}" y1="20" x2="{i*col_w:.1f}" y2="76" stroke="{t["card_border"]}" stroke-dasharray="3 3"/>'
            )
        blocks.append(f'<g shape-rendering="crispEdges">{pixel_text(val, cx, 22, 3.4, t["text_primary"])}</g>')
        blocks.append(
            f'<text x="{cx:.1f}" y="72" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" '
            f'font-size="11.5" font-weight="600" letter-spacing="1.2" fill="{t["text_secondary"]}">{esc(label)}</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="880" height="96" viewBox="0 0 880 96" role="img" aria-label="GitHub Stats HUD">
  <rect x="0.5" y="0.5" width="879" height="95" rx="12" fill="{t['card_bg']}" stroke="{t['card_border']}"/>
  {"".join(blocks)}
</svg>'''


def render_section_header(title: str, mode: str) -> str:
    """880x44 Pixel Studio terminal section divider (> TITLE ------)."""
    t = THEMES[mode]
    text = f"> {title}"
    scale = 2.4
    tw = pixel_text_width(text, scale)
    rule_x = 16 + tw + 16
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="880" height="44" viewBox="0 0 880 44" role="img" aria-label="{esc(title)}">
  <g shape-rendering="crispEdges">{pixel_text(text, 16, 13, scale, t['accent_green'])}</g>
  <line x1="{rule_x:.1f}" y1="22" x2="868" y2="22" stroke="{t['divider_rule']}" stroke-width="1.5" stroke-dasharray="5 5"/>
</svg>'''


def render_pr_card(
    prs: list[dict[str, Any]],
    kind: str,
    mode: str,
    max_rows: int = 8,
) -> str:
    """Dynamic-height Pixel Studio card for Active PRs or Merged PRs."""
    t = THEMES[mode]
    is_active = kind == "active"
    accent = t["accent_green"] if is_active else t["accent_purple"]
    badge_bg = t["accent_green_bg"] if is_active else t["accent_purple_bg"]
    badge_border = t["accent_green_border"] if is_active else t["accent_purple_border"]
    header_label = "ACTIVE PRS" if is_active else "MERGED PRS"
    status_text = "OPEN" if is_active else "MERGED"

    shown = prs[:max_rows]
    row_h = 44
    header_h = 56
    footer_h = 22
    total_h = header_h + max(1, len(shown)) * row_h + footer_h

    hdr_px = pixel_text(f"> {header_label}", 28, 20, 2.0, accent)

    rows_svg: list[str] = []
    if not shown:
        rows_svg.append(
            f'<text x="28" y="{header_h + 26}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" '
            f'font-size="13" fill="{t["text_secondary"]}">No pull requests to display yet — check back soon!</text>'
        )
    else:
        for idx, pr in enumerate(shown):
            ry = header_h + idx * row_h
            # Alternating subtle row container
            rows_svg.append(
                f'<rect x="20" y="{ry}" width="840" height="36" rx="8" fill="{t["row_bg"]}" stroke="{t["card_border"]}" stroke-opacity="0.7"/>'
            )
            # Pixel status icon
            rows_svg.append(
                f'<rect x="34" y="{ry+13}" width="10" height="10" rx="2" fill="{accent}"/>'
            )
            # Repo pill
            repo_label = truncate(pr["repo"], 28)
            repo_w = min(215, max(120, len(repo_label) * 7.2 + 18))
            rows_svg.append(
                f'<rect x="54" y="{ry+7}" width="{repo_w:.1f}" height="22" rx="5" fill="{t["pill_bg"]}" stroke="{t["pill_border"]}"/>'
                f'<text x="{54 + repo_w/2:.1f}" y="{ry+21.5}" text-anchor="middle" '
                f'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="11" font-weight="600" '
                f'fill="{t["accent_blue"]}">{esc(repo_label)}</text>'
            )
            # PR number + title
            tx = 54 + repo_w + 12
            avail_chars = max(24, int((748 - tx) / 7.2))
            pr_num = f"#{pr['number']}"
            title_short = truncate(pr["title"], avail_chars)
            rows_svg.append(
                f'<text x="{tx:.1f}" y="{ry+22}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" '
                f'font-size="11.5" font-weight="700" fill="{accent}">{esc(pr_num)}</text>'
            )
            num_w = len(pr_num) * 7.5 + 8
            rows_svg.append(
                f'<text x="{tx + num_w:.1f}" y="{ry+22}" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif" '
                f'font-size="12.5" fill="{t["text_primary"]}">{esc(title_short)}</text>'
            )
            # Date on right
            d_str = fmt_date(pr["updated_at"] if is_active else pr["closed_at"])
            rows_svg.append(
                f'<text x="846" y="{ry+22}" text-anchor="end" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" '
                f'font-size="11" fill="{t["text_muted"]}">{esc(d_str)}</text>'
            )

    count_badge = f"{len(prs)} {status_text}"
    badge_w = len(count_badge) * 7.6 + 20

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="880" height="{total_h}" viewBox="0 0 880 {total_h}" role="img" aria-label="{esc(header_label)}">
  <rect x="0.5" y="0.5" width="879" height="{total_h - 1}" rx="12" fill="{t['card_bg']}" stroke="{t['card_border']}"/>
  <g shape-rendering="crispEdges">{hdr_px}</g>
  <rect x="{856 - badge_w:.1f}" y="15" width="{badge_w:.1f}" height="24" rx="12" fill="{badge_bg}" stroke="{badge_border}"/>
  <text x="{856 - badge_w/2:.1f}" y="31" text-anchor="middle" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="11" font-weight="700" fill="{accent}">{esc(count_badge)}</text>
  {"".join(rows_svg)}
</svg>'''


def render_project_card(proj: dict[str, Any], repo_meta: dict[str, Any] | None, mode: str) -> str:
    """430x168 Pixel Studio project card with Space-Invader-style pixel sprite."""
    t = THEMES[mode]
    repo_full = proj["repo"]
    repo_name = repo_full.split("/")[-1]
    desc = proj.get("description") or (repo_meta.get("description") if repo_meta else "") or "Open-source project."
    stars = repo_meta.get("stargazerCount", 0) if repo_meta else 0
    lang = (
        (repo_meta.get("primaryLanguage") or {}).get("name")
        if repo_meta and repo_meta.get("primaryLanguage")
        else proj.get("language", "Python")
    )
    lang_color, lang_code = LANG_COLORS.get(lang, ("#3fb950", lang[:2].upper()))

    # Wrap description into 2 lines
    words = desc.split()
    line1, line2 = "", ""
    for w in words:
        if len(line1) + len(w) + 1 <= 46:
            line1 = (line1 + " " + w).strip()
        elif len(line2) + len(w) + 1 <= 44:
            line2 = (line2 + " " + w).strip()
        else:
            if not line2.endswith("…"):
                line2 = line2.rstrip(".") + "…"
            break

    # Pixel sprite 8x8 inside 48x48 rounded box at (24, 24)
    sprite_grid = SPRITES.get(proj.get("sprite", "invader"), SPRITES["invader"])
    sprite_rects = [
        f'<rect x="24" y="24" width="48" height="48" rx="10" fill="{t["sprite_bg"]}"/>'
    ]
    for r, row in enumerate(sprite_grid):
        for c, bit in enumerate(row):
            if bit == "1":
                col = t["sprite_hi"] if r < 3 else t["sprite_fg"]
                sprite_rects.append(
                    f'<rect x="{32 + c*4}" y="{32 + r*4}" width="4" height="4" fill="{col}"/>'
                )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="430" height="168" viewBox="0 0 430 168" role="img" aria-label="{esc(repo_name)}">
  <rect x="0.5" y="0.5" width="429" height="167" rx="12" fill="{t['card_bg']}" stroke="{t['card_border']}"/>
  <g shape-rendering="crispEdges">{"".join(sprite_rects)}</g>

  <text x="86" y="46" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif" font-size="17" font-weight="700" fill="{t['text_primary']}">{esc(truncate(repo_name, 28))}</text>
  <text x="86" y="66" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="11.5" fill="{t['text_muted']}">{esc(repo_full)}</text>

  <text x="24" y="98" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif" font-size="13" fill="{t['text_secondary']}">{esc(line1)}</text>
  <text x="24" y="117" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif" font-size="13" fill="{t['text_secondary']}">{esc(line2)}</text>

  <!-- Star count -->
  <text x="24" y="148" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="12.5" font-weight="700" fill="{t['accent_green']}">★ {fmt_compact(stars)}</text>

  <!-- Language badge -->
  <rect x="300" y="131" width="106" height="24" rx="6" fill="{t['pill_bg']}" stroke="{t['pill_border']}"/>
  <rect x="308" y="137" width="18" height="12" rx="3" fill="{lang_color}"/>
  <text x="317" y="146" text-anchor="middle" font-family="ui-monospace,monospace" font-size="8.5" font-weight="700" fill="#ffffff">{esc(lang_code)}</text>
  <text x="333" y="147" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="11.5" font-weight="600" fill="{t['text_primary']}">{esc(truncate(lang, 10))}</text>
</svg>'''


def render_activity_card(data: dict[str, Any], mode: str) -> str:
    """880x264 Pixel Studio > ACTIVITY card (26-week heatmap + streak stats)."""
    t = THEMES[mode]
    hdr = pixel_text("> ACTIVITY", 28, 22, 2.2, t["accent_green"])

    # Last 26 weeks
    weeks = data["weeks"][-26:]
    max_c = max(
        (d["contributionCount"] for w in weeks for d in w["contributionDays"]),
        default=1,
    )
    cells = []
    start_x, start_y = 28, 66
    cell_size, gap = 18, 4
    for wi, w in enumerate(weeks):
        for di, d in enumerate(w["contributionDays"]):
            cnt = d["contributionCount"]
            if cnt == 0:
                lvl = 0
            elif cnt <= max(1, max_c * 0.25):
                lvl = 1
            elif cnt <= max(2, max_c * 0.5):
                lvl = 2
            elif cnt <= max(3, max_c * 0.75):
                lvl = 3
            else:
                lvl = 4
            cx = start_x + wi * (cell_size + gap)
            cy = start_y + di * (cell_size + gap)
            cells.append(
                f'<rect x="{cx}" y="{cy}" width="{cell_size}" height="{cell_size}" rx="4" fill="{t["heatmap"][lvl]}"/>'
            )

    # Legend
    legend_x = 28
    legend_y = 232
    legend = [
        f'<text x="{legend_x}" y="{legend_y + 10}" font-family="ui-monospace,monospace" font-size="10.5" fill="{t["text_muted"]}">Less</text>'
    ]
    for i, col in enumerate(t["heatmap"]):
        legend.append(
            f'<rect x="{legend_x + 34 + i*16}" y="{legend_y}" width="12" height="12" rx="3" fill="{col}"/>'
        )
    legend.append(
        f'<text x="{legend_x + 34 + 5*16 + 4}" y="{legend_y + 10}" font-family="ui-monospace,monospace" font-size="10.5" fill="{t["text_muted"]}">More</text>'
    )

    # Right-hand stacked metrics
    rx = 640
    stats = [
        ("CURRENT STREAK", f"{data['current_streak']} DAYS", t["accent_green"]),
        ("BEST STREAK", f"{data['best_streak']} DAYS", t["text_primary"]),
        ("THIS YEAR", f"{data['total_contributions']:,}", t["text_primary"]),
    ]
    stat_svg = [
        f'<line x1="616" y1="56" x2="616" y2="236" stroke="{t["card_border"]}" stroke-dasharray="4 4"/>'
    ]
    for idx, (lbl, val, col) in enumerate(stats):
        sy = 64 + idx * 62
        stat_svg.append(
            f'<text x="{rx}" y="{sy}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" '
            f'font-size="11" font-weight="600" letter-spacing="1" fill="{t["text_secondary"]}">{esc(lbl)}</text>'
        )
        stat_svg.append(
            f'<g shape-rendering="crispEdges">{pixel_text(val, rx, sy + 10, 2.8, col)}</g>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="880" height="264" viewBox="0 0 880 264" role="img" aria-label="Contribution Activity">
  <rect x="0.5" y="0.5" width="879" height="263" rx="12" fill="{t['card_bg']}" stroke="{t['card_border']}"/>
  <g shape-rendering="crispEdges">{hdr}</g>
  <text x="852" y="36" text-anchor="end" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="11" fill="{t['text_muted']}">LAST 26 WEEKS</text>
  {"".join(cells)}
  {"".join(legend)}
  {"".join(stat_svg)}
</svg>'''


# ---------------------------------------------------------------------------
# README Generator
# ---------------------------------------------------------------------------
def picture_tag(username: str, name: str, alt: str, width: str = "100%") -> str:
    base = f"https://raw.githubusercontent.com/{username}/{username}/main/assets"
    return (
        f'<picture>\n'
        f'  <source media="(prefers-color-scheme: light)" srcset="{base}/{name}-light.svg">\n'
        f'  <source media="(prefers-color-scheme: dark)" srcset="{base}/{name}-dark.svg">\n'
        f'  <img alt="{esc(alt)}" src="{base}/{name}-dark.svg" width="{width}">\n'
        f'</picture>'
    )


def render_pr_markdown_table(prs: list[dict[str, Any]], kind: str, max_items: int) -> str:
    if not prs:
        return "_No pull requests in this section yet — updates automatically every 6 hours._"
    is_active = kind == "active"
    badge = "🟢 Open" if is_active else "🟣 Merged"
    date_col = "Updated" if is_active else "Merged"
    lines = [
        f"| Repository | Pull Request | Status | {date_col} |",
        "| :--- | :--- | :---: | :---: |",
    ]
    for pr in prs[:max_items]:
        repo_link = f"[`{pr['repo']}`](https://github.com/{pr['repo']})"
        title_clean = truncate(pr["title"].replace("|", "\\|"), 72)
        pr_link = f"[**#{pr['number']}** {title_clean}]({pr['url']})"
        d_str = fmt_date(pr["updated_at"] if is_active else pr["closed_at"])
        lines.append(f"| {repo_link} | {pr_link} | {badge} | `{d_str}` |")
    return "\n".join(lines)


def build_readme(cfg: dict[str, Any], data: dict[str, Any]) -> str:
    u = cfg["username"]
    links_md = " · ".join(
        f'<a href="{esc(lnk["url"])}">{esc(lnk["label"])}</a>'
        for lnk in cfg.get("links", [])
    )
    now_utc = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    # 2x2 clickable project grid
    proj_cards = []
    for idx, proj in enumerate(cfg.get("featured_projects", [])[:4], start=1):
        url = f"https://github.com/{proj['repo']}"
        pic = picture_tag(u, f"project-{idx}", proj["repo"], width="49%")
        proj_cards.append(f'<a href="{url}">\n{pic}\n</a>')

    projects_grid = (
        f'<p align="center">\n{proj_cards[0]}\n{proj_cards[1]}\n</p>\n'
        f'<p align="center">\n{proj_cards[2]}\n{proj_cards[3]}\n</p>'
        if len(proj_cards) >= 4
        else "\n".join(proj_cards)
    )

    active_table = render_pr_markdown_table(
        data["active_prs"],
        "active",
        cfg["pr_filter"].get("max_active_in_table", 15),
    )
    merged_table = render_pr_markdown_table(
        data["merged_prs"],
        "merged",
        cfg["pr_filter"].get("max_merged_in_table", 20),
    )

    return f"""<!-- Auto-generated by scripts/generate_profile.py (Pixel Studio Theme) -->
<p align="center">
{picture_tag(u, "pixel-room", f"{cfg['display_name']}'s Pixel Studio Room")}
</p>

<p align="center">
  <sub>Monitor shows live recent commits &amp; PRs · Wall clock shows IST · Auto-refreshed via GitHub Actions</sub><br/>
  <sub>{links_md}</sub>
</p>

<p align="center">
{picture_tag(u, "about", f"About {cfg['display_name']}")}
</p>

<p align="center">
{picture_tag(u, "stats-hud", "GitHub Stats HUD")}
</p>

<p align="center">
{picture_tag(u, "header-oss", "Open Source Contributions")}
</p>

<p align="center">
{picture_tag(u, "active-prs", "Active Pull Requests")}
</p>

<details open>
  <summary><b>🔗 Browse Active Pull Requests ({len(data['active_prs'])})</b></summary>
  <br/>

{active_table}

</details>

<br/>

<p align="center">
{picture_tag(u, "merged-prs", "Merged Pull Requests")}
</p>

<details open>
  <summary><b>🔗 Browse Merged Pull Requests ({len(data['merged_prs'])})</b></summary>
  <br/>

{merged_table}

</details>

<br/>

<p align="center">
{picture_tag(u, "header-projects", "Featured Projects")}
</p>

{projects_grid}

<p align="center">
{picture_tag(u, "activity", "Contribution Activity")}
</p>

<p align="center">
  <sub>Pixel Studio Theme · Auto-updated on <code>{now_utc}</code></sub>
</p>
"""


def main() -> int:
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if not token:
        print("ERROR: GITHUB_TOKEN environment variable is required.", file=sys.stderr)
        return 1

    username = cfg["username"]
    exclude_own = bool(cfg.get("pr_filter", {}).get("exclude_own_repos", True))

    print(f"Fetching GitHub profile & PR data for @{username}...")
    data = fetch_github_data(username, token, exclude_own)
    print(
        f"Fetched: {data['total_commits']} commits (1y), "
        f"{len(data['active_prs'])} active PRs, "
        f"{len(data['merged_prs'])} merged PRs, "
        f"{data['best_streak']}d best streak."
    )

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    for mode in ("dark", "light"):
        (ASSETS_DIR / f"pixel-room-{mode}.svg").write_text(
            render_pixel_room(cfg, data, mode), encoding="utf-8"
        )
        (ASSETS_DIR / f"about-{mode}.svg").write_text(
            render_about_card(cfg, data, mode), encoding="utf-8"
        )
        (ASSETS_DIR / f"stats-hud-{mode}.svg").write_text(
            render_stats_hud(data, mode), encoding="utf-8"
        )
        (ASSETS_DIR / f"header-oss-{mode}.svg").write_text(
            render_section_header("OPEN SOURCE CONTRIBUTIONS", mode), encoding="utf-8"
        )
        (ASSETS_DIR / f"active-prs-{mode}.svg").write_text(
            render_pr_card(
                data["active_prs"],
                "active",
                mode,
                max_rows=cfg["pr_filter"].get("max_active_in_svg", 8),
            ),
            encoding="utf-8",
        )
        (ASSETS_DIR / f"merged-prs-{mode}.svg").write_text(
            render_pr_card(
                data["merged_prs"],
                "merged",
                mode,
                max_rows=cfg["pr_filter"].get("max_merged_in_svg", 8),
            ),
            encoding="utf-8",
        )
        (ASSETS_DIR / f"header-projects-{mode}.svg").write_text(
            render_section_header("FEATURED PROJECTS", mode), encoding="utf-8"
        )
        for idx, proj in enumerate(cfg.get("featured_projects", [])[:4], start=1):
            meta = data["repos_by_name"].get(proj["repo"].lower())
            (ASSETS_DIR / f"project-{idx}-{mode}.svg").write_text(
                render_project_card(proj, meta, mode), encoding="utf-8"
            )
        (ASSETS_DIR / f"activity-{mode}.svg").write_text(
            render_activity_card(data, mode), encoding="utf-8"
        )

    README_PATH.write_text(build_readme(cfg, data), encoding="utf-8")
    print(f"Generated {len(list(ASSETS_DIR.glob('*.svg')))} SVGs and updated README.md.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
