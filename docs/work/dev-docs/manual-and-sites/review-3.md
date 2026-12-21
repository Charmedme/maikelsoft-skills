# Review 3: concept version 3, design file, and change table

Reviewer: fresh reviewer, 2026-12-21. Files: `concept.md`, `design.md`, and `grill.md`. I did not edit them.

## Verdict: NOT_READY

The author fixed most findings of review 2 well. I found no blocking finding. Three major findings are new, and each comes from a fix:

- Step 9 of the set workflow cannot show 0 errors, because of the order of its actions.
- Check A9 of the design file contradicts the new PC-LEAK rule.
- Phase 1 uses Mermaid for diagrams, but nothing renders or checks it.

All three are small text changes. After them, the concept is ready for the owner.

## Checks that I ran

- doccheck standard on `concept.md`, `design.md`, and `grill.md`: 0 errors and 0 warnings each.
- Length: `concept.md` has 496 lines, `design.md` 197, `grill.md` 316. All are under 500, but `concept.md` has 4 lines left.
- Counts agree. There are 29 pagecheck rules, 28 site checks, and 14 browser checks.
- Counts agree. There are 39 own questions plus 8 open points (47). The 15 lessons split 7, 6, and 2.
- Contrast: I computed each ratio of the colour table in the design file with the WCAG formula. All values in the table are correct. Text on `bg` is 17.51 and muted on `bg` is 7.56. Border-strong is 3.74 and 4.19. The four callouts give 5.51 to 9.31.
- Pins: `@scalar/astro` 0.4.51, `@astrojs/markdown-satteri` 0.5.0, `@fontsource-variable/inter` 5.3.2, and `@fontsource-variable/jetbrains-mono` 5.3.1 are the latest versions on npm today.
- Visual target: the Cloudflare row (Inter Variable, 16/28, 648 px, 84 characters, sidebar 300) and the Linear row (15/24, TOC 250) match research B.
- The rubric names Hierarchy, Alignment, Rhythm, Density, Consistency, and Content fit match `ux-design:ui-craft`.

## Status of each earlier finding

| Finding | Status | Evidence or remaining problem |
|---|---|---|
| B1 Workflow cannot reach 0 errors | Partly | Three runs exist (plan, page, release). `TODO:` needs `blocked_by`. PC-DRIFT, PC-APPROVE, and the quotes moved to the release run. Step 9 has a new order problem (N1) |
| B2 Draft flag removes the preview | Fixed | Own field `status`. The draft page builds with a badge. CI refuses a release with a draft. Starlight `draft` is for pages that never ship |
| B3 Rules fire on normal text | Mostly fixed | The author redesigned PC-TIME, PC-ABS, PC-TITLE, PC-TABLE, and PC-TERMS. Each has match and no-match examples in EN and NL. PC-LEAK and PC-LABELS still have a risk (N4, N5). Check A9 still flags `localhost` (N2) |
| M1 Design is generic | Fixed, with notes | The design file is concrete. See the design judgement below |
| M2 Scope too big | Fixed | Three phases, three releases. The PDF is in no phase |
| M3 Shared frame and handoff | Fixed | `set-workflow.md` and `gates.md` are in `plugins/dev-docs/shared/`. The call contract is in 1.4 |
| M4 `doccheck.py` and `.mdx` | Partly | Phase 1 uses `.md` only, and P5 changes the script in phase 2. Section 2.2 still says `index.mdx` for phase 1 (N7). The script has 661 lines already (N10) |
| M5 Weak lesson checks | Fixed | Two new reviewers, PC-METHOD-IMG, and quotes written by the verifier. Section 6 counts match |
| M6 Slugs and one-way doors | Fixed | Section 4.5 gives the slug and redirect rule. Section 7 lists three more doors |
| M7 Privacy | Fixed | Self-hosted fonts, check A27, empty `proxyUrl`, pinned actions, `contents: read` |
| M8 Scalar page | Fixed | `StarlightPage`, token mapping, only A1 and A15 excluded, own JS budget, the peer package |
| M9 Sizes and network | Fixed | P1, P5, P6, P9, and P10 are large. DG-TEXT has the width estimate. Cases 28-30 skip without `npm` and Chromium |
| M10 Trigger collisions | Fixed | Descriptions have Dutch words and boundaries. New skip and start queries. The text names the overlap with `web-accessibility` |
| M11 Tools and agent budget | Mostly fixed | `allowed-tools`, G-install, and 2 reviewers at a time. The list for the set skills is incomplete (N13) |
| m1-m11 | Fixed | Each minor finding has a row in the change table, and I found each change in the text. One exception: the type scale (N11) |

## New findings

### N1. Step 9 cannot show 0 errors (major)

Location: concept 2.1, step 9.

Step 9 says: run `pagecheck.py --release`, ask the question, set `status: ready` after yes, and finish when the release run shows 0 errors. At the time of the run, PC-STATUS fails (the pages are still drafts) and PC-APPROVE fails (no G-release row yet). The run cannot pass before the question, and the question needs a clean run.

**Fix.** Split step 9.
- Run `pagecheck.py --release --pre`. It runs all release rules except PC-STATUS and the G-release part of PC-APPROVE.
- Ask the question.
- After yes, write the G-release row, set `status: ready`, and run `--release`. Done when it shows 0 errors.

Add `--pre` to the grill table and to the tests.

### N2. Site checks A9 and A10 contradict PC-LEAK (major)

Where: design 11 (checks A9 and A10) and grill PC-LEAK.

PC-LEAK now allows `curl http://localhost:8080` in a code block of a quickstart. Check A9 on the built HTML fails on each `localhost`. Check A10 fails on `{{`, which is normal in code (for example `${{ secrets.TOKEN }}` in a CI example) and on `TODO` in a sample. So a good developer page passes the page run and fails the site check. This is the B3 problem of review 2, in the site checker.

**Fix.** Let A9 and A10 read the text outside `pre` and `code` elements. For `pre` and `code`, keep only the real leaks: a local path, a key pattern, and `file://`. Add match and no-match examples to the grill file for A9 and A10, as for the PC rules. Add a fixture with `localhost` and `{{` in a code block to `tests/test_sitecheck.py`.

### N3. Phase 1 diagrams have no renderer or check (major)

Where: concept 2.2 (Images), grill lesson 5, and design 7.

Phase 1 says "Mermaid text with a title and a legend". Starlight does not render Mermaid without a plugin. No Mermaid plugin is in the scaffold, in `versions.json`, or in the pin list. Design section 7 asks for SVG with 14 px text and token colours, and Mermaid does not follow that by default. Check A6 (`role=img` and a title) has nothing to read. Phase 1 has no site, so readers first see the manual in a repository viewer.

**Fix.** Choose one.
- Phase 1 diagrams are SVG files that the agent writes by the rules of design section 7. PC-IMG and the blind symbol test check them. Add one SVG template to `image-rules.md`.
- Or add a build-time Mermaid plugin with a pin to phase 2, and define its theme from the tokens. Then phase 1 can use Mermaid only as a source for the image.

### N4. PC-LEAK still fires on normal code (minor)

Location: grill PC-LEAK.

The rule gives an error for a host in a code block that is not an example domain or in `allowed_domains`. `git clone https://github.com/org/repo` and `curl https://api.example-product.com` are normal. An empty `allowed_domains` at the start makes the first page fail.

**Fix.** Let the allowed hosts default to the hosts of `facts.md`, the servers of the OpenAPI file, and a short list (github.com, gitlab.com, npmjs.com). Or make this part a warning.

### N5. PC-LABELS gives an error for bold that is not a label (minor)

Location: grill PC-LABELS.

A step can have bold for a typed value or a warning word: "Type **admin**" or "**Let op:**". The rule gives an error. Agents then drop good bold text.

**Fix.** Check only bold text that follows a click verb of `ui_verb` (Select, Click, Kies, Klik op). Keep the other bold text out of the rule.

### N6. PC-TITLE-FORM warns on good Dutch titles (minor)

Location: grill PC-TITLE-FORM.

The Dutch test needs 2 or more words. "Inloggen" is a correct task title. "Aan de slag" ends in "slag", so the test warns on the standard label of section 3 of the manual.

**Fix.** Accept one word that ends in "en". Skip the rule for the type `tutorial` and for titles in the `names` and section list of `plan.md`.

### N7. The phase 1 start page is two different files (minor)

Location: concept 2.2 and 4.3.

Section 2.2 says the start page is `index.mdx` with cards. Section 4.3 says phase 1 has `.md` pages and a list of links.

**Fix.** Change 2.2 to "start page (`index.md` in phase 1, `index.mdx` from phase 2)".

### N8. The design file leaves out several components (minor)

Location: design 6.

Section 6 says "the scaffold gives these components and no others". It has no spec for these parts:

- the TOC rail and the breadcrumb
- previous and next links, and the footer
- the search dialog and the language switch
- the 404 page
 The layout in section 5 uses the TOC rail. The card section says "one icon set" but does not name it. Concept 3.3 of version 2 listed these parts, and this version dropped them.

**Fix.** Add one row for each part, with size, colour role, and state. Name the icon set, for example Lucide at stroke 1.75. Add the 404 page to the templates, which it already is in section 10.

### N9. PC-DRIFT in phase 1 has no tokens file (minor)

Where: grill PC-DRIFT and concept 2.1.

A phase 1 manual has no site and no tokens file, but the rule compares two hashes.

**Fix.** Say that PC-DRIFT compares the tokens hash only when `tokens_file` in `style.md` has a value.

### N10. Two files are near or over the 500-line limit (minor)

- `shared/doccheck.py` has 661 lines, and P5 adds the `.mdx` code. Fix: put the `.mdx` and comment stripping in a new file `doccheck_mdx.py`, or record an exception in the edit log. The sync copies each shared file, so the new file needs a name in each `SKILL.md`. Or put the stripping into a function of `pagecheck_rules.py` and keep doccheck unchanged.
- `concept.md` has 496 lines. Any fix pushes it over 500. Fix: move section 9.3 (the edit-log rows) and section 8 detail to `grill.md`.

### N11. The type scale is not a ratio (minor)

Location: design 4.

The text says "the steps are about 1.2". The manual sizes 18, 21, 26, 36 have steps of 1.17, 1.24, and 1.38.

**Fix.** State that each size is a set value. Delete the ratio sentence.

### N12. The Identity score tests only "not the default" (minor)

Location: design 10.

See the design judgement. A site with Inter, a blue accent, and GitHub code themes passes Identity 3, and it looks like many other docs sites.

**Fix.** Add a signature rule to design section 8 and to the Identity row (below).

### N13. `allowed-tools` of the set skills is incomplete (minor)

Location: concept 2.1, "Tools".

The list has the checkers and `WebFetch`. The set skills also call page skills, start reviewer agents, and (`doc-manual`) run Playwright for screenshots.

**Fix.** Add the skill call and the agent call to the list. Add the Playwright command to `doc-manual`, or say that the human approves it.

### N14. A Dutch string is fixed in the design file (minor)

Location: design 5.

The design file fixes the name of the TOC disclosure as "Op deze pagina". The English site needs "On this page", and A26 checks English strings on Dutch pages only.

**Fix.** Say that the string comes from the Starlight UI strings of the page language.

## Design judgement: beautiful and modern, not yet distinctive

**Will it be a beautiful, modern site and not a generic one? Yes for beauty and modernity. Partly for distinctiveness.**

What works:
- The values are specific and checkable. It has a colour table with contrast for both themes and a type table for each profile. It also has spacing, radius, shadow, focus, and motion rules.
- The visual target uses measured numbers. They come from Cloudflare, Linear, GOV.UK, and the NL Design System, and I confirmed the first two against research B.
- The component specs have details that make a site look designed.
  - A 3 px bar on the active item, so that colour is not the only sign.
  - Numbered steps in circles with a connecting line.
  - A title bar and a copy button on code.
  - Cards with one link and an accent border on hover.
  - No zebra rows.
- The start pages have a layout with a first-screen rule at 390 px.
- The quality gate is real. Check A28 fails the Starlight default. The visual review has a rubric with a bar. The human approves at G-design.
- The calm rules (one accent, one callout, one picture) give the restrained look of the best docs sites.

What is missing:
- Inter, a blue accent, 6 to 8 px radius, and GitHub code themes are the common look of modern SaaS docs. The result is clean, but it looks like ten other sites. The Identity criterion passes it, because it compares only with the Starlight default.
- A brand colour changes the accent, but nothing says how the whole palette follows the brand. The neutrals are cool grey for every project.
- There is no hero or illustration direction beyond "flat, 2 colours". The manual start page, which is the first screen for readers, has cards and a search box only.

**Fix.**
- In design section 3, derive the neutrals from the brand hue: tint `surface`, `sunken`, and `border` with 2 to 4 percent of the accent hue. Give the formula and recompute the contrast.
- In section 8, add one signature element for each profile and write its spec. One example is a large lead line on the manual start page, with the product name in the accent colour. Another is a code sample card in the hero of the developer landing page.
- Change the Identity row: score 3 needs three own choices out of five (accent and tinted neutrals, font, radius, card style, signature element). A score of 2 means one or two choices.
- Keep the human G-design gate. A fresh reviewer scoring screenshots finds defects better than it finds taste.

## What is good

- The change table in `grill.md` maps each earlier finding to a location, and I found each change in the text.
- Each pagecheck rule has a match and no-match example in both languages. This is the right way to stop false alarms.
- The three phases keep each release testable, and the owner still gets all three skills.
- The facts that I checked (pins, contrast, research values) are correct.
