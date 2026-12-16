#!/usr/bin/env python3
"""Generate accessible, animated SVG cards for the GitHub profile README."""

import html
import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / "profile" / "config.json").read_text(encoding="utf-8"))
OUT = ROOT / "dist"
OUT.mkdir(exist_ok=True)

BG = CFG["background"]
PANEL = CFG["panel"]
ACCENT = CFG["accent"]
TEXT = CFG["text"]
MUTED = CFG["muted"]
USER = CFG["username"]
PALETTE = ("#25272D", "#503B2E", "#8B5C35", "#C47F43", ACCENT)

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
   contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}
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
        f'<linearGradient id="accent-gradient" x1="0" x2="1" y1="0" y2="1"><stop stop-color="{ACCENT}"/><stop offset="1" stop-color="#B875C8"/></linearGradient>',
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
        f'<rect x="1" y="1" width="{width-2}" height="{height-2}" rx="22" fill="{BG}" stroke="#34363D"/>',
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


def write_hero():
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
            f'<circle cx="1035" cy="155" r="70" fill="{PANEL}" stroke="#393B42"/>',
            f'<text x="1035" y="162" text-anchor="middle" font-family="Arial,sans-serif" font-size="21" font-weight="700" fill="{ACCENT}">VM</text>',
            '<image href="https://github.com/vishalmoota.png" x="975" y="95" width="120" height="120" preserveAspectRatio="xMidYMid slice" clip-path="url(#avatar-clip)"/>',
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


def write_tech():
    groups = [
        ("LANGUAGES & WEB", ["JavaScript", "Python", "HTML5", "CSS3"]),
        ("FRONTEND", ["React", "Vite", "Tailwind CSS", "Framer Motion", "Recharts", "React Router", "Monaco Editor"]),
        ("BACKEND & DATA", ["Node.js", "Express", "FastAPI", "REST APIs", "WebSockets", "Socket.IO"]),
        ("DATABASES & AUTH", ["MongoDB", "Mongoose", "Firebase", "Firestore", "JWT", "bcryptjs"]),
        ("COMPUTER VISION", ["OpenCV", "MediaPipe", "NumPy", "SciPy", "rPPG"]),
    ]
    lines = svg_open(
        1200,
        485,
        "Project technology stack",
        "Technologies documented in Vishal Moota's VitalSense, CodeQuest and E-Placement Portal project repositories.",
    )
    y = 44
    for group, items in groups:
        lines.append(f'<text x="34" y="{y}" class="label">{esc(group)}</text>')
        x = 34
        chip_y = y + 15
        for item_index, item in enumerate(items):
            width = max(76, len(item) * 7 + 34)
            if x + width > 1165:
                x = 34
                chip_y += 40
            lines.append(
                f'<g class="float" style="animation-delay:{(item_index % 5) * .15}s">'
                f'<rect x="{x}" y="{chip_y}" width="{width}" height="31" rx="15.5" fill="{PANEL}" stroke="#474047"/>'
                f'<circle cx="{x+15}" cy="{chip_y+15.5}" r="4" fill="url(#accent-gradient)"/>'
                f'<text x="{x+27}" y="{chip_y+20}" class="small">{esc(item)}</text></g>'
            )
            x += width + 10
        y = chip_y + 62
    lines.append(f'<text x="34" y="462" class="small">Shown because they appear in project documentation — not as proficiency ratings.</text>')
    write_svg("tech-stack.svg", lines)


def write_stats(user):
    collection = user["contributionsCollection"]
    repositories = user["repositories"]
    repo_nodes = repositories["nodes"]
    total_stars = sum(repo["stargazerCount"] for repo in repo_nodes)
    total_contributions = collection["contributionCalendar"]["totalContributions"]
    metrics = [
        ("PUBLIC REPOSITORIES", repositories["totalCount"], "all time"),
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
    lines.append(f'<text x="30" y="39" class="label">LIVE PROFILE SNAPSHOT · {datetime.now(timezone.utc).strftime("%d %b %Y").upper()} UTC</text>')
    positions = [(30, 58), (424, 58), (818, 58), (30, 158), (424, 158), (818, 158)]
    for (label, value, note), (x, y) in zip(metrics, positions):
        lines.extend(
            [
                f'<rect x="{x}" y="{y}" width="352" height="82" rx="15" fill="{PANEL}" stroke="#34363D"/>',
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
        column, row = divmod(index, 7)
        x, y = 32 + column * 16, 73 + row * 16
        date = datetime.strptime(day["date"], "%Y-%m-%d")
        if date.month != last_month and row == 0:
            lines.append(f'<text x="{x}" y="62" class="small">{date.strftime("%b")}</text>')
            last_month = date.month
        color = heat_color(day["contributionCount"], maximum)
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
        column, row = divmod(index, 7)
        x, y = 32 + column * 16, 56 + row * 16
        delay = (column * 0.035 + row * 0.025) % 2.2
        color = heat_color(day["contributionCount"], maximum)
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


def write_projects():
    lines = svg_open(
        1200,
        345,
        "Featured software projects",
        "Three project cards with descriptions and verified links to the public repositories.",
    )
    for index, project in enumerate(CFG["projects"]):
        x = 25 + index * 390
        lines.extend(
            [
                f'<rect x="{x}" y="21" width="370" height="302" rx="17" fill="{PANEL}" stroke="#393B42"/>',
                f'<rect x="{x+1}" y="22" width="368" height="2" rx="1" fill="url(#accent-gradient)"/>',
                f'<text x="{x+20}" y="50" class="label">0{index+1} / FEATURED PROJECT</text>',
                f'<text x="{x+20}" y="83" class="title">{esc(project["name"])}</text>',
                f'<text x="{x+20}" y="106" class="small">{esc(project["tagline"])}</text>',
            ]
        )
        for line_index, line in enumerate(wrap_text(project["description"], 46)[:4]):
            lines.append(f'<text x="{x+20}" y="{139 + line_index * 17}" class="body">{esc(line)}</text>')
        for line_index, line in enumerate(wrap_text(" · ".join(project["stack"]), 43)[:2]):
            lines.append(f'<text x="{x+20}" y="{222 + line_index * 16}" class="small">{esc(line)}</text>')
        button_y = 278
        repo_url = project.get("repo_url", "")
        if repo_url:
            lines.append(
                f'<a href="{esc(repo_url)}"><rect x="{x+20}" y="{button_y-17}" width="145" height="30" rx="15" fill="#282A30" stroke="#525058"/>'
                f'<text x="{x+36}" y="{button_y+2}" font-family="Arial,sans-serif" font-size="12" font-weight="700" fill="{ACCENT}">VIEW REPOSITORY ↗</text></a>'
            )
        live_url = project.get("live_url", "")
        if live_url:
            lines.append(
                f'<a href="{esc(live_url)}"><text x="{x+183}" y="{button_y+2}" font-family="Arial,sans-serif" font-size="12" font-weight="700" fill="{TEXT}">LIVE DEMO ↗</text></a>'
            )
    write_svg("projects.svg", lines)


def write_achievements():
    lines = svg_open(
        1200,
        238,
        "Leadership and documented achievements",
        "Leadership and participation highlights provided in the profile information.",
    )
    for index, achievement in enumerate(CFG["achievements"]):
        x = 25 + index * 390
        color = ("#F2A65A", "#B875C8", "#66B8AE")[index % 3]
        lines.extend(
            [
                f'<rect x="{x}" y="22" width="370" height="194" rx="17" fill="{PANEL}" stroke="#393B42"/>',
                f'<path d="M{x+25} 45 l12 -7 12 7 v14 l-12 7 -12 -7z" fill="{color}" fill-opacity=".2" stroke="{color}"/>',
                f'<text x="{x+62}" y="57" class="label">{esc(achievement["year"])}</text>',
                f'<text x="{x+20}" y="95" font-family="Arial,sans-serif" font-size="17" font-weight="700" fill="{TEXT}">{esc(achievement["title"])}</text>',
            ]
        )
        for line_index, line in enumerate(wrap_text(achievement["detail"], 49)[:4]):
            lines.append(f'<text x="{x+20}" y="{126 + line_index * 17}" class="body">{esc(line)}</text>')
    write_svg("achievements.svg", lines)


def main():
    write_hero()
    write_education()
    write_tech()
    write_projects()
    write_achievements()
    ensure_live_asset_fallbacks()
    user = api_data()
    write_stats(user)
    write_activity(user)
    write_contribution_blocks(user)
    write_languages(user)
    print("Generated animated profile SVGs in dist/")


if __name__ == "__main__":
    main()
