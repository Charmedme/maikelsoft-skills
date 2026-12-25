"""site_theme: the CSS and the JavaScript of the static profile of doc-site (build_site.py).

The look is the design system of site-rules.md on the tokens of sitetokens.py: the brand-tinted
neutrals, Inter and JetBrains Mono, the radii, the code theme, the header line and the h2 mark, and
the task path (the step circles). The layout is the layout system of references/layout.md, with the
same tokens as layout.css of the scaffold (LAYOUT below): 50rem for the sidebar, 72rem for the TOC column. The script has the theme select, the
menu, the search dialog (Ctrl K and /), the copy button, and the current TOC item. It loads no file
from another host. Python standard library only.
"""
from __future__ import annotations

import re

LATIN = ("U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,"
         "U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD")
LATIN_EXT = ("U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,U+0308,U+0329,U+1D00-1DBF,"
             "U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C0,U+2113,U+2C60-2C7F,U+A720-A7FF")
FONT_FILES = {  # family, weights, files of the @fontsource-variable packages (versions.json "fonts")
    "Inter Variable": ("100 900", "inter-latin-wght-normal.woff2", "inter-latin-ext-wght-normal.woff2"),
    "JetBrains Mono Variable": ("100 800", "jetbrains-mono-latin-wght-normal.woff2",
                                "jetbrains-mono-latin-ext-wght-normal.woff2"),
}


def font_faces() -> str:
    out = []
    for family, (weights, latin, ext) in FONT_FILES.items():
        for name, rng in ((ext, LATIN_EXT), (latin, LATIN)):
            out.append(f"@font-face{{font-family:'{family}';font-style:normal;font-display:swap;font-weight:{weights};"
                       f"src:url(/assets/fonts/{name}) format('woff2-variations');unicode-range:{rng}}}")
    return "\n".join(out) + "\n"


def css(light_roles: str, fallback_faces: str, fonts: bool) -> str:
    """The site CSS: the font faces, the light roles for a browser without JavaScript, and the rules."""
    head = (font_faces() if fonts else "") + fallback_faces
    head += "@media (prefers-color-scheme: light) {\n:root:not([data-theme]) {\n" + light_roles + "}\n}\n"
    return head + LAYOUT + spaced(RULES)


SPACE_REM = {"0.75": 3, "1": 4, "1.25": 5, "1.5": 6, "2": 8, "2.5": 10, "3": 12, "4": 16}


def spaced(rules: str) -> str:
    """The rules with the space tokens in each margin and gap of 0.75rem or more (--ds-space-N of tokens.css, the same
    values). So the layout option density (options.css) changes the static profile as it changes Starlight."""
    def value(m: re.Match) -> str:
        return re.sub(r"(?<![\w.-])(\d+(?:\.\d+)?)rem\b",
                      lambda n: f"var(--ds-space-{SPACE_REM[n.group(1)]})" if n.group(1) in SPACE_REM else n.group(0), m.group(0))
    return re.sub(r"(?<![\w-])(?:margin(?:-[a-z]+)?|(?:row-|column-)?gap):[^;}]+", value, rules)


# The layout tokens of references/layout.md. tests/test_site_layout.py keeps them equal to layout.css of the scaffold.
LAYOUT = """
:root{--ds-gutter:clamp(1rem, 0.5714rem + 2.1429vw, 2.5rem);--ds-measure:calc(32 * var(--ds-text-body));--ds-content-max:60rem;--ds-toc-width:15rem;--ds-card-min:14rem;--ds-cell-min:12rem;--ds-column:var(--ds-measure)}
"""

RULES = """
:root{color-scheme:dark;--ds-header:3.75rem;--ds-mono:var(--sl-font-mono),ui-monospace,monospace}
:root[data-theme='light']{color-scheme:light}
*,*::before,*::after{box-sizing:border-box}
html{scroll-padding-top:calc(var(--ds-header) + 1rem);-webkit-text-size-adjust:100%}
body{margin:0;background:var(--ds-bg);color:var(--ds-text);font-family:var(--sl-font),system-ui,sans-serif;font-size:var(--ds-text-body);line-height:1.7;text-rendering:optimizeLegibility}
a{color:var(--ds-accent);text-decoration-thickness:1px;text-underline-offset:0.2em}
a:hover{text-decoration-thickness:2px}
:focus-visible{outline:2px solid var(--ds-accent);outline-offset:2px;border-radius:var(--ds-radius-control)}
.ds-sr{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;border:0}
.ds-skip{position:absolute;left:1rem;top:-4rem;z-index:50;background:var(--ds-bg);color:var(--ds-accent);padding:0.5rem 1rem;border:2px solid var(--ds-accent);border-radius:var(--ds-radius-control)}
.ds-skip:focus{top:0.5rem}
svg.ds-icon{width:1.25rem;height:1.25rem;flex:none;fill:none;stroke:currentColor;stroke-width:1.75;stroke-linecap:round;stroke-linejoin:round}
/* header: the 3 px accent line on top is the signature of both profiles */
.ds-header{position:sticky;top:0;z-index:30;height:var(--ds-header);display:flex;align-items:center;gap:0.75rem;padding:0 1rem;background:var(--ds-bg);border-top:3px solid var(--ds-accent);border-bottom:1px solid var(--ds-border)}
.ds-brand span:last-child{overflow:hidden;text-overflow:ellipsis}
.ds-brand{display:flex;align-items:center;gap:0.625rem;min-width:0;min-height:2.5rem;color:var(--ds-text);text-decoration:none;font-size:1.0625rem;font-weight:600;letter-spacing:-0.01em;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ds-brand__mark{width:1.75rem;height:1.75rem;flex:none;border-radius:var(--ds-radius-control);background:var(--ds-accent);display:grid;place-items:center}
.ds-brand__mark svg{width:1.125rem;height:1.125rem;stroke:var(--ds-on-accent);fill:none;stroke-width:2.25;stroke-linecap:round}
.ds-header__end{margin-left:auto;display:flex;align-items:center;gap:0.75rem}
.ds-searchbtn{display:flex;align-items:center;gap:0.5rem;height:2.5rem;padding:0 0.75rem;min-width:2.5rem;font:inherit;font-size:0.9375rem;color:var(--ds-muted);background:var(--ds-bg);border:1px solid var(--ds-border-strong);border-radius:var(--ds-radius-control);cursor:pointer;transition:border-color var(--ds-motion)}
.ds-searchbtn:hover{border-color:var(--ds-accent)}
.ds-searchbtn kbd{margin-left:auto}
.ds-header .ds-searchbtn{width:22rem}
@media (max-width:71.99rem){.ds-header .ds-searchbtn{width:16rem}}
.ds-btn{display:inline-flex;align-items:center;gap:0.5rem;height:2.5rem;padding:0 0.75rem;font:inherit;font-size:0.9375rem;font-weight:500;color:var(--ds-text);background:var(--ds-bg);border:1px solid var(--ds-border-strong);border-radius:var(--ds-radius-control);cursor:pointer}
.ds-menubtn{display:none}
.ds-theme{display:flex;align-items:center;gap:0.5rem;font-size:0.875rem;color:var(--ds-muted)}
.ds-theme>.ds-sr{position:static;width:auto;height:auto;margin:0;clip:auto;overflow:visible}
.ds-theme__box{position:relative;display:flex}
.ds-theme select{appearance:none;height:2.5rem;font:inherit;font-size:0.9375rem;color:var(--ds-text);background:var(--ds-bg);border:1px solid var(--ds-border-strong);border-radius:var(--ds-radius-control);padding:0 2rem 0 0.75rem;cursor:pointer}
.ds-theme select:hover{border-color:var(--ds-accent)}
.ds-theme .ds-chev{position:absolute;right:0.625rem;top:50%;width:1rem;height:1rem;margin-top:-0.5rem;pointer-events:none;color:var(--ds-muted)}
kbd{font-family:var(--ds-mono);font-size:0.8125rem;padding:0.05rem 0.375rem;border:1px solid var(--ds-border-strong);border-radius:4px;background:var(--ds-surface);color:var(--ds-text)}
/* layout */
.ds-layout{display:grid;grid-template-columns:17.5rem minmax(0,1fr);min-height:calc(100vh - var(--ds-header));background:linear-gradient(90deg,var(--ds-sidebar-bg,var(--ds-surface)) 0 17.5rem,var(--ds-border) 17.5rem calc(17.5rem + 1px),transparent 0)}
.ds-sidebar{position:sticky;top:var(--ds-header);height:calc(100vh - var(--ds-header));overflow-y:auto;padding:1.5rem 1rem 3rem}
.ds-sidebar ul{list-style:none;margin:0;padding:0}
.ds-sidebar .top-level>li{margin-bottom:1.5rem}
.ds-sidebar .large{display:block;padding:0 0.75rem 0.375rem;font-size:0.8125rem;font-weight:650;color:var(--ds-text);letter-spacing:0.01em}
.ds-sidebar a{display:block;padding:0.375rem 0.75rem;margin:0.0625rem 0;border-radius:var(--ds-radius-control);color:var(--ds-text);text-decoration:none;font-size:var(--ds-text-nav);line-height:1.45;position:relative;transition:background-color var(--ds-motion)}
.ds-sidebar a:hover{background:var(--ds-sunken)}
.ds-sidebar a[data-ds-step]{display:flex;align-items:baseline;gap:0.5rem}.ds-sidebar a[data-ds-step]::before{content:attr(data-ds-step) / '';flex:none;min-width:1.25rem;color:var(--ds-muted);font-size:0.8125rem;font-weight:650;font-variant-numeric:tabular-nums}
.ds-sidebar a[aria-current='page']{background:var(--ds-accent-soft);color:var(--ds-accent);font-weight:600}.ds-sidebar__theme{display:none}
main{min-width:0;padding:2.5rem var(--ds-gutter) 4rem}
.ds-page{display:grid;grid-template-columns:minmax(0,var(--ds-content-max)) var(--ds-toc-width);column-gap:var(--ds-gutter);justify-content:start}
.ds-page:not(:has(>.ds-toc)),.ds-page--narrow{grid-template-columns:minmax(0,var(--ds-content-max))}
.ds-body{container-type:inline-size}
.ds-content>:is(h1,h2,p,.ds-lead,.ds-meta,.ds-crumbs,.ds-tocbar),.ds-body>*,.ds-body>:is(ol,ul)>li>:not(.ds-figure,figure,.ds-code,.ds-table){max-width:var(--ds-measure)}
.ds-body>:is(.ds-table,table,figure,.ds-figure,picture,img,iframe,pre,.ds-code,.ds-cards,.ds-topics),.ds-body>:is(ol,ul):has(>li>.ds-figure),.ds-body>:is(ol,ul):has(>li>.ds-figure)>li{max-width:none}
.ds-notfound .ds-searchbtn{width:100%;max-width:32rem;height:3rem;margin:0.5rem 0 1.5rem}
.ds-content{min-width:0}
.ds-toc{position:sticky;top:calc(var(--ds-header) + 2.5rem);align-self:start;max-height:calc(100vh - 6rem);overflow-y:auto;font-size:0.875rem}
.ds-toc h2,.ds-tocbar summary{font-size:0.8125rem;font-weight:650;color:var(--ds-muted);margin:0 0 0.5rem}
.ds-toc ul,.ds-tocbar ul{list-style:none;margin:0;padding:0;border-left:1px solid var(--ds-border)}
.ds-toc a,.ds-tocbar a{display:block;padding:0.25rem 0 0.25rem 0.875rem;margin-left:-1px;border-left:2px solid transparent;color:var(--ds-muted);text-decoration:none;line-height:1.4}
.ds-toc li.sub a{padding-left:1.625rem}
.ds-toc a:hover{color:var(--ds-text)}
.ds-toc a[aria-current='true']{color:var(--ds-accent);border-left-color:var(--ds-accent)}
.ds-tocbar{display:none;margin:0 0 1.75rem;border-bottom:1px solid var(--ds-border);padding:0 0 0.5rem}
.ds-tocbar summary{margin:0;padding:0.25rem 0;cursor:pointer;font-size:0.9375rem;font-weight:600;color:var(--ds-muted)}
.ds-tocbar ul{margin:0.25rem 0 0.5rem}
/* title block */
.ds-crumbs ol{list-style:none;display:flex;flex-wrap:wrap;gap:0.25rem 0.5rem;margin:0 0 0.75rem;padding:0;font-size:0.875rem;color:var(--ds-muted)}
.ds-crumbs li+li::before{content:'/';color:var(--ds-border-strong);margin-right:0.5rem}
.ds-crumbs a{color:var(--ds-muted);text-decoration:none;display:inline-flex;align-items:center;min-height:1.5rem}
.ds-crumbs a:hover{color:var(--ds-accent);text-decoration:underline}
h1,h2,h3,h4{color:var(--ds-text);font-weight:650;line-height:1.3;text-wrap:balance}
h1{font-size:var(--ds-text-h1);font-weight:700;line-height:1.2;letter-spacing:-0.015em;margin:0 0 0.75rem}
.ds-lead{font-size:var(--ds-text-lead);line-height:1.6;color:var(--ds-text);margin:0 0 1.5rem}
.ds-track-step{margin:0 0 0.25rem;color:var(--ds-muted);font-size:0.875rem;font-weight:600}
.ds-version-banner{margin:0 0 0.75rem;padding:0.5rem 0.75rem;border:1px solid var(--ds-border-strong);border-radius:var(--ds-radius-block);font-size:0.875rem;line-height:1.5;max-width:var(--ds-column)}
.ds-versions{display:flex;gap:0.5rem}.ds-versions ul{display:flex;flex-wrap:wrap;gap:0.25rem 1rem;list-style:none;margin:0;padding:0}
.ds-versions a[aria-current]{font-weight:650;color:var(--ds-text)}
.ds-meta{font-size:0.875rem;color:var(--ds-muted);margin:-0.75rem 0 1.5rem}
.ds-body h2{font-size:var(--ds-text-h2);letter-spacing:-0.01em;margin:3rem 0 0.75rem}
.ds-body h2::before,.ds-start h2::before{content:'';display:block;width:1.75rem;height:3px;border-radius:2px;background:var(--ds-accent);margin-bottom:1.25rem}
.ds-body h3{font-size:var(--ds-text-h3);font-weight:600;line-height:1.35;margin:2rem 0 0.75rem}
.ds-body h4{font-size:1.125rem;margin:1.5rem 0 0.5rem}
.ds-heading{position:relative}.ds-heading>h2,.ds-heading>h3{padding-inline-end:2rem}
.ds-anchor{position:absolute;inset-inline-end:0;bottom:0;display:grid;place-items:center;width:1.5rem;height:1.5rem;color:var(--ds-muted);text-decoration:none;opacity:0}
.ds-heading:hover .ds-anchor,.ds-anchor:focus-visible{opacity:1}
.ds-body p,.ds-body ul,.ds-body ol,.ds-body blockquote{margin:0 0 var(--ds-para-gap)}
.ds-body ul,.ds-body ol{padding-left:1.5rem}
.ds-body li{margin:0.375rem 0}
.ds-body li>p{margin:0.375rem 0}
.ds-body hr{border:0;border-top:1px solid var(--ds-border);margin:2.5rem 0}
.ds-body blockquote{border-left:3px solid var(--ds-border-strong);padding-left:1rem;color:var(--ds-muted)}
.ds-body strong{font-weight:650}
code{font-family:var(--ds-mono);font-size:0.875em}
:not(pre)>code{background:var(--ds-sunken);padding:0.1em 0.35em;border-radius:4px;overflow-wrap:anywhere}
/* summary box and callouts */
.ds-summary{border:1px solid var(--ds-border);border-radius:var(--ds-radius-block);padding:1rem 1.25rem;margin:0 0 2rem;background:var(--ds-surface)}
.ds-summary__label{font-size:0.8125rem;font-weight:650;color:var(--ds-muted);margin:0 0 0.375rem !important}
.ds-summary p{margin:0}
.ds-callout{--c:var(--ds-note);--c-bg:var(--ds-note-bg);border:1px solid color-mix(in srgb,var(--c) 45%,var(--c-bg));background:var(--c-bg);border-radius:var(--ds-radius-block);padding:1rem 1.25rem;margin:1.5rem 0}
.ds-callout--tip{--c:var(--ds-tip);--c-bg:var(--ds-tip-bg)}
.ds-callout--caution{--c:var(--ds-caution);--c-bg:var(--ds-caution-bg)}
.ds-callout--danger{--c:var(--ds-danger);--c-bg:var(--ds-danger-bg)}
.ds-callout__label{display:flex;align-items:center;gap:0.5rem;font-weight:650;color:var(--c);margin:0 0 0.25rem !important}
.ds-callout__label svg{fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
.ds-callout>:last-child{margin-bottom:0}
:root[data-theme='dark'] .ds-callout{background:color-mix(in srgb,var(--c-bg) 65%,var(--ds-bg))}
/* steps: the task path, numbered circles on a 2 px line */
.ds-body ol.ds-steps{list-style:none;padding:0;counter-reset:ds-step;margin:1rem 0 2rem;--ds-step:1.75rem}
.ds-steps>li{counter-increment:ds-step;position:relative;padding:0 0 1.25rem calc(var(--ds-step) + 1rem);margin:0}
.ds-steps>li::before{content:counter(ds-step);position:absolute;left:0;top:0.1rem;width:var(--ds-step);height:var(--ds-step);border-radius:50%;background:var(--ds-accent-soft);color:var(--ds-accent);box-shadow:inset 0 0 0 1px color-mix(in srgb,var(--ds-accent) 40%,transparent);font-size:0.875rem;font-weight:700;display:grid;place-items:center;line-height:1}
.ds-steps>li:not(:last-child)::after{content:'';position:absolute;left:calc(var(--ds-step) / 2 - 1px);top:calc(var(--ds-step) + 0.1rem);bottom:-0.1rem;width:2px;background:color-mix(in srgb,var(--ds-accent) 22%,var(--ds-accent-soft))}
.ds-steps>li>p:not(:first-child){font-size:var(--ds-text-small);color:var(--ds-muted);margin-top:0.25rem}
[data-reader='child'] .ds-body{font-size:var(--ds-text-child)}
[data-reader='child'] .ds-steps{--ds-step:2.25rem}
[data-reader='child'] .ds-steps>li::before{background:var(--ds-accent);color:var(--ds-on-accent);font-size:1rem}
/* tables: a labelled box; a stack of cards on a phone */
.ds-table{overflow-x:auto;margin:1.5rem 0;border:1px solid var(--ds-border);border-radius:var(--ds-radius-block)}
.ds-table table{border-collapse:collapse;width:100%;font-size:var(--ds-text-table);line-height:1.55}
.ds-table th{background:var(--ds-surface);text-align:left;font-weight:650;padding:0.625rem 0.875rem;border-bottom:1px solid var(--ds-border)}
.ds-table td{padding:0.625rem 0.875rem;border-bottom:1px solid var(--ds-border);vertical-align:top;min-width:7.5rem}
.ds-table tr:last-child td{border-bottom:0}
/* code */
.ds-code{margin:1.5rem 0;border:1px solid var(--ds-border);border-radius:var(--ds-radius-block);background:var(--ds-surface);overflow:hidden}
.ds-code__bar{display:flex;align-items:center;justify-content:space-between;gap:1rem;padding:0.25rem 0.375rem 0.25rem 1rem;border-bottom:1px solid var(--ds-border);font-size:0.8125rem;font-weight:600;color:var(--ds-muted)}
.ds-copy{font:inherit;font-weight:500;color:var(--ds-text);background:transparent;border:1px solid transparent;border-radius:var(--ds-radius-control);min-height:1.75rem;padding:0 0.625rem;cursor:pointer}
.ds-copy:hover{border-color:var(--ds-border-strong)}
.ds-code pre{margin:0;padding:0.875rem 1rem;overflow-x:auto;font-family:var(--ds-mono);font-size:var(--ds-text-code);line-height:1.6;color:var(--ds-text)}
.tk-k{color:var(--ds-accent)}.tk-s{color:var(--ds-tip)}.tk-n{color:var(--ds-caution)}.tk-f{color:var(--ds-fn)}.tk-c{color:var(--ds-muted);font-style:italic}
/* figures and diagrams */
.ds-figure{margin:2rem 0}
.ds-figure img,.ds-figure svg{display:block;max-width:100%;height:auto}
.ds-figure figcaption{font-size:var(--ds-text-small);color:var(--ds-muted);margin-top:0.625rem;line-height:1.5}
.ds-figure--screen img{border:1px solid var(--ds-border);border-radius:var(--ds-radius-block);box-shadow:var(--ds-shadow-hover)}
:root[data-theme='dark'] .ds-figure--screen img{border-color:var(--ds-muted)}
:root[data-theme='light'] .ds-figure__dark,:root[data-theme='dark'] .ds-figure__light{display:none}
:root:not([data-theme]) .ds-figure__dark{display:none}
.ds-figure .ds-diagram{width:100%;height:auto}
.ds-figure .ds-diagram--wide{display:none}
@container (min-width:42.5rem){.ds-figure .ds-diagram--wide{display:block}.ds-figure .ds-diagram--tall{display:none}}
.ds-figure .ds-diagram--tall{max-width:20rem}
.ds-figure--scroll .ds-scroll{overflow-x:auto;max-width:100%}
.ds-figure--scroll .ds-scroll img{max-width:none}
.ds-figure--diagram picture{display:block;overflow-x:auto}.ds-figure--diagram picture img{min-width:calc(var(--ds-natural,0px)*.86)}
/* pager and footer */
.ds-pager{display:grid;grid-template-columns:1fr;gap:1rem;margin-top:3.5rem}
.ds-pager a{display:flex;flex-direction:column;gap:0.125rem;padding:1rem 1.25rem;border:1px solid var(--ds-border);border-radius:var(--ds-radius-card);text-decoration:none;color:var(--ds-text);transition:border-color var(--ds-motion),box-shadow var(--ds-motion)}
.ds-pager a:hover{border-color:var(--ds-accent);box-shadow:var(--ds-shadow-hover)}
@media (min-width:50rem){.ds-pager{grid-template-columns:1fr 1fr}.ds-pager .next{grid-column:2;text-align:right}}
.ds-pager small{font-size:0.8125rem;color:var(--ds-muted)}
.ds-pager .prev small::before{content:'\\2190\\00a0'}
.ds-pager .next small::after{content:'\\00a0\\2192'}
.ds-pager span{font-size:1rem;font-weight:600;line-height:1.4;text-wrap:balance}
.ds-footer{border-top:1px solid var(--ds-border);margin-top:4rem;padding-top:1.5rem;font-size:0.875rem;color:var(--ds-muted);display:flex;flex-wrap:wrap;gap:0.5rem 1.5rem}
/* search dialog */
.ds-search{width:min(40rem,calc(100vw - 2rem));max-height:min(36rem,calc(100vh - 6rem));margin:5rem auto auto;padding:0;border:1px solid var(--ds-border);border-radius:var(--ds-radius-card);background:var(--ds-bg);color:var(--ds-text);box-shadow:0 16px 48px rgb(0 0 0 / 25%)}
.ds-search::backdrop{background:rgb(13 16 23 / 55%)}
.ds-search__bar{display:flex;align-items:center;gap:0.5rem;padding:0.75rem 0.75rem 0.75rem 1rem;border-bottom:1px solid var(--ds-border);color:var(--ds-muted)}
.ds-search input{flex:1;min-width:0;height:2.5rem;font:inherit;font-size:1.0625rem;color:var(--ds-text);background:transparent;border:0;outline:0}
.ds-search__bar:focus-within{box-shadow:inset 0 -2px 0 var(--ds-accent)}
.ds-search__status{margin:0;padding:0.75rem 1rem 0.25rem;font-size:0.875rem;color:var(--ds-muted)}
.ds-search ul{list-style:none;margin:0;padding:0.25rem 0.5rem 0.75rem;overflow-y:auto;max-height:26rem}
.ds-search li a{display:block;padding:0.625rem 0.75rem;border-radius:var(--ds-radius-block);text-decoration:none;color:var(--ds-text)}
.ds-search li a:hover,.ds-search li a:focus-visible{background:var(--ds-surface)}
.ds-search .p{display:block;font-size:0.8125rem;color:var(--ds-muted)}
.ds-search .t{display:block;font-size:0.9375rem;font-weight:600;color:var(--ds-accent)}
.ds-search .x{display:block;font-size:0.875rem;line-height:1.5;color:var(--ds-muted)}
.ds-search mark{background:var(--ds-accent-soft);color:var(--ds-text);border-radius:3px;padding:0 0.1em}
/* start page */
.ds-hero{display:grid;grid-template-columns:minmax(0,1fr);gap:2rem;align-items:center;padding:2.75rem;margin:0 0 3rem;border:1px solid var(--ds-border);border-radius:var(--ds-radius-card);background:color-mix(in srgb,var(--ds-accent-soft) 55%,var(--ds-surface))}
.ds-hero h1{font-size:2.25rem;margin-bottom:0.75rem}
.ds-hero .ds-lead{font-size:1.375rem;color:var(--ds-text);margin-bottom:1.75rem;max-width:34rem}
.ds-hero .ds-lead strong{color:var(--ds-accent);font-weight:650}
.ds-hero .ds-searchbtn{width:100%;max-width:32rem;height:3.25rem;font-size:1.0625rem;padding:0 1rem}
.ds-hero__art{display:none;min-width:0}
.ds-hero__art svg{display:block;max-width:100%;height:auto}
.ds-hero__art img{display:block;max-width:100%;width:auto;height:auto;max-height:12rem;object-fit:cover;object-position:top left;border-radius:var(--ds-radius-block)}
.ds-start h2{font-size:var(--ds-text-h2);letter-spacing:-0.01em;margin:3rem 0 1rem}
.ds-cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,18rem),1fr));gap:1rem}
.ds-card{border:1px solid var(--ds-border);border-radius:var(--ds-radius-card);padding:1.25rem;background:var(--ds-bg)}
.ds-card:nth-child(2){border-top-color:var(--ds-accent-2)}
.ds-card h2{font-size:1.125rem;margin:0 0 0.5rem}
.ds-card h2::before{display:none}
.ds-card h3{display:flex;align-items:center;gap:0.75rem;font-size:1.125rem;font-weight:600;margin:0 0 0.75rem}
.ds-card__icon{width:2.5rem;height:2.5rem;border-radius:var(--ds-radius-block);background:var(--ds-accent-soft);color:var(--ds-accent);display:grid;place-items:center;flex:none}
.ds-card:nth-child(2) .ds-card__icon{background:var(--ds-accent-2-soft);color:var(--ds-accent-2)}
.ds-card ul{list-style:none;margin:0;padding:0}
.ds-card li+li{border-top:1px solid var(--ds-border)}
.ds-card li a{display:flex;align-items:center;justify-content:space-between;gap:1rem;padding:0.625rem 0;color:var(--ds-text);text-decoration:none}
.ds-card li a:hover{color:var(--ds-accent);text-decoration:underline}
.ds-card li a svg{color:var(--ds-accent);width:1rem;height:1rem}
.ds-topics{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,var(--ds-card-min)),1fr));gap:0.75rem}
.ds-topics a{display:flex;align-items:center;justify-content:space-between;gap:1rem;padding:0.875rem 1rem;border:1px solid var(--ds-border);border-radius:var(--ds-radius-block);background:var(--ds-surface);color:var(--ds-text);text-decoration:none;transition:border-color var(--ds-motion)}
.ds-topics a:hover{border-color:var(--ds-accent)}
.ds-topics b{display:block;font-size:1.0625rem;font-weight:600}
.ds-topics small{display:block;font-size:0.875rem;color:var(--ds-muted)}
.ds-topics svg{color:var(--ds-accent)}
.ds-help{display:flex;gap:0.75rem;align-items:flex-start;margin:2.5rem 0 0;padding:1rem 1.25rem;border-radius:var(--ds-radius-block);background:var(--ds-surface)}
.ds-help svg{color:var(--ds-accent);margin-top:0.25rem}
.ds-help p{margin:0}
.ds-news{list-style:none;margin:0;padding:0;border-top:1px solid var(--ds-border)}
.ds-news li{display:grid;grid-template-columns:11rem 1fr;gap:1rem;padding:0.875rem 0;border-bottom:1px solid var(--ds-border)}
.ds-news time{font-size:0.9375rem;color:var(--ds-muted)}
@media (min-width:60rem){.ds-hero{grid-template-columns:minmax(0,1fr) 10rem;gap:1.5rem;padding:2rem}.ds-hero h1{font-size:2rem}.ds-hero .ds-lead{font-size:1.1875rem;margin-bottom:1.25rem}.ds-hero__art{display:block}}
/* breakpoints of references/layout.md */
@media (max-width:71.99rem){.ds-page{grid-template-columns:minmax(0,var(--ds-content-max))}.ds-toc{display:none}.ds-tocbar{display:block}}
@media (max-width:49.99rem){
.ds-layout{display:block;background:none}
.ds-menubtn{display:inline-flex;height:2.75rem}
.ds-header{padding:0 0.75rem;gap:0.5rem}
.ds-header .ds-searchbtn{width:2.75rem;height:2.75rem;padding:0;justify-content:center}
@media (max-width:24.99rem){:root .ds-brand{font-size:0.875rem;line-height:1.2;white-space:normal}:root .ds-brand span:last-child{white-space:normal;text-overflow:clip}}
.ds-header .ds-searchbtn .label,.ds-header .ds-searchbtn kbd,.ds-header .ds-theme{display:none}
.ds-sidebar{display:none;position:fixed;inset:var(--ds-header) 0 0 0;z-index:25;height:auto;background:var(--ds-surface)}
.ds-sidebar[data-open]{display:block}
.ds-sidebar__theme{display:flex;margin:0.5rem 0.75rem 0}
.ds-sidebar__theme .ds-theme{display:flex;gap:0.75rem;font-size:0.9375rem;color:var(--ds-text)}
.ds-sidebar__theme .ds-sr{position:static;width:auto;height:auto;margin:0;clip:auto;overflow:visible}
.ds-sidebar a{padding:0.5rem 0.75rem}
main{padding:1.5rem var(--ds-gutter) 3rem}
.ds-hero{padding:1.5rem;margin-bottom:2rem}
.ds-hero h1{font-size:1.875rem}
.ds-hero .ds-lead{font-size:1.1875rem;margin-bottom:1.25rem}
.ds-hero .ds-searchbtn{height:2.75rem}
.ds-start h2{margin-top:2rem}
.ds-news li{grid-template-columns:1fr;gap:0}
}
@container (max-width:35.99rem){
.ds-table--stack{border:0;overflow:visible}
.ds-table--stack table,.ds-table--stack tbody,.ds-table--stack tr,.ds-table--stack td{display:block;width:100%}
.ds-table--stack thead{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
.ds-table--stack tr{border:1px solid var(--ds-border);border-radius:var(--ds-radius-block);padding:0.5rem 0.875rem;margin-bottom:0.75rem}
.ds-table--stack td{border:0;padding:0.25rem 0}
.ds-table--stack td:first-child{font-weight:650}
.ds-table--stack td:not(:first-child)::before{content:attr(data-label);display:block;font-size:0.8125rem;font-weight:600;color:var(--ds-muted)}
}
@media (prefers-reduced-motion:reduce){*{transition:none !important;scroll-behavior:auto !important}}
@media print{
.ds-header,.ds-sidebar,.ds-toc,.ds-tocbar,.ds-pager,.ds-crumbs,.ds-search,.ds-skip,.ds-copy,.ds-searchbtn,.ds-versions,.ds-version-banner{display:none !important}
.ds-layout,.ds-page{display:block;max-width:none}
main{padding:0}
body{background:#fff;color:#000;font-size:11pt}
:root{--ds-bg:#fff;--ds-surface:#fff;--ds-text:#000;--ds-muted:#333}
a{color:#000}
main a[href^='http']::after{content:' (' attr(href) ')';font-size:0.85em;overflow-wrap:anywhere}
.ds-table{overflow:visible;border:0}
.ds-table table{table-layout:fixed;font-size:9pt}
.ds-table td,.ds-table th{overflow-wrap:anywhere;white-space:normal}
h2,h3{break-after:avoid}
figure,tr,.ds-callout,.ds-summary{break-inside:avoid}
.ds-figure .ds-diagram--wide{display:block}.ds-figure .ds-diagram--tall{display:none}
}
"""

HEAD_JS = ("(()=>{let c='auto';try{c=localStorage.getItem('ds-theme')||'auto'}catch(e){}"
           "const t=c==='auto'?(matchMedia('(prefers-color-scheme: light)').matches?'light':'dark'):c;"
           "document.documentElement.dataset.theme=t})()")

JS = """(() => {
  const root = document.documentElement, S = JSON.parse(document.getElementById('ds-strings').textContent);
  const media = matchMedia('(prefers-color-scheme: light)');
  const choice = () => { try { return localStorage.getItem('ds-theme') || 'auto'; } catch (e) { return 'auto'; } };
  const apply = c => { root.dataset.theme = c === 'auto' ? (media.matches ? 'light' : 'dark') : c; };
  const select = document.getElementById('ds-theme');
  if (select) {
    select.value = choice();
    select.addEventListener('change', () => { try { localStorage.setItem('ds-theme', select.value); } catch (e) {} apply(select.value); });
    media.addEventListener('change', () => choice() === 'auto' && apply('auto'));
    const phone = matchMedia('(max-width: 49.99rem)'), home = select.closest('.ds-theme'), slot = document.querySelector('.ds-sidebar__theme');
    const place = () => { if (slot) (phone.matches ? slot : document.querySelector('.ds-header__end')).appendChild(home); };
    place(); phone.addEventListener('change', place);
  }
  const menu = document.querySelector('.ds-menubtn'), nav = document.getElementById('ds-nav');
  const setMenu = open => { menu.setAttribute('aria-expanded', String(open)); open ? nav.setAttribute('data-open', '') : nav.removeAttribute('data-open');
    menu.lastChild.textContent = open ? S.close : S.menu; };
  if (menu && nav) menu.addEventListener('click', () => setMenu(menu.getAttribute('aria-expanded') !== 'true'));
  const dialog = document.querySelector('.ds-search'), input = dialog && dialog.querySelector('input');
  const list = dialog && dialog.querySelector('ul'), status = dialog && dialog.querySelector('.ds-search__status');
  let opener = null, api = null, timer = 0;
  const open = () => { if (!dialog || dialog.open) return; opener = document.activeElement; dialog.showModal(); input.select(); load(); };
  const load = () => api || (api = import('/pagefind/pagefind.js').then(m => m.init().then(() => m)));
  const esc = s => s.replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'})[c]);
  const run = async () => {
    const q = input.value.trim();
    if (!q) { list.innerHTML = ''; status.textContent = S.hint; return; }
    const r = await (await load()).search(q);
    if (q !== input.value.trim()) return;
    const data = await Promise.all(r.results.slice(0, 8).map(x => x.data()));
    status.textContent = data.length ? (r.results.length === 1 ? S.one : S.many.replace('[COUNT]', r.results.length)) : S.none.replace('[SEARCH_TERM]', q);
    list.innerHTML = data.map(d => '<li><a href="' + esc(d.url) + '">' + (d.meta.path ? '<span class="p" data-ds-result-path>' + esc(d.meta.path) + '</span>' : '') + '<span class="t">' + esc(d.meta.title) + '</span><span class="x">' + d.excerpt + '</span></a></li>').join('');
  };
  if (dialog) {
    input.addEventListener('input', () => { clearTimeout(timer); timer = setTimeout(run, 120); });
    dialog.addEventListener('close', () => opener && opener.focus && opener.focus());
    dialog.addEventListener('click', e => e.target === dialog && dialog.close());
    dialog.querySelector('.ds-search__close').addEventListener('click', () => dialog.close());
    document.querySelectorAll('[data-search]').forEach(b => b.addEventListener('click', open));
  }
  document.addEventListener('keydown', e => {
    const typing = /^(input|textarea|select)$/i.test(e.target.tagName) || e.target.isContentEditable;
    if ((e.key === 'k' || e.key === 'K') && (e.ctrlKey || e.metaKey)) { e.preventDefault(); open(); }
    else if (e.key === '/' && !typing && !(dialog && dialog.open)) { e.preventDefault(); open(); }
    else if (e.key === 'Escape' && menu && menu.getAttribute('aria-expanded') === 'true') { setMenu(false); menu.focus(); }
  });
  document.querySelectorAll('.ds-copy').forEach(b => b.addEventListener('click', () => {
    const code = b.closest('.ds-code').querySelector('code').innerText.replace(/^\\s*[$>] /gm, '');
    (navigator.clipboard ? navigator.clipboard.writeText(code) : Promise.reject()).then(() => {
      const was = b.textContent; b.textContent = b.dataset.copied; setTimeout(() => { b.textContent = was; }, 1500); }, () => {});
  }));
  const here = nav && nav.querySelector('[aria-current="page"]');
  if (here && nav.scrollHeight > nav.clientHeight) { const box = nav.getBoundingClientRect(), item = here.getBoundingClientRect();
    if (item.bottom > box.bottom || item.top < box.top) nav.scrollTop += item.top - box.top - box.height / 3; }
  document.querySelectorAll('.ds-tabs').forEach(row => {
    const tabs = [...row.querySelectorAll('a')];
    row.addEventListener('keydown', e => {
      const at = tabs.indexOf(document.activeElement), keys = {ArrowRight: at + 1, ArrowLeft: at - 1, Home: 0, End: tabs.length - 1};
      if (at < 0 || !(e.key in keys)) return;
      e.preventDefault();
      const next = tabs[(keys[e.key] + tabs.length) % tabs.length];
      tabs.forEach(a => { a.tabIndex = a === next ? 0 : -1; }); next.focus();
    });
    const mark = () => { const end = row.scrollLeft + row.clientWidth < row.scrollWidth - 1, start = row.scrollLeft > 1;
      if (end || start) row.dataset.more = end && start ? 'both' : end ? 'end' : 'start'; else delete row.dataset.more; };
    const current = row.querySelector('[aria-current]');
    const box = row.getBoundingClientRect(), tab = current && current.getBoundingClientRect();
    if (tab && tab.right > box.right) row.scrollLeft += tab.left - box.left - 16;
    mark(); row.addEventListener('scroll', mark, {passive: true}); addEventListener('resize', mark);
  });
  const links = [...document.querySelectorAll('.ds-toc a')];
  if (links.length && 'IntersectionObserver' in window) {
    const mark = id => links.forEach(a => a.getAttribute('href') === '#' + id ? a.setAttribute('aria-current', 'true') : a.removeAttribute('aria-current'));
    const io = new IntersectionObserver(es => { const hit = es.filter(e => e.isIntersecting)[0]; if (hit) mark(hit.target.id); }, {rootMargin: '-80px 0px -65% 0px'});
    mark(links[0].getAttribute('href').slice(1));
    document.querySelectorAll('.ds-body h2[id], .ds-body h3[id]').forEach(h => io.observe(h));
  }
})();
"""
