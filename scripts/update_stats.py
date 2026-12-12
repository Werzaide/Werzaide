"""Generate profile SVGs using public GitHub REST API data."""
import collections
import datetime as dt
import html
import json
import os
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
USER = os.getenv('PROFILE_USER', 'Werzaide')
COLORS = {'Python':'#3776AB','TypeScript':'#3178C6','JavaScript':'#d5a820','HTML':'#e34f26','CSS':'#8c6ac8','Shell':'#65a30d','PowerShell':'#5391fe','C':'#64748b','C++':'#f34b7d','Other':'#94a3b8'}

def api(path):
    headers = {'Accept':'application/vnd.github+json','User-Agent':'profile-stats','X-GitHub-Api-Version':'2022-11-28'}
    if os.getenv('GH_TOKEN'):
        headers['Authorization'] = 'Bearer ' + os.environ['GH_TOKEN']
    with urllib.request.urlopen(urllib.request.Request('https://api.github.com'+path, headers=headers), timeout=30) as resp:
        return json.load(resp)

def collect():
    repos = []
    page = 1
    while True:
        chunk = api(f'/users/{USER}/repos?type=owner&per_page=100&page={page}')
        repos.extend(r for r in chunk if not r['private'] and not r['fork'] and not r['archived'] and r['name'].lower()!=USER.lower())
        if len(chunk)<100: break
        page += 1
    languages = collections.Counter()
    for r in repos:
        languages.update(api(f"/repos/{r['full_name']}/languages"))
    return len(repos), sum(r['stargazers_count'] for r in repos), sum(r['forks_count'] for r in repos), languages

def render(count, stars, forks, languages, dark=False, updated=None):
    bg, fg, muted, border, accent = ('#0d1117','#e6edf3','#9daab9','#30363d','#64e1cb') if dark else ('#ffffff','#17253a','#52657c','#dbe4ed','#087e80')
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="960" height="250" viewBox="0 0 960 250" role="img" aria-label="Public GitHub metrics and programming language distribution"><rect x="1" y="1" width="958" height="248" rx="13" fill="{bg}" stroke="{border}"/>']
    def txt(x,y,t,size=16,color=fg,bold=False):
        s.append(f'<text x="{x}" y="{y}" font-family="Arial,Helvetica,sans-serif" font-size="{size}" fill="{color}" font-weight="{"700" if bold else "400"}">{html.escape(str(t))}</text>')
    txt(30,34,'PUBLIC PORTFOLIO',14,accent,True)
    for i,(label,value) in enumerate([('Repositories',count),('Stars received',stars),('Forks received',forks)]):
        y=76+i*50; txt(30,y,str(value) if value is not None else '—',27,fg,True); txt(115,y-3,label,15,muted)
    s.append(f'<path d="M390 25V220" stroke="{border}"/>')
    txt(420,34,'LANGUAGE DISTRIBUTION',14,accent,True)
    total=sum(languages.values())
    if total:
        top=languages.most_common(5); rest=total-sum(v for _,v in top)
        if rest: top.append(('Other',rest))
        x=420.0
        for name,value in top:
            w=510*value/total; s.append(f'<rect x="{x:.2f}" y="56" width="{w:.2f}" height="14" fill="{COLORS.get(name,"#94a3b8")}"/>'); x+=w
        for i,(name,value) in enumerate(top):
            x=420+(i%2)*260; y=105+(i//2)*32
            s.append(f'<circle cx="{x+5}" cy="{y-5}" r="5" fill="{COLORS.get(name,"#94a3b8")}"/>'); txt(x+17,y,f'{name}  {value/total:.1%}',14,fg)
    else:
        txt(420,85,'Language data will appear after the first workflow run.',15,muted)
    txt(30,232,('Updated '+updated+' UTC') if updated else 'Initial snapshot · awaiting first automated refresh',12,muted)
    s.append('</svg>')
    return ''.join(s)

def write(count, stars, forks, languages, updated=None):
    for theme in ('light','dark'):
        (ROOT/'assets'/f'stats-{theme}.svg').write_text(render(count,stars,forks,languages,theme=='dark',updated),encoding='utf-8')

if __name__=='__main__':
    write(*collect(), updated=dt.datetime.now(dt.timezone.utc).date().isoformat())
