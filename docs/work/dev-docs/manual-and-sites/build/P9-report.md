# P9 report: diagram.py (dev-docs 2.4.0, phase 3)

Package P9 of concept.md section 9.1, and the demo defects 8, 9, and 13.

## Files

| File | Change |
|---|---|
| `plugins/dev-docs/skills/doc-manual/scripts/diagram.py` | New. The command line, the spec rules, the tokens, the contrast check, and the check mode for SVG files (335 lines) |
| `plugins/dev-docs/skills/doc-manual/scripts/diagram_draw.py` | New. The SVG writer, the text width estimate, the title, and the legend with an icon for each sign (168 lines) |
| `plugins/dev-docs/skills/doc-manual/scripts/diagram_layouts.py` | New. The layouts flow, lanes, board, and git, each wide and narrow (354 lines) |
| `tests/test_diagram.py` | New. 34 tests |
| `plugins/dev-docs/skills/doc-manual/references/image-rules.md` | The diagram rules and the new section "diagram.py". The SVG template has a background rect, hex colours, a `desc`, and a legend line for the accent |
| `plugins/dev-docs/skills/doc-manual/SKILL.md` | `diagram.py` in `allowed-tools`, step 6, the commands, and the Audit rows 1 and 5 |
| `plugins/dev-docs/skills/doc-explanation/SKILL.md` | "A Mermaid diagram helps" became "A diagram (an SVG file) helps" (defect 13) |

The P8 builder changed `doc-manual/SKILL.md` at the same time (`oascheck.py`). Both changes are in the file. I did not touch `scaffold.py`, `assets/`, or a doc-site file.

## Decisions

1. **Three script files.** All the code in one file is more than 500 lines. `diagram.py` keeps the command line and the checks. The drawing is in two helper modules in the same folder, as `pagecheck_rules.py` does for `pagecheck.py`.
2. **Four kinds.** The concept names `board` and `flow`. The task also asks for lanes (a role view) and a git graph (lesson 7). So `kind` is `flow`, `lanes`, `board`, or `git`. The spec of grill.md ("Machine formats") is the base. A step is an object, not a string, because a step needs an actor, a number, and the next steps.
3. **Two variants.** A wide variant (680 px, the manual text column) and a narrow variant (340 px). The page shows them in a `picture` element with `min-width: 1152px` for the wide file. The reason: at 820 px the column is about 490 px. A scaled wide diagram then shows its text under 14 px. The narrow width is 340 px. The text column of a 390 px screen is 358 px. The design file says 12 px at 390 px (B3). The task asks for 14 px, and the script takes 14 px.
4. **Colours (defect 8).** Each colour is a hex value in the SVG. It comes from `tokens.json` or `tokens.css` of doc-site, else from design.md. The first shape is a background rect in `bg`. Theme `auto` adds a `prefers-color-scheme` block with the dark hex values, and it is light outside a browser. Theme `both` writes a light and a dark file. With the background rect, an auto file is readable on each page colour.
5. **The accent in the legend (defect 9).** Each drawn sign has `data-sign` and each legend entry `data-legend`. A sign without an entry is DG-LEGEND, also for the accent. The script writes no file then.
6. **The legend meaning comes from the spec.** The script does not invent a meaning. The writer knows what the sign means in this process.
7. **Extra rules.** DG-ACCENT allows one accent at most. DG-COLOR checks the contrast of the token colours. DG-SPEC checks the form: a loop goes in `back`, and no arrow runs through a step. Check mode adds DG-SVG, DG-BG, and DG-VAR. The five grill rules are as grill.md writes them, with the 0.55 x size x 1.1 estimate.

## Proof: the two Household process diagrams

The specs and the output are in `/home/maikel/.cache/tmp/claude-1000/s/945441145939/scratchpad/build/diagrams/` (`klusjes-proces.json`, `beloningen-proces.json`, 12 SVG files, the screenshots in `png/`, the review notes in `reviews/`). The colours come from `household-site/tokens.json` (violet accent #744ECF, not the fixed blue).

```text
$ python3 diagram.py klusjes-proces.json --tokens .../household-site/tokens.json --theme both
wrote klusjes-proces-wide-light.svg (680 x 645 px)
wrote klusjes-proces-narrow-light.svg (340 x 1217 px)
$ python3 diagram.py --check *narrow*.svg
6 file(s), 0 error(s)
$ python3 diagram.py --check *wide*.svg --column 680
6 file(s), 0 error(s)
```

I made screenshots with Chromium (`shot.py`), in light and dark. At 390 px the page shows the narrow file at 340 px. At 1440 px it shows the wide file at 680 px. `rsvg-convert` renders the files with the same colours, so the files work outside a browser. I looked at each screenshot with Read.

The klusjes spec now shows the branch after step 3: with or without a check by the parent. It also shows the step back from 4 to 3. The phase 1 version had a dashed box for the check. Its reviewer found that the arrows and the legend did not agree.

Blind symbol test (gates.md), each round with a fresh sub-agent, 4 images (both diagrams, narrow and wide):

| Round | Verdict | Changes after the round |
|---|---|---|
| 1 | pass, 4 of 4 | Two routes into step 5 got their own arrows. The legend icons of the branch and the step back follow the layout. More space above the legend. Spec text: "Nummer in een cirkel" for 4a and 4b, and "Household" instead of "Saldo" as the actor of step 5 |
| 2 | pass, 4 of 4 | None: the 2-round cap of image-rules.md |

## Checks

```text
$ python3 -m unittest tests.test_diagram
Ran 34 tests ... OK
$ python3 scripts/sync_shared.py
90 skills checked, 0 updated.
$ python3 -m unittest discover -s tests
Ran 970 tests in 51.294s
FAILED (failures=1, errors=7, skipped=27)
$ claude plugin validate --strict ./plugins/dev-docs
✔ Validation passed
```

The 8 failing tests are the Playwright tests of ux-design (`test_uxcheck`, `test_ux_batch2`, `test_ux_batch3`). Chromium does not start, because the `chrome-headless-shell` executable of Playwright is not installed. No other test fails.

doccheck (`--level standard`) shows 0 errors and 0 warnings on `image-rules.md`, `doc-manual/SKILL.md`, `doc-explanation/SKILL.md`, and this report. `skillcheck.py` on doc-manual shows 0 errors and 1 warning (SK-PORT on `argument-hint`, from phase 1).

## Open points

1. **The site theme.** An `img` cannot read the theme switch of the site. An `auto` file follows the system scheme. To follow the site theme, doc-site must show the light or the dark file of `--theme both`. That is a doc-site change (P8 or later), and image-rules.md does not say that doc-site does it.
2. **The Figure component of doc-site** shows one `img`. To show both variants, it needs the `picture` element of image-rules.md. Also a doc-site change.
3. **Round 2 findings, not fixed (round cap).**
   - The actor "Household" goes under the number, because the word does not fit next to it.
   - The exits of step 4 have no labels ("goed", "terug"). The legend explains them.
   - In the wide beloningen variant, the junction dot is near the arrow head into 4a.
   - The accent marks the element that each page is about, so it means another thing in each diagram.
4. **No edge labels.** A spec cannot put a word on an arrow. Add it when a test needs it.
5. **Not eval-tested.** The skill text changes have no eval case of their own. Cases 30 and 31 of phase 3 belong to P8 and P10. The edit-log row, the CHANGELOG entry, and the version are for the phase release.
6. **The demo pages** in the scratchpad still have the old SVG files. I did not change the demo. The new files are in the build folder.
