# Build report: package P8

This is package P8 of phase 3 ([concept](../concept.md), section 9.1). It has `oascheck.py` with its tests, and the Scalar page of the API reference in the assets of `doc-site`. It also has the option `scaffold.py --openapi` and eval case 30. Builder: one session, no commit. Date: 2026-12-21.

## Files

New files:

| File | Content |
|---|---|
| `plugins/dev-docs/skills/doc-manual/scripts/oascheck.py` | The OpenAPI checks OA-DESC, OA-OPID, OA-TAGS, OA-ERR, OA-DEPR, OA-EXAMPLE, OA-AUTH, OA-SERVER, and OA-REF. 448 lines, standard library, never writes the file |
| `tests/test_oascheck.py` | 28 tests: each rule, the clean file, 3.0 and 3.2, the catalogue page, the sandbox rows, YAML without PyYAML, a file that does not change |
| `plugins/dev-docs/skills/doc-site/assets/openapi/ApiReference.astro` | The page: Scalar inside `StarlightPage`, the mode sync with `data-theme`, one main landmark |
| `.../assets/openapi/scalar.css` | The Scalar theme: each colour variable takes a site token, and the layout fixes of the review |
| `.../assets/openapi/copy-scalar.mjs.tmpl` | Copies the Scalar build and the OpenAPI file to `public/` before each build |
| `.../assets/openapi/api.astro.tmpl` | The route of one language |

Changed files:

| File | Change |
|---|---|
| `.../doc-site/scripts/scaffold.py` | Option `--openapi` (profile `developer` only): the page, the sidebar link, the start page link, `sitecheck.json`, `.gitignore`, and `package.json` |
| `.../doc-site/scripts/sitecheck.py` | Key `js_kb_routes`: an A17 budget for one route |
| `.../doc-site/scripts/sitebrowse.py` | Waits for Scalar and scrolls through the page before each check, so the checks see the rendered reference. 499 lines |
| `.../doc-site/assets/versions.json` | Profile list `openapi` with `@scalar/api-reference`, and a new `$comment` |
| `tests/test_scaffold.py` | Class `OpenApiTests`, 5 tests |
| `.../doc-manual/SKILL.md` | `oascheck.py` in `allowed-tools`, the inputs, step 2, and Commands |
| `.../doc-manual/references/developer-pages.md` | The section "API reference from OpenAPI": the steps and the rule table |
| `.../doc-site/SKILL.md` | `--openapi` in step 5, step 8, Commands, and Gotchas |
| `.../doc-site/references/profiles.md` | New section "The API reference page" |
| `.../doc-site/references/site-checks.md`, `site-rules.md` | `js_kb_routes`, the screenshot set of 36 images, and the scaffold files |
| `evals/dev-docs/evals.json`, `evals/measure.json` | Case 30 `developer-oascheck` |
| `docs/work/dev-docs/manual-and-sites/design.md` | Section 9: P8 checked the variable names |

## Decisions

1. **YAML: no reader of my own.** A safe subset reader is not practical with the standard library. OpenAPI files use anchors, block scalars, flow maps, and implicit types (`200` as a number, `on` as true). A subset reader that misreads such a file gives wrong findings without an error. So the script does what the concept says. It uses PyYAML when the machine has it. Else it stops with exit code 3 and prints `npx --yes @redocly/cli@2.98.0 bundle <file> --ext json --output <name>.bundled.json`. I ran that command on `orders-api.yaml`, and the copy gives the same 21 errors as the JSON fixture.
2. **No `@scalar/astro`.** Version 0.4.51 has two modes. Its `static` mode writes a whole HTML document into a `div`. Its `client` mode loads the UMD bundle (4.9 MB, 1.4 MB gzip) from jsdelivr by default. The page instead loads the ESM build of `@scalar/api-reference` 1.89.0 from `public/scalar/`. That build is 860 KB (203 KB gzip), and the other chunks load on demand. The pin of `@scalar/astro` stays in `versions.json` with a note, and no profile installs it.
3. **The OpenAPI file stays where it is.** `copy-scalar.mjs` copies it at each build. So the page shows the contract of the last build, and nobody edits a copy.
4. **Scalar options.** Scalar gets no own sidebar, search, or dark mode switch. The page sets `proxyUrl` empty, `telemetry` false, and `disabled` on `mcp` and `agent`. The browser run shows 50 requests to the own host and 0 to another host. It ran in light and dark, at 390 and 1440 px.
5. **Theme variable names (open point of design 9).** The CSS of 1.89.0 has each name of the design table: `--scalar-color-1`, `-2`, `--scalar-background-1`, `-2`, `--scalar-color-accent`, `--scalar-font`, `--scalar-font-code`, and `--scalar-radius`. The theme also sets the 3rd levels, the border, the code, sidebar, and status colours, the radii, and the shadows. It sets them on `.scalar-app` and on the mode classes inside it, because Scalar forces `dark-mode` on its request card.
6. **One main landmark.** Scalar renders its own `main`. The page script gives it `role="region"` with the API title as its name. axe then gives 0 WCAG findings. Two best-practice findings stay: `aria-allowed-role` (minor, for this role) and `heading-order` (moderate). The fixture has no tags, so Scalar goes from h1 to h3.
7. **Checks.** A1 and A15 exclude the route, as the concept says. Scalar writes a second h1, and the page is not in the search index. The A17 budget is 3740 KB. `sitecheck.py` measured 3396 KB for the ESM build and its static imports, without gzip. The budget adds 10%.
8. **The route** is `/reference/api/` (`/<lang>/reference/api/` for the second language). The sidebar group API reference starts with the link "All endpoints", and the start page links to the page. I tested `--lang both`: the English page links to `/en/reference/api/`.
9. **Case 30.** The case has 3 `tool_ran` checks: `oascheck.py` on the file, `scaffold.py --openapi`, and the dry run. It also has an `absent` check and 5 judge assertions.

## Command output

```text
$ python3 oascheck.py evals/dev-docs/fixtures/orders-api.json
orders-api.json: components.schemas.Order.properties.customerId: ERROR OA-DESC the property 'customerId' has no description
...
oascheck: 21 errors, 3 warnings | openapi=3.1.0 operations=2
$ python3 oascheck.py orders-api.yaml   (without PyYAML)
exit 3, prints: npx --yes @redocly/cli@2.98.0 bundle orders-api.yaml --ext json --output orders-api.bundled.json
$ npm run build   (sites-p8/project/docs-site, scaffold.py --profile developer --lang en --samples --openapi ../orders-api.json)
[build] 9 page(s) built ... [build] Complete!
$ python3 sitecheck.py dist --profile developer
sitecheck: 0 errors, 0 warnings | pages=9
$ python3 sitebrowse.py dist --profile developer --axe node_modules/axe-core/axe.min.js --checks B1,B2,...,B12,B14
sitebrowse: 0 errors | pages=8 checks=B1,B2,B3,B4,B5,B6,B7,B8,B9,B10,B11,B12,B14
$ python3 sitebrowse.py dist --profile developer --checks B13 --out .../sites-p8/shots
-: INFO B13 48 screenshots
$ python3 scripts/sync_shared.py; python3 scripts/sync_shared.py --check
90 skills checked, 0 updated.
90 skills checked, 0 stale.
$ python3 -m unittest discover -s tests
Ran 975 tests in 51.547s
FAILED (failures=1, errors=7, skipped=27)
$ claude plugin validate --strict ./plugins/dev-docs
Validation passed
$ skillcheck.py doc-manual; skillcheck.py doc-site
0 errors, 1 warnings (SK-PORT: argument-hint), for each skill
```

The 8 failing tests are the UX tests (`test_ux_batch2`, `test_ux_batch3`, `test_uxcheck`): Chromium of Playwright does not start, as in P7. The tests of this package pass: `test_oascheck` (28), `test_scaffold` (30), `test_sitecheck`, and `test_sitebrowse`.

Each Markdown file that I changed has 0 errors in `doccheck.py --level standard`. Three warnings stay. Two are in `profiles.md` (table cells with folder names), and one is in `site-rules.md` (the contents line "4 Type, spacing, shape").

Screenshots: `/home/maikel/.cache/tmp/claude-1000/s/945441145939/scratchpad/build/sites-p8/shots/`. The API reference is `reference-api-{390,820,1440}-{light,dark}.png`. The site is `/home/maikel/.cache/tmp/claude-1000/s/945441145939/scratchpad/build/sites-p8/project/docs-site/`.

## Visual review

Each round had a fresh reviewer agent with the `ux-design:ui-craft` rubric and the 6 screenshots of the page.

| Round | Average | Score of 1 | Fixes after the round |
|---|---|---|---|
| 1 | 2.0 | none | One content edge. The request card in the site tokens. The radius. The weight of the headings and the sub-heads |
| 2 | 2.17 | none | Sticky bar over the sidebar border, 320 px scroll (B2), dark Test button, title sizes, section padding |
| 3 | 2.33 | none | Intro in one column, Ask AI control off, copy button hidden, chips spacing, download link style |
| 4 | 2.17 | none | None: I stopped after 3 fix loops |

**The bar (average 2.5) is not met.** No criterion scored 1. The findings that stay are parts of Scalar:

- the centred "Show More" button of the models section, and the empty band under it
- the tab line of the authentication card at 390 px
- code that scrolls without a cue on a phone

 Two tries to move "Show More" broke the layout, so I took them back. A further step needs CSS on more internal class names of Scalar, which can change with each version.

## Eval case 30

One run for each try, model Sonnet 5.5, variant `plugin`, cost USD 0.19 and 0.10 for the grader each time.

| Run | Checks | Judge | Failed |
|---|---|---|---|
| 1 | 4/4 | 3/5 | J1 (the reply grouped the property names, no full paths), J4 (no word about the tokens) |
| 2, after a change to step 8 and to `developer-pages.md` | 4/4 | 2/5 | J1, J3 (no file list), J4 |

The change asks for one row for each path, and a sentence about the tokens and the hosts. The second run did not follow it. With one run, I cannot tell the effect of the change from the variance.

## Patch for tests/test_sitecheck.py (not applied)

The mesh refused the write ("outside the declared intent"). Add this test before `test_a23_region_locale_and_no_root_locale` in the class `SiteChecks`. I ran it in a copy of the file: 24 tests, OK.

```python
    def test_a17_route_budget_of_js_kb_routes(self):
        self.edit("dist/_astro/site.js", "const pages", 'import "./chunk.js";\nconst pages')
        (self.dist / "_astro" / "chunk.js").write_text("//" + "x" * 210 * 1024, encoding="utf-8")
        self.edit("sitecheck.json", '"js_kb_warn": 200,', '"js_kb_warn": 200, "js_kb_routes": {"/": 300},')
        warned = {f["file"] for f in check(self.dist)[1] if f["rule"] == "A17"}
        self.assertNotIn("index.html", warned)
        self.assertTrue(warned)
```

## Open points

- **Visual bar not met** (average 2.17 to 2.33, no 1). See "Visual review".
- **Case 30 judge J1 and J4 fail** in 2 runs. The phase eval needs 3 runs for each variant, with the baseline.
- **Release not done.** I did not change `plugin.json`, `CHANGELOG.md`, the README rows, or `edit-log.md` (row E5), because P9 and P10 are also part of 2.4.0.
- **`doc-manual/SKILL.md` has a second builder.** P9 added `diagram.py` to the same lines while I worked. My lines for `oascheck.py` are in place.
- **The page is not in the site search.** This is the fallback case of `starlight-openapi` in the concept.
- **Pins.** `@astrojs/starlight` 0.43.4 and `astro` 7.5.3 exist. The pins stay. `@redocly/cli` 2.98.0 is a constant in `oascheck.py`, not in `versions.json` of `doc-site`, because `doc-manual` uses it.
