# Site checks

Read this file before step 6 (Check) and step 7 (the screenshot set). Two scripts check a built site. `sitecheck.py` reads the HTML with the Python standard library and runs A1 to A28. `sitebrowse.py` opens the pages in Chromium and runs B1 to B14. Both read the build folder (`dist/` of the site) and write nothing in the site, except the screenshots of B13.

## Contents

- Commands
- Inputs and exit codes
- Checks of sitecheck.py
- Checks of sitebrowse.py
- Fixes

## Commands

Run the commands from the site folder. `<skill>` is `${CLAUDE_SKILL_DIR}`. The CI of the site runs its own copies in `scripts/`.

```sh
python3 <skill>/scripts/sitecheck.py dist --profile manual|developer [--style ../docs/_meta/<set>/style.md]
python3 <skill>/scripts/sitebrowse.py dist --profile manual|developer --axe node_modules/axe-core/axe.min.js
python3 <skill>/scripts/sitebrowse.py dist --profile manual|developer --checks B13 --out <folder>
```

- `sitebrowse.py` serves `dist` on a local port. With `--url`, it opens a running preview instead.
- `--checks B1,B4` runs only these checks. B13 writes the screenshot set to `--out`, else to `screenshots/` of the site. In Check mode, give an `--out` folder outside the repository, or leave B13 out, because Check mode changes no file.
- `--format json` gives one object for each finding, for a script.

## Inputs and exit codes

The scripts read these files of the site folder, the parent of `dist`:

| File | Used by | Content |
|---|---|---|
| `sitecheck.json` | both | `exclude`: routes for each check, `{"A1": ["/reference/api/"]}`. `image_kb_warn` (300), `image_kb_fail` (600), `js_kb_warn` (200). `search`: a list of `{"query", "expect"}` for B7. `templates`: the routes of the screenshot set for B13 |
| `src/content/docs/` | A24 | The Markdown source. A24 runs `doccheck.py`, and `mdxstrip.py` first for an `.mdx` page |
| `src/styles/tokens.css` | A28 | The tokens of the site |
| `node_modules/axe-core/axe.min.js` | B1 | axe-core, with the exact pin of `package.json`. `--axe` gives another path |

Without `templates`, B13 takes the start page, the first page of each `doc-type`, and the 404 page. `sitecheck.py` needs `sitecheck_rules.py` in its folder, and `sitebrowse.py` imports it too.

| Exit code | `sitecheck.py` | `sitebrowse.py` |
|---|---|---|
| 0 | No error | No error |
| 1 | One or more errors | One or more errors |
| 2 | Bad usage or a missing folder | Bad usage or a missing folder |
| 3 | - | Playwright, Chromium, or axe-core is missing. This is not a site error. Give the install command of the output and the pins of `assets/versions.json` in the report |

## Checks of sitecheck.py

| ID | Check |
|---|---|
| A1, A2 | Exactly one h1. No skipped heading level |
| A3 | `<html lang>` has a value, and the value is the locale of the folder |
| A4 | `<title>` is unique and 60 characters or fewer. Meta description of 100-160 characters |
| A5 | Each `img` has an `alt` attribute, `width`, and `height`. `alt=""` marks a decorative image and passes. The first image is not `loading=lazy` |
| A6 | Each inline `svg` has `role=img` and a title, or `aria-hidden` |
| A7, A8 | Each internal link and anchor resolves. Each page is in the sidebar or has a link to it |
| A9 | Outside `pre` and `code`: no local path or machine data (`/home/`, `/Users/`, `C:\`, `file://`, `localhost`, `.cache/tmp`). Inside `pre` and `code`: only a local path, a key pattern, or `file://`. |
| A10 | Outside `pre` and `code`: no placeholder or internal marker (`TODO`, `TBD`, `FIXME`, `lorem`, `TEST-FIX`, "komt hier zodra", `XXX`, `{{`). Code is not read |
| A11 | No broken Markdown in the text (`**`, `]({`, a single backtick) |
| A12, A13 | A `404.html` in the site language with a link to the start page. `sitemap.xml` lists each page, `robots.txt` exists |
| A14 | No two pages with the same title and h1, unless one is a redirect |
| A15 | The Pagefind page count is the number of content pages that are not excluded |
| A16, A17 | Each raster image: warning above 300 KB, error above 600 KB. Page JS: warning above 200 KB |
| A18, A19 | The meta tags `last-validated` and `doc-type` are on each page, with valid values |
| A20 | No link text "hier", "klik hier", "lees meer", "here", "click here", "read more" alone |
| A21 | Each table has a header row and no empty header cell |
| A22 | Each code block has a language or a title (developer profile) |
| A23 | Each translated page has its pair and `hreflang` links both ways |
| A24 | doccheck shows 0 errors on the Markdown source |
| A25 | No fact marker and no HTML comment of the source in the visible text |
| A26 | No English theme string on a Dutch page (a list, for example "results for", "On this page") |
| A27 | No `src`, `href` of a stylesheet or script, `@import`, or `url()` to a host other than the site host. The only exception is the sandbox row of `style.md` |
| A28 | `tokens.css` sets `--sl-color-accent`, `--sl-font`, and the radius tokens. A value equal to the Starlight default is an error |

The checks A9, A10, A11, A25, and A26 read only the text outside `pre` and `code`. A4 and A14 compare the pages of one language. A Starlight fallback page in a second language has the title of its source page. `scaffold.py` excludes the fallback route `/<lang>/404/` from A8, A13, A15, and A23.

## Checks of sitebrowse.py

| ID | Check |
|---|---|
| B1 | axe-core with the tags wcag2a, wcag2aa, wcag21aa, wcag22aa: 0 serious or critical violations, in the light and the dark theme |
| B2 | At 320 px, no page scrolls sideways |
| B3 | Diagrams fit their column at 820 px and wider. SVG text is 14 px or more at 1440 px and 12 px or more at 390 px |
| B4 | Contrast of body text, muted text, links, navigation items, and callout text, in both themes |
| B5 | The skip link is the first Tab stop. Each focus is visible and not under the sticky header |
| B6 | At 390 px, the menu button opens and closes with Enter and Escape, `aria-expanded` or the popover state changes, and the focus returns |
| B7 | Ctrl+K and `/` open the search. Each known query (with Dutch word forms) gives the expected page first, with result text in the page language |
| B8 | Navigation links, buttons, and tabs are 24 by 24 px or larger |
| B9 | The text spacing of WCAG 1.4.12 clips no text |
| B10 | Print: no navigation, no cut table, link targets shown |
| B11 | The theme choice stays across pages, with no flash of the wrong theme |
| B12 | Lighthouse (mobile) on the start page and one long page: LCP 2.5 s or less, CLS 0.1 or less. Without Lighthouse, Chromium measures LCP and CLS with a slow network and CPU, and the finding names the method |
| B13 | Screenshots at 390, 820, and 1440 px, light and dark, of each template, for the visual review |
| B14 | Manual profile: at 390 px, the start page shows its "Waar begin je?" or "Waar begint u?" choices in the first screen |

## Fixes

Fix the cause in the site, then run the script again.

| Finding | Fix |
|---|---|
| A4, A12 on the 404 page | Use the `404.mdx` of the scaffold: it has a description and a link to the start page |
| A5 | Give the image `alt` (empty for a decorative image), `width`, and `height`. Remove `loading="lazy"` from the first image |
| A9, A10, A11, A24 on a page | The page text belongs to `doc-manual`. List the finding for it, with the page and the line |
| A13 | `public/robots.txt` of the scaffold. Starlight writes the sitemap when `site` in `astro.config.mjs` has the URL (`scaffold.py --site-url`) |
| A18, A19 | The front matter of the page needs `type` and `last_validated`. `Head.astro` writes the meta tags |
| A26 | Add the missing key to `src/content/i18n/nl.json`. `check-i18n.mjs` tells if Starlight knows the key |
| A27 | Remove the request to the other host. Fonts come from the pinned `@fontsource-variable` packages |
| A28 | Set the accent, the font, and the radius in `tokens.css` with `scaffold.py --accent`, or from `DESIGN.md` |
| B1, B4 | Change the token in `tokens.css`, not one component. Then check each ratio of `site-rules.md` section 3 |
| B7 | Add the query and its page to `search` in `sitecheck.json`, and check the Dutch Pagefind keys |
