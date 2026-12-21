# Build report: package P5

Package P5 of phase 2 ([concept](../concept.md), section 9.1): `mdxstrip.py`, the site checks `sitecheck.py` and `sitebrowse.py`, and their tests. Builder: one session, no commit. Date: 2026-12-21.

## Files

| File | Lines | Change |
|---|---|---|
| `plugins/dev-docs/shared/mdxstrip.py` | 98 | New. Blanks the MDX-only lines and keeps the line count, so that `doccheck.py` reads the page through stdin |
| `plugins/dev-docs/skills/doc-site/scripts/sitecheck.py` | 397 | New. The command line, the site model, and the site checks A4 (unique title), A7, A8, A12-A17, A23, A24, A27 (CSS files), and A28 |
| `plugins/dev-docs/skills/doc-site/scripts/sitecheck_rules.py` | 408 | New. The HTML reader and the page checks A1-A6, A9-A11, A18-A22, A25, A26, A27 (page), and the tokens check of A28 |
| `plugins/dev-docs/skills/doc-site/scripts/sitebrowse.py` | 499 | New. The browser checks B1-B14 with Playwright for Python and axe-core |
| `tests/test_mdxstrip.py` | 143 | New. 9 tests |
| `tests/test_sitecheck.py` | 473 | New. `build_site()` writes the fixture site. 23 tests of the site checks |
| `tests/test_sitecheck_rules.py` | 191 | New. 15 tests: the match and no-match cases of each page check |
| `tests/test_sitebrowse.py` | 136 | New. 7 tests: the exit codes, and the browser checks on the fixture site |

`doccheck.py` did not change. No `SKILL.md` names `mdxstrip.py` yet, so the sync made no copy.

## Decisions

1. **28 checks, not 26.** The brief says A1-A26. Concept section 3.5 and the design file give A1-A28. A27: no request to another host. A28: the tokens override the Starlight defaults. The script runs all 28.
2. **Place of the files.** `mdxstrip.py` is in `plugins/dev-docs/shared/`, because 2 skills use it (concept 1.5). The 3 site scripts are in `plugins/dev-docs/skills/doc-site/scripts/`, because only `doc-site` uses them (concept 1.5, CLAUDE.md). The folder has no `SKILL.md` until P7. `claude plugin validate --strict` passes with this folder.
3. **The fixture site is in the test file.** The mesh refused `tests/fixtures/doc-site/` ("outside the declared intent"). So `build_site()` in `tests/test_sitecheck.py` writes the site into a temporary folder. The site has 3 Dutch pages and a 404 page. It also has the sitemap, `robots.txt`, the Pagefind entry, the CSS, and the JS (search dialog, menu, theme select). `sitecheck.json`, `tokens.css`, and the Markdown source are next to the build folder. `test_sitebrowse.py` uses the same site.
4. **The meta tag names** of A18 and A19 are `last-validated` and `doc-type` (design file). The script also accepts `last_validated`, `type`, and `doc_type`.
5. **A24 finds `doccheck.py` and `mdxstrip.py`** in the folder of `sitecheck.py`, else in the `scripts/` folder of the site. Without a Markdown source, A24 gives a warning, not an error.
6. **A28.** Starlight 0.43 has no radius token. So the check needs one custom property with "radius" in its name. An accent value equal to the Starlight default is an error. The check knows the HSL value and the hex value, also through one `var()`. A `--sl-font` with the system font is an error.
7. **The site checks that compare pages** compare inside one language. A4 (unique title) and A14 (same title and h1) do not compare an English page with a Dutch page. A Starlight fallback page has the title of its source page.
8. **A12** needs the link to the start page in the main text. The header link does not count.
9. **A5.** A missing `alt` attribute is an error. An empty `alt` without `role=presentation` or `aria-hidden` is a warning.
10. **A26** finds English phrases ("On this page", "results for") in the text and in the UI attributes. It also finds a single word, for example Search, Next, or Close. The word must be the whole text of an element or an attribute.
11. **Locales.** `--locales` gives the root locale first. Without it, the script reads the `lang` of `index.html` and of each top folder with a language code. When `index.html` is a redirect, each locale has a folder.
12. **B6** also accepts a popover. The Starlight 0.43 menu button has `popovertarget` and no `aria-expanded` attribute. The check reads the popover state as the expanded state.
13. **B10** checks the navigation only. Starlight prints the header with the site title.
14. **B12** uses Lighthouse when the command exists. Else it measures LCP and CLS in Chromium with a slow network and a 4x slower CPU. The finding names the method.
15. **B13** takes the templates from `sitecheck.json` (`templates`). Else it takes the start page, the first page of each `doc-type`, and the 404 page.
16. **New keys in `sitecheck.json`:** `search` (a list of `{"query", "expect"}` for B7) and `templates` (for B13). The grill gives only `exclude` and the budgets.
17. **Chromium.** When the Chromium of the installed Playwright version is missing, `sitebrowse.py` tries a Chromium on the PATH. On this computer, Playwright 1.66.1 needs a browser build that is not installed.
18. **`sitebrowse.py` has 499 lines.** The JavaScript of the checks is dense. A split into `sitebrowse.py` and a checks module is possible later. Then P6 must copy one more file.

## Real Starlight build

I built a Starlight 0.43.3 site (Astro 7.5.2) in the scratchpad, with a Dutch root and English pages, and ran both scripts on it. The results show what the P6 scaffold must fix:

- A26: the Expressive Code strings "Terminal window", "Copy to clipboard", and "Copied!" are English on a Dutch page. `nl.json` needs these 3 UI strings.
- B7: Starlight 0.43 opens the search only with Ctrl+K. The `Search` override must add the `/` key. The Pagefind result strings are English ("results for", "No results"): the 5 Pagefind keys in `nl.json`.
- A12 and A4: the default 404 page has no meta description and no link to the start page in its text.
- A13: Starlight writes no `robots.txt`.
- A18 and A19: the meta tags need the `Head` override.

No check gave a false positive on the other Starlight output. This output has the headings, the code blocks, asides, icons, the popover menu, the sitemap, and the Pagefind count. B4, B6, B10, and B14 passed.

## Review

A fresh reviewer read the code and the tests and gave 15 findings, one of them blocking. I fixed 14 of them:

- The blocking finding: in `mdxstrip.py`, a prose line that starts with "import" blanked the rest of the page. The patterns now need MDX syntax.
- A23 now works with region locales (`pt-br`) and without a root locale.
- A sandbox host is no longer an internal link for A7.
- A27 now reads an inline `style` element.
- B7 now waits for the search input.
- A17 now counts a file in an import cycle one time.
- A5 accepts an empty `alt` as a warning.
- An exclude route no longer includes the base path.
- B4 now reads OKLCH colours through a canvas.
- B12 now has a timeout and catches an empty value.
- A9 now finds a key in the text too.
- The template routes are now normalized.
- I added tests for the gaps that the reviewer found.

I did not change finding 13: the code language `text` stays a valid language for A22, because the writer selected it.

## Command output

```text
$ python3 scripts/sync_shared.py
89 skills checked, 0 updated.
$ python3 -m unittest tests.test_mdxstrip tests.test_sitecheck tests.test_sitecheck_rules tests.test_sitebrowse
Ran 54 tests in 42.545s
OK                     (AXE_CORE_JS set; without it, the 4 browser tests skip)
$ python3 -m unittest discover -s tests
Ran 907 tests in 61.025s
FAILED (failures=1, errors=7, skipped=27)
$ claude plugin validate --strict ./plugins/dev-docs
Validation passed (1 plugin directory warning: no icon)
```

The 8 failing tests of the full run are UX tests (`test_ux_batch2`, `test_ux_batch3`, `test_uxcheck`). They fail because Playwright 1.66.1 cannot find its Chromium build (`chromium_headless_shell-1260` is not installed). They are not part of this package.

## Open points

- **For P7 (`doc-site` SKILL.md):** name `mdxstrip.py`, so that the sync copies it into `doc-site/scripts/`. Also name `pagecheck.py`, `pagecheck_rules.py`, and `gates.md` (concept 2.8). `sitecheck.py` needs `sitecheck_rules.py` in its folder, and `sitebrowse.py` imports `sitecheck_rules.py` too. `site-checks.md` must give the keys `search` and `templates` of `sitecheck.json`, and the exit code 3 of `sitebrowse.py`. `doc-manual` must also name `mdxstrip.py` (concept 1.5).
- **For P6 (scaffold):** copy `sitecheck.py`, `sitecheck_rules.py`, `sitebrowse.py`, `doccheck.py`, and `mdxstrip.py` into `scripts/` of the site in both profiles. The manual start page is `index.mdx` too, so the manual profile also needs `mdxstrip.py`. Use the meta names `doc-type` and `last-validated`. Fix the gaps of section "Real Starlight build". Add `axe-core` to `package.json` with the exact pin, because `sitebrowse.py` reads `node_modules/axe-core/axe.min.js` of the site.
- **For the grill:** add the keys `search` and `templates` to the `sitecheck.json` format.
- The skill `dev-build:build-skill` was not used, because this package has no skill text or reference text.
