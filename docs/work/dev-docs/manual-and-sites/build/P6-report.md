# Build report: package P6

Package P6 of phase 2 ([concept](../concept.md), section 9.1): the scaffold of `doc-site`, its assets, and the tests. The visual design comes from [the design file](../design.md). Builder: one session, no commit. Date: 2026-12-21.

## Files

All files are new. The skill folder `doc-site` has no `SKILL.md` yet (package P7), so the sync does not copy files into it.

| File | Lines | Content |
|---|---|---|
| `plugins/dev-docs/skills/doc-site/scripts/scaffold.py` | 338 | The command line, the file plan, the dry run, the write step, the redirects from `plan.md`, and `--verify-fonts` |
| `plugins/dev-docs/skills/doc-site/scripts/scaffold_pages.py` | 203 | The sidebar, the start page, the 404 page, and the sample pages |
| `plugins/dev-docs/skills/doc-site/scripts/sitetokens.py` | 348 | The colour roles from one accent (OKLCH), the contrast check, `tokens.css`, `tokens.json` (DTCG), and the code theme |
| `plugins/dev-docs/skills/doc-site/assets/versions.json` | 113 | The exact pins: packages, tools, actions (commit SHA), and the SHA-256 of the font files |
| `plugins/dev-docs/skills/doc-site/assets/base/` | 34 files | `astro.config.mjs.tmpl`, `ec.config.mjs`, the content schema, the route middleware, 17 components, 6 style files, the i18n strings, `check-i18n.mjs`, and the 2 workflow templates |
| `plugins/dev-docs/skills/doc-site/assets/pages/start.json` | 50 | The texts of the start page and the 404 page, for each profile and language |
| `plugins/dev-docs/skills/doc-site/assets/samples/` | 21 files | Example pages for the visual review: manual (nl, en) and developer (en, nl) |
| `tests/test_scaffold.py` | 292 | 24 tests (section "Command output") |

## What the scaffold writes

`scaffold.py --profile manual|developer --lang nl|en|both --out DIR` writes 49 to 56 files:

- `package.json` with the exact pins of `versions.json` and the scripts `build`, `check`, and `preview`. `.npmrc` sets `save-exact`.
- `astro.config.mjs`: the locales, the sidebar, the redirects, `starlight-links-validator`, the TOC with h2 and h3, and the component overrides. The developer profile adds `starlight-llms-txt` and the last-updated date.
- `src/content.config.ts`: the schema requires `type`, `owner`, `last_validated`, `audience`, and `status` (`draft` or `ready`), so a page without a field fails the build.
- `src/route-data.ts`: a draft page keeps its badge but gets no sidebar entry.
- `src/content/i18n/nl.json`: the 10 Pagefind keys and the other UI strings in Dutch. `scripts/check-i18n.mjs` runs before each build and fails on a key that the installed Starlight does not know.
- `src/styles/tokens.css`, `tokens.json`, and the code theme, made from the accent.
- The components of the design file. The header search opens with "Ctrl K" and with "/". The title block has the breadcrumb, h1, lead, meta row, and status badge.
- Also callouts, steps, cards, figure, previous and next, the footer, the start page of each profile, and the 404 page.
- `.github/workflows/docs.yml` and `docs-links.yml`, with each action pinned to a commit SHA and `permissions: contents: read`.
- `scripts/`: `doccheck.py`, `pagecheck.py`, `pagecheck_rules.py`, `mdxstrip.py`, `sitecheck.py`, `sitecheck_rules.py`, and `sitebrowse.py`.

## Decisions

1. **Fonts: a pinned npm package, not files in the repository.** The licence (OFL-1.1) allows a copy. The scaffold still uses `@fontsource-variable/inter` 5.3.2 and `@fontsource-variable/jetbrains-mono` 5.3.1. Reasons: the repository holds text only, and npm checks each package with the SHA-512 of `package-lock.json`. The build copies the `woff2` files to the own host, so no request goes to a font service (A27). `versions.json` also keeps the SHA-256 of the 4 Latin font files, and `scaffold.py --verify-fonts DIR` compares them.
2. **Fallback metrics.** I computed them with fontTools in a scratch folder, against Liberation Sans and Liberation Mono. These fonts have the metrics of Arial and Courier New. Inter: `size-adjust` 106.72%, ascent 90.77%, descent 22.6%. JetBrains Mono: 100%, 102%, 30%.
3. **Palette.** `sitetokens.py` makes each role from the hue of the accent with OKLCH. The default accent gives the values of the design file within 5 of 255 for each channel. The test checks 24 hues and 3 edge accents (yellow, near black, red) against each ratio of the design file. Too light an accent gets darker until it passes.
4. **Draft pages in the screenshots.** Each sample page has `status: draft`, so the default build shows no sidebar entry for them. The variable `DOCS_SHOW_DRAFTS=1` shows them for the screenshot set only. The default stays as the concept says.
5. **Workflows.** GitHub reads workflows only from the root of a repository. So the scaffold writes them to `.github/workflows/` of the Git repository of the site folder. Without a repository, they go into the site folder. The dry run shows the path.
6. **Breakpoints.** Starlight shows the sidebar from 800 px and the TOC rail from 1152 px. The design file says 1024 px and 1280 px. I kept the Starlight values: other values need copies of Starlight components, and a copy breaks at an upgrade. The two reviewers named this, and it is an open point for the design file.
7. **Summary box.** "In het kort" is page meta, not a callout. It is a neutral box with a border and no colour bar. So the one callout of a screen stays free for a real callout.
8. **Code blocks.** Each block has a title bar: the file name, or the language. The copy button is in the bar. A scrollable code box gets `tabindex="0"` (axe `scrollable-region-focusable`).
9. **Logo mark.** The mark is a CSS image next to the site name. As an `img` with an empty `alt`, it failed A5 of `sitecheck.py`.
10. **Sidebar.** One group for each section folder of the profile (concept 4.1 and 4.2) that has pages when the scaffold runs. A new section needs a new run with `--force` or one line in `astro.config.mjs`.
11. **Samples.** `--samples` writes example pages for step 7. With `--lang both`, the samples are in the source language only. Starlight shows them as fallback pages in the other language.
12. **404 with two languages.** Starlight makes `/en/404/` from the root 404 page. `sitecheck.json` excludes this route from A8, A13, A15, and A23.
13. **Names for the checkers.** Meta tags `doc-type`, `doc-status`, and `last-validated`. Radius tokens `--ds-radius-control`, `--ds-radius-block`, and `--ds-radius-card`. `--sl-color-accent` is `var(--ds-accent)`, which A28 of P5 reads.
14. **Pins.** Starlight 0.43.4 exists now. The pin stays at 0.43.3, as the concept says. Step 3 decides an upgrade. I added Playwright 1.66.1 (PyPI, for the CI) and lychee 0.24.2 after a fetch on 2026-12-21. The Lighthouse pin is not in the file.
15. **Option `--font atkinson`.** The tokens support it, but the package has no pin. The scaffold stops with exit 2 and asks for the pin first.

The skill `dev-build:build-skill` was not used: this package has no `SKILL.md` and no reference text.

## Command output

```text
$ python3 scaffold.py --profile manual --lang nl --out sites/manual-nl --samples --dry-run
56 files (dry run, nothing written).
$ npm install            (manual-nl and developer-en)
added 298 packages in 12s
added 333 packages in 12s
$ npm run build          (manual-nl)
 validating links
· All internal links are valid. ·
[build] 8 page(s) built in 1.65s
$ python3 scripts/sitecheck.py dist --profile manual        (and developer)
sitecheck: 0 errors, 0 warnings | pages=8
$ python3 scripts/sitebrowse.py dist --profile manual        (and developer)
sitebrowse: 0 errors | pages=7 checks=B1,B2,B3,B4,B5,B6,B7,B8,B9,B10,B11,B12,B13,B14
$ doccheck.py --level standard on the 12 sample pages and the 4 start pages
0 errors, 0 warnings on each file
$ python3 -m unittest tests.test_scaffold
Ran 24 tests in 0.341s
OK
$ python3 scripts/sync_shared.py; python3 scripts/sync_shared.py --check
89 skills checked, 0 updated.
89 skills checked, 0 stale.
$ python3 -m unittest discover -s tests
Ran 900 tests in 49.713s
FAILED (failures=1, errors=7, skipped=26)
$ claude plugin validate --strict ./plugins/dev-docs
Validation passed (1 warning of the plugin directory: no icon)
```

The 8 failures of the full run are UX tests (`test_ux_batch2`, `test_ux_batch3`, `test_uxcheck`). Each stops at the same point: Playwright cannot start, because `chromium_headless_shell-1260` is not on this machine. For the screenshots I used the system Chromium. The smoke builds of `manual` with `--lang both`, `manual` with `en`, and `developer` with `nl` also gave 0 sitecheck errors.

## The 4 points of P5

The coordinator gave 4 points from the Starlight build of P5. The scaffold has each point:

1. `nl.json` has the 10 Pagefind keys (the 5 result keys and 5 more) and the 3 Dutch Expressive Code strings.
2. `Search.astro` opens the search with "/" when the focus is not in a text field (B7).
3. `404.mdx` has a description of 100 to 160 characters and a link to the start page in its text.
4. `public/robots.txt` exists. `Head.astro` writes `doc-type`, `doc-status`, and `last-validated`.

The checks of P5 on the two sample sites, with `AXE_CORE_JS` set to the `axe.min.js` of the site:

```text
manual-nl:    sitecheck: 0 errors, 0 warnings | pages=8
manual-nl:    sitebrowse: 0 errors | pages=7 checks=B1,B2,B3,B4,B5,B6,B7,B8,B9,B10,B11,B12,B13,B14
developer-en: sitecheck: 0 errors, 0 warnings | pages=8
developer-en: sitebrowse: 0 errors | pages=7 checks=B1,B2,B3,B4,B5,B6,B7,B8,B9,B10,B11,B12,B13,B14
```

## Visual review

The screenshot set is in `/home/maikel/.cache/tmp/claude-1000/s/945441145939/scratchpad/build/sites/shots/`: 5 templates for each profile, at 390, 820, and 1440 px, light and dark (60 images). The stock Starlight page for the Identity criterion is in `shots/reference/`. Three fresh reviewers scored the set with the `ux-design:ui-craft` mockup rubric and the 3 criteria of the design file. Each reviewer started with no context.

| Round | Manual | Developer | Lowest score | Fixes after the round |
|---|---|---|---|---|
| 1 | 2.67 | 2.78 | 2 | Step circles, summary box, badge in the meta row, menu button, footer, tables, header hint |
| 2 | 2.56 | 2.56 | 2 | Code scrolls again, column width, TOC width, diagram at 820 px, header grid, cards 2 by 2, title bars |
| 3 | 2.78 | 2.67 | 2 | Copy button in the title bar |

Each round passed the bar: no score of 1, and each average is 2.5 or more. Round 3 gave Identity 3 in both profiles: 5 own choices against stock Starlight. No reviewer found an AI tell that needs a fix.

## Open points

- **For P5:** A5 of `sitecheck.py` fails an `img` with `alt=""` and no `role`. An empty `alt` is the correct mark of a decorative image (WCAG H67). The scaffold now has no such image, but a page can have one.
- **For P7:** the `SKILL.md` of `doc-site` must name `pagecheck.py`, `pagecheck_rules.py`, and `mdxstrip.py`, so that the sync copies them into `scripts/`. Until then, `scaffold.py` takes them from `plugins/dev-docs/shared/` and `shared/` of the repository. `scaffold.py` needs `scaffold_pages.py` and `sitetokens.py` in the same folder.
- **For the design file:** the breakpoints of decision 6.
- **Not fixed from round 3:**
  - the step gap on long steps
  - a sidebar group with one item
  - the full-width search box of the start page, next to the header search
- **Not done:** the start page has only the form with "je" ("Waar begin je?"). The form with "u" needs the `pronoun` of `style.md` as an option. The Lighthouse pin of step 3 is not in `versions.json`.
- **Machine:** Playwright 1.66 expects `chromium_headless_shell-1260`. Run `python3 -m playwright install chromium` for the UX tests.
