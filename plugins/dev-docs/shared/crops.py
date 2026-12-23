#!/usr/bin/env python3
"""crops: make the screen crops of the steps of a manual, sharp and complete (the crop helper).

    python3 crops.py crops.json [--check-only]

crops.json is a list of crops. Each crop has a source, a part, and an output name:

    {"out": "docs/manual/img/kind-afmaken-1",          the file name without -2x.png
     "html": "design/board.html" | "url": "http://127.0.0.1:4321/today" | "image": "shot-4k.png",
     "selector": "#chore-card",  or  "clip": [x, y, width, height],
     "padding": 12, "viewport": [390, 844], "scale": 2, "lang": "nl-NL", "theme": "light|dark|both", "reader": "child",
     "image_dark": "shot-4k-dark.png", "image_scale": 2,
     "actions": [{"click": "text=Today"}, {"fill": ["#name", "Sam"]}, {"press": "Enter"},
                 {"wait_for": ".sheet"}, {"wait": 300}, {"eval": "document.body.dataset.state='done'"},
                 {"replace": {"Feed the rabbit": "Het konijn eten geven"}}]}

- html or url: the page opens in Chromium with the viewport, the language, and the colour scheme of
  the theme, at device scale "scale" (default 2). The actions run in order, so a crop can show the
  state of an interactive design board. The crop is the box of the selector plus "padding" CSS px
  (default 12), or the clip box in CSS px. It fails when the content of the element scrolls (overflow
  auto, scroll, hidden, or clip with more content than the box), because then the crop cuts it. A child
  that only draws outside the box (overflow visible) is no fault (CROP-SCROLL). It fails when the part is
  wider than 640 CSS px, because the site shows a step crop at its CSS width in a text column of 680 px or
  less, and the text of a wider part gets too small to read (CROP-WIDE): crop a smaller part, or use the
  phone viewport. A crop for adults is 420 CSS px wide or more with its margin, or as wide as a phone
  viewport (CROP-NARROW, a warning), so that the site shows it at a readable size. "reader": "child" allows a crop of one control.
- replace: the text of the design in the language of the page. Each key is a text of the design (a label
  or sample data), each value its text from labels.md (the label or the proposal) or a sample in the page
  language. The action changes the text nodes, and the placeholder and value of a field, before the crop.
- image: a PNG of the design (a concept screenshot). "image_scale" is its pixel density: the pixel width
  of the file divided by the CSS width of its layout. Measure it, do not guess: a 3840 px file of a
  1920 px layout has 2, a 3840 px file of a 3840 px layout has 1 and gives a 1x crop (PNG-SCALE). The
  clip box is in CSS px of the image. "image_dark" gives the file of the dark theme for theme dark or
  both. A PNG keeps its own words: "replace" works only on html and url (bad usage, exit 2), so a PNG in another
  language than the page cannot go on the page (PC-IMG with the column lang of images.md).
- The output is <out>-2x.png at scale 2 (<out>.png at scale 1), and <out>-dark-2x.png for the dark
  theme. The site shows a -2x file at half its pixel size (docs-html.mjs of doc-site), and the pair
  of light and dark in the theme of the reader.
- After each crop, pngcheck.py (same folder) checks the file: PNG-EMPTY and PNG-CUT are errors.
  --check-only runs only these checks on the files that exist.

Needs Playwright for Python and a Chromium. Without the Chromium of Playwright, the script uses a
Chromium on the PATH. Exit code: 0 each crop is complete, 1 a crop has an error, 2 bad usage,
3 Playwright or Chromium is missing.
"""
from __future__ import annotations

import argparse
import base64
import json
import pathlib
import shutil
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pngcheck  # noqa: E402

THEMES = {"light": ["light"], "dark": ["dark"], "both": ["light", "dark"]}
MAX_WIDTH = 640  # CSS px: the widest step crop that shows its text at full size in the text column (CROP-WIDE)
MIN_WIDTH = 420  # CSS px: a narrower crop on a page for adults shows small beside the column (CROP-NARROW, review A)
SCROLLS = ("e => { const s = getComputedStyle(e), cut = (v) => ['auto', 'scroll', 'hidden', 'clip'].includes(v);"
           " return (cut(s.overflowY) && e.scrollHeight > e.clientHeight + 1)"
           " || (cut(s.overflowX) && e.scrollWidth > e.clientWidth + 1); }")
REPLACE = ("(map) => { const keys = Object.keys(map).sort((a, b) => b.length - a.length);"
           " const swap = (t) => keys.reduce((s, k) => s.split(k).join(map[k]), t);"
           " const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);"
           " for (let n = walk.nextNode(); n; n = walk.nextNode()) n.nodeValue = swap(n.nodeValue);"
           " for (const f of document.querySelectorAll('input, textarea')) {"
           " if (f.placeholder) f.placeholder = swap(f.placeholder); if (f.value) f.value = swap(f.value); } }")


def outputs(crop: dict) -> list[tuple[str, pathlib.Path]]:
    """(theme, file) for each file of one crop."""
    scale = crop.get("image_scale", 1) if "image" in crop else crop.get("scale", 2)
    tail = "-2x.png" if scale == 2 else ".png"
    base = crop["out"]
    return [(t, pathlib.Path(base + ("-dark" if t == "dark" else "") + tail)) for t in THEMES[crop.get("theme", "light")]]


def validate(crops) -> list[str]:
    problems = []
    if not isinstance(crops, list):
        return ["crops.json must be a list of crops"]
    for i, c in enumerate(crops):
        sources = [k for k in ("html", "url", "image") if k in c]
        if len(sources) != 1:
            problems.append(f"crop {i}: give exactly one of html, url, image")
        if "out" not in c:
            problems.append(f"crop {i}: no out")
        if "selector" not in c and "clip" not in c:
            problems.append(f"crop {i}: give selector or clip")
        if "image" in c and any("replace" in a for a in c.get("actions", []) if isinstance(a, dict)):
            problems.append(f"crop {i}: replace works only on html or url, not on an image (D8)")
        if "image" in c and "selector" in c:
            problems.append(f"crop {i}: an image crop needs clip, not selector")
        if c.get("theme", "light") not in THEMES:
            problems.append(f"crop {i}: theme is light, dark, or both")
        if c.get("theme") in ("dark", "both") and "image" in c and "image_dark" not in c:
            problems.append(f"crop {i}: a dark image crop needs image_dark")
    return problems


def _image_page(path: pathlib.Path, density: float) -> str:
    """A page that shows the image at its CSS size, so that device scale = density maps 1:1."""
    data = base64.b64encode(path.read_bytes()).decode()
    return (f"<!doctype html><html><head><style>html,body{{margin:0}}img{{display:block;zoom:{1 / density}}}</style>"
            f"</head><body><img src='data:image/png;base64,{data}'></body></html>")


def _act(page, actions: list[dict]) -> None:
    for a in actions or []:
        if "click" in a:
            page.locator(a["click"]).first.click()
        elif "fill" in a:
            page.locator(a["fill"][0]).first.fill(a["fill"][1])
        elif "press" in a:
            page.keyboard.press(a["press"])
        elif "wait_for" in a:
            page.locator(a["wait_for"]).first.wait_for()
        elif "wait" in a:
            page.wait_for_timeout(int(a["wait"]))
        elif "eval" in a:
            page.evaluate(a["eval"])
        elif "replace" in a:
            page.evaluate(REPLACE, a["replace"])


def width_findings(name: str, width: float, crop: dict) -> list[tuple[str, str, str]]:
    """CROP-WIDE: the text of a wider crop gets too small. CROP-NARROW: a step crop for adults is 420 CSS px or
    more with its margin, or the full width of a phone viewport, so the site shows it at a readable size. A crop
    for a child ("reader": "child") can be a single control."""
    if width > MAX_WIDTH + 2 * crop.get("padding", 12):
        return [("error", "CROP-WIDE", f"{name}: {width:.0f} CSS px wide, {MAX_WIDTH} at most: crop a smaller part, "
                 "or use the phone viewport [390, 844]")]
    least = MIN_WIDTH if "image" in crop else min(MIN_WIDTH, crop.get("viewport", [390, 844])[0])  # a phone is 390 wide
    if width < least and crop.get("reader") != "child":
        return [("warning", "CROP-NARROW", f"{name}: {width:.0f} CSS px wide, {least} at least: crop the part "
                 "with its context, or give \"reader\": \"child\"")]
    return []


def shoot(browser, crop: dict, base: pathlib.Path) -> list[tuple[str, str, str]]:
    """Make the files of one crop. Return (severity, rule, message) for each problem."""
    found = []
    for theme, out in outputs(crop):
        out = out if out.is_absolute() else base / out
        out.parent.mkdir(parents=True, exist_ok=True)
        if "image" in crop:
            density = crop.get("image_scale", 1)
            src = base / crop["image_dark" if theme == "dark" else "image"]
            page = browser.new_page(device_scale_factor=density, viewport={"width": 400, "height": 400})
            page.set_content(_image_page(src, density))
        else:
            w, h = crop.get("viewport", [390, 844])
            page = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=crop.get("scale", 2),
                                    locale=crop.get("lang", "nl-NL"), color_scheme=theme)
            page.goto(crop["url"] if "url" in crop else (base / crop["html"]).resolve().as_uri())
        page.wait_for_load_state("networkidle")
        _act(page, crop.get("actions"))
        if "clip" in crop:
            x, y, w, h = crop["clip"]
            box = {"x": x, "y": y, "width": w, "height": h}
            found += width_findings(out.name, w, {**crop, "padding": 0})  # a clip has no margin
        else:
            el = page.locator(crop["selector"]).first
            el.scroll_into_view_if_needed()
            if el.evaluate(SCROLLS):
                found.append(("error", "CROP-SCROLL", f"{out.name}: the content of {crop['selector']} scrolls, so the crop cuts it. "
                              "Select the inner element, or make the viewport higher"))
            b = el.bounding_box()
            pad = crop.get("padding", 12)
            found += width_findings(out.name, b["width"] + 2 * pad, crop)
            scroll = page.evaluate("[window.scrollX, window.scrollY]")
            box = {"x": max(0, b["x"] + scroll[0] - pad), "y": max(0, b["y"] + scroll[1] - pad),
                   "width": b["width"] + 2 * pad, "height": b["height"] + 2 * pad}
        page.screenshot(path=str(out), clip=box, full_page=True)
        page.close()
        found += [f for f in pngcheck.findings(out) if f[1] != "PNG-SCALE" or "-2x" not in out.name]
    return found


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Make the screen crops of a manual (the crop helper).")
    ap.add_argument("spec", type=pathlib.Path)
    ap.add_argument("--check-only", action="store_true", help="only check the files that exist")
    args = ap.parse_args(argv)
    try:
        crops = json.loads(args.spec.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"crops: cannot read {args.spec}: {exc}", file=sys.stderr)
        return 2
    problems = validate(crops)
    if problems:
        for p in problems:
            print(f"crops: {p}", file=sys.stderr)
        return 2
    base = args.spec.resolve().parent
    found: list[tuple[str, str, str]] = []
    if args.check_only:
        for crop in crops:
            for _, out in outputs(crop):
                path = out if out.is_absolute() else base / out
                found += pngcheck.findings(path) if path.is_file() else [("error", "CROP-MISSING", f"{path.name}: no file")]
    else:
        try:
            from playwright.sync_api import Error as PlaywrightError, sync_playwright
        except ImportError:
            print("crops: Playwright for Python is missing: pip install playwright==<pin of versions.json>", file=sys.stderr)
            return 3
        with sync_playwright() as p:
            try:
                browser = p.chromium.launch()
            except PlaywrightError:
                exe = shutil.which("chromium") or shutil.which("chromium-browser") or shutil.which("google-chrome")
                if not exe:
                    print("crops: no Chromium: run python3 -m playwright install chromium", file=sys.stderr)
                    return 3
                browser = p.chromium.launch(executable_path=exe)
            for crop in crops:
                found += shoot(browser, crop, base)
            browser.close()
    for severity, rule, message in found:
        print(f"{severity} {rule} {message}")
    errors = sum(f[0] == "error" for f in found)
    print(f"crops: {errors} errors | crops={len(crops)} files={sum(len(outputs(c)) for c in crops)}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
