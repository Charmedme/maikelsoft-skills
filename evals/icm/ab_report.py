#!/usr/bin/env python3
"""Analysis of the ICM test: scores, tokens, cost, variance, and the decision rules of the preregistration.

    python3 evals/icm/ab_report.py --study <study.json> [--json out.json] [--md out.md]

The study file (JSON) has "skills": {<skill>: {"kind": dev-docs|dev-stack|product-flow, "pooled": <pooled
runs>, "key": <key.json of pool.py>, "cases_from": <frozen copy>, "cases": [<case>, ...]}}, "primary":
["a", "b"] (control, treatment), "secondary": [["a", "c"], ["a", "along"]], and optional "probe" (the
probe-*.json files), optional "low_baseline" (prompts whose screening A mean is below 0.7: d is reported
for them apart, against regression to the mean), and optional "flagged" ({prompt: [assertion ids]}: a
sensitivity analysis without these assertions). Each run row comes from the pooled root (checks and judge grades) and from the source
run of the key (tokens, cost: tokens.py). A run with a missing result is a fault, never a silent fail:
no final.md, a check file that the scorer did not write, a judge grade that is missing, or tokens missing.

Score of a run = passed assertions / all assertions (checks and judges), with no assertion dropped. The
unit is the prompt (a skill plus a case). For each prompt, d = mean(treatment) - mean(control).
- H1 (co-primary): mean of d over the prompts, paired t-interval and p; hierarchical bootstrap, sign test,
  and Wilcoxon as checks; the mean of d for each skill.
- H2 (co-primary): the log of mean tokens (treatment / control) for each prompt; t-interval; the geometric
  mean ratio. Holm over the p of H1 and H2.
- H3-H7 (secondary, descriptive): cell SD and pass^k; reference bytes read (H5); the pass rate of the
  assertions with tag gate (H6) and planted (H7).
- Sensitivity: the score without the assertions that have the same result in every run of both variants.
The decision applies the table of prereg-full.md (decide_full). decide_pilot is the rule for a pilot.

Standard library only. Python 3.12 or later.
"""
import argparse
import json
import math
import pathlib
import statistics
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import skillrun  # noqa: E402
import stats  # noqa: E402
import tokens as tok  # noqa: E402

SESOI = 0.05


def load_cases(kind, root):
    """{case name: case} of a frozen copy for one kind."""
    root = pathlib.Path(root)
    if kind == "dev-docs":
        evals = json.loads((root / "evals/dev-docs/evals.json").read_text(encoding="utf-8"))["evals"]
    elif kind == "product-flow":
        evals = json.loads((root / "evals/product-flow/v2/evals.json").read_text(encoding="utf-8"))["evals"]
    else:
        evals = list(json.loads((root / "evals/dev-stack/evals.json").read_text(encoding="utf-8"))["evals"])
        evals += [json.loads(p.read_text(encoding="utf-8")) for p in sorted((root / "evals/dev-stack/cases").glob("*.json"))]
    return {e["name"]: e for e in evals}


def assertion_ids(kind, ev):
    """[(id, kind of assertion, tag)] in the order of the case. Checks: C1.. (dev-docs), A<index>
    (product-flow), or the id of the case (dev-stack). Judges: skillrun.judges ids (J1.. or the id)."""
    out, n_check, judges = [], 0, iter(skillrun.judges(ev))
    for i, a in enumerate(ev["assertions"]):
        tag = a.get("tag", "")
        if "judge" in a:
            out.append((next(judges)[0], "judge", tag))
        elif "check" in a:
            n_check += 1
            cid = a.get("id") if kind == "dev-stack" else (f"A{i}" if kind == "product-flow" else f"C{n_check}")
            out.append((cid, "check", tag))
    return out


def check_results(kind, pooled, rel, ev):
    """{check id: passed} of one pooled run, or None when the scorer wrote nothing for it."""
    pooled = pathlib.Path(pooled)
    case, folder, m = rel.split("/")
    if kind == "dev-docs":
        f = pooled / "scores.json"
        data = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
        checks = (data.get(case, {}).get(folder, {}).get(m) or {}).get("checks")
        return None if checks is None else {f"C{i + 1}": bool(c["passed"]) for i, c in enumerate(checks)}
    if kind == "dev-stack":
        f = pooled / rel / "checks.json"
        if not f.is_file():
            return None
        data = json.loads(f.read_text(encoding="utf-8"))
        items = data if isinstance(data, list) else data.get("results", [])
        return {c["id"]: bool(c["ok"]) for c in items}
    f = pooled / "scores-pf.json"
    rows = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else []
    mine = [r for r in rows if r["eval"] == case and r["variant"] == folder and str(r["run"]) == m]
    return {f"A{r['assertion']}": bool(r["pass"]) for r in mine} if mine else None


def collect(skill, conf):
    """One row for each run of a skill."""
    key = json.loads(pathlib.Path(conf["key"]).read_text(encoding="utf-8"))
    cases = load_cases(conf["kind"], conf["cases_from"])
    rows = []
    for rel, info in sorted(key.items()):
        case = rel.split("/")[0]
        if conf.get("cases") and case not in conf["cases"]:
            continue
        ev = cases[case]
        run = pathlib.Path(conf["pooled"]) / rel
        ids = assertion_ids(conf["kind"], ev)
        faults = []
        checks = check_results(conf["kind"], conf["pooled"], rel, ev) if any(k == "check" for _, k, _ in ids) else {}
        if checks is None:
            faults.append("checks missing")
            checks = {}
        grade = {}
        if any(k == "judge" for _, k, _ in ids):
            g = run / "grade.json"
            data = json.loads(g.read_text(encoding="utf-8")) if g.is_file() else {}
            grade = {str(r.get("id")): r.get("pass") is True for r in data.get("results") or [] if isinstance(r, dict)}
            if not grade:
                faults.append("judges missing")
        vec = {aid: (checks if k == "check" else grade).get(aid, False) for aid, k, _ in ids}
        tags = {aid: tag for aid, _, tag in ids}
        source = pathlib.Path(info["source"])
        if conf["kind"] == "dev-docs":
            runs_root = source.parents[2]
            t = tok.totals(runs_root / "_records" / source.relative_to(runs_root), "dev-docs")
        else:
            t = tok.totals(source, conf["kind"])
        if not (run / "final.md").is_file():
            faults.append("no final.md")
        if not t["results"] or t["consistent"] is False:
            faults.append("tokens missing")
        ref_bytes = 0
        for r in t["reads"]:
            p = pathlib.Path(r)
            if "/references/" in r and p.is_file():
                ref_bytes += p.stat().st_size
        rows.append({"skill": skill, "case": case, "prompt": f"{skill}/{case}", "variant": info["variant"],
                     "run": str(source), "pass": vec, "tags": tags,
                     "score": sum(vec.values()) / len(vec) if vec else 0.0, "tokens": t["tokens"]["total"],
                     "cost_usd": t["cost_usd"], "attempt_cost_usd": t["attempt_cost_usd"], "num_turns": t["num_turns"],
                     "duration_ms": t["duration_ms"], "skills": t["skills"], "reads": t["reads"], "ref_bytes": ref_bytes,
                     "other_models": t["other_models"], "faults": faults})
    return rows


def cells(rows, field, variants):
    out = {}
    for r in rows:
        if r["variant"] in variants:
            out.setdefault(r["prompt"], {}).setdefault(r["variant"], []).append(r[field])
    return {p: v for p, v in out.items() if all(x in v for x in variants)}


def constant_ids(rows, prompt, variants):
    """The assertion ids of a prompt with the same result in every run of the variants."""
    mine = [r for r in rows if r["prompt"] == prompt and r["variant"] in variants]
    if not mine:
        return set()
    return {aid for aid in mine[0]["pass"] if len({r["pass"].get(aid) for r in mine}) == 1}


def compare(rows, control, treatment):
    """The H1-H7 numbers of treatment against control."""
    vs = (control, treatment)
    score, token = cells(rows, "score", vs), cells(rows, "tokens", vs)
    prompts = sorted(score)
    d = [statistics.mean(score[p][treatment]) - statistics.mean(score[p][control]) for p in prompts]
    logr = [math.log(statistics.mean(token[p][treatment]) / statistics.mean(token[p][control])) for p in prompts
            if statistics.mean(token[p][control]) and statistics.mean(token[p][treatment])]
    h1 = stats.paired_t(d)
    h1["bootstrap"] = stats.bootstrap(score, lambda c: statistics.mean(
        statistics.mean(v[treatment]) - statistics.mean(v[control]) for v in c.values())) if len(prompts) > 1 else None
    h1["sign"] = stats.sign_test(d)
    h1["wilcoxon"] = stats.wilcoxon(d)
    per_skill = {}
    for p, x in zip(prompts, d):
        per_skill.setdefault(p.split("/")[0], []).append(x)
    h1["per_skill"] = {s: stats.paired_t(v) for s, v in per_skill.items()}
    h2 = stats.paired_t(logr)
    h2["ratio"] = math.exp(h2["mean"]) if logr else None
    h2["ratio_ci"] = [math.exp(x) for x in h2["ci"]] if logr and h2["ci"][0] is not None else [None, None]
    sd = {v: [statistics.stdev(score[p][v]) if len(score[p][v]) > 1 else 0.0 for p in prompts] for v in vs}
    h3 = {"mean_sd": {v: statistics.mean(sd[v]) if sd[v] else 0.0 for v in vs},
          "prompts_lower_sd": sum(b < a for a, b in zip(sd[control], sd[treatment])),
          "pass_k": {v: sum(stats.pass_k(score[p][v]) for p in prompts) for v in vs}}
    ref = cells(rows, "ref_bytes", vs)
    h5 = {v: statistics.mean(statistics.mean(ref[p][v]) for p in ref) if ref else 0 for v in vs}
    by_tag = {}
    for r in rows:
        if r["variant"] in vs and r["prompt"] in score:
            for aid, ok in r["pass"].items():
                tag = r["tags"].get(aid) or "untagged"
                t = by_tag.setdefault(tag, {v: [0, 0] for v in vs})
                t[r["variant"]][0] += ok
                t[r["variant"]][1] += 1
    classes = {}
    for p in prompts:
        mine = [r for r in rows if r["prompt"] == p]
        for aid in mine[0]["pass"]:
            base = [r["pass"][aid] for r in mine if r["variant"] == control]
            other = [r["pass"][aid] for r in mine if r["variant"] == treatment]
            c = stats.divergence(sum(base), sum(other), len(base), len(other))
            classes[c] = classes.get(c, 0) + 1
    sens = []
    for p in prompts:
        const = constant_ids(rows, p, vs)
        means = {}
        for v in vs:
            vals = []
            for r in rows:
                if r["prompt"] == p and r["variant"] == v:
                    keep = [ok for aid, ok in r["pass"].items() if aid not in const]
                    vals.append(sum(keep) / len(keep) if keep else None)
            means[v] = statistics.mean(vals) if vals and None not in vals else None
        if None not in means.values():
            sens.append(means[treatment] - means[control])
    per_prompt = {p: {"control": statistics.mean(score[p][control]), "treatment": statistics.mean(score[p][treatment]),
                      "d": x, "sd_control": s0, "sd_treatment": s1,
                      "tokens_control": statistics.mean(token[p][control]), "tokens_treatment": statistics.mean(token[p][treatment]),
                      "runs": [len(score[p][control]), len(score[p][treatment])]}
                  for p, x, s0, s1 in zip(prompts, d, sd[control], sd[treatment])}
    return {"control": control, "treatment": treatment, "prompts": len(prompts), "per_prompt": per_prompt, "H1": h1,
            "H2": h2, "H3": h3, "H5_ref_bytes": h5, "by_tag": by_tag, "divergence": classes,
            "sensitivity_without_constant": stats.paired_t(sens) if sens else None}


def decide_full(primary, faults, alpha=0.05):
    """The decision table of prereg-full.md for the primary comparison (Holm over H1 and H2)."""
    if faults:
        return "FAULT: fix the listed faults and run the missing runs again; no decision"
    h1, h2 = primary["H1"], primary["H2"]
    if h1["p"] is None:
        return "FAULT: fewer than 2 prompts"
    adj = stats.holm({"H1": h1["p"], "H2": h2["p"] if h2["p"] is not None else 1.0}, alpha)
    lo, hi, est = h1["ci"][0], h1["ci"][1], h1["mean"]
    if adj["H1"][1] and lo > 0 and est >= SESOI:
        return "H1 SUPPORTED: propose ICM for skills of the same type; test a 4th skill before a rollout"
    if adj["H2"][1] and primary["H2"]["ratio"] <= 0.90 and primary["H2"]["ratio_ci"][1] < 1.0 and lo > -SESOI:
        return "H2 SUPPORTED WITHOUT A LOSS IN H1: adopt for the token gain, per skill type"
    if est <= -SESOI and hi < 0:
        return "B WORSE: keep A; write the cause in the edit log"
    if lo >= -SESOI and hi <= SESOI and (primary["H2"]["ratio"] or 1.0) >= 1.0:
        return "NO EFFECT FOUND (CI inside +-5 pp, tokens not lower): keep A"
    return "INCONCLUSIVE: report the estimates and CIs; no change"


def strict_losses(rows, control, treatment, min_fail=2):
    """Prompts with an assertion that control passes in every run and treatment fails in min_fail runs or more."""
    out = {}
    for p in sorted({r["prompt"] for r in rows}):
        a = [r["pass"] for r in rows if r["prompt"] == p and r["variant"] == control]
        b = [r["pass"] for r in rows if r["prompt"] == p and r["variant"] == treatment]
        if not a or not b:
            continue
        ids = [k for k in a[0] if all(x.get(k) for x in a) and sum(not x.get(k) for x in b) >= min_fail]
        if ids:
            out[p] = ids
    return out


def decide_pilot(rows, d_pp, faults):
    """The pilot rule of the owner approval: a fault -> fix; clearly negative -> stop; else continue.
    Clearly negative: d at or below -10 pp, or in 2 prompts an assertion that A passes in every run and B
    fails in at least 2 runs (the calibrated strict loss)."""
    if faults:
        return "FIX: pipeline fault, run the pilot again"
    losses = strict_losses(rows, "a", "b")
    if d_pp <= -10 or len(losses) >= 2:
        return "STOP: clearly negative"
    return "CONTINUE to the full run"


def analyse(study):
    rows = []
    for skill, conf in study["skills"].items():
        rows += collect(skill, conf)
    control, treatment = study.get("primary", ["a", "b"])
    faults = [f"{r['prompt']} {r['variant']} {r['run']}: {f}" for r in rows for f in r["faults"]]
    primary = compare(rows, control, treatment)
    secondary = {f"{x}-{y}": compare([r for r in rows if r["variant"] in (x, y)], x, y)
                 for x, y in study.get("secondary", []) if any(r["variant"] == y for r in rows)}
    probes = {}
    for name, path in (study.get("probe") or {}).items():
        p = pathlib.Path(path)
        probes[name] = json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None
    totals = {}
    for r in rows:
        t = totals.setdefault(r["variant"], {"runs": 0, "cost_usd": 0.0, "attempt_cost_usd": 0.0, "tokens": 0})
        t["runs"] += 1
        t["cost_usd"] += r["cost_usd"]
        t["attempt_cost_usd"] += r["attempt_cost_usd"]
        t["tokens"] += r["tokens"]
    extra = {}
    low = set(study.get("low_baseline") or [])
    if low:
        extra["d_low_baseline"] = stats.paired_t([v["d"] for p, v in primary["per_prompt"].items() if p in low])
        extra["d_other"] = stats.paired_t([v["d"] for p, v in primary["per_prompt"].items() if p not in low])
    flagged = study.get("flagged") or {}
    if flagged:
        trimmed = [dict(r, **{"pass": {k: ok for k, ok in r["pass"].items() if k not in flagged.get(r["prompt"], [])}}) for r in rows]
        for r in trimmed:
            r["score"] = sum(r["pass"].values()) / len(r["pass"]) if r["pass"] else 0.0
        extra["without_flagged"] = compare(trimmed, control, treatment)["H1"]
    return {"rows": rows, "faults": faults, "primary": primary, "secondary": secondary, "probes": probes,
            "totals": totals, "extra": extra, "decision": decide_full(primary, faults)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--study", required=True, type=pathlib.Path)
    parser.add_argument("--json", type=pathlib.Path)
    args = parser.parse_args(argv)
    result = analyse(json.loads(args.study.read_text(encoding="utf-8")))
    if args.json:
        args.json.write_text(json.dumps(result, indent=1, default=str), encoding="utf-8")
    p = result["primary"]
    print("| Prompt | control | treatment | d | SD c | SD t | tokens c | tokens t |\n|---|---|---|---|---|---|---|---|")
    for name, v in p["per_prompt"].items():
        print(f"| {name} | {v['control']:.3f} | {v['treatment']:.3f} | {v['d']:+.3f} | {v['sd_control']:.3f} | "
              f"{v['sd_treatment']:.3f} | {v['tokens_control']:.0f} | {v['tokens_treatment']:.0f} |")
    print(f"H1: {p['H1']['mean']:+.4f} CI {p['H1']['ci']} p {p['H1']['p']}; sign {p['H1']['sign']}; "
          f"wilcoxon {p['H1']['wilcoxon']}")
    print(f"H2: ratio {p['H2']['ratio']} CI {p['H2']['ratio_ci']} p {p['H2']['p']}")
    print(f"faults: {len(result['faults'])}")
    for f in result["faults"][:20]:
        print(f"  {f}")
    print(f"DECISION: {result['decision']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
