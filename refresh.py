"""Refresh the public README graphics. No dependencies outside Python 3.11+."""
from pathlib import Path
from datetime import datetime, date, timedelta, timezone
from collections import Counter
from html import escape
from urllib.request import Request, urlopen
import math, json, os, re, sys, shutil
from zoneinfo import ZoneInfo
from concurrent.futures import ThreadPoolExecutor

ROOT=Path(__file__).parent
OWNER="umairahmadx"
BUILD_WORKFLOWS = {
    "dexor": "ci.yml",
    "flashshare": "android-apk.yml",
    "telstorage": "flutter_ci.yml",
}
APPS = list(BUILD_WORKFLOWS)
IST=ZoneInfo("Asia/Kolkata")

def get(path):
    headers={"User-Agent":"riverside-profile"}
    if os.getenv("GITHUB_TOKEN"):
        headers["Authorization"]="Bearer "+os.environ["GITHUB_TOKEN"]
    with urlopen(Request("https://api.github.com/"+path,headers=headers),timeout=30) as r:
        return json.load(r)

def calendar():
    # Same public heatmap visible to a signed-out visitor. Fail closed on markup changes.
    url=f"https://github.com/users/{OWNER}/contributions"
    with urlopen(Request(url,headers={"User-Agent":"riverside-profile"}),timeout=30) as response:
        page=response.read().decode()
    keys=dict(re.findall(r'data-date="([\d-]+)" id="(contribution-day-component-[\d-]+)"',page))
    counts=dict(re.findall(r'for="(contribution-day-component-[\d-]+)"[^>]*>(No|[0-9,]+) contribution',page))
    days={d:0 if counts[k]=='No' else int(counts[k].replace(',','')) for d,k in sorted(keys.items())}
    if len(days)<360 or sum(days.values())!=int(re.search(r'([\d,]+)\s+contributions?\s+in the last year',page).group(1).replace(',','')):
        raise ValueError("GitHub calendar format changed")
    return days

def detect_stack(slug):
    # Inspect paths only. Avoid downloading source contents or dependencies.
    tree = get(f'repos/{OWNER}/{slug}/git/trees/HEAD?recursive=1')
    paths = [x['path'] for x in tree['tree'] if x['type']=='blob'
             and 'node_modules/' not in x['path'] and not x['path'].startswith('vendor/')]
    tests={'flutter':r'(^|/)pubspec.yaml$', 'dart':r'\.dart$',
           'android':r'(^|/)AndroidManifest.xml$', 'typescript':r'\.tsx?$',
           'cloudflare':r'(^|/)wrangler\.(toml|jsonc?)$',
           'githubactions':r'^\.github/workflows/.*\.ya?ml$'}
    return [k for k,pattern in tests.items() if any(re.search(pattern,p) for p in paths)]

def toolkit(keys):
    icons=json.loads((ROOT/'art/icons.json').read_text())
    labels=['Flutter','Dart','Android','TypeScript','Cloudflare','Actions','Git']
    selected=[(k,label) for k,label in zip(icons,labels) if k in keys]
    widths=[33+len(label)*7.6 for _,label in selected]
    gap=(880-sum(widths))/len(selected)
    x=gap/2
    b=''
    for (k,label),w in zip(selected,widths):
        b+=icons[k].replace('<svg ',f'<svg x="{x:.1f}" y="17" width="25" height="25" ',1)
        b+=txt(round(x+32),35,label,15,WHITE,700)
        x+=gap+w
    return panel(880,59,b)

def build_status(name, branch, sha, tag):
    """Match the default branch tip, excluding PR checks and unrelated workflows."""
    workflow = BUILD_WORKFLOWS[name]
    path = f"repos/{OWNER}/{name}/actions/workflows/{workflow}/runs?head_sha={sha}"
    runs = get(path)["workflow_runs"]
    for run in runs:
        if run["head_sha"] != sha or run["event"] not in ("push", "workflow_dispatch"):
            continue
        ref = run["head_branch"]
        # Flash Share builds Android packages on version tags only.
        if ref == branch or (name == "flashshare" and tag and ref == tag):
            return run["conclusion"] or run["status"]
    return "no build"


def collect():
    repos=[]
    branches={}
    for page in range(1,101):
        rows=get(f"users/{OWNER}/repos?per_page=100&page={page}&type=owner")
        branches.update({r["name"]: r["default_branch"] for r in rows if r["name"] in APPS})
        repos.extend(r['language'] for r in rows if not r['private'] and r['name'].lower()!=OWNER)
        if len(rows)<100: break
    def app(name):
        base=f'repos/{OWNER}/{name}/'
        tag=get(base+'releases/latest')['tag_name'] if name in APPS[:2] else ''
        commits=get(base+'commits?per_page=1')
        return dict(tag=tag,
                    build=build_status(name, branches[name], commits[0]['sha'], tag),
                    log=[[c['commit']['committer']['date'],c['commit']['message'].splitlines()[0],c['sha'][:7]] for c in commits])
    with ThreadPoolExecutor(max_workers=3) as pool:
        apps=dict(zip(APPS,pool.map(app,APPS)))
        stack={'git'}.union(*pool.map(detect_stack,APPS+['livestream','picscan','mergemypdf']))
    return dict(stack=sorted(stack),days=calendar(),languages=dict(Counter(x for x in repos if x)),apps=apps)

PALETTES={
    'dusk':('#181729','#393551','#ffad73','#ff7c93','#b198ff','#30294b'),
    'moonlight':('#101d32','#264361','#70f4db','#60bcff','#a696ff','#223257'),
    'sunrise':('#2c1b33','#543044','#ffca76','#fd8b72','#eb9bd1','#4e2c4b')}
WHITE='#f6f4ff'
MUTED='#bcbad2'
def rect(x,y,w,h,c,r=0):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c}"/>'
def txt(x,y,s,size=16,c=WHITE,b=400,anchor='start',mono=False):
    face='monospace' if mono else 'Arial, Liberation Sans, sans-serif'
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{face}" font-size="{size}" font-weight="{b}" fill="{c}">{escape(str(s))}</text>'
def label(x,y,s,c=WHITE):
    return txt(x,y,s,14,c,700,mono=True)
def panel(w,h,body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'+rect(0,0,w,h,edge,14)+rect(1,1,w-2,h-2,bg,13)+body+'</svg>\n'
def cut(v,n):
    return v if len(v)<=n else v[:n-1].rstrip()+'…'
def stamp(d):
    return date.fromisoformat(d[:10]).strftime('%d %b')
def release(app,info):
    dx=app=='dexor'
    name,sub=('Dexor','Offline developer tools') if dx else ('Flash Share','Temporary file links')
    icon=rect(18,19,54,54,lilac if dx else accent,13)
    icon+=txt(45,53,'{ }',23,bg,700,'middle',True) if dx else f'<path d="M48 28L30 49H43L40 65L60 42H47Z" fill="{bg}"/>'
    body=icon+txt(88,40,name,21,WHITE,700)+txt(88,64,sub,16,MUTED)
    body+=txt(380,39,cut(info['tag'],12),15,accent,700,'end',True)
    body+=f'<path stroke="{accent}" stroke-width="2" fill="none" d="M394 40l14-14m-14 0h14v14"/>'
    return panel(432,92,body)
def river(days,narrow=False):
    vals=list(days.values())
    best=run=0
    for v in vals:
        run=run+1 if v else 0
        best=max(run,best)
    first=date.fromisoformat(min(days))
    grid=first-timedelta(days=(first.weekday()+1)%7)
    w=(date.fromisoformat(max(days))-grid).days//7+1
    step=636//w
    start=855-w*step
    body=label(22,29,'CONTRIBUTION GHATS',accent)+txt(21,86,sum(vals),51,WHITE,700)
    body+=txt(23,108,'in the past year',16,MUTED)
    body+=txt(23,147,str(sum(v>0 for v in vals))+' active days',17,WHITE,700)+txt(23,171,f'{best}-day best streak',16,MUTED)
    body+=txt(854,29,'ONE WINDOW PER DAY',13,MUTED,700,'end',True)
    if narrow:
        body=label(18,27,'CONTRIBUTION GHATS',accent)+txt(18,57,f'{sum(vals)} contributions this past year',19,WHITE,700)
        body+=txt(18,80,f'{sum(v>0 for v in vals)} active days   ·   {best}-day best streak',16,MUTED)
        body+='<g transform="translate(-119 79) scale(.63)">'
    for j in range(w):
        x=start+j*step
        # A roof above each group of weeks, and lit windows for active days.
        roof=9+(j*13%5)*2 if j%6==0 else (j//3*13)%14+2
        body+=rect(x,65-roof,step,roof+84,dim)
        if j%6==0:
            for m in range(5): body+=rect(x+m,65-roof-3*m,step-2*m,3,dim)
            body+=rect(x+5,44-roof,1,12,edge)+rect(x+6,44-roof,5,3,hot)
        for k in range(7):
            d=grid+timedelta(days=j*7+k)
            n=days.get(d.isoformat())
            if n is None: continue
            color=bg if n==0 else lilac if n==1 else hot if n<5 else accent if n<9 else '#fff5ad'
            body+=rect(x+2,65+k*12,step-4,9,color,1)
            if n: body+=rect(x+1+(k%4),154+k*4,6,2,color)
        if j%2==0: body+=rect(x,159+j*5%17,14,2,edge)
    body+=f'<g><animateTransform attributeName="transform" type="translate" values="{start+12} 0;785 0;{start+12} 0" dur="44s" repeatCount="indefinite"/>'
    body+=f'<path fill="{bg}" d="M-2 148h54v24H-2z"/><path fill="{lilac}" d="M0 158h48l-7 7H6zM12 149h20l4 4H9zM13 153h2v5h-2zM30 153h2v5h-2z"/>'
    body+=rect(22,154,4,4,accent)+rect(10,168,24,2,edge)+'</g>'
    if narrow: return panel(432,209,body+"</g>")
    return panel(880,195,body)
def insights(days,langs):
    counts=Counter()
    for d,n in days.items():counts[date.fromisoformat(d).weekday()]+=n
    b=label(22,29,'ACTIVITY BY WEEKDAY')
    for i in range(7):
        h=round(77*counts[i]/max(1,max(counts.values())))
        x=30+56*i
        b+=rect(x,134-h,34,h,accent if counts[i]==max(counts.values()) else lilac,4)
        b+=txt(x+17,126-h,counts[i],14,WHITE,700,'middle')+txt(x+17,155,'Mon Tue Wed Thu Fri Sat Sun'.split()[i],14,MUTED,400,'middle')
    l=label(22,29,'PRIMARY LANGUAGES')+txt(410,29,'BY REPO',13,MUTED,700,'end',True)
    total=sum(langs.values())
    grouped=Counter(langs).most_common(4)
    grouped+=[('Other',total-sum(n for _,n in grouped))]
    l+=txt(92,114,total,30,WHITE,700,'middle')
    offset=0
    for i,((name,n),col) in enumerate(zip(grouped,[accent,lilac,'#58b4ff',hot,'#737b9c'])):
        pct=n*100/max(total,1)
        l+=f'<circle cx="92" cy="104" r="49" fill="none" stroke="{col}" stroke-width="14" transform="rotate(-90 92 104)" pathLength="100" stroke-dasharray="{max(0,pct-1.2):.2f} 100" stroke-dashoffset="{-offset:.2f}"/>'
        offset+=pct
        y=62+i*24
        l+=rect(181,y-11,11,11,col,5)+txt(203,y,cut(name,18),16)+txt(405,y,n,16,WHITE,700,'end')
    return panel(432,175,b),panel(432,175,l)
def changes(apps):
    b=label(22,29,'LATEST COMMITS',accent)+txt(853,29,'ONE PER PROJECT',13,MUTED,700,'end',True)
    for i,(name,v) in enumerate(sorted(apps.items(),key=lambda a:a[1]['log'][0][0],reverse=True)):
        d,msg,sha=v['log'][0]
        y=65+i*35
        if i<2:b+=rect(29,y,2,31,edge)
        b+=rect(25,y-10,10,10,[accent,lilac,hot][i],5)+label(48,y,name)+txt(172,y,cut(msg,62),16)+txt(851,y,stamp(d),14,MUTED,400,'end',True)
    return panel(880,158,b)
def builds(apps):
    b=label(22,31,'DEFAULT BRANCH CI')
    for i,(name,v) in enumerate(apps.items()):
        x=204+i*222
        state=v['build']
        col={'success':'#69e4b0','failure':'#ff899c'}.get(state,accent)
        b+=rect(x,20,10,10,col,5)+txt(x+17,31,name,16,WHITE,700)+txt(x+108,31,cut(state.replace('_',' '),12),14,col)
    return panel(880,51,b)
def narrow_changes(apps):
    import textwrap
    b=label(19,29,'LATEST COMMITS',accent)
    for i,(name,v) in enumerate(sorted(apps.items(),key=lambda a:a[1]['log'][0][0],reverse=True)):
        d,msg,_=v['log'][0]
        y=62+i*74
        b+=label(19,y,name)+txt(410,y,stamp(d),14,MUTED,400,'end',True)
        for k,line in enumerate(textwrap.wrap(msg,width=42,max_lines=2,placeholder="…")):
            b+=txt(19,y+21+19*k,line,16)
    return panel(432,272,b)
def narrow_builds(apps):
    b=label(19,28,'DEFAULT BRANCH CI')
    for i,(name,v) in enumerate(apps.items()):
        y=58+27*i
        state=v['build']
        col={'success':'#69e4b0','failure':'#ff899c'}.get(state,accent)
        b+=rect(19,y-10,11,11,col,5)+txt(40,y,name,16,WHITE,700)+txt(410,y,state.replace('_',' '),15,col,400,'end')
    return panel(432,132,b)

def local_theme(hour):
    return 'sunrise' if 6<=hour<16 else 'dusk' if 16<=hour<19 else 'moonlight'
def render(data,theme,out):
    global bg,edge,accent,hot,lilac,dim
    bg,edge,accent,hot,lilac,dim=PALETTES[theme]
    out.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(ROOT/'art'/(theme+'.gif'),out/'banner.gif')
    (out/'palette.txt').write_text(theme)
    apps=data['apps']
    cards={k:release(k,apps[k]) for k in APPS[:2]}
    cards['stack']=toolkit(data['stack'])
    cards['ghats']=river(data['days'])
    cards['week'],cards['languages']=insights(data['days'],data['languages'])
    cards['commits']=changes(apps)
    cards['checks']=builds(apps)
    cards['ghats-small']=river(data['days'],True)
    cards['commits-small']=narrow_changes(apps)
    cards['checks-small']=narrow_builds(apps)
    for k,card in cards.items():
        (out/(k+'.svg')).write_text(card)
if __name__=='__main__':
    render(collect(),local_theme(datetime.now(IST).hour),ROOT/'cards')
