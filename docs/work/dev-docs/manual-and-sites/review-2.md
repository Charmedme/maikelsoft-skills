# Review 2: concept for manuals, developer docs, and docs sites

Reviewer: fresh reviewer, 2026-12-21. Files: `concept.md` and `grill.md` in this folder. I did not edit them.

## Verdict: NOT_READY

The concept is thorough, and its numbers and pins are correct. Three defects stop the build.

- The workflow cannot reach 0 errors.
- The draft flag removes pages from the preview.
- Some checker rules fire on normal text, or a stdlib script cannot compute them.

The fixes are small. Each is a change in the text of the concept, not a new design. After these fixes and major findings 1 to 4, the concept is ready for the owner.

The earlier review of 25 findings is not in this folder. The file `sources/review.txt` is a review of the Dutch manual, not of the concept. So I cannot confirm the 25 fixes one by one. I checked the internal counts instead, and they agree. They are 27 pagecheck rules, 26 site checks, 14 browser checks, 15 lessons, 37 own questions, and 8 open points.

## Answers to the eight questions

1. **Coverage.** The concept covers the 6 capabilities, but job 4 is unclear (minor finding 1). All 15 lessons have a rule and a check in section 6. Five have a weak check (major finding 5).
2. **Trigger collisions.** Four risks remain (major finding 10).
3. **Buildable.** Mostly yes. The sync rules, the 500-line limit, and the test plan fit. Three gaps remain (major findings 3, 4, 9). They are the shared frame of the two set skills, the `.mdx` change in `doccheck.py`, and `diagram.py`.
4. **Scope.** Too big for one release. A cut is in major finding 2.
5. **One-way doors.** The five marked doors are correct. Three doors are missing (major finding 6).
6. **Design rules.** The numbers are concrete. The visual identity is not. A build agent builds a tidy default Starlight site (major finding 1).
7. **Language.** The Dutch and English rules are sound. Two small points are in minor findings 4 and 5.
8. **Facts.** All pins match the live registries (section "Fact check").

## Blocking findings

### B1. The workflow cannot reach 0 errors

Location: concept 2.1 steps 2, 7, 8, and the grill rules PC-LEAK, PC-DRIFT, PC-APPROVE.

- Step 2 allows a `TODO:` for a missing fact, and the unattended run keeps going. PC-LEAK gives an error for `TODO`. Step 7 needs 0 errors. Eval case 24 needs 0 errors in an unattended run. These three cannot all hold.
- PC-DRIFT is an error, and it runs in step 7. Step 8 writes the file `verify.md`. In step 7 the file is missing or old. So the check always fails.
- PC-APPROVE says "G-plan comes before the first page commit". The check reads `approvals.md` only. It cannot know the commit order without git.

**Fix.**
- Let PC-LEAK accept `TODO:` on a page that has a `blocked_by` value. The error stays for a page without it. Say so in 2.1.
- Move PC-DRIFT, PC-FACT (the verdict part), and PC-APPROVE (the G-release part) to a second run `pagecheck.py --release`. Run it in step 9. Step 7 runs the page rules only.
- Check G-plan like this: each page in `plan.md` has a date in `approvals.md` that is not later than the first row of the page. Read the commit order with `git log` only when a `ref` column holds a hash.

### B2. The draft flag removes the page from the preview

Location: concept 2.1 (unattended run), 2.6 (G-release), 4.3, and the grill rule PC-OPEN.

Starlight leaves a page with `draft: true` out of each production build. The reference says so at starlight.astro.build/reference/frontmatter. So the preview has no draft pages. The human cannot review them at G-release. `sitecheck.py` cannot check them. The links validator reports each link to them as broken.

**Fix.** Use an own field, for example `status: draft | ready`, and keep Starlight `draft` for pages that must never ship. Let the scaffold hide a `status: draft` page from the sidebar and add a "Draft" badge, but still build it in the preview. Let CI fail when a `status: draft` page is in the release build. Change PC-OPEN, PC-APPROVE, and the unattended text to use the new field.

### B3. Rules that fire on normal text, or that a script cannot compute (grill "pagecheck.py")

- **PC-TIME (error).** The words "new", "now", "nieuw" are normal in a task. "Een nieuw item maken" and "Create a new invoice" are good titles. With severity E, each manual fails.
- **PC-LEAK (error).** "A domain that is not an example domain" flags each real link, for example github.com. `localhost` is normal in a developer quickstart.
- **PC-ABS.** "alleen" is one of the most common Dutch words. The warning will be noise, and agents learn to ignore it.
- **PC-TITLE (error) and PC-TABLE.** "Siblings start with one word class" needs a part-of-speech tagger. The standard library has none.
- **PC-TERMS.** The definition pattern "X is" matches almost any sentence, so it proves nothing.

**Fix.**
- PC-TIME: check only "currently", "soon", "binnenkort", "momenteel", "at the moment", and "nu nieuw". Drop "new", "now", "nieuw". Keep the rest as a warning.
- PC-LEAK: flag a real domain only inside a code block that is not an `https://` link in the facts table. Allow `localhost` when `type` is `quickstart` or `how-to` and the line is in a code block.
- PC-ABS: drop "alleen". Keep "always", "never", "altijd", "nooit".
- PC-TITLE: use form heuristics that a script can compute. Dutch task title: the last word ends in "en" and the title has 2 or more words. English task title: the first word is in a verb list that the style file holds, or does not end in "ing" or "s". Make the sibling-form rule a warning plus a reviewer item.
- PC-TABLE: move to the reviewer (the jargon test, section 2.7), or give it the same kind of heuristic as PC-TITLE.
- PC-TERMS: a term counts as defined when a link points to the glossary. It also counts when the term is in bold with a definition on the same line.
- Add one test per rule for a good and a bad sample that uses the words above.

## Major findings

### M1. The design rules give a tidy page, not a beautiful one

Location: concept 3.3 and the grill check B13.

Section 3.3 gives a grid, a type scale, and spacing. It does not give an identity. "System font stack", "one accent colour", and "16 components" give default Starlight with a new accent. The G-design gate is the only guard, and it asks a human to judge without a rubric. The repository already has `ux-design:ui-craft` (a rubric and a list of AI tells) and `ux-design:brand-rules` (DESIGN.md and DTCG tokens). The concept uses neither.

**Fix.** Add to `references/site-rules.md` and the scaffold:
- A concrete token set. It has neutral and accent colour steps for light and dark (hex or OKLCH values), a radius, a shadow rule, and a border rule.
- One font decision: one self-hosted variable font with a metric fallback. Name the default. A system stack is only the fallback.
- A code block theme for light and dark, with its contrast values.
- A spec for the sidebar, the active item, and the callouts. Add a spec for the cards of the start page (size, icon style, hover state) and for its hero.
- A rule for the illustration style on the start page.
- A check in `sitecheck.py`: `tokens.css` overrides the accent, the font, and the radius. A site that still has the Starlight default values fails.
- G-design: score the screenshots with the `ui-craft` rubric before the human sees them, with a minimum score. Write the tokens as DTCG when the project has a `brand-rules` file.
- Name 3 or 4 reference sites in the research of B as the visual target, with the measured values that the concept uses.

### M2. The scope is too big for one release (concept 9, 8)

The plan has 3 skills and about 15 scripts. It has 78 checks in five checkers. It has 8 eval cases (48 runs), a change to `language.md` that reaches every plugin, and 12 packages. Parts of it are risky: a diagram renderer, a PDF route that is "not tested yet", a second static site builder, and the Scalar page.

**Fix.** Cut into three releases.
- **2.2.0:** P0, P1, P4, and `doc-manual`, without `diagram.py`. The author draws the diagram as Mermaid text or as an image with a legend, and the reviewer checks it. Evals 23 to 25. This is the first need of the owner: a good manual.
- **2.3.0:** `doc-site` with the Starlight profile for both readers. No static profile, no PDF route. Evals 28 and 29.
- **2.4.0:** `doc-devportal`, `oascheck.py`, and the Scalar page. Also `diagram.py`, the static profile, and evals 26, 27, and 30.

Give the reason in the concept. The manual and the site are the open jobs of the owner. The developer portal needs the site first.

### M3. The frame of the two set skills has no shared source (concept 1.5, 2.1, 2.2, 2.3)

Section 2.1 gives one frame for both set skills: 7 meta files, 3 modes, 10 steps, and the unattended run. Section 1.5 has no shared file for it. So both `SKILL.md` files repeat it. This is the duplicate (P3) that section 1.2 rejects for the templates. The file `gates.md` and the reviewer briefs sit under `doc-manual` only, but `doc-devportal` needs both. Two `SKILL.md` files with the frame, the gates, and the reviewers also strain the 20,000-byte limit of `tests/test_skill_size.py`.

**Fix.** Add `set-workflow.md` (the frame) and `gates.md` (gates and reviewer briefs) to `plugins/dev-docs/shared/`. Name them in both `SKILL.md` files. Add them to the table in 1.5. Keep the step list of each skill to its own parts.

The handoff to the page skills is not defined. Step 6 says "give each page to its writing skill". The page workflow asks the format question each time, can convert, and ends with a report. Say how the set skill calls a page skill (the same way as `update-docs`). Say what it passes.

- The language and the audience.
- "je" or "u".
- The format "Markdown" and the file path.

 The page skill asks no question and does not convert. Add this to the new step 1 of `workflow.md`.

### M4. No package changes the doccheck script for `.mdx`

Location: concept 1.5, 4.3, and 9.1.

Section 4.3 says doccheck reads `.mdx` and skips the import lines. I ran `shared/doccheck.py` on a small start page. It reports an error, `STE-8.1`, on the `import { Card, CardGrid } ...` line. The `:::note` callout and the JSX lines pass.

No package in 9.1 changes `shared/doccheck.py`. The sync copies that file into each skill of each plugin, so the change reaches far. The file already has 661 lines.

**Fix.** Add a package P0b: `doccheck.py` skips `import`, `export`, and JSX-only lines in `.mdx`, and it ignores `{/* ... */}` and `<!-- ... -->` comments. Add tests to `tests/test_doccheck.py`. Or keep the start page as `.md` with a plain list of links and a CSS grid, and make no change. Do one of the two, and write it in the concept.

### M5. Five lessons have a weak check (concept 2.7, 6)

- **Lesson 8** (a rule needs its cases): section 6 says "PC-ABS and the reviewer". No reviewer in 2.7 has this question.
- **Lesson 4** (parallel form): PC-TABLE is a warning on a word class (see B3). Text outside tables has no check.
- **Lesson 3** (roles after the process): PC-PLAN-ORDER checks the navigation. It does not check the text of a process page.
- **Lesson 7** (a visual per method): PC-PLAN-SUB counts methods in `plan.md`. Nothing checks that each method page has an image.
- **Lesson 13** (the verifier fetches each source): PC-FACT needs the verdict SUPPORTED in `facts.md`. The skill itself can write that word. Nothing proves that the reviewer wrote it.

**Fix.**
- Add two reviewers to 2.7. "Rule cases" asks: "Name each rule that says always or never. Give the case where another action fits." "Parallel form" asks: "List each table column and each list where the sentences do not follow one pattern."
- Add a check: each subtopic page with 2 or more methods has one image per method (PC-IMG with the `plan.md` row).
- Let the source verifier write its own file, `verify.md` rows, with the fetched quote and the fetch date. PC-FACT reads the quote from there and checks that it is not empty.

### M6. URL slugs and three one-way doors are missing

Location: concept 3.1, 4, 7, and the grill questions G10, G12, G27.

- The concept does not give a slug rule. Dutch pages sit at the root, and English pages sit under `en/`. Check A23 (`hreflang` both ways) needs a pair rule. If the Dutch slug is Dutch and the English slug is English, nothing links the pair.
- A slug is part of a published URL. A change later breaks links and bookmarks. This is a one-way door.
- Two more doors are not marked. One is the Dutch and English heading strings that PC-PARTS requires: they are in published pages and in each translation. The other is the fact marker syntax `fact:F12` in user pages.

**Fix.**
- Add a slug rule. Use the same slug in each language, in English kebab-case. Or use a `slug` field in the front matter and a pair table in `plan.md`. Pick one. Add a redirect rule for a renamed page.
- Mark the slug rule, the heading strings, and the marker syntax as one-way doors in section 7 and in the grill file.

### M7. Privacy and third-party requests are not checked

Location: concept 3.1 and 3.3, and the grill site checks.

The rules say "one variable font" but not "self-hosted". A font from a font CDN sends the IP address of each reader to a third party. This matters for Dutch public and EU sites. Scalar can send try-it calls through a hosted proxy. The scaffold also writes GitHub workflows, and the concept does not pin actions or set permissions.

**Fix.**
- Add check A27: the built HTML and CSS have no request to a host other than the site host. The only exception is the sandbox server of the try-it, which `style.md` names.
- Add to `site-rules.md`: fonts are self-hosted and the Scalar `proxyUrl` is empty or the own host.
- Add to the scaffold: pin each GitHub Action to a commit SHA and set `permissions: contents: read` for `docs.yml`.

### M8. The Scalar page is outside the design system and outside the checks (concept 3.1, 3.4, 3.5)

`src/pages/reference/api.astro` is an Astro page outside the Starlight layout. It loses the header, the sidebar, the language switch, and the theme sync. Section 3.1 also excludes the route from the checks that it "cannot pass" (one h1, search index). The API reference is the most used page of a developer portal, and axe must still run on it. The Scalar bundle is also large for the JS budget (A17).

**Fix.**
- Add a rule: the Scalar page uses the Starlight page shell (header and footer components), maps the Scalar theme variables to `tokens.css`, and follows `data-theme`.
- Exclude only the checks that cannot apply (A1, A15). Keep axe (B1), the contrast checks (B4), and the keyboard checks (B5) on that route.
- Give the route its own JS budget in `sitecheck.json`, and write the number in the concept.
- Add a "peer packages" line to `versions.json` notes: `starlight-openapi` 0.27.2 needs `@astrojs/markdown-satteri` as a peer, and the fallback in 3.1 does not name it.

### M9. Package sizes are too low, and the evals need the network (concept 9.1, 8)

- `diagram.py` renders a board or a flow to SVG with text wrapping, a 14 px minimum, a legend, and a vertical variant. The standard library has no font metrics, so the check DG-TEXT needs a width estimate. The concept sizes P5 as medium. It is large, and it has its own risk.
- P3 holds the scaffold, assets, the stdlib builder split in two files, the theme file, and a new PDF route test. The concept sizes it as medium. It is large.
- Evals 28 to 30 need `npm`, the network, and Playwright in the grader sandbox. The concept does not say what happens when they are missing.

**Fix.**
- Mark P3 and P5 as large, and split P3 into the Starlight scaffold and the static profile (see M2).
- For DG-TEXT, state the estimate: width = number of characters x 0.55 x font size. Keep a safety margin of 10%.
- Add to section 8: evals 28 to 30 run only when `npm` and Chromium exist. Otherwise the run is "skipped", and the result file says so.

### M10. Trigger collisions

Location: concept 1.3 and the grill trigger table.

- **`doc-site` and `ux-design:web-accessibility`.** The query "Check our docs site for accessibility" fits both. The description of `web-accessibility` does not exclude a docs site. A change in the `ux-design` plugin needs its own release.
- **`doc-site` has no Dutch trigger words.** The trigger table has a Dutch start query ("Zet een site op voor de handleiding"). The description has "help site" and "manual site" only. `doc-manual` has "handleiding". Add "documentatiesite" and "handleiding" to `doc-site`.
- **"Write a getting started guide for the app."** This fits `doc-tutorial`, `doc-manual`, and `doc-devportal`. Add this query to the skip list of `doc-manual` and `doc-devportal`, and to the start list of `doc-tutorial`.
- **"Document our API."** This fits `doc-reference`, `doc-devportal`, and `update-docs`. The boundary "one page or a set" works only when the user says so. Add 2 queries without that signal to the trigger sets. Let the description of `doc-devportal` say "for people who integrate", and let `doc-reference` keep "one endpoint, one CLI, one config file".

**Fix.** Make these changes in the descriptions and the trigger sets. For `web-accessibility`, note the open overlap in the report and let `doc-site` own the query about a docs site. Test it in the trigger run.

### M11. Tools, side effects, and the agent budget are not stated (concept 2.7, 2.8)

- No skill lists `allowed-tools`. `doc-site` runs `npm`, writes many files, and installs packages. `update-docs` lists its tool in the frontmatter. Rule W18 says a skill with side effects starts only when a person calls it. The trigger table lets `doc-site` start from a normal request. Choose one, and write the reason.
- Section 2.7 starts 6 fresh reviewers in step 8. The owner budget is 2 concurrent agents.

**Fix.** Add `allowed-tools` for each new skill (the checker commands, `WebFetch` for the facts). For `doc-site`, either set `disable-model-invocation: true` and drop the auto-start queries, or keep the auto-start and gate each `npm` call by the human. In 2.7, run the reviewers in batches of 2, and say so in step 8.

## Minor findings

1. **Section 1.1, job 4.** Jobs 3, 4, and 6 are all "set up a site". Job 4 adds nothing (a documentation site, profile manual or developer). Fix: merge jobs 3 and 4. Or name a third site type and put it out of scope. An example is project docs for engineers.
2. **Section 3.2.** "Max-width 60ch" and "text column 680 px" disagree: 60ch at 18 px is about 600 px. Fix: use 68ch for the manual.
3. **Section 3.3.** "Ratio 1.25" does not give h3 = 21 px from 18 px (that is 22.5). Fix: say "about 1.2" or list the sizes as given.
4. **Section 4.3 (Dutch labels).** "Nodig:" is telegraphic Dutch. Fix: use "Vooraf nodig:" or "Voorwaarden:", and add the reason to the grill file.
5. **Section 5.1.** The Dutch rule "keep the English technical nouns" stays for developer readers. For end users the concept says "use the words of the product UI". Add one example pair for the build agent. The UI says "Dashboard", so the manual says "dashboard". The UI says "Overzicht", so the manual does not write "dashboard".
6. **Section 5.1 and 9.2.** The change of `language.md` goes into each skill of each plugin (about 100 copies). Step P0 runs `claude plugin validate` for `dev-docs` only. Fix: run `python3 -m unittest discover -s tests` and `claude plugin validate .` for the whole marketplace. Keep the new rules in `language.md` to those that all writing skills need (gaps 5, 6, 11).
7. **Section 2.1 folders.** `update-docs` inventories `docs/`. Say that it skips `docs/_meta/`. Say that the meta files pass doccheck or are exempt. Then a CI of a project does not fail on the terms table.
8. **Front matter.** `last_validated` has no age rule. Fix: PC-FM gives a warning when the date is more than 12 months old.
9. **Section 2.5.** Pagecheck reads the marker `{/* fact:F12 */}`. Say that the marker must be on the same line as its sentence. Then a script can find it.
10. **Section 3.1 scaffold.** The `fetch-depth: 0` setting is correct. Add a note that a shallow clone shows a wrong "last updated" date.
11. **Grill G26.** A PDF route that is "not tested yet" belongs to the cut in M2, not to a package.

## Fact check

All checks used the live npm registry, GitHub, and the Material for MkDocs README on 2026-12-21.

| Claim in concept 3.1 | Live result | Verdict |
|---|---|---|
| `@astrojs/starlight` 0.43.3 | latest 0.43.3 (2026-12-11), peer `astro` ^7.2.10 | Correct |
| `astro` 7.5.2 | latest 7.5.2 (2026-12-15) | Correct |
| `pagefind` 1.6.0 | npm latest 1.6.0, GitHub release v1.6.0 | Correct |
| `starlight-links-validator` 0.27.2 | latest 0.27.2 (2026-12-09), peer `astro` >=7.2.10 | Correct |
| `@scalar/api-reference` 1.89.0 | latest 1.89.0 (2026-12-18) | Correct |
| `starlight-openapi` 0.27.2 | latest 0.27.2 (2026-12-04), peers include `@astrojs/markdown-satteri` | Correct, one peer is missing from the concept (M8) |
| `starlight-llms-txt` 0.12.0, axe-core 4.14.1 | 0.12.0 and 4.14.1 | Correct |
| lychee 0.24.2 | GitHub release lychee-v0.24.2 | Correct |
| Material for MkDocs end of life 2027-05-05 | The README says "end of life" on 2027-05-05 and names Zensical as successor | Correct |
| `draft: true` behaviour | Not in production builds (Starlight frontmatter reference) | The concept uses it wrongly (B2) |

Not checked: the 5 Pagefind keys in `nl.json`, the Scalar licence and its OpenAPI 3.2 support, and the Zensical test results. They come from research B. The build must check the 5 keys against the installed Starlight version, because a wrong key name fails without an error.

## What is good

- The split into three skills has good reasons, and the rejected options are real options.
- The sync mapping is right. A file in `plugins/dev-docs/shared/` goes only into a skill that names it, and no name clashes with another name.
- Gates ask a fixed question and record the answer. The unattended run never writes an approval.
- The page type list, the required headings in two languages, and the machine formats are precise enough to build from.
- The test plan follows CONTRIBUTING.md, with planted faults and binary assertions.
