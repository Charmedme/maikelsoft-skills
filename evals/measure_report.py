"""Read the results of a measure run and write one report for each plugin.

measure.py calls this module. Each eval set has an adapter (field "adapter" of the set in evals/measure.json)
that turns the result files of one run into assertions that pass or fail:

    checks     <run>/checks.json (a list, or {"results": [...]}, items with "ok") and <run>/grade.json
               ({"results": [{"id", "pass"}]}): dev-stack and dev-team
    rows       the JSON rows that the scorer prints (saved as <runs>/<score_file>, items with "eval", "variant",
               "run", and "pass") and <run>/grade.json: dev-setup and product-flow
    hidden     <runs>/scores.json with "<case>/<variant>/<n>": {"built", "E": "x/y", ...}: the hidden tests of
               review-flow hard and the delivery suite. A run that does not build passes no hidden test
    ux-core    <run>/score.json of evals/ux-design/score.py
    ux-setup   <runs>/setup/scores.json of evals/ux-design/score3.py --suite setup
    ux-brand   <runs>/brand/scores.json of evals/ux-design/score3.py --suite brand
    docs       <runs>/scores.json of evals/dev-docs/score.py ({case: {variant: {n: {"checks": [{"passed"}]}}}})
    keyed      <runs>/<score_file> with "<case>/<variant>/<n>": [{"id", "pass"}] (evals/dev-build/score.py)
    split      <runs>/scores.json of evals/stack-split/score.py: the must and never checks of the scenario, and
               the judge grade (0 to 10) as one assertion with the value grade / 10
    codefix    <runs>/scores.json of evals/security/codefix/score.py: one check for each challenge of the run
    trigger    <runs>/triggers-result.json of evals/trigger.py: one check for each run of a query

The run folder of a case, variant, and run number comes from the field "layout" of the set (default
"{case}/{variant}/{n}"). The layout "hash" is the record folder r/<sha1 of "<case>/<variant>/<model>-<n>">
of the stack-split and codefix runners, with <model> the short model name of the combination.

The pass rate of a run is the passed assertions divided by all assertions of the run. The report gives,
for each case and each model-effort combination, the mean and the spread over the runs, the cost, the
time, and the outcomes (meta.json), and the provenance of the runs (claude version, commit, model IDs).

Standard library only. Python 3.12 or later.
"""
import collections
import hashlib
import json
import pathlib
import re
import statistics

ROOT = pathlib.Path(__file__).resolve().parents[1]
UX_SETUP_TOPICS = 8  # the topics of evals/ux-design/score3.py (TOPICS)
UX_BRAND_SECTIONS = 8  # the DESIGN.md sections of evals/ux-design/score3.py (GOOGLE)


def load_json(path, default=None):
    try:
        return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def judges(run_dir):
    """The judge results of grade.json, or None when the run has no grade."""
    data = load_json(run_dir / "grade.json")
    if not isinstance(data, dict) or not isinstance(data.get("results"), list):
        return None
    return [bool(r.get("pass")) for r in data["results"] if isinstance(r, dict)]


def _fraction(text):
    m = re.fullmatch(r"\s*(\d+)\s*/\s*(\d+)\s*", str(text or ""))
    return (int(m.group(1)), int(m.group(2))) if m else None


def run_id(case, variant, combo, n):
    """The run id of the stack-split and codefix plans: <case>/<variant>/<short model>-<n>."""
    return f"{case}/{variant}/{combo.split('-')[0]}-{n}"


def run_folder(s, runs, combo, case, variant, n):
    """The folder with final.md and meta.json of one run."""
    layout = s.get("layout", "{case}/{variant}/{n}")
    if layout == "hash":
        return pathlib.Path(runs) / "r" / hashlib.sha1(run_id(case, variant, combo, n).encode()).hexdigest()[:10]
    return pathlib.Path(runs) / layout.format(case=case, variant=variant, n=n)


def _skill_checks(s, runs, case, variant, n, combo, cache):
    """The (checks, judges) of the adapters of the skill runners (evals/skillrun.py), or None for another adapter."""
    kind = s.get("adapter")
    if kind == "docs":
        data = cache.setdefault("docs", load_json(runs / "scores.json"))
        if not isinstance(data, dict):
            return None, None
        run = ((data.get(case) or {}).get(variant) or {}).get(str(n)) or {}
        return [bool(c.get("passed")) for c in run.get("checks") or []], None
    if kind == "keyed":
        data = cache.setdefault("keyed", load_json(runs / s.get("score_file", "scores.json")))
        if not isinstance(data, dict):
            return None, None
        return [bool(r.get("pass")) for r in data.get(f"{case}/{variant}/{n}") or [] if isinstance(r, dict)], None
    if kind == "split":
        data = cache.setdefault("split", load_json(runs / "scores.json"))
        entry = data.get(run_id(case, variant, combo, n)) if isinstance(data, dict) else None
        if not isinstance(entry, dict):
            return None, None
        if entry.get("written"):
            checks = list((entry.get("must") or {}).values()) + [not v for v in (entry.get("never") or {}).values()]
        else:
            sc = cache.setdefault("scenarios", load_json(ROOT / s["scenarios_file"], {})).get(case) or {}
            checks = [False] * (len(sc.get("must") or {}) + len(sc.get("never") or {}))
        grade = entry.get("grade")
        return [bool(c) for c in checks], (None if grade is None else [float(grade) / 10])
    if kind == "codefix":
        rows = cache.setdefault("codefix", load_json(runs / "scores.json"))
        if not isinstance(rows, list):
            return None, None
        rid = run_id(case, variant, combo, n)
        return [bool(r.get("correct")) for r in rows if r.get("run") == rid] or None, None
    if kind == "trigger":
        data = cache.setdefault("trigger", load_json(runs / "triggers-result.json"))
        found = [r for r in (data or {}).get("results") or [] if r.get("id") == case and r.get("run") == n]
        return ([bool(found[0].get("ok"))] if found else None), None
    return "other", None


def _checks(s, runs, case, variant, n, run_dir, cache):
    """The check results of one run as a list of booleans, or None when the run has no score yet."""
    kind = s.get("adapter", "checks")
    if kind == "checks":
        data = load_json(run_dir / "checks.json")
        data = data.get("results") if isinstance(data, dict) else data
        return [bool(r.get("ok")) for r in data if isinstance(r, dict)] if isinstance(data, list) else None
    if kind == "rows":
        rows = cache.setdefault("rows", load_json(runs / s.get("score_file", "score-rows.json")))
        if not isinstance(rows, list):
            return None
        return [bool(r.get("pass")) for r in rows
                if r.get("eval") == case and r.get("variant") == variant and str(r.get("run")) == str(n)]
    if kind == "hidden":
        table = cache.setdefault("hidden", load_json(runs / "scores.json"))
        if not isinstance(table, dict) or f"{case}/{variant}/{n}" not in table:
            return None
        keys = s.get("hidden_keys", ["passed"])
        facts = table[f"{case}/{variant}/{n}"]
        if not facts.get("built", True):
            # The tests of the case: the largest count of another run of the case, else 1.
            totals = [sum((_fraction(f.get(k)) or (0, 0))[1] for k in keys)
                      for key, f in table.items() if key.split("/")[0] == case]
            return [False] * max(totals + [1])
        out = []
        for k in keys:
            passed, total = _fraction(facts.get(k)) or (0, 0)
            out += [True] * passed + [False] * (total - passed)
        return out
    if kind == "ux-core":
        d = load_json(run_dir / "score.json")
        if not isinstance(d, dict):
            return None
        out = [bool(d.get("design_exists")), (d.get("mockup_files") or 0) > 0, d.get("tells") == 0,
               d.get("missing_state_frames") == 0, d.get("design_errors") == 0]
        total = d.get("faults_total") or 0
        if total:
            found, kept = set(d.get("faults_detected") or []), set(d.get("faults_propagated") or [])
            out += [True] * len(found) + [False] * (total - len(found))
            out += [False] * len(kept) + [True] * (total - len(kept))
        return out
    if kind in ("ux-setup", "ux-brand"):
        suite = kind.split("-")[1]
        recs = cache.setdefault(kind, load_json(runs / suite / "scores.json"))
        rec = next((r for r in recs or [] if r.get("run") == f"{suite}/{case}/{variant}/{n}"), None)
        if rec is None:
            return None
        if suite == "setup":
            facts, total = rec.get("facts") or 0, rec.get("facts_total") or 0
            return ([bool(rec.get("has_section")), not rec.get("invented_seat")]
                    + [True] * facts + [False] * (total - facts)
                    + [True] * (rec.get("topics") or 0) + [False] * (UX_SETUP_TOPICS - (rec.get("topics") or 0)))
        faults = cache.setdefault("faults", load_json(ROOT / s["faults_file"]) if s.get("faults_file") else [])
        named = len(rec.get("faults_named") or [])
        sections = rec.get("design_sections") or 0
        return ([rec.get("dtcg_errors") == 0, rec.get("contrast_fails") == 0, bool(rec.get("design_in_order"))]
                + [True] * sections + [False] * (UX_BRAND_SECTIONS - sections)
                + [True] * named + [False] * max(0, len(faults or []) - named))
    raise SystemExit(f"unknown adapter {kind}")


def outcome_facts(meta):
    """The outcome and the number of infra retries of one run, from meta.json."""
    if not isinstance(meta, dict):
        return "no meta.json", 0
    attempts = list(meta.get("attempts") or [])
    for turn in meta.get("per_turn") or []:
        attempts += turn.get("attempts") or []
    retries = sum(1 for a in attempts if isinstance(a, dict) and a.get("outcome") == "infra")
    return meta.get("outcome") or "unknown", retries


def minutes(meta):
    if not isinstance(meta, dict):
        return None
    if meta.get("duration_ms"):
        return meta["duration_ms"] / 60000
    return meta["seconds"] / 60 if meta.get("seconds") else None


def run_result(s, runs, case, variant, n, cache, combo=""):
    """The facts of one run: pass rate, cost, minutes, outcome, retries, and whether the grade is missing."""
    run_dir = run_folder(s, runs, combo, case, variant, n)
    if not (run_dir / "final.md").is_file():
        return None
    meta = load_json(run_dir / "meta.json")
    checks, graded = _skill_checks(s, runs, case, variant, n, combo, cache)
    if checks == "other":
        checks = _checks(s, runs, case, variant, n, run_dir, cache)
    if graded is None:
        graded = judges(run_dir)
    scored = (checks or []) + (graded or [])
    outcome, retries = outcome_facts(meta)
    return {"rate": sum(scored) / len(scored) if scored else None, "scored": checks is not None,
            "ungraded": bool(s.get("judges")) and graded is None, "cost": (meta or {}).get("cost_usd"),
            "minutes": minutes(meta), "outcome": outcome, "retries": retries, "meta": meta or {}}


def summarize(results, expected):
    """Mean, spread, cost, time, and outcomes of the runs of one case, combination, and variant."""
    rates = [r["rate"] for r in results if r["rate"] is not None]
    costs = [r["cost"] for r in results if r["cost"] is not None]
    mins = [r["minutes"] for r in results if r["minutes"] is not None]
    outcomes = collections.Counter(r["outcome"] for r in results)
    return {"runs": len(results), "expected": expected, "rates": rates,
            "mean": statistics.mean(rates) if rates else None,
            "sd": statistics.stdev(rates) if len(rates) > 1 else (0.0 if rates else None),
            "min": min(rates) if rates else None, "max": max(rates) if rates else None,
            "cost": statistics.mean(costs) if costs else None, "cost_total": sum(costs),
            "minutes": statistics.mean(mins) if mins else None, "outcomes": dict(outcomes),
            "retries": sum(r["retries"] for r in results),
            "unscored": sum(1 for r in results if not r["scored"]),
            "ungraded": sum(1 for r in results if r["ungraded"])}


def collect(s, runs, n_expected, combo=""):
    """{(case, variant): summary} and the list of meta dicts of one set and combination."""
    cache, table, metas = {}, {}, []
    for case in s["cases"]:
        for variant in s["variants"]:
            results = [r for r in (run_result(s, runs, case, variant, n, cache, combo)
                                   for n in range(1, n_expected + 1)) if r]
            metas += [r["meta"] for r in results]
            table[(case, variant)] = summarize(results, n_expected)
    return table, metas


def provenance(metas):
    def values(key):
        return sorted({str(m.get(key)) for m in metas if m.get(key) is not None}) or ["none"]
    dirty = sum(1 for m in metas if m.get("dirty"))
    return {"claude": values("claude_version"), "commit": values("commit"), "model": values("model"),
            "requested": values("model_requested"), "effort": values("effort"), "dirty": dirty}


def runs_word(count):
    return f"{count} run" if count == 1 else f"{count} runs"


def pct(x):
    return "-" if x is None else f"{100 * x:.0f}%"


def rate_cell(summary):
    if summary["mean"] is None:
        return f"no score ({summary['runs']} of {runs_word(summary['expected'])})"
    spread = f" ± {100 * summary['sd']:.0f}" if summary["sd"] else ""
    return f"{pct(summary['mean'])}{spread} ({runs_word(summary['runs'])})"


def outcome_cell(summary):
    parts = [f"{v} {k}" for k, v in sorted(summary["outcomes"].items())]
    if summary["retries"]:
        parts.append(f"{summary['retries']} infra retries")
    if summary["ungraded"]:
        parts.append(f"{summary['ungraded']} not graded")
    if summary["unscored"]:
        parts.append(f"{summary['unscored']} not scored")
    missing = summary["expected"] - summary["runs"]
    if missing:
        parts.append(f"{missing} missing")
    return ", ".join(parts) or "no runs"


def money(x):
    return "-" if x is None else f"$ {x:.2f}"


def number(x):
    return "-" if x is None else f"{x:.1f}"


def grader_line(m, s):
    if not s.get("judges"):
        return "This set has no grader."
    effort = s.get("grader_effort")
    return (f"Grader: {m['grader_model']} at " + (f"the effort {effort}." if effort else "the default effort of the model."))


def set_section(m, plugin, s, combos, runs_dir):
    """The Markdown lines of one eval set, and the meta dicts of its runs.

    A set without a variant without the plugin (field "without" is null, for example a trigger set) gives the
    pass rate of each variant and no difference. A case in "not_counted" shows its reason and is not in the
    totals."""
    n = m["runs_per_variant"]
    base_variant = s.get("without")
    with_variants = [v for v in s["variants"] if v != base_variant]
    skipped = s.get("not_counted") or {}
    label = lambda case: (s.get("labels") or {}).get(case, case)
    lines = [f"## Set {s['name']}", "", s.get("metric", "The pass rate is the share of the assertions that pass."), "",
             grader_line(m, s), ""]
    data, metas = {}, []
    for combo, _model, _effort in combos:
        data[combo], found = collect(s, runs_dir(m, plugin, s, combo), n, combo)
        metas += found
    if base_variant:
        lines += [f"The column {base_variant} is the variant without the plugin. "
                  "Each cell gives the mean pass rate, the standard deviation in points, and the number of runs.", ""]
        head = (["Case", "Model and effort", base_variant] + with_variants
                + [f"{v} minus {base_variant}" for v in with_variants])
    else:
        lines += ["This set has no variant without the plugin. Each cell gives the mean pass rate, "
                  "the standard deviation in points, and the number of runs.", ""]
        head = ["Case", "Model and effort"] + with_variants
    lines += ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for case in s["cases"]:
        for combo, _model, _effort in combos:
            row = data[combo]
            if case in skipped:
                cells = [label(case), combo] + ["not counted"] * (len(head) - 2)
                lines.append("| " + " | ".join(cells) + " |")
                continue
            cells = [label(case), combo] + [rate_cell(row[(case, v)]) for v in ([base_variant] if base_variant else []) + with_variants]
            for v in with_variants if base_variant else []:
                base, other = row[(case, base_variant)], row[(case, v)]
                diff = None if base["mean"] is None or other["mean"] is None else other["mean"] - base["mean"]
                cells.append("-" if diff is None else f"{100 * diff:+.0f} points")
            lines.append("| " + " | ".join(cells) + " |")
    if skipped:
        lines += ["", "Cases that the report does not count:", ""]
        lines += [f"- {label(case)}: {reason}" for case, reason in skipped.items()]
    lines += ["", "Cost and time are the mean for one run. The time is the API time of the run.", "",
              "| Case | Model and effort | Variant | Min to max | Cost | Minutes | Outcomes |", "|---|---|---|---|---|---|---|"]
    for case in s["cases"]:
        for combo, _model, _effort in combos:
            for v in s["variants"]:
                sm = data[combo][(case, v)]
                span = "-" if sm["min"] is None or case in skipped else f"{pct(sm['min'])} to {pct(sm['max'])}"
                lines.append(f"| {label(case)} | {combo} | {v} | {span} | {money(sm['cost'])} | {number(sm['minutes'])} | "
                             f"{outcome_cell(sm)} |")
    lines += ["", "Totals for each combination and variant, without the cases that the report does not count:", "",
              "| Model and effort | Variant | Mean pass rate | Runs | Total cost | Outcomes |", "|---|---|---|---|---|---|"]
    counted = [case for case in s["cases"] if case not in skipped]
    for combo, _model, _effort in combos:
        for v in s["variants"]:
            sms = [data[combo][(case, v)] for case in counted]
            rates = [r for sm in sms for r in sm["rates"]]
            merged = summarize([], 0)
            merged["outcomes"] = dict(sum((collections.Counter(sm["outcomes"]) for sm in sms), collections.Counter()))
            for key in ("retries", "ungraded", "unscored"):
                merged[key] = sum(sm[key] for sm in sms)
            merged["runs"], merged["expected"] = sum(sm["runs"] for sm in sms), len(sms) * n
            lines.append(f"| {combo} | {v} | {pct(statistics.mean(rates)) if rates else '-'} | {merged['runs']} of "
                         f"{merged['expected']} | {money(sum(sm['cost_total'] for sm in sms))} | {outcome_cell(merged)} |")
    return lines + [""], metas


def write_report(m, plugin, combos, runs_dir, out_dir, manifest_commit=""):
    """Write <out_dir>/<plugin>.md and return its path."""
    cfg = m["plugins"][plugin]
    sections, metas = [], []
    for s in cfg["sets"]:
        lines, found = set_section(m, plugin, s, combos, runs_dir)
        sections += lines
        metas += found
    prov = provenance(metas)
    names = ", ".join(c for c, _, _ in combos)
    folders = sorted({str(runs_dir(m, plugin, s, "<combination>")) for s in cfg["sets"]})
    head = [f"# Measure run {m['date']}: {plugin}", "",
            f"This file gives the results of the measure run of {m['date']} for {plugin}. "
            "The script evals/measure.py wrote it from the run folders. Do not edit it by hand.", "",
            f"- Combinations: {names}. Each variant has {runs_word(m['runs_per_variant'])} for each case.",
            f"- Grader model: {m['grader_model']}. Each set tells the effort of its grader.",
            "- Run folders: " + (", ".join(folders) or "none"),
            "", "## Provenance", "",
            f"- Claude Code version: {', '.join(prov['claude'])}",
            f"- Commit of the repository: {', '.join(prov['commit'])}"
            + (f" ({runs_word(prov['dirty'])} with changes that were not committed)" if prov["dirty"] else ""),
            f"- Model IDs from the init events: {', '.join(prov['model'])}",
            f"- Effort of the runs: {', '.join(prov['effort'])}",
            f"- Manifest: evals/measure.json at commit {manifest_commit or 'unknown'}", ""]
    if cfg.get("note"):
        head += [cfg["note"], ""]
    out = pathlib.Path(out_dir) / f"{plugin}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(head + sections).rstrip() + "\n", encoding="utf-8")
    return out
