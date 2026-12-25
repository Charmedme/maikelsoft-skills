#!/usr/bin/env python3
"""oascheck: check an OpenAPI 3.0, 3.1, or 3.2 file for the developer docs (doc-manual).

Usage:
    python3 oascheck.py FILE [--errors PAGE] [--style STYLE_MD] [--format text|json]

FILE is the OpenAPI file. JSON is read with the standard library. For YAML, the script
uses PyYAML when it is installed. Else it stops with exit code 3 and prints the command
that makes a JSON copy (Redocly CLI bundle). The script never writes, reformats, or saves
FILE: the contract is a read-only input (DR-56).

Rules (grill file of the concept, "oascheck.py"):
    OA-DESC     each operation, parameter, and schema property has a description that is
                more than its name (a schema or the API without one: warning)
    OA-OPID     each operation has a unique operationId and a summary that starts with a verb
    OA-TAGS     each operation has a tag, and each tag has a description in the tags list
    OA-ERR      each operation has an error response; each 4xx and 5xx response has a
                description and a schema, as problem details (application/problem+json).
                With --errors PAGE: each error code has a catalogue row with cause, fix, retry
    OA-DEPR     each deprecated item has "Replacement:" and "End date:" in its description
    OA-EXAMPLE  each request body has an example; each operation with a response body has
                a response example
    OA-AUTH     the file has security schemes with a description, and each security
                requirement names a defined scheme
    OA-SERVER   the file has servers, no server is localhost, and with --style each server
                is a row with sandbox yes in the table "Try-it servers" of style.md
    OA-REF      each $ref resolves (only local references; bundle a file with external ones)

Each finding gives the path in the file, for example paths./orders/{id}.get.responses.404.
Exit code: 0 no errors, 1 errors, 2 bad usage or not an OpenAPI 3 file,
3 a YAML file and PyYAML is not installed. Python standard library only.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

try:  # optional: PyYAML reads YAML files. Without it, the script asks for a JSON copy (exit 3).
    import yaml  # type: ignore
except ImportError:  # pragma: no cover - depends on the machine
    yaml = None

# The Redocly CLI pin of the bundle command (npm registry, fetched 2026-12-21).
REDOCLY_PIN = "2.98.0"
METHODS = ("get", "put", "post", "delete", "options", "head", "patch", "trace", "query")
# The first word of an English summary. A Dutch summary ends with the verb (object + infinitive).
VERBS = set("""add approve archive assign authenticate authorize cancel change check close complete confirm
connect copy count create deactivate decline delete disable download enable end export fetch find generate get
import invite issue join leave link list lock log merge move notify open pause place post publish put read receive
refresh refund register reject release remove rename replace request reset resend restore resume retrieve revoke
rotate run search send set sign start stop submit subscribe suspend sync test transfer unlink unlock unsubscribe
update upload validate verify view void watch write""".split())
DEPR_MARKS = (("replacement:", "vervanging:"), ("end date:", "einddatum:"))
CATALOGUE_COLS = {"cause": ("cause", "oorzaak"), "fix": ("fix", "oplossing"), "retry": ("retry", "opnieuw")}


class InputError(Exception):
    """The file cannot be read, or it is not an OpenAPI 3 document."""


class NeedJson(Exception):
    """A YAML file, and PyYAML is not installed."""


def load(path: pathlib.Path) -> dict:
    """Read FILE as JSON, or as YAML with PyYAML. Never write to it."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise InputError(f"cannot read {path}: {exc}") from exc
    if path.suffix.lower() in (".yaml", ".yml") or not text.lstrip().startswith("{"):
        if yaml is None:
            raise NeedJson(path)
        try:
            data = yaml.safe_load(text)
        except yaml.YAMLError as exc:
            raise InputError(f"{path} is not valid YAML: {exc}") from exc
    else:
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            raise InputError(f"{path} is not valid JSON: line {exc.lineno}: {exc.msg}") from exc
    if not isinstance(data, dict):
        raise InputError(f"{path}: the top level is not an object")
    version = str(data.get("openapi", ""))
    if not re.match(r"3\.[012]\.\d+", version):
        found = f"swagger {data['swagger']}" if "swagger" in data else (version or "no openapi field")
        raise InputError(f"{path}: not an OpenAPI 3.0, 3.1, or 3.2 file ({found})")
    return data


class Spec:
    """The document, a resolver for local $ref values, and the list of findings."""

    def __init__(self, data: dict):
        self.data = data
        self.version = str(data.get("openapi"))
        self.operations = 0
        self.found: list[tuple[str, str, str, str]] = []

    def add(self, sev: str, rule: str, where: str, msg: str) -> None:
        item = (sev, rule, where, msg)
        if item not in self.found:
            self.found.append(item)

    def resolve(self, node, where: str):
        """Follow $ref until a node without one. Return (node, the path of the node)."""
        seen: set[str] = set()
        while isinstance(node, dict) and isinstance(node.get("$ref"), str):
            ref = node["$ref"]
            if not ref.startswith("#/"):
                self.add("warning", "OA-REF", where, f"external $ref not followed: {ref} (bundle the file first)")
                return None, where
            if ref in seen:
                return None, where
            seen.add(ref)
            target = self.data
            for part in ref[2:].split("/"):
                part = part.replace("~1", "/").replace("~0", "~")
                target = target.get(part) if isinstance(target, dict) else None
            if target is None:
                self.add("error", "OA-REF", where, f"$ref does not resolve: {ref}")
                return None, where
            node, where = target, ref[2:].replace("/", ".")
        return node, where


def norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", str(text).lower())


def weak(description, name: str) -> bool:
    """True when the description is empty or only repeats the name."""
    text = description.strip() if isinstance(description, str) else ""
    return not text or norm(text) == norm(name) or len(norm(text)) < 3


def has_example(media: dict, schema) -> bool:
    if "example" in media or media.get("examples"):
        return True
    return isinstance(schema, dict) and ("example" in schema or bool(schema.get("examples")))


def operations(spec: Spec):
    """Yield (path, method, operation, where, path item) for each operation, with additionalOperations (3.2)."""
    for path, item in (spec.data.get("paths") or {}).items():
        item, item_where = spec.resolve(item, f"paths.{path}")
        if not isinstance(item, dict):
            continue
        for method in METHODS:
            if isinstance(item.get(method), dict):
                yield path, method, item[method], f"{item_where}.{method}", item
        for method, op in (item.get("additionalOperations") or {}).items():
            if isinstance(op, dict):
                yield path, method, op, f"{item_where}.additionalOperations.{method}", item


def check_deprecated(spec: Spec, node: dict, where: str, what: str) -> None:
    if node.get("deprecated") is True:
        text = str(node.get("description") or "").lower()
        missing = [marks[0].capitalize() for marks in DEPR_MARKS if not any(m in text for m in marks)]
        if missing:
            spec.add("error", "OA-DEPR", where,
                     f"the deprecated {what} has no line {' and no line '.join(missing)} in its description")


def check_schema(spec: Spec, schema, where: str, seen: set) -> None:
    """OA-DESC and OA-DEPR for the properties of a schema, through allOf, oneOf, anyOf, items, and $ref."""
    schema, where = spec.resolve(schema, where)
    if not isinstance(schema, dict) or where in seen:
        return
    seen.add(where)
    check_deprecated(spec, schema, where, "schema")
    for name, prop in (schema.get("properties") or {}).items():
        pwhere = f"{where}.properties.{name}"
        if isinstance(prop, dict) and set(prop) == {"$ref"}:
            check_schema(spec, prop, pwhere, seen)
        elif isinstance(prop, dict):
            if weak(prop.get("description"), name):
                spec.add("error", "OA-DESC", pwhere, f"the property '{name}' has no description")
            check_deprecated(spec, prop, pwhere, "property")
            check_schema(spec, prop, pwhere, seen)
    for key in ("allOf", "oneOf", "anyOf"):
        for i, part in enumerate(schema.get(key) or []):
            check_schema(spec, part, f"{where}.{key}.{i}", seen)
    if isinstance(schema.get("items"), dict):
        check_schema(spec, schema["items"], f"{where}.items", seen)


def check_components(spec: Spec, seen: set) -> None:
    for name, schema in ((spec.data.get("components") or {}).get("schemas") or {}).items():
        where = f"components.schemas.{name}"
        if isinstance(schema, dict) and "$ref" not in schema and weak(schema.get("description"), name):
            spec.add("warning", "OA-DESC", where, f"the schema '{name}' has no description")
        check_schema(spec, schema, where, seen)


def check_info_and_tags(spec: Spec) -> dict:
    info = spec.data.get("info") or {}
    if weak(info.get("description"), info.get("title", "")):
        spec.add("warning", "OA-DESC", "info.description", "the API has no description")
    tags = {}
    for i, tag in enumerate(spec.data.get("tags") or []):
        if isinstance(tag, dict) and tag.get("name"):
            tags[tag["name"]] = tag
            if weak(tag.get("description"), tag["name"]):
                spec.add("warning", "OA-TAGS", f"tags.{i}", f"the tag '{tag['name']}' has no description")
    return tags


def check_requirements(spec: Spec, reqs, where: str, schemes: set) -> None:
    for i, req in enumerate(reqs or []):
        for name in req or {}:
            if name not in schemes:
                spec.add("error", "OA-AUTH", f"{where}.{i}", f"the security requirement names no defined scheme: {name}")


def check_auth(spec: Spec) -> set:
    schemes = (spec.data.get("components") or {}).get("securitySchemes") or {}
    if not schemes:
        spec.add("error", "OA-AUTH", "components.securitySchemes", "the file has no security schemes")
    for name, scheme in schemes.items():
        scheme, where = spec.resolve(scheme, f"components.securitySchemes.{name}")
        if isinstance(scheme, dict) and weak(scheme.get("description"), name):
            spec.add("error", "OA-AUTH", where,
                     f"the security scheme '{name}' has no description (how to get and send the credential)")
    check_requirements(spec, spec.data.get("security"), "security", set(schemes))
    return set(schemes)


def sandbox_urls(style: pathlib.Path) -> set[str]:
    """The URLs with sandbox yes in the table under the H2 'Try-it servers' of style.md."""
    urls, inside, cols = set(), False, []
    for line in style.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            inside, cols = line[3:].strip().lower() == "try-it servers", []
            continue
        if not inside or not line.strip().startswith("|"):
            continue
        cells = [c.strip().strip("`") for c in line.strip().strip("|").split("|")]
        if not cols:
            cols = [c.lower() for c in cells]
        elif not set("".join(cells)) <= set("-: ") and {"url", "sandbox"} <= set(cols):
            row = dict(zip(cols, cells))
            if row.get("sandbox", "").lower() in ("yes", "ja"):
                urls.add(row["url"].rstrip("/"))
    return urls


def check_servers(spec: Spec, style: pathlib.Path | None) -> None:
    servers = [(f"servers.{i}", s) for i, s in enumerate(spec.data.get("servers") or [])]
    for _path, _method, op, where, _item in operations(spec):
        servers += [(f"{where}.servers.{i}", s) for i, s in enumerate(op.get("servers") or [])]
    if not servers:
        spec.add("error", "OA-SERVER", "servers", "the file has no servers, so the try-it client has no target")
    sandbox = sandbox_urls(style) if style else None
    for where, server in servers:
        url = str((server or {}).get("url", "")) if isinstance(server, dict) else ""
        if re.search(r"//(localhost|127\.0\.0\.1|0\.0\.0\.0|\[::1\])([:/]|$)", url):
            spec.add("error", "OA-SERVER", where, f"the server URL is a local host: {url}")
        elif url.startswith("http://"):
            spec.add("warning", "OA-SERVER", where, f"the server URL is not HTTPS: {url}")
        if sandbox is not None and url.rstrip("/") not in sandbox:
            spec.add("error", "OA-SERVER", where,
                     f"the try-it server {url} is not a row with sandbox yes in 'Try-it servers' of style.md")


def error_codes(response: dict, content: dict) -> set[str]:
    """The error codes of a response: 'Code: x' in its description, and the code of its examples."""
    codes = set(re.findall(r"\b[Cc]ode\s*[:=]\s*`?([A-Za-z][\w.\-]*[A-Za-z0-9])", str(response.get("description", ""))))
    for media in content.values():
        values = [media.get("example")] + [e.get("value") for e in (media.get("examples") or {}).values()
                                           if isinstance(e, dict)]
        codes |= {v["code"] for v in values if isinstance(v, dict) and isinstance(v.get("code"), str)}
    return codes


def check_summary(spec: Spec, op: dict, where: str, label: str, ids: dict) -> str:
    op_id = op.get("operationId")
    if not op_id:
        spec.add("error", "OA-OPID", where, f"{label} has no operationId")
    elif op_id in ids:
        spec.add("error", "OA-OPID", where, f"the operationId '{op_id}' is also used at {ids[op_id]}")
    else:
        ids[op_id] = where
    summary = str(op.get("summary") or "").strip()
    words = re.findall(r"[A-Za-z][\w-]*", summary)
    if not words:
        spec.add("error", "OA-OPID", where, f"{label} has no summary")
    elif words[0].lower() not in VERBS and not (len(words) > 1 and words[-1].endswith("en")):
        spec.add("warning", "OA-OPID", where, f"the summary '{summary}' does not start with a verb")
    return summary


def check_responses(spec: Spec, op: dict, where: str, label: str, catalogue: list[str] | None) -> None:
    bodies = examples = errors = 0
    for status, response in (op.get("responses") or {}).items():
        code = str(status)
        response, rwhere = spec.resolve(response, f"{where}.responses.{code}")
        if not isinstance(response, dict):
            continue
        content = response.get("content") or {}
        if code[0] in "45" or code == "default":
            errors += 1
            if weak(response.get("description"), code):
                spec.add("error", "OA-ERR", rwhere, f"the {code} response of {label} has no description")
            if not any(isinstance(m, dict) and m.get("schema") for m in content.values()):
                spec.add("error", "OA-ERR", rwhere,
                         f"the {code} response of {label} has no schema (use problem details, RFC 9457)")
            elif not any("problem+json" in m for m in content):
                spec.add("warning", "OA-ERR", rwhere, f"the {code} response of {label} is not application/problem+json")
            if catalogue is not None:
                for want in sorted(error_codes(response, content)) or [code]:
                    check_catalogue(spec, catalogue, want, rwhere)
        elif code.startswith("2"):
            for media in content.values():
                schema, _ = spec.resolve(media.get("schema"), rwhere) if isinstance(media, dict) else (None, rwhere)
                if schema is not None:
                    bodies += 1
                    examples += has_example(media, schema)
        for mtype, media in content.items():
            if isinstance(media, dict) and media.get("schema") is not None:
                check_schema(spec, media["schema"], f"{rwhere}.content.{mtype}.schema", set())
    if not errors:
        spec.add("error", "OA-ERR", f"{where}.responses", f"{label} has no 4xx or 5xx response")
    if bodies and not examples:
        spec.add("error", "OA-EXAMPLE", f"{where}.responses", f"{label} has no response example")


def check_operation(spec: Spec, path: str, method: str, op: dict, where: str, item: dict,
                    known: tuple[dict, set, dict], catalogue: list[str] | None) -> None:
    tags, schemes, ids = known
    label = f"{method.upper()} {path}"
    summary = check_summary(spec, op, where, label, ids)
    if weak(op.get("description"), summary or label):
        spec.add("error", "OA-DESC", where, f"{label} has no description")
    check_deprecated(spec, op, where, "operation")
    if not op.get("tags"):
        spec.add("error", "OA-TAGS", where, f"{label} has no tag")
    for tag in op.get("tags") or []:
        if tag not in tags:
            spec.add("warning", "OA-TAGS", where, f"the tag '{tag}' is not in the tags list with a description")
    check_requirements(spec, op.get("security"), f"{where}.security", schemes)
    for i, param in enumerate(list(item.get("parameters") or []) + list(op.get("parameters") or [])):
        param, pwhere = spec.resolve(param, f"{where}.parameters.{i}")
        if isinstance(param, dict):
            name = str(param.get("name", ""))
            if weak(param.get("description"), name):
                spec.add("error", "OA-DESC", pwhere,
                         f"the {param.get('in', '')} parameter '{name}' of {label} has no description")
            check_deprecated(spec, param, pwhere, "parameter")
    body, bwhere = spec.resolve(op.get("requestBody"), f"{where}.requestBody")
    if isinstance(body, dict):
        for mtype, media in (body.get("content") or {}).items():
            schema, _ = spec.resolve(media.get("schema"), f"{bwhere}.content.{mtype}.schema")
            if not has_example(media, schema):
                spec.add("error", "OA-EXAMPLE", f"{bwhere}.content.{mtype}", f"the request body of {label} has no example")
            check_schema(spec, media.get("schema"), f"{bwhere}.content.{mtype}.schema", set())
    check_responses(spec, op, where, label, catalogue)


def catalogue_rows(page: pathlib.Path) -> list[str]:
    """The rows of each Markdown table with the columns cause, fix, and retry (Dutch: oorzaak, oplossing, opnieuw).

    Each row is its cells joined with ' | ', plus ' <empty NAME>' for each required cell without text."""
    rows, cols = [], None
    for line in page.read_text(encoding="utf-8").splitlines():
        if not line.strip().startswith("|"):
            cols = None
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cols is None:
            low = [c.lower().strip("*` ") for c in cells]
            found = {key: next((i for i, c in enumerate(low) if c.startswith(names)), None)
                     for key, names in CATALOGUE_COLS.items()}
            cols = found if None not in found.values() else {}
        elif cols and not set("".join(cells)) <= set("-: "):
            empty = [key for key, i in cols.items() if i >= len(cells) or not cells[i].strip("`*- ")]
            rows.append(" | ".join(cells) + "".join(f" <empty {k}>" for k in empty))
    return rows


def check_catalogue(spec: Spec, rows: list[str], code: str, where: str) -> None:
    pattern = re.compile(rf"(?<![\w-]){re.escape(code)}(?![\w-])")
    hits = [row for row in rows if pattern.search(row.split(" <empty")[0])]
    if not hits:
        spec.add("error", "OA-ERR", where, f"the error catalogue has no row for {code}")
    elif all("<empty" in row for row in hits):
        missing = sorted(set(re.findall(r"<empty (\w+)>", hits[0])))
        spec.add("error", "OA-ERR", where, f"the catalogue row of {code} has no {', '.join(missing)}")


def run(data: dict, errors_page: pathlib.Path | None = None, style: pathlib.Path | None = None) -> Spec:
    """Check the document. Return the Spec with its findings."""
    spec = Spec(data)
    catalogue = catalogue_rows(errors_page) if errors_page else None
    if errors_page and not catalogue:
        spec.add("error", "OA-ERR", errors_page.name, "the page has no table with the columns cause, fix, and retry")
    known = (check_info_and_tags(spec), check_auth(spec), {})
    check_servers(spec, style)
    check_components(spec, set())
    for path, method, op, where, item in operations(spec):
        spec.operations += 1
        check_operation(spec, path, method, op, where, item, known, catalogue)
    if not spec.operations:
        spec.add("error", "OA-OPID", "paths", "the file has no operations")
    return spec


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("file", type=pathlib.Path)
    ap.add_argument("--errors", type=pathlib.Path, metavar="PAGE", help="the error catalogue page (Markdown)")
    ap.add_argument("--style", type=pathlib.Path, metavar="STYLE_MD", help="style.md with the table Try-it servers")
    ap.add_argument("--format", choices=["text", "json"], default="text")
    args = ap.parse_args(argv)
    for extra in (args.errors, args.style):
        if extra is not None and not extra.is_file():
            print(f"oascheck: {extra} does not exist", file=sys.stderr)
            return 2
    try:
        spec = run(load(args.file), args.errors, args.style)
    except NeedJson:
        out = args.file.with_suffix(".bundled.json").name
        print(f"oascheck: {args.file} is YAML, and PyYAML is not installed. Make a JSON copy, then check the copy:\n"
              f"  npx --yes @redocly/cli@{REDOCLY_PIN} bundle {args.file} --ext json --output {out}\n"
              f"  python3 oascheck.py {out}", file=sys.stderr)
        return 3
    except InputError as exc:
        print(f"oascheck: {exc}", file=sys.stderr)
        return 2
    found = sorted(spec.found, key=lambda f: (f[0] != "error", f[2]))
    errors = sum(f[0] == "error" for f in found)
    if args.format == "json":
        print(json.dumps([dict(zip(("severity", "rule", "path", "message"), f)) for f in found], indent=1))
    else:
        for sev, rule, where, msg in found:
            print(f"{args.file.name}: {where}: {sev.upper()} {rule} {msg}")
        print(f"oascheck: {errors} errors, {len(found) - errors} warnings | openapi={spec.version} "
              f"operations={spec.operations}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
