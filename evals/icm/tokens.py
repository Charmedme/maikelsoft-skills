#!/usr/bin/env python3
"""Token totals, cost, and file reads of eval runs, from the stream-json records of claude.

    python3 evals/icm/tokens.py <record or run folder> [...] [--kind dev-docs|dev-stack|product-flow]
    python3 evals/icm/tokens.py --runs <runs> --kind dev-docs        # each record under <runs>/_records

Where the streams of a run are (the layouts of the runners):

- dev-docs (and the other runners on evals/skillrun.py): <runs>/_records/<case>/<variant>/<n>/stream.jsonl,
  or turn-1/, turn-2/, ... below that folder for a conversation.
- dev-stack: <run>/stream.jsonl.
- product-flow v2: <run>/turn-1.jsonl, <run>/turn-2.jsonl, ...
A failed attempt that the harness started again is in attempt-<n>/ (dev-docs, dev-stack) or
logs/turn-<n>/attempt-<m>/ (product-flow). Its tokens are not part of the run; its cost is, as "attempt_cost_usd".

Facts of the stream (checked on recorded runs):
- The "usage" of a "result" event counts the API calls of that claude start only. A turn that resumes the
  session (--resume) starts again from zero.
- "modelUsage" and "total_cost_usd" count the whole session, also in a resumed turn. So the cost of a
  conversation is the cost of its last turn, not the sum.
- "modelUsage" also holds the calls of other models (for example a Haiku call of WebFetch); "usage" holds
  only the main model. So "consistent" compares the summed usage with the modelUsage of the main model
  (the model of the init event) only, and "other_models" lists the tokens of the other models.
- The output_tokens of the "assistant" events are partial. Only the result event has the full count.

Standard library only. Python 3.12 or later.
"""
import argparse
import json
import pathlib
import re
import sys

KEYS = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")
MODEL_KEYS = {"input_tokens": "inputTokens", "cache_creation_input_tokens": "cacheCreationInputTokens",
              "cache_read_input_tokens": "cacheReadInputTokens", "output_tokens": "outputTokens"}
KINDS = ("dev-docs", "dev-stack", "product-flow")


def events(path):
    """The JSON events of a stream-json file. A line that is not JSON is skipped."""
    path = pathlib.Path(path)
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("{"):
            try:
                yield json.loads(line)
            except ValueError:
                continue


def _turn_number(path):
    m = re.search(r"turn-(\d+)", str(path))
    return int(m.group(1)) if m else 0


def streams(folder, kind="dev-docs"):
    """The stream files of the final attempt of one run, in turn order."""
    folder = pathlib.Path(folder)
    if kind == "product-flow":
        return sorted(folder.glob("turn-*.jsonl"), key=_turn_number)
    turns = sorted(folder.glob("turn-*/stream.jsonl"), key=_turn_number)
    if turns:
        return turns
    return [folder / "stream.jsonl"] if (folder / "stream.jsonl").is_file() else []


def attempt_streams(folder, kind="dev-docs"):
    """The stream files of the failed attempts of one run (the harness started the run again)."""
    folder = pathlib.Path(folder)
    if kind == "product-flow":
        return sorted(folder.glob("logs/turn-*/attempt-*/stream.jsonl"))
    return sorted(folder.glob("attempt-*/stream.jsonl")) + sorted(folder.glob("turn-*/attempt-*/stream.jsonl"))


def last_cost(stream):
    """The total_cost_usd of the last result event of a stream (0.0 when there is none)."""
    cost = 0.0
    for ev in events(stream):
        if ev.get("type") == "result":
            cost = ev.get("total_cost_usd") or 0.0
    return cost


def model_total(model_usage, only=None):
    """The summed counts of a modelUsage object, in the keys of usage. only: one model name, or None for all."""
    out = dict.fromkeys(KEYS, 0)
    for name, mu in (model_usage or {}).items():
        if only is not None and name != only:
            continue
        for key, mkey in MODEL_KEYS.items():
            out[key] += mu.get(mkey) or 0
    return out


def totals_of(paths, attempts=()):
    """The facts of one run from its stream files (in turn order) and its failed attempts."""
    tokens = dict.fromkeys(KEYS, 0)
    tokens["thinking_tokens"] = 0
    tools, reads, skills = {}, [], []
    results, cost, turns, duration, last_model, main = 0, 0.0, 0, 0, None, None
    for stream in paths:
        for ev in events(stream):
            kind = ev.get("type")
            if kind == "system" and ev.get("subtype") == "init" and main is None:
                main = ev.get("model")
            elif kind == "assistant":
                content = (ev.get("message") or {}).get("content")
                for block in content if isinstance(content, list) else []:
                    if not isinstance(block, dict) or block.get("type") != "tool_use":
                        continue
                    name = block.get("name") or "?"
                    tools[name] = tools.get(name, 0) + 1
                    args = block.get("input") or {}
                    if name == "Read" and args.get("file_path"):
                        reads.append(str(args["file_path"]))
                    if name == "Skill":
                        skills.append(str(args.get("skill", "")))
            elif kind == "result":
                results += 1
                usage = ev.get("usage") or {}
                for key in KEYS:
                    tokens[key] += usage.get(key) or 0
                tokens["thinking_tokens"] += (usage.get("output_tokens_details") or {}).get("thinking_tokens") or 0
                cost = ev.get("total_cost_usd") or 0.0
                turns += ev.get("num_turns") or 0
                duration += ev.get("duration_ms") or 0
                last_model = ev.get("modelUsage")
    tokens["total"] = sum(tokens[k] for k in KEYS)
    consistent, other = None, {}
    if last_model is not None:
        name = main if main in (last_model or {}) else None
        if name is None and len(last_model) == 1:
            name = next(iter(last_model))
        if name is not None:
            consistent = all(model_total(last_model, name)[k] == tokens[k] for k in KEYS)
            other = {m: sum(model_total(last_model, m).values()) for m in last_model if m != name}
    return {"streams": len(paths), "results": results, "main_model": main, "tokens": tokens,
            "cost_usd": round(cost, 6), "attempt_cost_usd": round(sum(last_cost(a) for a in attempts), 6),
            "attempts": len(attempts), "num_turns": turns, "duration_ms": duration, "tools": tools,
            "reads": reads, "skills": skills, "consistent": consistent, "other_models": other}


def totals(folder, kind="dev-docs"):
    """The facts of one record (dev-docs) or run folder (dev-stack, product-flow)."""
    out = totals_of(streams(folder, kind), attempt_streams(folder, kind))
    out["record"] = str(folder)
    return out


def records(runs):
    """Each record folder of the dev-docs layout under <runs>/_records."""
    base = pathlib.Path(runs) / "_records"
    found = set()
    for stream in base.rglob("stream.jsonl"):
        folder = stream.parent
        if folder.name.startswith("attempt-"):
            folder = folder.parent
        if folder.name.startswith("turn-"):
            folder = folder.parent
        if folder.name.startswith("human-") or any(p.startswith(("human-", "attempt-")) for p in folder.parts[-2:]):
            continue
        found.add(folder)
    return sorted(found)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("records", nargs="*", type=pathlib.Path)
    parser.add_argument("--runs", type=pathlib.Path, help="a dev-docs runs folder: each record under <runs>/_records")
    parser.add_argument("--kind", choices=KINDS, default="dev-docs")
    args = parser.parse_args(argv)
    items = list(args.records) + (records(args.runs) if args.runs else [])
    if not items:
        parser.error("give a record or --runs")
    for item in items:
        print(json.dumps(totals(item, args.kind), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
