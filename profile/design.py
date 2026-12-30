"""Illustrated profile sections; icons are locally vendored Devicon SVGs."""
from pathlib import Path
import math
import re

ICONS = Path(__file__).resolve().parent / 'icons'


def logo(name, x, y, size):
    """Inline a self-contained mark; no network or SVG image references required."""
    svg = (ICONS / (name + '.svg')).read_text(encoding='utf-8')
    # All vendored marks are trusted local files. Avoid duplicate IDs when repeated.
    prefix = f'i{name}{int(x)}x{int(y)}'
    svg = re.sub(r'id="([^"]+)"', lambda m: f'id="{prefix}{m[1]}"', svg)
    svg = re.sub(r'url\(#([^)]*)\)', lambda m: f'url(#{prefix}{m[1]})', svg)
    svg = svg.replace('<svg ', f'<svg x="{x}" y="{y}" width="{size}" height="{size}" fill="#222b3e" ', 1)
    return svg


def tech(svg_open, write_svg, esc, phase=None):
    groups = [
        ('01 / LANGUAGES', [('C','c'),('C++*','cplusplus'),('Java','java'),('Python','python'),('JavaScript','javascript'),('TypeScript','typescript')]),
        ('02 / FRONTEND', [('HTML5','html5'),('CSS3','css3'),('React','react'),('Vite','vite'),('Tailwind','tailwindcss'),('Framer Motion','framermotion')]),
        ('03 / BACKEND & DATA', [('Node.js','nodejs'),('Express','express'),('FastAPI','fastapi'),('MongoDB','mongodb'),('MySQL','mysql'),('Firebase','firebase')]),
        ('04 / TOOLS & VISION', [('Git','git'),('GitHub','github'),('Docker','docker'),('Vercel','vercel'),('OpenCV','opencv')]),
    ]
    lines = svg_open(1200, 650, 'Technology universe', 'Recognizable technology logos from the resume and public repository language data. Decorative orbital motion, not proficiency ratings.')
    lines += ['<text x="44" y="48" class="title">Technology universe</text>', '<text x="44" y="72" class="body">A constellation of tools used across projects and engineering practice.</text>']
    for row, (label, items) in enumerate(groups):
        y = 145 + row * 130
        lines += [f'<text x="46" y="{y-12}" class="label">{esc(label)}</text>', f'<path d="M250 {y-10} C440 {y-42}, 920 {y+22}, 1150 {y-10}" fill="none" stroke="#71809b" stroke-opacity=".38" stroke-dasharray="2 8"/>']
        for i, (title, key) in enumerate(items):
            x = 306 + i * 157
            dy = (i % 3 - 1) * 9
            if phase is not None:
                dy += round(6 * math.sin(phase + i * .7 + row))
            lines.append(f'<g transform="translate(0 {dy})">')
            if phase is None:
                lines.append(f'<animateTransform attributeName="transform" type="translate" values="0 {dy};0 {dy-6};0 {dy}" dur="{4+i*.4:.1f}s" repeatCount="indefinite"/>')
            lines += [f'<circle cx="{x}" cy="{y-10}" r="37" fill="#111b2c" stroke="#53637d"/>', f'<circle cx="{x}" cy="{y-10}" r="31" fill="#f2f3ed"/>', logo(key,x-21,y-31,42), f'<text x="{x}" y="{y+50}" text-anchor="middle" class="small">{esc(title)}</text>', '</g>']
        lines.append(f'<circle cx="{238+row*8}" cy="{y-10}" r="4" fill="#F3C34E"/>')
    lines.append('<text x="44" y="630" class="small">Resume and project tools · *C++ appears in a public fork; logos do not imply proficiency</text>')
    write_svg('tech-stack.svg', lines)


def trophies(svg_open, write_svg, esc):
    items = [('CSI CO-HEAD','Technical leadership','2025–26'),('HACKVERSE 2.0','24-hour organizer','CSI committee'),('NEC IIT BOMBAY','Finalist participation','2025'),('E-CELL MEMBER','Technical committee','2025–26'),('HACKATHONS','Three finalist selections','2025–26')]
    colors = [('#FBE58A','#B87816'),('#D9E0E8','#68798D'),('#F4B987','#98552D'),('#FBE58A','#B87816'),('#D9E0E8','#68798D')]
    lines=svg_open(1200, 315, 'Leadership and participation cabinet', 'Decorative trophies represent documented roles and finalist participation, not prize placements.')
    lines += ['<text x="40" y="46" class="title">Leadership &amp; participation cabinet</text>', '<text x="40" y="70" class="small">A record of roles and finalist selections — metallic finishes are decorative, not rankings.</text>']
    for i,(name,detail,year) in enumerate(items):
        x=35+i*232; light,dark=colors[i]; gid=f'metal{i}'
        lines += [f'<defs><linearGradient id="{gid}" x2="1" y2="1"><stop stop-color="{light}"/><stop offset=".5" stop-color="{dark}"/><stop offset="1" stop-color="{light}"/></linearGradient></defs>',f'<rect x="{x}" y="92" width="214" height="190" rx="17" fill="#1B2235" stroke="#3A435A"/>', f'<g><animateTransform attributeName="transform" type="translate" values="0 0;0 -5;0 0" dur="{4+i*.4}s" repeatCount="indefinite"/>', f'<path d="M{x+74} 125 C{x+47} 118 {x+52} 158 {x+79} 157 M{x+139} 125 C{x+166} 118 {x+161} 158 {x+134} 157" fill="none" stroke="{light}" stroke-width="5"/>', f'<path d="M{x+70} 117 H{x+144} L{x+136} 155 Q{x+130} 175 {x+107} 177 Q{x+84} 175 {x+78} 155 Z" fill="url(#{gid})" stroke="{light}" stroke-width="2"/>', f'<path d="M{x+107} 176 V190 M{x+85} 198 H{x+129}" stroke="{light}" stroke-width="7" stroke-linecap="round"/>', f'<path d="M{x+84} 202 L{x+130} 202 L{x+138} 213 L{x+130} 225 H{x+84} L{x+76} 213 Z" fill="#30394b" stroke="{dark}"/>','</g>', f'<text x="{x+107}" y="245" text-anchor="middle" font-family="Arial,sans-serif" font-weight="700" font-size="12" fill="#F5F3ED">{esc(name)}</text>',f'<text x="{x+107}" y="263" text-anchor="middle" class="small">{esc(detail)} · {esc(year)}</text>']
    lines.append('<text x="40" y="304" class="small">Hackathon finalist: Hack To Crack 2.0 · SYN3RGY 3.0 · HackCelestial 3.0</text>')
    write_svg('trophy-cabinet.svg',lines)


def achievements(svg_open, write_svg, esc):
    cards=[('01','LEADERSHIP','Technical Co-Head, CSI','Technical events, interviews','and team operations.'),('02','ORGANIZING','Hackverse 2.0','Helped organize a 24-hour','hackathon through CSI.'),('03','FINALIST','NEC · IIT Bombay','Selected as a finalist','through E-Cell in 2025.'),('04','HACKATHONS','Final-round selections','Hack To Crack 2.0, SYN3RGY 3.0','and HackCelestial 3.0.')]
    colors=['#F3C34E','#C3D0DB','#E5A674','#B4D45A']
    lines=svg_open(1200,280,'Technical milestones and highlights','Personal leadership and finalist milestones from the resume, not GitHub achievement badges.')
    lines += ['<text x="40" y="46" class="title">Technical milestones &amp; highlights</text>','<text x="40" y="68" class="small">Personal milestones, not GitHub achievement badges</text>']
    for i,(num,kind,title,desc1,desc2) in enumerate(cards):
        x=32+i*292; c=colors[i]
        lines += [f'<rect x="{x}" y="88" width="276" height="160" rx="16" fill="#1B2235" stroke="#3A435A"/>',f'<path d="M{x+29} 126 l23 -13 23 13 v26 l-23 13 -23 -13z" fill="#30394b" stroke="{c}" stroke-width="2"><animate attributeName="stroke-opacity" values=".5;1;.5" dur="{3+i*.5}s" repeatCount="indefinite"/></path>',f'<text x="{x+52}" y="145" text-anchor="middle" font-family="Arial" font-weight="bold" font-size="14" fill="{c}">{num}</text>',f'<text x="{x+90}" y="125" class="label">{kind}</text>',f'<text x="{x+90}" y="149" font-family="Arial" font-weight="700" font-size="14" fill="#F5F3ED">{esc(title)}</text>',f'<text x="{x+24}" y="190" class="body">{esc(desc1)}</text>',f'<text x="{x+24}" y="209" class="body">{esc(desc2)}</text>']
    write_svg('achievements.svg',lines)


def competitive(cfg, svg_open, write_svg, esc):
    cards=[('LeetCode','leetcode','#F5B33F'),('CodeChef','codechef','#E6B38E'),('GeeksforGeeks','geeksforgeeks','#8BCD86'),('HackerRank','hackerrank','#84DBB3')]
    lines=svg_open(1200,230,'Competitive programming profiles','Configured handles only; no unverified statistics are shown.')
    lines += ['<text x="40" y="45" class="title">Competitive programming</text>','<text x="40" y="69" class="small">Account handles must be supplied and verified before linking.</text>']
    for i,(title,key,color) in enumerate(cards):
        x=32+i*292; handle=str(cfg.get('competitive_programming',{}).get(key,'')).strip()
        status=f'@{handle}' if handle else 'Handle not configured'
        lines += [f'<rect x="{x}" y="91" width="276" height="103" rx="15" fill="#1B2235" stroke="#3A435A"/>',f'<rect x="{x}" y="91" width="5" height="103" rx="2" fill="{color}"/>',f'<circle cx="{x+39}" cy="126" r="15" fill="{color}" opacity=".25"/>',f'<text x="{x+65}" y="131" font-family="Arial" font-size="16" font-weight="700" fill="#F5F3ED">{esc(title)}</text>',f'<text x="{x+25}" y="167" class="small">{esc(status)}</text>']
    lines.append('<text x="40" y="216" class="small">No problem counts, ratings or rankings are inferred.</text>')
    write_svg('competitive-programming.svg',lines)


def projects(cfg, svg_open, write_svg, esc, wrap_text):
    icons=[['react','python','mongodb'],['react','nodejs','mongodb'],['firebase','javascript','html5']]
    colors=['#F29B38','#B4D45A','#92AAEE']
    lines=svg_open(1200,385,'Featured software projects','Illustrated project cards; source links are also provided as ordinary README links.')
    for i, project in enumerate(cfg['projects']):
        x=24+i*391; c=colors[i]
        lines += [f'<rect x="{x}" y="18" width="370" height="346" rx="19" fill="#1B2235" stroke="#47536a"/>',f'<rect x="{x+1}" y="19" width="368" height="104" rx="18" fill="{c}" opacity=".16"/>',f'<path d="M{x+22} 98 H{x+346}" stroke="{c}" opacity=".4"/>',f'<circle cx="{x+313}" cy="66" r="34" fill="none" stroke="{c}" stroke-dasharray="3 6"><animateTransform attributeName="transform" type="rotate" from="0 {x+313} 66" to="360 {x+313} 66" dur="18s" repeatCount="indefinite"/></circle>', f'<text x="{x+23}" y="49" class="label">0{i+1} / FEATURED PROJECT</text>', f'<text x="{x+23}" y="85" font-family="Arial" font-size="23" font-weight="700" fill="#F5F3ED">{esc(project["name"])}</text>',f'<text x="{x+23}" y="150" font-family="Arial" font-size="13" font-weight="700" fill="{c}">{esc(project["tagline"])}</text>']
        for j, txt in enumerate(wrap_text(project['description'],43)[:4]): lines.append(f'<text x="{x+23}" y="{177+j*19}" class="body">{esc(txt)}</text>')
        for j,key in enumerate(icons[i]):
            xx=x+24+j*40; lines += [f'<circle cx="{xx+14}" cy="276" r="14" fill="#f2f3ed"/>',logo(key,xx+4,266,20)]
        lines += [f'<text x="{x+24}" y="327" font-family="Arial" font-size="12" font-weight="700" fill="{c}">SOURCE CODE ↗</text>',f'<text x="{x+170}" y="327" class="small">{esc("DEMO LISTED" if project.get("live_url") else "OPEN SOURCE REPOSITORY")}</text>']
    write_svg('projects.svg',lines)
