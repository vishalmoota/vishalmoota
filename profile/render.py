#!/usr/bin/env python3
"""Generate accessible, animated SVG cards for the GitHub profile README."""

import html
import base64
import re
import sys
import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / "profile" / "config.json").read_text(encoding="utf-8"))
OUT = ROOT / "profile-assets"
OUT.mkdir(exist_ok=True)

BG = CFG["background"]
PANEL = CFG["panel"]
ACCENT = CFG["accent"]
TEXT = CFG["text"]
MUTED = CFG["muted"]
USER = CFG["username"]
PALETTE = ("#252D42", "#58683B", "#819E42", "#B4D45A", "#F3C34E")

QUERY = """
query($login:String!,$from:DateTime!,$to:DateTime!,$after:String){
 user(login:$login){
  followers(first:1){totalCount}
  repositories(ownerAffiliations:OWNER,first:100,privacy:PUBLIC,orderBy:{field:UPDATED_AT,direction:DESC},after:$after){
   totalCount pageInfo{hasNextPage endCursor}
   nodes{
    stargazerCount
    languages(first:100,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}
   }
  }
  contributionsCollection(from:$from,to:$to){
   totalCommitContributions totalPullRequestContributions totalIssueContributions
   contributionCalendar{totalContributions weeks{contributionDays{date contributionCount contributionLevel}}}
  }
 }
}
"""


def esc(value):
    return html.escape(str(value), quote=True)


def svg_open(width, height, title, description):
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
        f"<title id=\"title\">{esc(title)}</title>",
        f"<desc id=\"desc\">{esc(description)}</desc>",
        "<defs>",
        f'<linearGradient id="accent-gradient" x1="0" x2="1" y1="0" y2="1"><stop stop-color="{ACCENT}"/><stop offset="1" stop-color="#F29B38"/></linearGradient>',
        f'<radialGradient id="hero-glow"><stop stop-color="{ACCENT}" stop-opacity=".2"/><stop offset="1" stop-color="{BG}" stop-opacity="0"/></radialGradient>',
        '<clipPath id="avatar-clip"><circle cx="1035" cy="155" r="60"/></clipPath>',
        "<style>",
        f".label{{font:600 11px Arial,sans-serif;fill:{MUTED};letter-spacing:1.35px}}",
        f".small{{font:12px Arial,sans-serif;fill:{MUTED}}}",
        f".body{{font:13px Arial,sans-serif;fill:{MUTED}}}",
        f".value{{font:700 29px Arial,sans-serif;fill:{TEXT}}}",
        f".title{{font:700 21px Arial,sans-serif;fill:{TEXT}}}",
        ".float{transform-box:fill-box;transform-origin:center;animation:float 5s ease-in-out infinite}",
        ".pulse{animation:pulse 3.2s ease-in-out infinite}",
        "@keyframes float{0%,100%{transform:translateY(0)}50%{transform:translateY(-5px)}}",
        "@keyframes pulse{0%,100%{opacity:.55}50%{opacity:1}}",
        "</style>",
        "</defs>",
        f'<rect x="1" y="1" width="{width-2}" height="{height-2}" rx="22" fill="{BG}" stroke="#3A435A"/>',
    ]


def svg_end(lines):
    lines.append("</svg>")
    return "\n".join(lines)


def write_svg(name, lines):
    (OUT / name).write_text(svg_end(lines), encoding="utf-8")


def wrap_text(text, limit):
    lines = []
    current = ""
    for word in str(text).split():
        candidate = f"{current} {word}".strip()
        if len(candidate) > limit and current:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines


def request_github(token, variables):
    body = json.dumps({"query": QUERY, "variables": variables}).encode("utf-8")
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "vishalmoota-profile-readme",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")[:400]
        raise RuntimeError(f"GitHub GraphQL API returned HTTP {error.code}: {detail}") from error
    if data.get("errors"):
        messages = "; ".join(item.get("message", "Unknown GraphQL error") for item in data["errors"])
        raise RuntimeError(f"GitHub GraphQL query failed: {messages}")
    user = data.get("data", {}).get("user")
    if user is None:
        raise RuntimeError(f"GitHub user was not found: {USER}")
    return user


def api_data():
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        raise RuntimeError(
            "Set GH_TOKEN or GITHUB_TOKEN before generating live statistics. "
            "GitHub Actions provides GITHUB_TOKEN automatically."
        )

    now = datetime.now(timezone.utc)
    variables = {
        "login": USER,
        "from": (now - timedelta(days=365)).isoformat().replace("+00:00", "Z"),
        "to": now.isoformat().replace("+00:00", "Z"),
        "after": None,
    }
    user = request_github(token, variables)
    repositories = user["repositories"]
    nodes = list(repositories["nodes"])
    while repositories["pageInfo"]["hasNextPage"]:
        variables["after"] = repositories["pageInfo"]["endCursor"]
        next_user = request_github(token, variables)
        repositories = next_user["repositories"]
        nodes.extend(repositories["nodes"])

    user["repositories"]["nodes"] = nodes
    return user


def avatar_data():
    """Embed the actual avatar on Actions; preserve the last good image on failure."""
    existing = OUT / "hero.svg"
    if os.environ.get("PROFILE_REFRESH_AVATAR") == "1":
        try:
            request = urllib.request.Request(f"https://github.com/{USER}.png?size=256", headers={"User-Agent": "profile-render"})
            with urllib.request.urlopen(request, timeout=20) as response:
                data = response.read(2_000_001)
            if len(data) > 2_000_000:
                raise ValueError("avatar too large")
            mime = "image/png" if data.startswith(b"\x89PNG\r\n\x1a\n") else "image/jpeg" if data.startswith(b"\xff\xd8\xff") else None
            if not mime:
                raise ValueError("unexpected avatar format")
            return f"data:{mime};base64,{base64.b64encode(data).decode('ascii')}"
        except (OSError, ValueError) as error:
            print(f"Warning: could not refresh avatar: {error}", file=sys.stderr)
    if existing.exists():
        match = re.search(r'data:image/(?:png|jpeg);base64,[A-Za-z0-9+/=]+', existing.read_text(encoding="utf-8"))
        if match:
            return match.group(0)
    return f"https://github.com/{USER}.png"


def write_hero():
    import design
    lines = svg_open(
        1200,
        315,
        f'{CFG["display_name"]} — {CFG["headline"]}',
        "A charcoal-themed animated introduction to Vishal Moota, a computer engineering student and full-stack developer.",
    )
    lines.extend(
        [
            '<circle cx="1025" cy="155" r="172" fill="url(#hero-glow)"/>',
            f'<circle cx="1035" cy="155" r="115" fill="none" stroke="{ACCENT}" stroke-opacity=".38" stroke-dasharray="3 11"><animateTransform attributeName="transform" type="rotate" from="0 1035 155" to="360 1035 155" dur="34s" repeatCount="indefinite"/></circle>',
            '<circle cx="1035" cy="155" r="87" fill="none" stroke="url(#accent-gradient)" stroke-width="1.5" stroke-dasharray="140 405" class="pulse"><animateTransform attributeName="transform" type="rotate" from="0 1035 155" to="360 1035 155" dur="11s" repeatCount="indefinite"/></circle>',
            f'<circle cx="1035" cy="155" r="70" fill="{PANEL}" stroke="#3A435A"/>',
            f'<image href="{avatar_data()}" x="975" y="95" width="120" height="120" preserveAspectRatio="xMidYMid slice" clip-path="url(#avatar-clip)"/>',
            '<path d="M975 115 H1095 M975 135 H1095 M975 155 H1095 M975 175 H1095 M975 195 H1095 M995 95 V215 M1015 95 V215 M1035 95 V215 M1055 95 V215 M1075 95 V215" clip-path="url(#avatar-clip)" stroke="#101322" stroke-opacity=".23" stroke-width="1"/>',
            '<circle cx="1035" cy="155" r="62" fill="none" stroke="#F3C34E" stroke-width="2"/>',
            design.logo('react', 902, 85, 26), design.logo('python', 1126, 185, 26), design.logo('javascript', 1068, 35, 26),
            f'<text x="58" y="57" class="label" fill="{ACCENT}">HELLO, WORLD — I AM</text>',
            f'<text x="55" y="119" font-family="Arial,sans-serif" font-size="48" font-weight="700" fill="{TEXT}">{esc(CFG["display_name"])}</text>',
            f'<text x="58" y="158" font-family="Arial,sans-serif" font-size="19" font-weight="600" fill="{ACCENT}">{esc(CFG["headline"])}</text>',
        ]
    )
    roles = CFG["rotating_titles"]
    for index, role in enumerate(roles):
        opacity = "1" if index == 0 else "0"
        lines.append(
            f'<text x="58" y="193" class="body" opacity="{opacity}">{esc(role)}'
            f'<animate attributeName="opacity" values="1;1;0;0;1" keyTimes="0;.28;.33;.96;1" dur="{len(roles) * 3}s" begin="{index * 3}s" repeatCount="indefinite"/>'
            "</text>"
        )
    lines.extend(
        [
            '<circle cx="62" cy="235" r="5" fill="#79C99E" class="pulse"/>',
            f'<text x="78" y="239" class="small">{esc(CFG["subtitle"])}</text>',
            f'<text x="58" y="278" class="label">COMPUTER ENGINEERING · {esc(CFG["academic_period"])}</text>',
        ]
    )
    write_svg("hero.svg", lines)


def write_education():
    lines = svg_open(
        1200,
        175,
        "Education",
        "Bachelor of Engineering in Computer Engineering at Watumull Institute of Engineering and Technology, 2023 to 2027.",
    )
    lines.extend(
        [
            f'<circle cx="92" cy="87" r="36" fill="{PANEL}" stroke="url(#accent-gradient)" stroke-width="2"/>',
            f'<text x="92" y="92" text-anchor="middle" font-family="Arial,sans-serif" font-size="16" font-weight="700" fill="{ACCENT}">BE</text>',
            f'<text x="156" y="70" class="label">EDUCATION</text>',
            f'<text x="156" y="101" class="title">{esc(CFG["degree"])}</text>',
            f'<text x="156" y="127" class="body">{esc(CFG["college"])}</text>',
            f'<text x="156" y="149" class="small">{esc(CFG["academic_period"])}</text>',
        ]
    )
    cgpa = str(CFG.get("cgpa", "")).strip()
    if cgpa:
        lines.extend(
            [
                f'<text x="915" y="74" class="label">CGPA</text>',
                f'<text x="915" y="116" class="value">{esc(cgpa)}</text>',
            ]
        )
    write_svg("education.svg", lines)


def write_stats(user):
    collection = user["contributionsCollection"]
    repositories = user["repositories"]
    repo_nodes = repositories["nodes"]
    total_stars = sum(repo["stargazerCount"] for repo in repo_nodes)
    total_contributions = collection["contributionCalendar"]["totalContributions"]
    metrics = [
        ("PUBLIC REPOSITORIES", repositories["totalCount"], "current public total"),
        ("STARS EARNED", total_stars, "across public repositories"),
        ("FOLLOWERS", user["followers"]["totalCount"], "current public profile"),
        ("COMMITS", collection["totalCommitContributions"], "last 12 months"),
        ("PULL REQUESTS", collection["totalPullRequestContributions"], "last 12 months"),
        ("ISSUES", collection["totalIssueContributions"], "last 12 months"),
    ]
    lines = svg_open(
        1200,
        300,
        "GitHub profile statistics",
        "Live public repository, follower, commit, pull request and issue counts from GitHub.",
    )
    lines.append(f'<text x="30" y="39" class="label">GITHUB PROFILE SNAPSHOT · {datetime.now(timezone.utc).strftime("%d %b %Y").upper()} UTC</text>')
    positions = [(30, 58), (424, 58), (818, 58), (30, 158), (424, 158), (818, 158)]
    for (label, value, note), (x, y) in zip(metrics, positions):
        lines.extend(
            [
                f'<rect x="{x}" y="{y}" width="352" height="82" rx="15" fill="{PANEL}" stroke="#3A435A"/>',
                f'<rect x="{x}" y="{y}" width="3" height="82" rx="1.5" fill="url(#accent-gradient)"/>',
                f'<text x="{x+18}" y="{y+25}" class="label">{esc(label)}</text>',
                f'<text x="{x+18}" y="{y+62}" class="value">{int(value):,}</text>',
                f'<text x="{x+148}" y="{y+59}" class="small">{esc(note)}</text>',
            ]
        )
    lines.append(f'<text x="31" y="274" class="small">{total_contributions:,} total contributions in the last 12 months · Counts are queried from GitHub, not hardcoded.</text>')
    write_svg("github-stats.svg", lines)


def contribution_days(user):
    weeks = user["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [day for week in weeks for day in week["contributionDays"]][-371:]


def heat_color(count, maximum):
    if count <= 0:
        return PALETTE[0]
    ratio = count / max(maximum, 1)
    if ratio <= 0.25:
        return PALETTE[1]
    if ratio <= 0.5:
        return PALETTE[2]
    if ratio <= 0.75:
        return PALETTE[3]
    return PALETTE[4]


def write_activity(user):
    days = contribution_days(user)
    maximum = max((day["contributionCount"] for day in days), default=0)
    total = user["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    lines = svg_open(
        1200,
        242,
        "GitHub contribution heatmap",
        "A day-by-day heatmap of actual GitHub contributions over approximately the past 12 months.",
    )
    lines.append('<text x="30" y="36" class="label">CONTRIBUTION ACTIVITY · LAST 12 MONTHS</text>')
    last_month = None
    for index, day in enumerate(days):
        date = datetime.strptime(day["date"], "%Y-%m-%d")
        first = datetime.strptime(days[0]["date"], "%Y-%m-%d")
        column, row = divmod(index + (first.weekday() + 1) % 7, 7)
        x, y = 32 + column * 16, 73 + row * 16
        if date.month != last_month and row == 0:
            lines.append(f'<text x="{x}" y="62" class="small">{date.strftime("%b")}</text>')
            last_month = date.month
        color = PALETTE[{"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}.get(day.get("contributionLevel"), 0)]
        lines.append(
            f'<rect x="{x}" y="{y}" width="11" height="11" rx="2.5" fill="{color}">'
            f'<title>{esc(day["date"])}: {int(day["contributionCount"])} contributions</title></rect>'
        )
    lines.extend(
        [
            f'<text x="32" y="207" class="small">{total:,} contributions · Each tile represents the actual GitHub daily count.</text>',
            f'<text x="32" y="225" class="small">Less</text>',
        ]
    )
    for index, color in enumerate(PALETTE):
        lines.append(f'<rect x="{80 + index * 17}" y="214" width="11" height="11" rx="2" fill="{color}"/>')
    lines.append('<text x="171" y="225" class="small">More</text>')
    write_svg("contributions.svg", lines)


def write_contribution_blocks(user):
    days = contribution_days(user)
    maximum = max((day["contributionCount"] for day in days), default=0)
    total = user["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    lines = svg_open(
        1200,
        205,
        "Animated contribution block stream",
        "A data-driven falling-block visualization. Each block is colored from the corresponding real GitHub contribution day.",
    )
    lines.append('<text x="30" y="35" class="label">CONTRIBUTION BLOCK STREAM · REAL DAILY ACTIVITY</text>')
    for index, day in enumerate(days):
        first = datetime.strptime(days[0]["date"], "%Y-%m-%d")
        column, row = divmod(index + (first.weekday() + 1) % 7, 7)
        x, y = 32 + column * 16, 56 + row * 16
        delay = (column * 0.035 + row * 0.025) % 2.2
        color = PALETTE[{"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}.get(day.get("contributionLevel"), 0)]
        lines.append(
            f'<rect x="{x}" y="{y}" width="11" height="11" rx="2" fill="{color}">'
            f'<title>{esc(day["date"])}: {int(day["contributionCount"])} contributions</title>'
            f'<animateTransform attributeName="transform" type="translate" from="0 -125" to="0 0" '
            f'dur="7.5s" begin="{delay:.2f}s" repeatCount="indefinite" '
            'values="0 -125;0 0;0 0" keyTimes="0;.22;1"/>'
            "</rect>"
        )
    lines.append(f'<text x="32" y="187" class="small">{total:,} actual contributions · Animated falling-block interpretation of the same heatmap data.</text>')
    write_svg("contribution-tetris.svg", lines)



def write_snake(user):
    """Animate a decorative snake over the real calendar; cells are not fictional events."""
    days = contribution_days(user)
    lines = svg_open(1200, 225, "Contribution snake", "Animated snake following the GitHub contribution calendar. Cell colors are actual contribution levels.")
    lines.append('<text x="32" y="38" class="title">Contribution snake</text>')
    if not days:
        lines.append('<text x="32" y="90" class="body">No contribution data available.</text>')
        write_svg("contribution-snake.svg", lines)
        return
    offset = (datetime.strptime(days[0]["date"], "%Y-%m-%d").weekday() + 1) % 7
    levels = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
    for index, day in enumerate(days):
        column, row = divmod(index + offset, 7)
        x, y = 48 + column * 18, 61 + row * 18
        color = PALETTE[levels.get(day.get("contributionLevel"), 0)]
        lines.append(f'<rect x="{x}" y="{y}" width="13" height="13" rx="3" fill="{color}"><title>{esc(day["date"])}: {int(day["contributionCount"])} contributions</title></rect>')
    columns = (len(days) + offset + 6) // 7
    # Traverse columns in a continuous serpentine path, then return along the top edge.
    points = []
    for col in range(columns):
        rows = range(7) if col % 2 == 0 else range(6, -1, -1)
        points.extend((54.5 + col * 18, 67.5 + row * 18) for row in rows)
    path = 'M' + ' L'.join(f'{x:g} {y:g}' for x, y in points) + f' L{points[-1][0]:g} 50 L{points[0][0]:g} 50 Z'
    lines.append(f'<path d="{path}" fill="none" stroke="#f3c34e" stroke-width="5" stroke-linecap="round" stroke-dasharray="25 14000" opacity=".75"><animate attributeName="stroke-dashoffset" from="0" to="-7000" dur="40s" repeatCount="indefinite"/></path>')
    origin_x, origin_y = points[0]
    relative_path = 'M' + ' L'.join(f'{x-origin_x:g} {y-origin_y:g}' for x, y in points) + f' L{points[-1][0]-origin_x:g} {50-origin_y:g} L0 {50-origin_y:g} Z'
    for segment in range(5, -1, -1):
        radius = 6 if segment == 0 else 4.5
        lines.append(f'<circle cx="{origin_x:g}" cy="{origin_y:g}" r="{radius}" fill="{ACCENT}" stroke="#fff3c7" stroke-width="1"><animateMotion dur="40s" begin="-{segment * .12:.2f}s" repeatCount="indefinite" path="{relative_path}"/></circle>')
    lines.append('<text x="32" y="213" class="small">Snake motion is decorative; squares use GitHub’s actual daily contribution levels.</text>')
    write_svg("contribution-snake.svg", lines)


def write_contribution_dashboard(user):
    days = contribution_days(user)
    if not days:
        return
    total = user["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    # Streaks are bounded by the queried window, not claimed as lifetime records.
    runs, run = [], []
    for day in days:
        if day["contributionCount"]:
            run.append(day["date"])
        else:
            if run: runs.append(run)
            run = []
    if run: runs.append(run)
    longest = max(runs, key=len, default=[])
    # A current streak remains active when only today has no contributions yet.
    active = bool(runs and (days[-1]["contributionCount"] or (len(days) > 1 and days[-2]["contributionCount"])))
    current = runs[-1] if active else []
    period = f'{days[0]["date"]} – {days[-1]["date"]}'
    cards = [("CONTRIBUTIONS", str(total), period), ("CURRENT STREAK", f"{len(current)} day{'' if len(current) == 1 else 's'}", f"{current[0]} – {current[-1]}" if current else "No active streak"), ("LONGEST STREAK", f"{len(longest)} day{'' if len(longest) == 1 else 's'}", f"{longest[0]} – {longest[-1]}" if longest else "No active days in window")]
    lines = svg_open(1200, 210, "Contribution dashboard", "Contribution total and streaks within the queried 12-month window.")
    lines.append('<text x="30" y="38" class="label">CONTRIBUTION PULSE / ROLLING WINDOW</text>')
    for i, (title, value, detail) in enumerate(cards):
        x = 30 + i * 390
        lines.extend([f'<rect x="{x}" y="56" width="368" height="124" rx="16" fill="{PANEL}" stroke="#3A435A"/>', f'<circle cx="{x+48}" cy="118" r="25" fill="none" stroke="{ACCENT}" stroke-width="3" stroke-dasharray="115 42" class="pulse"/>', f'<text x="{x+87}" y="86" class="label">{title}</text>', f'<text x="{x+87}" y="124" class="value">{esc(value)}</text>', f'<text x="{x+87}" y="151" class="small">{esc(detail)}</text>'])
    lines.append('<text x="30" y="199" class="small">Streaks are limited to the displayed window; today may still be in progress.</text>')
    write_svg("contribution-dashboard.svg", lines)


def write_activity_chart(user):
    days = contribution_days(user)
    if not days: return
    weeks = user["contributionsCollection"]["contributionCalendar"]["weeks"]
    values = [(week["contributionDays"][0]["date"], sum(d["contributionCount"] for d in week["contributionDays"])) for week in weeks if week["contributionDays"]]
    maximum = max((v for _, v in values), default=0)
    points = [(50 + i * 1090 / max(1, len(values)-1), 190 - 120 * v / max(1, maximum)) for i, (_, v) in enumerate(values)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x,y in points)
    lines = svg_open(1200, 260, "Contribution activity over time", "Weekly sums of actual GitHub contribution counts in the rolling window.")
    lines.extend(['<text x="30" y="38" class="label">CONTRIBUTION ACTIVITY / WEEKLY TOTALS</text>', '<path d="M50 70 H1140 M50 130 H1140 M50 190 H1140" stroke="#3A435A" stroke-width="1"/>', f'<polygon points="50,190 {line} 1140,190" fill="url(#accent-gradient)" opacity=".2"/>', f'<polyline points="{line}" fill="none" stroke="{ACCENT}" stroke-width="3" stroke-linejoin="round"/>', f'<text x="12" y="75" class="small">{maximum}</text>', '<text x="22" y="195" class="small">0</text>'])
    for i in range(0, len(values), 9):
        lines.append(f'<text x="{points[i][0]:.1f}" y="217" class="small">{esc(values[i][0][5:])}</text>')
    lines.append('<text x="50" y="245" class="small">Weekly contributions · first and last weeks may be partial</text>')
    write_svg("contribution-activity.svg", lines)


def write_languages(user):
    language_bytes = {}
    for repo in user["repositories"]["nodes"]:
        for edge in repo.get("languages", {}).get("edges", []):
            name = edge["node"]["name"]
            language_bytes[name] = language_bytes.get(name, 0) + edge["size"]
    top = sorted(language_bytes.items(), key=lambda item: item[1], reverse=True)[:5]
    lines = svg_open(
        1200,
        225,
        "Public repository language mix",
        "Programming-language byte totals aggregated from the languages GitHub reports for public repositories owned by this profile.",
    )
    lines.append('<text x="30" y="37" class="label">LANGUAGE MIX · PUBLIC REPOSITORY CODE SIZE</text>')
    if not top or sum(size for _, size in top) == 0:
        lines.append('<text x="32" y="103" class="body">GitHub has no language data to display for these repositories.</text>')
    else:
        max_size = top[0][1]
        for index, (name, size) in enumerate(top):
            y = 69 + index * 29
            width = max(2, round(505 * size / max_size))
            lines.extend(
                [
                    f'<text x="32" y="{y+13}" class="small">{esc(name)}</text>',
                    f'<rect x="190" y="{y}" width="510" height="11" rx="5.5" fill="{PANEL}"/>',
                    f'<rect x="190" y="{y}" width="{width}" height="11" rx="5.5" fill="url(#accent-gradient)"/>',
                    f'<text x="720" y="{y+10}" class="small">{size:,} bytes</text>',
                ]
            )
        lines.append('<text x="32" y="216" class="small">Based on GitHub language byte totals; not a measure of skill or proficiency.</text>')
    write_svg("language-stats.svg", lines)


def ensure_live_asset_fallbacks():
    pending_assets = {
        "language-stats.svg": (
            180,
            "Language mix",
            "Language totals are populated from GitHub after the first successful profile refresh.",
        ),
        "contribution-tetris.svg": (
            180,
            "Contribution block stream",
            "This animation is built from real contribution days. No synthetic activity is displayed.",
        ),
    }
    for filename, (height, title, message) in pending_assets.items():
        if (OUT / filename).exists():
            continue
        lines = svg_open(1200, height, title, message)
        lines.extend(
            [
                f'<text x="32" y="52" class="label">{esc(title.upper())} · AWAITING LIVE DATA</text>',
                f'<text x="32" y="99" class="body">{esc(message)}</text>',
            ]
        )
        write_svg(filename, lines)


def main():
    write_hero()
    write_education()
    import design
    design.tech(svg_open, write_svg, esc)
    design.projects(CFG, svg_open, write_svg, esc, wrap_text)
    design.trophies(svg_open, write_svg, esc)
    design.achievements(svg_open, write_svg, esc)
    design.competitive(CFG, svg_open, write_svg, esc)
    ensure_live_asset_fallbacks()
    user = api_data()
    write_stats(user)
    write_activity(user)
    write_snake(user)
    write_contribution_dashboard(user)
    write_activity_chart(user)
    write_contribution_blocks(user)
    import animations
    animations.write_contribution_gifs(user, OUT)
    write_languages(user)
    print("Generated animated profile SVGs in profile-assets/")


if __name__ == "__main__":
    main()
