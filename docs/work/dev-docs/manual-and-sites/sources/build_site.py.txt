#!/usr/bin/env python3
"""Build the Dutch manual as a small static site (standard library only).

Usage: python3 build_site.py [--src nl] [--out site]
Reads the Markdown pages in nl/, inlines the SVG diagrams of nl/img/, picks up the
illustrations of codex-jobs/<Name>Result/ (a placeholder box when a picture does not
exist yet), and writes one HTML file per page with a left navigation, previous and
next links, collapsible details, light and dark themes, and print styles.
"""
import argparse
import html
import json
import pathlib
import re
import shutil

HERE = pathlib.Path(__file__).resolve().parent
CODEX = pathlib.Path("/home/maikel/projects/maikelsoft-skills/codex-jobs")

# Section order of the navigation. Each entry: (section title, [page paths without .md]).
SECTIONS = [
    ("Start", ["00-start"]),
    ("Zo werkt het", ["01-hoe-het-werkt", "02-de-backlog", "03-de-overdracht"]),
    ("Werkprocessen", ["05-kies-je-werkproces", "werkprocessen/kanban", "werkprocessen/scrum-ai",
                       "werkprocessen/scrumban", "werkprocessen/agile", "werkprocessen/autonoom"]),
    ("Leren door te doen", ["06-eerste-item"]),
    ("Zo doe je het", ["howto/project-inrichten", "howto/harde-checks-aanzetten", "howto/bug-melden", "howto/hotfix"]),
    ("Git", ["git/overzicht", "git/integratiemethode", "git/branch-bijwerken", "git/worktrees", "git/werkwijzen",
             "git/bug-en-hotfix", "git/terugdraaien", "git/forks"]),
    ("Rollen (naslag)", ["04-rollen", "rollen/product-owner", "rollen/business-analyst", "rollen/ux-designer",
                         "rollen/developer", "rollen/tech-lead", "rollen/test-engineer", "rollen/qa-engineer",
                         "rollen/security-engineer", "rollen/devops-engineer", "rollen/release-manager", "rollen/sre",
                         "rollen/flow-lead", "rollen/technical-writer", "rollen/ai-agent"]),
    ("Naslag", ["naslag/statussen", "naslag/beslissingswoorden", "naslag/harde-checks", "naslag/metrieken",
                "naslag/begrippen"]),
    ("Over deze handleiding", ["99-verantwoording"]),
]

NO_V1 = {"04Backlog"}  # image review: never use the first 04Backlog result

# The signs in each illustration (owner decision D1, image briefs in codex-jobs/<Name>.md and
# <Name>V2.md). The site writes one short line per sign in the caption and in the alt text.
# Version 1 shows the AI agent as a small grey block with a blue dot; version 2 as a small robot.
# 04Backlog used its two rounds: its accepted V2 result still shows the grey block.
SIGNS = {
    "01Cover": ["agent", "hexagon", "mood"],
    "02TeamAndAgent": ["agent"],
    "03HumanDecides": ["agent", "hexagon"],
    "04Backlog": ["agent"],
    "05ChooseProcess": ["agent", "hexagon", "colours"],
    "06Kanban": ["agent", "octagon-v1"],
    "07ScrumAI": ["agent"],
    "08Scrumban": ["agent"],
    "09Agile": ["agent"],
    "10Autonomous": ["agent", "hexagon"],
    "11Handover": ["agent", "hexagon"],
    "12Improve": ["agent"],
}
OLD_AGENT = {"04Backlog"}  # these V2 results still show the grey block
SIGN_TEXT = {
    "agent-block": "Het kleine grijze blok met de blauwe stip is de AI-agent.",
    "agent-robot": "De kleine robot is de AI-agent.",
    "hexagon": "De zwarte zeshoek is een besluit van een mens.",
    "octagon-v1": "Het zwarte achthoekige teken op een kaart heeft geen betekenis.",
    "colours": ("Elke kleur is één werkproces: groen Kanban, blauw Scrum met AI, paars Scrumban, "
                "oranje Standaard Agile en geel Autonoom."),
    "mood": "Het bord in dit beeld is een sfeerbeeld, geen bord van een werkproces.",
}


def pick_illustration(name):
    """Return (path, version). A V2 result wins when <Name>V2-preferred.png exists; else the V1 file."""
    v2 = CODEX / (name + "V2Result") / (name + "V2-preferred.png")
    if v2.exists():
        return v2, 2
    if name in NO_V1:
        return None, 0
    folder = CODEX / (name + "Result")
    for cand in (folder / (name + "-preferred.png"), folder / "image.png"):
        if cand.exists():
            return cand, 1
    return None, 0


def sign_lines(name, version):
    out = []
    for s in SIGNS.get(name, []):
        if s == "agent":
            s = "agent-robot" if version == 2 and name not in OLD_AGENT else "agent-block"
        if s == "octagon-v1" and version != 1:
            continue
        out.append(SIGN_TEXT[s])
    return out

FONT = '"Segoe UI", "Noto Sans", "Helvetica Neue", Arial, "Liberation Sans", sans-serif'

CSS = """
:root{--bg:#FFFFFF;--surface:#F5F6F8;--text:#1B1F24;--muted:#4B5563;--line:#6B7280;--soft:#D9DCE1;
--link:#0B57D0;--accent:#0072B2;--accent-fill:#E0EEF6;--ok:#007A5A;--ok-fill:#E0EFEB;--warn:#8F6100;--warn-fill:#F2ECE0;
--code:#EEF0F3;color-scheme:light}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#0F1318;--surface:#1A2028;--text:#E8EAED;--muted:#A8B0BB;
--line:#8B95A3;--soft:#2B323C;--link:#8AB4F8;--accent:#56B4E9;--accent-fill:#1C303E;--ok:#2FC29A;--ok-fill:#15322F;--warn:#E69F00;
--warn-fill:#362C14;--code:#222A34;color-scheme:dark}}
:root[data-theme=dark]{--bg:#0F1318;--surface:#1A2028;--text:#E8EAED;--muted:#A8B0BB;--line:#8B95A3;--soft:#2B323C;
--link:#8AB4F8;--accent:#56B4E9;--accent-fill:#1C303E;--ok:#2FC29A;--ok-fill:#15322F;--warn:#E69F00;--warn-fill:#362C14;--code:#222A34;color-scheme:dark}
*{box-sizing:border-box}
html{font-size:17px}
body{margin:0;background:var(--bg);color:var(--text);font-family:FONT;line-height:1.6}
a{color:var(--link)}
a:focus-visible,button:focus-visible,input:focus-visible,summary:focus-visible{outline:3px solid var(--link);outline-offset:2px;border-radius:4px}
.skip{position:absolute;left:-999px}.skip:focus{left:12px;top:12px;background:var(--bg);padding:8px;z-index:9}
.top{display:flex;align-items:center;gap:16px;padding:12px 24px;border-bottom:1px solid var(--soft);position:sticky;top:0;background:var(--bg);z-index:5}
.brand{font-weight:700;text-decoration:none;color:var(--text);font-size:1.05rem}
.brand span{color:var(--muted);font-weight:400}
.top .sp{flex:1}
.pill{background:var(--surface);color:var(--text);border:1px solid var(--line);border-radius:999px;padding:6px 14px;font:inherit;font-size:.85rem;cursor:pointer}
.layout{display:grid;grid-template-columns:290px minmax(0,1fr);max-width:1400px;margin:0 auto}
nav.side{padding:20px 16px 40px 24px;border-right:1px solid var(--soft);position:sticky;top:57px;height:calc(100vh - 57px);overflow:auto}
nav.side h2{font-size:.75rem;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);margin:22px 0 6px}
nav.side ul{list-style:none;margin:0;padding:0}
nav.side li a{display:block;padding:4px 10px;border-radius:8px;text-decoration:none;color:var(--text);font-size:.92rem;line-height:1.35}
nav.side li a:hover{background:var(--surface)}
nav.side li a[aria-current]{background:var(--accent-fill);color:var(--text);font-weight:650;box-shadow:inset 3px 0 0 var(--accent)}
nav.side li.sub a{padding-left:22px;font-size:.88rem}
.search{width:100%;padding:8px 12px;border:1px solid var(--line);border-radius:10px;background:var(--bg);color:var(--text);font:inherit;font-size:.9rem}
.navtoggle{display:none}
.pill{white-space:nowrap}
main{padding:28px 48px 60px;max-width:1120px;min-width:0}
main>.kort,main>.let,main>.tip,main>details,main>figure.illu{max-width:820px}
main.wide{max-width:none}
.crumb{color:var(--muted);font-size:.85rem;margin-bottom:4px}
h1{font-size:2rem;line-height:1.2;margin:.2em 0 .5em}
h2{font-size:1.4rem;margin:1.8em 0 .5em;padding-top:.4em;border-top:1px solid var(--soft)}
h3{font-size:1.12rem;margin:1.4em 0 .4em}
h4{font-size:1rem;margin:1.2em 0 .3em}
p,li{max-width:72ch}
ol,ul{padding-left:1.5em}
li{margin:.25em 0}
li .more{display:block;margin-top:.35em;color:var(--muted)}
ol>li::marker{font-weight:700;color:var(--accent)}
code{background:var(--code);padding:.08em .35em;border-radius:5px;font-size:.9em;font-family:ui-monospace,"Cascadia Mono","DejaVu Sans Mono",monospace}
pre{background:var(--code);padding:14px 16px;border-radius:10px;overflow:auto;font-size:.88rem;line-height:1.45;max-width:100%}
pre code{background:none;padding:0}
blockquote{margin:1em 0;padding:.6em 1em;border-left:4px solid var(--line);background:var(--surface);border-radius:0 10px 10px 0}
.kort{border:1px solid var(--accent);background:var(--accent-fill);border-radius:14px;padding:14px 20px 10px;margin:0 0 1.6em}
.kort .kop{font-weight:700;display:flex;align-items:center;gap:8px;margin:0 0 .3em;color:var(--text)}
.kort .kop::before{content:"";width:10px;height:10px;border-radius:50%;background:var(--accent);display:inline-block}
.kort ul,.kort ol{margin:.2em 0 .4em}
.let{border:1px solid var(--warn);background:var(--warn-fill);border-radius:12px;padding:10px 16px;margin:1em 0}
.tip{border:1px solid var(--ok);background:var(--ok-fill);border-radius:12px;padding:10px 16px;margin:1em 0}
.tablewrap{overflow-x:auto;margin:1em 0}
table{border-collapse:collapse;font-size:.92rem;min-width:50%}
th,td{border-bottom:1px solid var(--soft);padding:8px 12px;text-align:left;vertical-align:top}
th{background:var(--surface);font-weight:650;border-bottom:2px solid var(--line)}
tbody tr:hover{background:var(--surface)}
details{border:1px solid var(--soft);border-radius:12px;padding:6px 16px;margin:1em 0;background:var(--bg)}
details[open]{padding-bottom:12px}
details.desc{margin-top:-.4em;font-size:.92rem;border-style:dashed}
summary{cursor:pointer;font-weight:650;padding:6px 0;list-style:none;display:flex;gap:8px;align-items:center}
summary::-webkit-details-marker{display:none}
summary::before{content:"";width:8px;height:8px;border-right:2px solid var(--text);border-bottom:2px solid var(--text);transform:rotate(-45deg);transition:transform .15s;flex:none}
details[open]>summary::before{transform:rotate(45deg)}
figure{margin:1.4em 0}
figure.dia .scroll{overflow-x:auto;border:1px solid var(--soft);border-radius:14px;background:var(--bg)}
figure.dia svg{display:block;width:100%;height:auto}
figure.dia .scroll{width:max-content;max-width:100%}
figure.dia .inner{max-width:none}
figure.dia .hint{display:none;font-size:.85rem;color:var(--text);margin:6px 0 0;font-weight:600}
figure.dia.overflow .hint{display:block}
figure.dia.overflow .scroll{box-shadow:inset -14px 0 10px -10px rgba(0,0,0,.25)}
figcaption.ai span{display:block;font-size:.8rem;margin-top:2px}
code{overflow-wrap:anywhere}
.results{list-style:none;margin:6px 0 0;padding:0}
.results li{margin:0;padding:6px 8px;border-bottom:1px solid var(--soft);font-size:.85rem;max-width:none}
.results li a{font-weight:650}
.results li small{display:block;color:var(--muted)}
.let .kop,.tip .kop{font-weight:700;margin:0 0 .2em}
figcaption{color:var(--muted);font-size:.9rem;margin-top:8px;max-width:72ch}
figure.illu img{width:100%;height:auto;display:block}
figure.illu .panel{background:#F3F4F6;border-radius:16px;padding:12px}
:root[data-theme=dark] figure.illu .panel{filter:brightness(.88)}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]) figure.illu .panel{filter:brightness(.88)}}
figure.illu img{max-height:360px;object-fit:contain}
figure.illu .panel img{border-radius:10px}
.placeholder{border:2px dashed var(--line);border-radius:16px;background:var(--surface);aspect-ratio:16/7;display:flex;
flex-direction:column;align-items:center;justify-content:center;color:var(--muted);text-align:center;padding:16px}
.placeholder b{color:var(--text);font-size:1rem}
.pager{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-top:3em;border-top:1px solid var(--soft);padding-top:1.2em}
.pager a{display:block;border:1px solid var(--soft);border-radius:12px;padding:10px 14px;text-decoration:none}
.pager a:hover{border-color:var(--link)}
.pager small{display:block;color:var(--muted)}
.pager .next{text-align:right;grid-column:2}
.meta{color:var(--muted);font-size:.8rem;margin-top:2em}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:12px;margin:1em 0;padding:0;list-style:none}
.cards li{border:1px solid var(--soft);border-radius:12px;padding:10px 14px;margin:0;max-width:none}
.cards li a{font-weight:650}
@media (max-width:900px){
 html{font-size:16px}
 .layout{display:block}
 nav.side{position:static;height:auto;border-right:0;border-bottom:1px solid var(--soft);padding:8px 16px;display:none}
 nav.side.open{display:block}
 .navtoggle{display:inline-block}
 main{padding:20px 18px 48px}
 h1{font-size:1.6rem}
 .top{padding:10px 16px}
 .brand span{display:none}
 .brand{font-size:.95rem;line-height:1.2}
 .pill{padding:6px 10px;font-size:.8rem;white-space:nowrap}
 .pager{grid-template-columns:1fr}
 .top{flex-wrap:wrap;gap:8px}
 .top .sp{display:none}
 nav.side li a{padding:10px 10px}
 .pager .next{grid-column:1}
}
@media print{
 .top,nav.side,.pager,.pill,.search{display:none!important}
 .layout{display:block}
 main{padding:0;max-width:none}
 body{background:#fff;color:#000;font-size:11pt}
 a{color:#000}
 details{border:0;padding:0}
 summary::before{display:none}
 figure.dia .scroll{overflow:visible;border:0}
 h2{break-after:avoid}
 figure,table{break-inside:avoid}
}
""".replace("FONT", FONT)

JS = """
(function(){
 var KEY='wp-theme', root=document.documentElement;
 function apply(t){
  if(t==='light'||t==='dark'){root.setAttribute('data-theme',t);}else{root.removeAttribute('data-theme');}
  document.querySelectorAll('svg.dg').forEach(function(s){s.classList.remove('dg-dark','dg-light');
   if(t==='light'||t==='dark'){s.classList.add('dg-'+t);}});
  var b=document.getElementById('themebtn');
  if(b){b.textContent= t==='dark'?'Thema: donker':(t==='light'?'Thema: licht':'Thema: automatisch');}
 }
 var t=null; try{t=localStorage.getItem(KEY);}catch(e){}
 apply(t);
 document.addEventListener('DOMContentLoaded',function(){
  apply(t);
  var b=document.getElementById('themebtn');
  if(b){b.addEventListener('click',function(){t= t==='light'?'dark':(t==='dark'?null:'light');
   try{t?localStorage.setItem(KEY,t):localStorage.removeItem(KEY);}catch(e){} apply(t);});}
  var nt=document.querySelector('.navtoggle'), nav=document.querySelector('nav.side');
  if(nt&&nav){nt.addEventListener('click',function(){var o=nav.classList.toggle('open');nt.setAttribute('aria-expanded',o);});}
  var q=document.querySelector('.search'), res=document.querySelector('.results');
  function load(cb){ if(window.SEARCH){cb();return;} var sc=document.createElement('script');
   sc.src=q.getAttribute('data-index'); sc.onload=cb; document.head.appendChild(sc); }
  function run(){ var v=q.value.toLowerCase().trim(); res.innerHTML='';
   nav.querySelectorAll('section').forEach(function(s){s.hidden=!!v;});
   if(!v){return;} var words=v.split(/\\s+/), up=q.getAttribute('data-up'), n=0;
   window.SEARCH.forEach(function(p){ var hay=(p.t+' '+p.h+' '+p.x).toLowerCase();
    if(words.every(function(w){return hay.indexOf(w)>=0;}) && n<25){ n++;
     var i=p.x.toLowerCase().indexOf(words[0]), snip= i>=0 ? p.x.slice(Math.max(0,i-50), i+90) : p.h.slice(0,120);
     var li=document.createElement('li'), a=document.createElement('a'); a.href=up+p.u; a.textContent=p.t;
     var sm=document.createElement('small'); sm.textContent=snip; li.appendChild(a); li.appendChild(sm); res.appendChild(li);} });
   if(!n){res.innerHTML='<li>Geen pagina gevonden.</li>';} }
  if(q){q.addEventListener('input',function(){load(run);}); q.addEventListener('focus',function(){load(function(){});});}
  function fit(){document.querySelectorAll('figure.dia').forEach(function(f){var s=f.querySelector('.scroll');
   f.classList.toggle('overflow', s.scrollWidth > s.clientWidth + 1);});}
  fit(); window.addEventListener('resize', fit);
  window.addEventListener('beforeprint',function(){document.querySelectorAll('details').forEach(function(d){d.setAttribute('open','');});});
 });
})();
"""


def slug(text):
    s = re.sub(r"<[^>]+>", "", text).lower()
    s = re.sub(r"[^a-z0-9\u00e0-\u00ff -]", "", s).strip().replace(" ", "-")
    return re.sub(r"-+", "-", s)


def inline(text):
    codes = []

    def keep(m):
        codes.append("<code>" + html.escape(m.group(1)) + "</code>")
        return "\x00%d\x00" % (len(codes) - 1)

    text = re.sub(r"\x60([^\x60]+)\x60", keep, text)
    text = html.escape(text, quote=False)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", text)

    def link(m):
        label, url = m.group(1), m.group(2)
        if not re.match(r"[a-z]+:", url):
            url = re.sub(r"\.md(#|$)", r".html\1", url)
        ext = ' rel="noopener"' if url.startswith("http") else ""
        return '<a href="%s"%s>%s</a>' % (url, ext, label)

    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, text)
    return re.sub(r"\x00(\d+)\x00", lambda m: codes[int(m.group(1))], text)


class Page:
    def __init__(self, rel, src):
        self.rel = rel
        raw = src.read_text(encoding="utf-8")
        self.meta = {}
        if raw.startswith("---\n"):
            end = raw.index("\n---\n", 4)
            for line in raw[4:end].splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    self.meta[k.strip()] = v.strip().strip('"')
            raw = raw[end + 5:]
        self.md = raw
        m = re.search(r"^# (.+)$", raw, re.M)
        self.title = m.group(1).strip() if m else rel
        self.nav = self.meta.get("nav", self.title)


class Renderer:
    def __init__(self, page, depth, img_dir, out_dir):
        self.page, self.depth, self.img_dir, self.out = page, depth, img_dir, out_dir
        self.fig = 0
        self.missing = []

    def up(self):
        return "../" * self.depth

    def figure(self, alt, path, caption):
        name = pathlib.Path(path).name
        if path.startswith("illustraties/") or "/illustraties/" in path:
            return self.illustration(alt, pathlib.Path(name).stem, caption)
        svg_file = self.img_dir / name
        if not svg_file.exists():
            self.missing.append(name)
            return '<div class="placeholder"><b>%s</b>diagram ontbreekt</div>' % html.escape(name)
        self.fig += 1
        svg = svg_file.read_text(encoding="utf-8")
        svg = re.sub(r"<\?xml[^>]*>", "", svg).strip()
        pre = "f%d-" % self.fig
        svg = re.sub(r'id="([^"]+)"', lambda m: 'id="%s%s"' % (pre, m.group(1)), svg)
        svg = re.sub(r'url\(#([^)]+)\)', lambda m: "url(#%s%s)" % (pre, m.group(1)), svg)
        svg = re.sub(r'aria-labelledby="[^"]*"', 'aria-label="%s" aria-describedby="%sdg-desc"' % (html.escape(alt), pre), svg, count=1)
        w = re.search(r'viewBox="0 0 ([0-9.]+) ([0-9.]+)"', svg)
        natural = float(w.group(1)) if w else 900
        minw = int(natural * 0.62)
        cap = "<figcaption>%s</figcaption>" % inline(caption) if caption else ""
        return ('<figure class="dia"><div class="scroll" role="region" tabindex="0" aria-label="Diagram, schuif opzij als het niet past">'
                '<div class="inner" style="width:%dpx">%s</div></div><p class="hint">Het diagram is breder dan je scherm. Schuif het in het kader opzij.</p>%s</figure>' % (int(natural), svg, cap))

    def illustration(self, alt, name, caption):
        pic, version = pick_illustration(name)
        signs = sign_lines(name, version)
        text = " ".join(([caption] if caption else []) + signs)
        cap = ('<figcaption class="ai">' + ((inline(text) + " ") if text else "")
               + "<span>Illustratie gemaakt met AI.</span></figcaption>")
        full_alt = " ".join([alt] + signs)
        if pic:
            dest = self.out / "illustraties" / (name + ".png")
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(pic, dest)
            return '<figure class="illu"><div class="panel"><img src="%sillustraties/%s.png" alt="%s" loading="lazy"></div>%s</figure>' % (
                self.up(), name, html.escape(full_alt), cap)
        return ('<figure class="illu"><div class="placeholder" role="img" aria-label="%s"><b>Illustratie: %s</b>'
                'De illustratie volgt.</div></figure>' % (html.escape(full_alt), html.escape(name)))

    def table(self, rows):
        def cells(r):
            r = r.strip()
            if r.startswith("|"):
                r = r[1:]
            if r.endswith("|"):
                r = r[:-1]
            return [c.strip() for c in re.split(r"(?<!\\)\|", r)]
        head = cells(rows[0])
        body = [cells(r) for r in rows[2:]]
        out = ['<div class="tablewrap"><table><thead><tr>']
        out += ["<th>%s</th>" % inline(c) for c in head]
        out.append("</tr></thead><tbody>")
        for r in body:
            out.append("<tr>" + "".join("<td>%s</td>" % inline(c.replace("\\|", "|")) for c in r) + "</tr>")
        out.append("</tbody></table></div>")
        return "".join(out)

    def lists(self, lines):
        # lines: list items with indentation; supports 2 levels and continuation lines.
        out, stack = [], []
        newpara = False
        for ln in lines:
            if ln == "":
                newpara = True
                continue
            m = re.match(r"^(\s*)([-*]|\d+[.)]|[a-z][.)])\s+(.*)$", ln)
            if not m:
                if out and out[-1].endswith("</li>"):
                    sep = '<span class="more">' if newpara else " "
                    end = "</span>" if newpara else ""
                    out[-1] = out[-1][:-5] + sep + inline(ln.strip()) + end + "</li>"
                newpara = False
                continue
            newpara = False
            ind = len(m.group(1))
            kind = "ul" if m.group(2) in "-*" else "ol"
            if m.group(2)[0].isalpha() and kind == "ol":
                kind = "ola"
            while stack and stack[-1][0] > ind:
                out.append("</%s></li>" % stack.pop()[1][:2])
            if not stack or stack[-1][0] < ind:
                if stack and out and out[-1].endswith("</li>"):
                    out[-1] = out[-1][:-5]
                tag = "ol" if kind.startswith("ol") else "ul"
                attr = ' type="a"' if kind == "ola" else ""
                out.append("<%s%s>" % (tag, attr))
                stack.append((ind, tag))
            out.append("<li>%s</li>" % inline(m.group(3)))
        while stack:
            tag = stack.pop()[1]
            out.append("</%s>" % tag + ("</li>" if stack else ""))
        return "".join(out)

    def blocks(self, md):
        lines = md.splitlines()
        out, i, para = [], 0, []

        def flush():
            if para:
                out.append("<p>%s</p>" % inline(" ".join(para)))
                para.clear()

        while i < len(lines):
            ln = lines[i]
            s = ln.strip()
            if not s:
                flush(); i += 1; continue
            if s.startswith("\x60\x60\x60"):
                flush()
                j = i + 1
                while j < len(lines) and not lines[j].strip().startswith("\x60\x60\x60"):
                    j += 1
                out.append("<pre><code>%s</code></pre>" % html.escape("\n".join(lines[i + 1:j])))
                i = j + 1; continue
            m = re.match(r"^(#{1,4}) (.+)$", s)
            if m:
                flush()
                lvl, txt = len(m.group(1)), m.group(2)
                out.append('<h%d id="%s">%s</h%d>' % (lvl, slug(txt), inline(txt), lvl))
                i += 1; continue
            if s.startswith("<details") or s.startswith("</details") or s.startswith("<summary"):
                flush()
                if s.startswith("<summary"):
                    inner = re.sub(r"</?summary>", "", s)
                    out.append("<summary>%s</summary>" % inline(inner))
                else:
                    out.append(s)
                i += 1; continue
            m = re.match(r'^!\[([^\]]*)\]\(([^)\s]+)(?:\s+"([^"]*)")?\)$', s)
            if m:
                flush()
                out.append(self.figure(m.group(1), m.group(2), m.group(3) or ""))
                i += 1
                if "illustraties/" not in m.group(2):
                    k = i
                    while k < len(lines) and not lines[k].strip():
                        k += 1
                    buf = []
                    while k < len(lines) and lines[k].strip() and not re.match(r"^(#|\||>|!\[|<|[-*] |\d+[.)] )", lines[k].strip()):
                        buf.append(lines[k].strip()); k += 1
                    if buf:
                        out.append('<details class="desc"><summary>Beschrijving van het diagram</summary><p>%s</p></details>' % inline(" ".join(buf)))
                        i = k
                continue
            if s.startswith("|"):
                flush()
                j = i
                while j < len(lines) and lines[j].strip().startswith("|"):
                    j += 1
                out.append(self.table(lines[i:j]))
                i = j; continue
            if s.startswith(">"):
                flush()
                j = i
                buf = []
                while j < len(lines) and lines[j].strip().startswith(">"):
                    buf.append(re.sub(r"^\s*>\s?", "", lines[j]))
                    j += 1
                first = buf[0].strip() if buf else ""
                km = re.match(r"^\*\*(In het kort|Let op|Tip)\*\*:?\s*(.*)$", first)
                if km:
                    cls = {"In het kort": "kort", "Let op": "let", "Tip": "tip"}[km.group(1)]
                    rest = ([km.group(2)] if km.group(2) else []) + buf[1:]
                    out.append('<div class="%s"><p class="kop">%s</p>%s</div>' % (
                        cls, km.group(1), self.blocks("\n".join(rest))))
                else:
                    out.append("<blockquote>%s</blockquote>" % self.blocks("\n".join(buf)))
                i = j; continue
            if re.match(r"^([-*]|\d+[.)])\s+", s):
                flush()
                j = i
                buf = []
                while j < len(lines):
                    t = lines[j]
                    if not t.strip():
                        k = j + 1
                        if k < len(lines) and (re.match(r"^\s*([-*]|\d+[.)]|[a-z][.)])\s+", lines[k]) and
                                               (lines[k].startswith(" ") or re.match(r"^([-*]|\d+[.)])\s", lines[k]))):
                            j += 1; continue
                        if k < len(lines) and lines[k].startswith("  ") and lines[k].strip():
                            buf.append(""); j += 1; continue
                        break
                    if re.match(r"^\s*([-*]|\d+[.)]|[a-z][.)])\s+", t) or t.startswith("  "):
                        if re.match(r"^\s*[a-z][.)]\s+", t) and not t.startswith(" "):
                            break
                        buf.append(t); j += 1; continue
                    break
                out.append(self.lists(buf))
                i = j; continue
            para.append(s)
            i += 1
        flush()
        return "\n".join(out)


def nav_html(pages, current, depth):
    up = "../" * depth
    out = ['<input class="search" type="search" placeholder="Zoek in de handleiding" aria-label="Zoek in de tekst van de handleiding" data-index="%ssearch-index.js" data-up="%s"><ul class="results" aria-live="polite"></ul>' % (up, up)]
    for title, rels in SECTIONS:
        out.append("<section><h2>%s</h2><ul>" % html.escape(title))
        for r in rels:
            p = pages[r]
            cur = ' aria-current="page"' if r == current else ""
            sub = ' class="sub"' if "/" in r and r.split("/")[0] in ("rollen", "werkprocessen") else ""
            out.append('<li%s><a href="%s%s.html"%s>%s</a></li>' % (sub, up, r, cur, html.escape(p.nav)))
        out.append("</ul></section>")
    return "".join(out)


def build(src, out):
    img_dir = src / "img"
    order = [r for _, rels in SECTIONS for r in rels]
    pages = {}
    for r in order:
        f = src / (r + ".md")
        if not f.exists():
            raise SystemExit("missing page: %s" % f)
        pages[r] = Page(r, f)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    (out / "style.css").write_text(CSS, encoding="utf-8")
    (out / "site.js").write_text(JS, encoding="utf-8")
    section_of = {r: t for t, rels in SECTIONS for r in rels}
    report = {"pages": 0, "figures": 0, "missing": []}
    for i, r in enumerate(order):
        p = pages[r]
        depth = r.count("/")
        rd = Renderer(p, depth, img_dir, out)
        body = rd.blocks(p.md)
        report["figures"] += rd.fig
        report["missing"] += rd.missing
        up = "../" * depth
        prev_l = next_l = ""
        if i > 0:
            q = order[i - 1]
            prev_l = '<a class="prev" href="%s%s.html"><small>Vorige</small>%s</a>' % (up, q, html.escape(pages[q].nav))
        if i + 1 < len(order):
            q = order[i + 1]
            next_l = '<a class="next" href="%s%s.html"><small>Volgende</small>%s</a>' % (up, q, html.escape(pages[q].nav))
        meta = p.meta
        metal = ""
        if meta:
            bits = []
            if meta.get("type"):
                bits.append("Soort pagina: " + meta["type"])
            if meta.get("eigenaar"):
                bits.append("Eigenaar: " + meta["eigenaar"])
            if meta.get("gecontroleerd"):
                bits.append("Laatst gecontroleerd: " + meta["gecontroleerd"])
            if meta.get("versie"):
                bits.append("Beschrijft: " + meta["versie"])
            metal = '<p class="meta">%s</p>' % html.escape(" · ".join(bits))
        doc = """<!doctype html>
<html lang="nl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s · Werkprocessen met AI-agents</title>
<link rel="stylesheet" href="%(up)sstyle.css"><script src="%(up)ssite.js"></script></head>
<body><a class="skip" href="#inhoud">Ga naar de inhoud</a>
<header class="top"><button class="pill navtoggle" type="button" aria-expanded="false" aria-controls="nav">Menu</button>
<a class="brand" href="%(up)sindex.html">Werkprocessen met AI-agents <span>· handleiding</span></a><span class="sp"></span>
<button class="pill themebtn" id="themebtn" type="button">Thema: automatisch</button></header>
<div class="layout"><nav class="side" id="nav" aria-label="Hoofdstukken">%(nav)s</nav>
<main id="inhoud"><p class="crumb">%(section)s</p>%(body)s%(meta)s<nav class="pager" aria-label="Vorige en volgende pagina">%(prev)s%(next)s</nav></main></div>
</body></html>""" % {"title": html.escape(p.title), "up": up, "nav": nav_html(pages, r, depth), "body": body,
                     "prev": prev_l, "next": next_l, "section": html.escape(section_of[r]), "meta": metal}
        dest = out / (r + ".html")
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(doc, encoding="utf-8")
        report["pages"] += 1
    (out / "index.html").write_text('<!doctype html><html lang="nl"><head><meta charset="utf-8">'
        '<meta http-equiv="refresh" content="0; url=00-start.html"><title>Werkprocessen met AI-agents</title>'
        '<link rel="canonical" href="00-start.html"></head><body><a href="00-start.html">Naar de handleiding</a></body></html>',
        encoding="utf-8")
    index = []
    for r in order:
        md = pages[r].md
        heads = " ".join(re.findall(r"^#{2,4} (.+)$", md, re.M))
        txt = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", md)
        txt = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", txt)
        txt = re.sub(r"<[^>]+>|[*#>|\x60]|-{3,}", " ", txt)
        txt = re.sub(r"\s+", " ", txt).strip()
        index.append({"t": pages[r].title, "u": r + ".html", "h": heads, "x": txt})
    (out / "search-index.js").write_text("window.SEARCH=" + json.dumps(index, ensure_ascii=False) + ";", encoding="utf-8")
    return report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=str(HERE / "nl"))
    ap.add_argument("--out", default=str(HERE / "site"))
    a = ap.parse_args()
    rep = build(pathlib.Path(a.src), pathlib.Path(a.out))
    print(json.dumps(rep, indent=1))
    return 1 if rep["missing"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
