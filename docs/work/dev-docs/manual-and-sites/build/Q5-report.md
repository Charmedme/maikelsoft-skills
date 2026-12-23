# Q5 report: the visual direction of the warm design

Builder: Q5 (visual design of the warm profile of `doc-site`). Input: the Q4 report, the visual reviews of demo 3 and demo 3b, `design.md`, and `site-rules.md`. Goal: an average of 2.7 or more for the warm profile, and no drop for the calm profile.

## Result

- The warm profile has a new direction: "a printed family handbook". It has its own type pair, flat warm surfaces, an index instead of tiles, a margin note, and a plate for each screen image.
- Light: from 2.22 to 2.44 (Q4) to 2.67 in the last two rounds. Dark: from 2.33 to 2.44 (Q4) to 2.56. No criterion scored 1 in any round. So the bar of 2.5 is met in both themes.
- **The target of 2.7 is not met.** The causes that stay are mostly outside the site assets (see "Open points").
- The calm profile scored 2.56 (the range of Q3b and Q4 was 2.56 to 2.78). The calm CSS did not change, apart from one fix of the table box.
- `sitecheck` and `sitebrowse` have 0 errors on both sites. The tests pass, apart from the 8 Playwright tests of ux-design.
- No commit, no push, and no change to the git state. I did not call `declare_intent`, `end_intent`, or `start_work`.

## The direction

| Part | Decision | Reason |
|---|---|---|
| Type | Fraunces Variable (SOFT 100, weight 600) for the headings, the site name, the card titles, and the step numbers. Atkinson Hyperlegible Next Variable for the text | Each review named Inter as generic. Atkinson has a capital I that differs from a small l, so a child reads "Iemand" correctly. The soft serif gives the warm identity with one means |
| Fonts | Self-hosted from `@fontsource-variable/fraunces` 5.3.2 (`soft.css`, 62 kB for Latin) and `@fontsource-variable/atkinson-hyperlegible-next` 5.3.1, both OFL-1.1, with a SHA-256 for each `woff2` file | No font service (A27). `soft.css` loads only the 2 axes that the site uses. The full file is 121 kB |
| Fallback | `Atkinson Fallback` and `Fraunces Fallback` in `fonts.css`, with `size-adjust` and the ascent and descent overrides, measured with fontTools on a Dutch and English sample | B12 (CLS) stays at 0 errors |
| Hero | One flat `sun-soft` panel without a gradient. The screen has no bottom line, a soft fade, and its caption under it | Each review named the gradient (TELL-05). In round 1 I tried a disc behind the screen and a caption label above it. The reviewers said that they compete |
| Audience cards | Filled `surface` panels without a line, a round icon, a title in Fraunces. One column from 800 to 1151 px | The 4 px top line looked clipped. At 820 px two cards gave one task on three lines |
| All topics | An index: a 1 px line above each entry, no tiles, one column under 600 px and from 800 to 1151 px | 9 tiles with one radius and one border were TELL-12 |
| Summary box | A margin note with a 4 px bar in the colour of the task path, no fill | One panel less. A yellow bar beside the yellow badge "Concept" was a second strong colour (dark review, round 2) |
| Screen images | A light `surface` plate as wide as the step text, the screen in the middle, the caption under it. An edge of 8 px under 600 px. 60% brightness in the dark theme | No empty band beside a short screen, one right edge, and the same frame for each screen |
| Sidebar | `bg` with its 1 px line, the active item a `surface` sheet with the 3 px bar | Cream now marks only the panels with content (TELL-12). The lavender fill of the active item looked foreign on cream |
| Help line, 404 links | A closing line under a rule. The 404 links are index rows | The hero is the one warm surface of the start page |

The colour roles did not change. `sitetokens.py` checks one ratio more: `muted` on `sun-soft` (4.5:1), for the caption of the hero.

## Rounds

Each round had a fresh reviewer for each theme. Each reviewer opened all 22 screenshots of its theme and used the ui-craft rubric with the 3 docs criteria.

| Round | Light | Dark | Changes after the round |
|---|---|---|---|
| Q4 (before) | 2.33 | 2.44 | - |
| 1 | 2.44 | 2.56 | Plate as wide as the text, no disc in the hero, a margin note, a lighter plate, the 404 index |
| 2 | 2.44 | 2.56 | Screen in the middle of the plate, help line without a panel, smaller plate edge on a phone, darker screens in dark |
| 3 | 2.67 | 2.44 | Sidebar on `bg`, a brown-violet hero in dark, no `text-wrap: balance` in the sidebar, cards back to one height |
| 4 | 2.67 | 2.56 | After round 4: the header search hides again on the start page and the 404 page (both reviewers asked for it). Not reviewed |

Calm profile (sample site, both themes, one reviewer): 2.56, no score of 1.

The reviews disagreed on some points from round to round. One example is the width of the plate. Round 1 found "an empty band beside the screen", and round 2 found "a plate wider than the screen". The place of the narrow diagram and the header search on the start page are two more examples. I kept the choice that the most rounds asked for.

## Decisions

1. **Scripts changed, not only assets.** A self-hosted type pair needs the pins, the package list, and the stylesheet list. So these files changed:
   - `sitetokens.py`: the fonts of each design and the token `--ds-font-display`.
   - `scaffold.py`: `@@FONT_CSS@@`, `@@DESIGN_CSS@@`, and the font packages in `package.json`. `--verify-fonts` checks only the packages of the site.
   - `astro.config.mjs.tmpl` and `versions.json`.

   `SKILL.md` did not change.
2. **One extra stylesheet.** The warm rules are in `assets/base/src/styles/warm.css`. `scaffold.py` adds it to `customCss` only for `--design warm`. So a calm site loads no warm rule and no warm font. The warm work cannot lower the calm score.
3. **`--font` has no fixed default.** Without `--font`, calm gets Inter and warm gets Atkinson. `--font inter` still works for a warm site.
4. **The demo was rebuilt with `scaffold.py --force`, not with `--meta-only`.** `--meta-only` does not write the components and the styles. `--force` does not change a content page, so the page text of demo 3b is the same. The font packages came from `npm pack` of the exact pins in `scratchpad/build/fonts-v`, and `--verify-fonts` checked their SHA-256.
5. **The table box has no round bottom corners** (`content.css`, both profiles). The round corner with `overflow-x: auto` cut the last line of each table (the "short last rule" of demo 3 and demo 3b).
6. **The step text does not change on a page for a child.** The 5 screens of a child page and the repeated caption come from DR-60 and DR-45 of `doc-manual`. The site gives them a calm frame. It does not hide a caption.

## Files

- New: `plugins/dev-docs/skills/doc-site/assets/base/src/styles/warm.css` (336 lines).
- Changed: `assets/versions.json`, `assets/base/astro.config.mjs.tmpl`, `assets/base/src/styles/fonts.css`, `assets/base/src/styles/content.css` (table box), `scripts/sitetokens.py`, `scripts/scaffold.py`, `references/site-rules.md` (sections 2 and 6a). All paths are under `plugins/dev-docs/skills/doc-site/`.
- Tests: `tests/test_build_site.py` (the type pair and the stylesheet of each design, the font packages of `versions.json`), `tests/test_scaffold.py` (`--font atkinson` is now a valid choice).
- Proof, in the scratchpad: `demo3b/household-site` (rebuilt), `build/sites-v/calm` (calm sample site), `build/sites-v/shots-warm-r1` to `shots-warm-r4`, `build/sites-v/shots-calm-r1`, and `build/sites-v/make-q5.sh`. The page sources of demo 3b before this package are in `demo3b/household-site-src-q4-backup`, and the old screenshots in `demo3b/household-site/screenshots-q4`.

## Command output

```text
$ python3 scripts/sync_shared.py
91 skills checked, 0 updated.
$ python3 scripts/sync_shared.py --check
91 skills checked, 0 stale.
$ python3 -m unittest discover -s tests
Ran 1123 tests in 63.771s
FAILED (failures=1, errors=7, skipped=30)
$ claude plugin validate --strict ./plugins/dev-docs
✔ Validation passed
$ python3 shared/doccheck.py --level standard plugins/dev-docs/skills/doc-site/references/site-rules.md
0 errors, 1 warnings
$ scaffold.py --verify-fonts household-site
0 font problems.
$ sitecheck.py dist --profile manual        (demo 3b, warm)
sitecheck: 0 errors, 0 warnings | pages=42
$ sitebrowse.py dist --axe ... --task-test ...   (demo 3b, warm)
INFO B17 29 of 29 questions show their answer page in the first 5 results
sitebrowse: 0 errors | pages=41 checks=B1,...,B17
$ sitecheck.py dist --profile manual        (calm sample)
sitecheck: 0 errors, 0 warnings | pages=8
$ sitebrowse.py dist --axe ...              (calm sample)
sitebrowse: 0 errors | pages=7 checks=B1,...,B17
```

The 8 failing tests are the Playwright tests of the ux-design plugin (`test_ux_batch2`, `test_ux_batch3`, `test_uxcheck`). Chromium does not start for them, as in Q3b and Q4. The warning of doccheck is STE-3.5 on the heading "Type, spacing, shape", from before.

## Open points

1. **The target of 2.7.** These causes come back in each round:
   - The narrow diagram of `diagram.py` (`doc-manual`) at 390 and 820 px. Its boxes are 90 to 110 px wide, with text in 4 to 6 lines and an empty lower half. The site shows the narrow file under 1152 px, because the wide file has 14 px text only at 680 px.
   - A page for a child has 5 screens with the same caption (DR-60, DR-45 of `doc-manual`). Proposal from Q4 for the owner: a crop of only the control that the step names.
   - The design screens are light. In the dark theme they still glare at 60% brightness. `crops.py` can make dark files when the design has a dark mode.
   - At 1440 px a page without a TOC leaves about 450 px empty on the right (the same start x on each page, section 5).
   - Starlight parts: the TOC disclosure at 820 px shows "Begin van de pagina" next to the button, and the theme select in the menu is small.
2. **The last change was not reviewed.** After round 4 the header search hides again on the start page and the 404 page, as before this package.
3. **A cream strip at the bottom of the sidebar** shows in the full-page shots at 820 and 1440 px. I did not find its element. Possibly only the full-page capture of B13 shows it.
4. **Release work.** I did not change `plugin.json`, `CHANGELOG.md`, `README.md`, or the edit log, because another builder works in the same checkout. Proposed changelog lines:
   - "The warm design has its own type pair: Fraunces for the headings and Atkinson Hyperlegible Next for the text, self-hosted with pins."
   - "The warm design loads `warm.css`: an index of topics, a margin note, and a plate for each screen image."
   - "A table box has no round bottom corners, so the last line of a table is whole."
5. **The static profile** (`build_site.py`) has no warm design and still uses Inter.
