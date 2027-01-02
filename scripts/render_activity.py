#!/usr/bin/env python3
"""Render an animated snake using recent public GitHub events only."""
import argparse,json,os
from collections import Counter
from datetime import datetime,timedelta,timezone
from pathlib import Path
from urllib.request import Request,urlopen

USER="Mujahidkhandyd"
REPO=f"{USER}/{USER}".lower()
OUT=Path(__file__).resolve().parents[1]/"assets/v3/activity-snake.svg"

def fetch():
    events=[]
    headers={"Accept":"application/vnd.github+json","User-Agent":"profile-activity-svg","X-GitHub-Api-Version":"2026-03-10"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"]="Bearer "+os.environ["GITHUB_TOKEN"]
    for page in range(1,4):
        url=f"https://api.github.com/users/{USER}/events/public?per_page=100&page={page}"
        with urlopen(Request(url,headers=headers),timeout=25) as response:
            batch=json.load(response)
        if not isinstance(batch,list):
            raise ValueError("Unexpected response")
        events.extend(batch)
        if len(batch)<100: break
    return events

def render(events,today):
    start=today-timedelta(days=(today.weekday()+1)%7+84)
    counts=Counter()
    seen=set()
    for e in events:
        if e.get("id") in seen or e.get("public") is not True or e.get("repo",{}).get("name","").lower()==REPO: continue
        seen.add(e.get("id"))
        try: day=datetime.fromisoformat(e["created_at"].replace("Z","+00:00")).date()
        except (KeyError,ValueError,TypeError): continue
        if start<=day<=today: counts[day]+=1
    total=sum(counts.values()); active=sum(1 for v in counts.values() if v)
    gx,gy,step,size=47,56,31,25
    colors=["#162944","#206a8e","#259dae","#45d7c4","#b8f0dd"]
    parts=[f'''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="307" viewBox="0 0 1000 307" role="img" aria-labelledby="title desc">
<title id="title">Public GitHub activity snake</title><desc id="desc">Recent public GitHub events excluding the profile repository. {total} events on {active} days. This is not GitHub's native contribution calendar.</desc>
<defs><linearGradient id="bg"><stop stop-color="#0c1d36"/><stop offset="1" stop-color="#0a2531"/></linearGradient><linearGradient id="trace"><stop stop-color="#5e99ff"/><stop offset=".5" stop-color="#37e0d9"/><stop offset="1" stop-color="#ffd18c"/></linearGradient><style>@media(prefers-reduced-motion:reduce){{.motion{{display:none}}}}</style></defs>
<rect x="1" y="1" width="998" height="305" rx="19" fill="url(#bg)" stroke="#31516a"/><g font-family="Arial, Helvetica, sans-serif"><text x="47" y="33" fill="#8ddcf0" font-size="15" letter-spacing="1.6" font-weight="bold">RECENT PUBLIC ACTIVITY · 13 WEEKS</text>''']
    for row,label in ((1,"M"),(3,"W"),(5,"F")):
        parts.append(f'<text x="29" y="{gy+row*step+17}" text-anchor="middle" fill="#92a9c1" font-size="12">{label}</text>')
    points=[]
    for col in range(13):
        for row in range(7):
            day=start+timedelta(days=col*7+row)
            n=counts[day]; level=0 if not n else min(4,1+(n-1)//2)
            c=colors[level] if day<=today else "#101b2e"
            parts.append(f'<rect x="{gx+col*step}" y="{gy+row*step}" width="{size}" height="{size}" rx="4" fill="{c}"><title>{day.isoformat()}: {n} public event(s)</title></rect>')
        for row in (range(7) if col%2==0 else range(6,-1,-1)):
            points.append((gx+col*step+size/2,gy+row*step+size/2))
    path="M"+" L".join(f"{x:g} {y:g}" for x,y in points); length=(len(points)-1)*step
    parts.append(f'''<g class="motion"><path d="{path}" fill="none" stroke="url(#trace)" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="65 {length-65}"><animate attributeName="stroke-dashoffset" from="0" to="-{length}" dur="25s" repeatCount="indefinite"/></path><circle r="5" fill="#dcffff"><animateMotion path="{path}" dur="25s" repeatCount="indefinite"/></circle></g>
<path d="M477 58V265" stroke="#4c7488" stroke-opacity=".45"/><text x="509" y="76" fill="#6cdef0" font-size="17" font-weight="bold">PUBLIC GITHUB EVENTS</text><text x="509" y="130" font-size="48" font-weight="bold" fill="#edfaff">{total}</text><text x="509" y="152" font-size="15" fill="#adc4d8">Recent events returned by GitHub</text><text x="789" y="130" font-size="48" font-weight="bold" fill="#edfaff">{active}</text><text x="789" y="152" font-size="15" fill="#adc4d8">Active days</text><text x="509" y="197" font-size="15" fill="#9bbed0">Public events only · Profile repo excluded</text><text x="509" y="221" font-size="15" fill="#9bbed0">Not the native contribution calendar</text><text x="509" y="251" font-size="14" fill="#ffcb8d">Refreshed {today.isoformat()} (UTC)</text></g></svg>''')
    return "\n".join(parts)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--input",type=Path)
    args=p.parse_args()
    data=json.loads(args.input.read_text()) if args.input else fetch()
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(render(data,datetime.now(timezone.utc).date()),encoding="utf-8")
