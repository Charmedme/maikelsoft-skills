"""site_search: the search index of build_site.py (doc-site, static profile), without Node.

Pagefind needs Node, so the static profile has its own small index. Python writes the stems of
each page, and pagefind/pagefind.js stems the query with the same rules (the rule data goes from
this module into the script). The script has the part of the Pagefind JavaScript API that the
site and sitebrowse.py use: init() and search(query), with result.data() = {url, meta.title,
excerpt}. pagefind/pagefind-entry.json gives the page count of check A15.

Dutch-aware matching: lower case, no accents (een, één), a light Dutch stemmer (kolommen = kolom,
projecten = project, statussen = status, bordje = bord, maak = maken), stop words out of the query,
and a part of a compound word (sprintdoel finds doel) at a lower score. Each word of the query must
match the page, as in Pagefind. Python standard library only.
"""
from __future__ import annotations

import json
import re
import unicodedata

STOP = set("""de het een en of in op aan van voor met naar bij uit om te tot over door als dan dat die dit
deze is zijn was waren wordt worden ik je jij u we wij ze zij hij mijn jouw uw ons onze hoe wat waar wanneer
waarom wie welke niet geen ook nog al er hier daar maar want dus mag kan kun kunt moet wil wilt the a an and or
of to in on for with at by from is are be how what where when why who do does i you my your it this that""".split())
DIMINUTIVE = ["etjes", "tjes", "pjes", "jes", "etje", "tje", "pje", "je"]
ENDINGS = ["heden", "ingen", "ing", "en", "ene", "e", "s"]
WEIGHTS = {"t": 10, "k": 8, "h": 4, "x": 1}


def fold(text: str) -> str:
    """Lower case without accents: Één = een."""
    return "".join(c for c in unicodedata.normalize("NFKD", text.lower()) if not unicodedata.combining(c))


def words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", fold(text).replace("'", ""))


def _vowel(c: str) -> bool:
    return c in "aeiouy"


def stem(word: str) -> str:
    """A light Dutch stemmer. The same rules run in pagefind.js (RULES)."""
    w = word
    if len(w) <= 3 or w.isdigit():
        return w
    for suf in DIMINUTIVE:
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            w = w[:-len(suf)]
            break
    for suf in ENDINGS:
        if not w.endswith(suf) or len(w) - len(suf) < 3:
            continue
        rest = w[:-len(suf)]
        if suf == "heden":
            w = rest + "heid"
        elif suf == "s" and (_vowel(rest[-1]) or rest[-1] in "sj"):
            continue
        elif suf in ("e", "en", "ene") and _vowel(rest[-1]):
            continue
        else:
            w = rest
        break
    if len(w) > 3 and w[-1] == w[-2] and not _vowel(w[-1]):
        w = w[:-1]  # kolomm = kolom
    if len(w) >= 4 and not _vowel(w[-1]) and w[-2] == w[-3] and w[-2] in "aeou" and not _vowel(w[-4]):
        w = w[:-2] + w[-1]  # maak = mak (maken)
    return w


def stems(text: str) -> list[str]:
    return sorted({stem(w) for w in words(text) if w not in STOP or len(w) > 3})


def page_entry(url: str, title: str, terms: str, heads: str, body: str, path: str = "") -> dict:
    """The index entry of one page: the texts for the excerpt, the path line (the section of the page, B7), and
    the stems of each field."""
    return {"u": url, "t": title, "p": path, "x": " ".join(body.split())[:6000],
            "s": {"t": stems(title), "k": stems(terms), "h": stems(heads), "x": stems(body)}}


def add_synonyms(entries: list[dict], synonyms: dict[str, str]) -> None:
    """A word of the reader (the Synonyms table of task-test.md, a banned word of style.md) finds the pages
    of its term: each field with the stem of the term also gets the stem of the word (B17)."""
    for word, term in synonyms.items():
        mine, theirs = stem(term), stem(word)
        for entry in entries:
            for field, pool in entry["s"].items():
                if mine in pool and theirs not in pool:
                    pool.append(theirs)


def score(entry: dict, query: str) -> float:
    """The score of the page for the query, as pagefind.js computes it (0: no match). For the tests."""
    terms = [w for w in words(query) if w not in STOP] or words(query)
    total = 0.0
    for term in {stem(w) for w in terms}:
        best = 0.0
        for field, weight in WEIGHTS.items():
            pool = entry["s"][field]
            if term in pool:
                best = max(best, weight)
            elif len(term) >= 4 and any(term in s for s in pool):
                best = max(best, weight / 2)
        if not best:
            return 0.0
        total += best
    return total


def entry_json(lang: str, count: int) -> str:
    return json.dumps({"version": "build_site static index 1", "languages": {lang: {"page_count": count}}}) + "\n"


def module_js() -> str:
    rules = json.dumps({"stop": sorted(STOP), "dim": DIMINUTIVE, "end": ENDINGS, "weights": WEIGHTS})
    return JS.replace("__RULES__", rules)


JS = r"""// The search of the static profile (build_site.py). Not Pagefind: the same small API.
const R = __RULES__;
const STOP = new Set(R.stop);
let pages = null;
const fold = t => t.toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g, '');
const words = t => fold(t).replace(/'/g, '').match(/[a-z0-9]+/g) || [];
const vowel = c => 'aeiouy'.includes(c);
export function stem(word) {
  let w = word;
  if (w.length <= 3 || /^\d+$/.test(w)) return w;
  for (const s of R.dim) if (w.endsWith(s) && w.length - s.length >= 3) { w = w.slice(0, -s.length); break; }
  for (const s of R.end) {
    if (!w.endsWith(s) || w.length - s.length < 3) continue;
    const rest = w.slice(0, -s.length), last = rest[rest.length - 1];
    if (s === 'heden') w = rest + 'heid';
    else if (s === 's' && (vowel(last) || 'sj'.includes(last))) continue;
    else if (['e', 'en', 'ene'].includes(s) && vowel(last)) continue;
    else w = rest;
    break;
  }
  const n = w.length;
  if (n > 3 && w[n - 1] === w[n - 2] && !vowel(w[n - 1])) w = w.slice(0, -1);
  const m = w.length;
  if (m >= 4 && !vowel(w[m - 1]) && w[m - 2] === w[m - 3] && 'aeou'.includes(w[m - 2]) && !vowel(w[m - 4]))
    w = w.slice(0, m - 2) + w[m - 1];
  return w;
}
export async function init() {
  if (!pages) pages = await (await fetch(new URL('index.json', import.meta.url))).json();
}
function excerpt(text, terms) {
  const ws = text.split(/\s+/);
  let at = ws.findIndex(x => terms.some(t => stem(words(x)[0] || '').startsWith(t) || fold(x).includes(t)));
  if (at < 0) at = 0;
  const from = Math.max(0, at - 8), part = ws.slice(from, from + 30);
  const esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  return (from ? '… ' : '') + part.map(x => {
    const w = words(x)[0] || '';
    return w && terms.some(t => stem(w) === t || (t.length >= 4 && w.includes(t))) ? '<mark>' + esc(x) + '</mark>' : esc(x);
  }).join(' ') + (from + 30 < ws.length ? ' …' : '');
}
export async function search(query) {
  await init();
  let ws = words(query).filter(w => !STOP.has(w));
  if (!ws.length) ws = words(query);
  const terms = [...new Set(ws.map(stem))];
  const hits = [];
  for (const p of terms.length ? pages : []) {
    let total = 0;
    for (const t of terms) {
      let best = 0;
      for (const [f, wt] of Object.entries(R.weights)) {
        const pool = p.s[f];
        if (pool.includes(t)) best = Math.max(best, wt);
        else if (t.length >= 4 && pool.some(s => s.includes(t))) best = Math.max(best, wt / 2);
      }
      if (!best) { total = 0; break; }
      total += best;
    }
    if (total) hits.push({p, total});
  }
  hits.sort((a, b) => b.total - a.total || a.p.t.length - b.p.t.length);
  return {results: hits.map(({p, total}) => ({id: p.u, score: total,
    data: async () => ({url: p.u, meta: {title: p.t, path: p.p || ''}, excerpt: excerpt(p.x, terms)})}))};
}
"""
