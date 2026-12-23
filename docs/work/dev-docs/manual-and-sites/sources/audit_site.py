import json, pathlib, sys
from playwright.sync_api import sync_playwright
site=pathlib.Path(sys.argv[1]); out=pathlib.Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
order=[p for p in sorted(site.rglob('*.html')) if p.name!='index.html']
shots=["00-start","02-de-backlog","werkprocessen/kanban","werkprocessen/autonoom","rollen/developer","git/overzicht","git/integratiemethode","git/branch-bijwerken","git/worktrees","git/werkwijzen","git/bug-en-hotfix","git/terugdraaien","git/forks"]
JS="""() => {
 const r={overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth, figs:[]};
 document.querySelectorAll('figure.dia').forEach(f=>{
  const svg=f.querySelector('svg'), box=f.querySelector('.scroll');
  const vb=svg.viewBox.baseVal, sc=svg.getBoundingClientRect().width/vb.width;
  let mn=99; svg.querySelectorAll('text').forEach(t=>{const fs=parseFloat(t.getAttribute('font-size')||getComputedStyle(t).fontSize); mn=Math.min(mn,fs*sc);});
  const cut = box.scrollWidth > box.clientWidth + 1;
  r.figs.push({name: svg.querySelector('title').textContent, scale: +sc.toFixed(3), minText:+mn.toFixed(1), scroll: cut, hint: cut ? getComputedStyle(f.querySelector('.hint')).display!=='none' : null});
 });
 return r; }"""
res={}
with sync_playwright() as p:
    b=p.chromium.launch()
    for w in (1440,768,390,320):
        ctx=b.new_context(viewport={"width":w,"height":900},device_scale_factor=1); pg=ctx.new_page()
        for f in order:
            rel=str(f.relative_to(site))[:-5]
            pg.goto(f.as_uri()); pg.wait_for_timeout(120)
            res.setdefault(str(w),{})[rel]=pg.evaluate(JS)
            if rel in shots:
                pg.screenshot(path=str(out/(rel.replace('/','-')+f"-{w}.png")), full_page=True)
                pg.screenshot(path=str(out/(rel.replace('/','-')+f"-{w}-top.png")))
        ctx.close()
    b.close()
(out/'audit.json').write_text(json.dumps(res,indent=1))
summ={}
for w,pages in res.items():
    figs=[f for p in pages.values() for f in p['figs']]
    summ[w]={"pages_overflow":[k for k,v in pages.items() if v['overflow']>0],"min_text":min(f['minText'] for f in figs),"min_scale":min(f['scale'] for f in figs),
             "figs":len(figs),"scrolling":sum(f['scroll'] for f in figs),"scroll_without_hint":sum(1 for f in figs if f['scroll'] and not f['hint'])}
print(json.dumps(summ,indent=1))
