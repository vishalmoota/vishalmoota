#!/usr/bin/env python3
import os, json, html, urllib.request, urllib.error
from pathlib import Path
from datetime import datetime, timedelta, timezone

ROOT=Path(__file__).resolve().parents[1]
CFG=json.loads((ROOT/'profile/config.json').read_text(encoding='utf-8'))
OUT=ROOT/'dist'; OUT.mkdir(exist_ok=True)
BG,PANEL=CFG['background'],CFG['panel']
ACCENT,TEXT,MUTED=CFG['accent'],CFG['text'],CFG['muted']
USER=CFG['username']

QUERY='''
query($login:String!,$from:DateTime!,$to:DateTime!){
 user(login:$login){
  followers{totalCount}
  repositories(ownerAffiliations:OWNER,first:100,privacy:PUBLIC,orderBy:{field:UPDATED_AT,direction:DESC}){
   totalCount nodes{stargazerCount}
  }
  contributionsCollection(from:$from,to:$to){
   totalCommitContributions totalPullRequestContributions
   contributionCalendar{totalContributions weeks{contributionDays{date contributionCount color}}}
  }
 }
}'''

def esc(v): return html.escape(str(v),quote=True)

def svg_open(w,h,title):
 return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}">'
 f'<title>{esc(title)}</title><defs><style>'
 f'.label{{font:600 11px Arial;fill:{MUTED};letter-spacing:1px}}'
 f'.small{{font:12px Arial;fill:{MUTED}}}'
 f'.value{{font:700 27px Arial;fill:{TEXT}}}'
 f'.float{{animation:float 4s ease-in-out infinite}}'
 f'.pulse{{animation:pulse 3s ease-in-out infinite}}'
 f'@keyframes float{{0%,100%{{transform:translateY(0)}}50%{{transform:translateY(-5px)}}}}'
 f'@keyframes pulse{{0%,100%{{opacity:.4}}50%{{opacity:1}}}}'
 f'</style></defs><rect x="1" y="1" width="{w-2}" height="{h-2}" rx="22" fill="{BG}" stroke="#34363D"/>')

def api_data():
 token=os.getenv('GH_TOKEN') or os.getenv('GITHUB_TOKEN')
 if not token: raise RuntimeError('Set GH_TOKEN/GITHUB_TOKEN. GitHub Actions supplies GITHUB_TOKEN automatically.')
 now=datetime.now(timezone.utc)
 body=json.dumps({'query':QUERY,'variables':{'login':USER,'from':(now-timedelta(days=365)).isoformat().replace('+00:00','Z'),'to':now.isoformat().replace('+00:00','Z')}}).encode()
 req=urllib.request.Request('https://api.github.com/graphql',data=body,headers={'Authorization':'Bearer '+token,'Content-Type':'application/json','User-Agent':'vishalmoota-profile-readme'},method='POST')
 try:
  with urllib.request.urlopen(req,timeout=30) as res: data=json.loads(res.read().decode())
 except urllib.error.HTTPError as ex: raise RuntimeError(f'GitHub API HTTP {ex.code}: {ex.read().decode(errors="replace")[:400]}')
 if data.get('errors'): raise RuntimeError('GraphQL: '+'; '.join(x.get('message','Unknown') for x in data['errors']))
 user=data.get('data',{}).get('user')
 if not user: raise RuntimeError('GitHub user not found: '+USER)
 return user

def write_hero():
 s=[svg_open(1200,270,CFG['display_name']+' — '+CFG['headline'])]
 s += [f'<circle cx="1045" cy="132" r="118" fill="none" stroke="{ACCENT}" stroke-opacity=".4" stroke-dasharray="5 10"><animateTransform attributeName="transform" type="rotate" from="0 1045 132" to="360 1045 132" dur="28s" repeatCount="indefinite"/></circle>',
 f'<circle cx="1045" cy="132" r="76" fill="none" stroke="{ACCENT}" stroke-opacity=".3" class="pulse"/>',
 f'<text x="54" y="58" class="label" fill="{ACCENT}">HELLO, WORLD — I AM</text>',
 f'<text x="52" y="119" font-family="Arial" font-size="48" font-weight="700" fill="{TEXT}">{esc(CFG["display_name"])}</text>',
 f'<text x="55" y="155" font-family="Arial" font-size="19" font-weight="600" fill="{ACCENT}">{esc(CFG["headline"])}</text>',
 f'<text x="55" y="187" class="small">{esc(CFG["subtitle"])}</text>',
 '<circle cx="60" cy="216" r="5" fill="#79C99E" class="pulse"/>',
 '<text x="75" y="220" class="small">Building · Learning · Shipping</text></svg>']
 (OUT/'hero.svg').write_text('\n'.join(s),encoding='utf-8')

def write_tech():
 groups=[('LANGUAGES',['JavaScript','TypeScript','Python','Java','C','SQL']),('FRONTEND',['React','Vite','Tailwind CSS','Framer Motion','Recharts']),('BACKEND & DATA',['Node.js','Express','FastAPI','MongoDB','MySQL','Firebase']),('ENGINEERING TOOLS',['Git','GitHub','Docker','REST APIs','WebSockets'])]
 s=[svg_open(1200,340,'Technology stack')]; y=45
 for _,items in groups:
  s.append(f'<text x="34" y="{y}" class="label">{_}</text>'); x=34
  for j,item in enumerate(items):
   width=max(75,len(item)*7+30)
   s.append(f'<g class="float" style="animation-delay:{(j%5)*.16}s"><rect x="{x}" y="{y+16}" width="{width}" height="34" rx="17" fill="{PANEL}" stroke="{ACCENT}" stroke-opacity=".45"/><circle cx="{x+14}" cy="{y+33}" r="3" fill="{ACCENT}"/><text x="{x+25}" y="{y+37}" class="small">{esc(item)}</text></g>')
   x+=width+11
  y+=78
 s.append('</svg>'); (OUT/'tech-stack.svg').write_text('\n'.join(s),encoding='utf-8')

def write_stats(u):
 c=u['contributionsCollection']; repos=u['repositories']['nodes']
 vals=[('PUBLIC REPOSITORIES',u['repositories']['totalCount']),('STARS EARNED',sum(r['stargazerCount'] for r in repos)),('FOLLOWERS',u['followers']['totalCount']),('CONTRIBUTIONS · 1 YEAR',c['contributionCalendar']['totalContributions']),('COMMITS · 1 YEAR',c['totalCommitContributions']),('PULL REQUESTS · 1 YEAR',c['totalPullRequestContributions'])]
 s=[svg_open(1200,270,'GitHub statistics'),'<text x="32" y="42" class="label">GITHUB / PUBLIC PROFILE METRICS</text>']
 for (label,val),(x,y) in zip(vals,[(32,72),(420,72),(808,72),(32,166),(420,166),(808,166)]):
  s.append(f'<rect x="{x}" y="{y}" width="360" height="76" rx="14" fill="{PANEL}" stroke="#34363D"/><text x="{x+18}" y="{y+25}" class="label">{label}</text><text x="{x+18}" y="{y+59}" class="value">{val:,}</text>')
 s.append(f'<text x="34" y="257" class="small">Live API snapshot · {datetime.now(timezone.utc).strftime("%d %b %Y")} UTC</text></svg>')
 (OUT/'github-stats.svg').write_text('\n'.join(s),encoding='utf-8')

def write_activity(u):
 days=[d for week in u['contributionsCollection']['contributionCalendar']['weeks'] for d in week['contributionDays']][-371:]
 s=[svg_open(1200,210,'Contribution activity'),'<text x="30" y="38" class="label">CONTRIBUTION ACTIVITY · LAST 12 MONTHS</text>']
 for i,d in enumerate(days):
  col,row=divmod(i,7); x=32+col*15; y=65+row*15; color=d['color'] or '#292C32'
  s.append(f'<rect x="{x}" y="{y}" width="11" height="11" rx="2.5" fill="{color}" opacity="{1 if d["contributionCount"] else .48}"><title>{esc(d["date"])}: {d["contributionCount"]} contributions</title></rect>')
 total=u['contributionsCollection']['contributionCalendar']['totalContributions']
 s.append(f'<text x="32" y="190" class="small">{total:,} contributions in the last year · Daily cells show GitHub contribution counts</text></svg>')
 (OUT/'contributions.svg').write_text('\n'.join(s),encoding='utf-8')

def write_projects():
 s=[svg_open(1200,330,'Featured projects')]
 for i,p in enumerate(CFG['projects']):
  x=30+i*395
  s.append(f'<rect x="{x}" y="24" width="350" height="282" rx="17" fill="{PANEL}" stroke="#393B42"/><text x="{x+20}" y="57" class="label">0{i+1} / FEATURED PROJECT</text><text x="{x+20}" y="91" font-family="Arial" font-size="21" font-weight="700" fill="{TEXT}">{esc(p["name"])}</text><text x="{x+20}" y="117" class="small">{esc(p["tagline"])}</text>')
  words=p['description'].split(); lines=[]; line=''
  for word in words:
   if len(line+' '+word)>43: lines.append(line); line=word
   else: line=(line+' '+word).strip()
  if line: lines.append(line)
  for j,line in enumerate(lines[:4]): s.append(f'<text x="{x+20}" y="{151+j*17}" class="small">{esc(line)}</text>')
  s.append(f'<text x="{x+20}" y="237" class="small">{esc(" · ".join(p["stack"])[:45])}</text>')
  if p.get('repo_url'): s.append(f'<a href="{esc(p["repo_url"])}"><text x="{x+20}" y="277" font-family="Arial" font-size="13" font-weight="700" fill="{ACCENT}">VIEW REPOSITORY ↗</text></a>')
  else: s.append(f'<text x="{x+20}" y="277" class="small">PROJECT OVERVIEW BELOW</text>')
 s.append('</svg>'); (OUT/'projects.svg').write_text('\n'.join(s),encoding='utf-8')

def write_achievements():
 s=[svg_open(1200,230,'Achievements and leadership')]
 for i,a in enumerate(CFG['achievements']):
  x=30+i*390
  s.append(f'<rect x="{x}" y="25" width="350" height="175" rx="17" fill="{PANEL}" stroke="#393B42"/><circle cx="{x+28}" cy="57" r="7" fill="{ACCENT}" class="pulse"/><text x="{x+48}" y="61" class="label">{esc(a["year"])}</text><text x="{x+20}" y="99" font-family="Arial" font-size="18" font-weight="700" fill="{TEXT}">{esc(a["title"][:34])}</text>')
  words=a['detail'].split(); lines=[]; line=''
  for word in words:
   if len(line+' '+word)>43: lines.append(line); line=word
   else: line=(line+' '+word).strip()
  if line: lines.append(line)
  for j,line in enumerate(lines[:3]): s.append(f'<text x="{x+20}" y="{132+j*17}" class="small">{esc(line)}</text>')
 s.append('</svg>'); (OUT/'achievements.svg').write_text('\n'.join(s),encoding='utf-8')

if __name__=='__main__':
 write_hero(); write_tech(); write_projects(); write_achievements()
 data=api_data(); write_stats(data); write_activity(data)
 print('Generated profile SVGs in dist/')
