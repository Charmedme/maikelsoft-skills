# Site checks

Read this file before step 6 (Check) and step 7 (the screenshot set). Two scripts check a built site. `sitecheck.py` reads the HTML with the Python standard library and runs A1 to A37. `sitebrowse.py` opens the pages in Chromium and runs B1 to B21. Both read the build folder (`dist/` of the site) and write nothing in the site, except the screenshots of B13.

## Contents

- Commands
- Inputs and exit codes
- Checks of sitecheck.py
- Checks of sitebrowse.py
- Fixes

## Commands

Run the commands from the site folder. `<skill>` is `${CLAUDE_SKILL_DIR}`. The CI of the site runs its own copies in `scripts/`.

```sh
python3 <skill>/scripts/sitecheck.py dist --profile manual|developer [--style ../docs/_meta/<set>/style.md] [--plan ../docs/_meta/<set>/plan.md] [--release]
python3 <skill>/scripts/sitecheck.py dist --profile manual --style ../docs/_meta/<set>/style.md --plan ../docs/_meta/<set>/plan.md --source ../docs/<set> --tokens tokens.css
python3 <skill>/scripts/sitebrowse.py dist --profile manual|developer --axe node_modules/axe-core/axe.min.js [--task-test ../docs/_meta/<set>/task-test.md]
python3 <skill>/scripts/sitebrowse.py dist --profile manual|developer --checks B13 --out <folder>
```

- The second `sitecheck.py` line is for the static profile: its site folder has no `src/`. Without `--source`, A24 and A32 do not run. Without `--tokens`, A28 gives an error.
- `sitebrowse.py` serves `dist` on a local port. With `--url`, it opens a running preview instead.
- `--checks B1,B4` runs only these checks. B13 writes the screenshot set to `--out`, else to `screenshots/` of the site. In Check mode, give an `--out` folder outside the repository, or leave B13 out, because Check mode changes no file.
- `--format json` gives one object for each finding, for a script.
- `exclude` of `sitecheck.json` has no effect on B1, B2, B4, B5, B6, B8, B9, and B21. An accessibility failure (WCAG 2.2 AA, the keyboard) is an error on each page, never a choice of the owner.
- `--release` is for the release build (`npm run build` after G-release). A draft page or the draft bar of a preview build is then an error (A33). An example domain in the HTML, `robots.txt`, or the sitemap is an error (A30). An `OPEN-n` code anywhere in the HTML and the placeholder of a missing screen are errors too (A10).

## Inputs and exit codes

The scripts read these files of the site folder, the parent of `dist`:

| File | Used by | Content |
|---|---|---|
| `sitecheck.json` | both | `exclude`: routes for each check, `{"A1": ["/reference/api/"]}`. `image_kb_warn` (300), `image_kb_fail` (600), `js_kb_warn` (200). `js_kb_routes`: an own A17 budget in KB for a route, `{"/reference/api/": 3740}`. `search`: a list of `{"query", "expect"}` for B7. `templates`: the routes of B6 and B13. `plan` and `task_test` (from `scaffold.py --meta` or `build_site.py`): the paths of `plan.md` (A29) and `task-test.md` (B16), relative to the folder of `sitecheck.json` |
| `sitecheck.json`, key `site_title` | A4 | The site title (from `build_site.py`) |
| `src/content/docs/` | A24, A32 | The Markdown source (`--source`). A24 runs `doccheck.py`, and `mdxstrip.py` first for an `.mdx` page |
| `labels.md` | A24 | In the folder of `plan.md`. `mdxstrip.py --labels` masks each confirmed label in bold, so doccheck does not judge a word of the product. A label with an `OPEN-n` status stays in the check |
| `src/styles/tokens.css` | A28 | The tokens of the site |
| `src/nav.json` | A34 | The sections of `plan.md`. With sections, each breadcrumb item must be a link |
| `src/search.json` | B17 | The synonyms that the search box replaces |
| `task-test.md` | B16, B17 | The tables "Questions" and "Synonyms" (`--task-test` or the key `task_test`) |
| `node_modules/axe-core/axe.min.js` | B1 | axe-core, with the exact pin of `package.json`. `--axe` gives another path. Only B1 needs it |

Without `templates`, B6 and B13 take the start page and the 404 page. They also take the first page of each kind: how-to, process or explanation, reference or glossary, page for a child, and API reference. `sitecheck.py` needs `sitecheck_rules.py`, `sitecheck_nav.py`, and `sitecheck_css.py` in its folder. `sitebrowse.py` imports them too, and `sitebrowse_js.py` and `sitebrowse_layout.py` (B20, B21, the compare sheets).

| Exit code | `sitecheck.py` | `sitebrowse.py` |
|---|---|---|
| 0 | No error | No error |
| 1 | One or more errors | One or more errors |
| 2 | Bad usage or a missing folder | Bad usage or a missing folder |
| 3 | - | Playwright or Chromium is missing, or axe-core when B1 is in `--checks`. This is not a site error. The message gives the way to get axe-core without Node (`curl` and `tar` of the pin). Give it in the report, and run the other checks |

## Checks of sitecheck.py

| ID | Check |
|---|---|
| A1, A2 | Exactly one h1. No skipped heading level |
| A3 | `<html lang>` has a value, and the value is the locale of the folder |
| A4 | `<title>` is unique. Its page part (the text before " \| <site title>") has 60 characters or fewer, the limit of the titles in `page-types.md`. The site title comes from `og:site_name`, else from `site_title` of `sitecheck.json`. Meta description of 100-160 characters |
| A5 | Each `img` has an `alt` attribute, `width`, and `height`. `alt=""` marks a decorative image and passes. The first image is not `loading=lazy` |
| A6 | Each inline `svg` has `role=img` and a title, or `aria-hidden` |
| A7, A8 | Each internal link and anchor resolves. Each page is in the sidebar or has a link to it |
| A9 | Outside `pre` and `code`: no local path or machine data (`/home/`, `/Users/`, `C:\`, `file://`, `localhost`, `.cache/tmp`). Inside `pre` and `code`: only a local path, a key pattern, or `file://`. |
| A10 | Outside `pre` and `code`: no placeholder or internal marker (`TODO`, `TBD`, `FIXME`, `lorem`, `TEST-FIX`, "komt hier zodra", `XXX`, `{{`, an `OPEN-n` code). Code is not read. No HTML comment with `TODO`, `TBD`, `FIXME`, `OPEN-n`, or `fact:` in the HTML. With `--release`, no `OPEN-n` code in an attribute or a meta tag either, and no placeholder of a missing screen (`src/docs-html.mjs`) |
| A11 | No broken Markdown in the text (`**`, `]({`, a single backtick) |
| A12, A13 | A `404.html` in the site language with a link to the start page, and a 404 page for each other language (a warning). `sitemap.xml` lists each page, `robots.txt` exists |
| A14 | No two pages with the same title and h1, unless one is a redirect |
| A15 | The Pagefind page count is the number of content pages that are not excluded. A page of a second language that is not translated yet has no index entry, so A15 does not count it |
| A16, A17 | Each raster image: warning above 300 KB, error above 600 KB. Page JS: warning above 200 KB |
| A18, A19 | The meta tags `last-validated` and `doc-type` are on each page, with valid values. A draft page (meta tag `doc-status` draft) has no check date yet, so A18 skips it |
| A20 | No link text "hier", "klik hier", "lees meer", "here", "click here", "read more" alone |
| A21 | Each table has a header row and no empty header cell |
| A22 | Each code block has a language or a title (developer profile) |
| A23 | Each translated page has its pair and `hreflang` links both ways |
| A24 | doccheck shows 0 errors on the Markdown source. `mdxstrip.py` masks a confirmed label of `labels.md` in bold first |
| A25 | No fact marker and no HTML comment of the source in the visible text |
| A26 | No English theme string on a Dutch page (a list, for example "results for", "On this page"). A bold word is a UI label of the product and passes |
| A27 | No `src`, `href` of a stylesheet or script, `@import`, or `url()` to a host other than the site host. The only exception is the sandbox row of `style.md` |
| A28 | `tokens.css` sets `--sl-color-accent`, `--sl-font`, and the radius tokens. A value equal to the Starlight default is an error |
| A29 | The sidebar groups and their pages have the order and the sections of `plan.md` (`--plan` or the key `plan`). Each page is in the group of its section. A link on the top level is an error, except for a section of one page. A page of the plan that is not in the sidebar is no error |
| A30 | No example domain (`example.com`, `example.org`, `example.net`) in a link of the page text or in a `mailto:` link. Manual profile: also not in the text outside code. With `--release`, also not elsewhere in the HTML outside code (a canonical link, `og:url`, a meta tag), and not in `robots.txt` or the sitemap |
| A31 | The tab title repeats no part: "Household handleiding \| Household handleiding" is an error |
| A32 | Each PNG of the source that a page shows as a screen image (`ds-figure--screen`, `img[data-zoom]`) is complete (`pngcheck.py`). An illustration, or a PNG that no page shows, is not checked. PNG-EMPTY: content is less than 1.5% of the pixels, or one side is more than half empty. PNG-CUT: content crosses an edge. Both are errors. PNG-SCALE (a warning): the name has no `-2x` |
| A33 | With `--release`: no page with `status: draft`, except the start page and an overview page. No draft bar of a preview build |
| A34 | Each breadcrumb item is a link or the current page, when `src/nav.json` has sections |
| A35 | No CSS rule gives a rounded box a border of more than 1 px on one side. Such a border bends at the corners into a curved bar. The check reads each CSS file of `dist/`, also the CSS of Starlight. A rule with radius 0 passes |
| A36 | A site with 2 or more languages has a Pagefind index for each language (`pagefind/pagefind-entry.json`). Pagefind splits the index by the `lang` of each page, so a wrong `lang` gives a missing index |
| A37 | On a page of a second language, each link of the menu and the breadcrumb to a translated page shows the title of that page. The label of the source language there is an error, once for each link. A page that is not translated yet keeps its source title. A translated page or an overview page with the title of its source page is an error too |

The checks A9, A10, A11, A25, and A26 read only the text outside `pre` and `code`. `sitecheck.py` needs `pngcheck.py` in its folder for A32, and `sitebrowse.py` needs `sitebrowse_search.py` for B7, B16, and B17. A4 and A14 compare the pages of one language. A Starlight fallback page in a second language has the title of its source page. `scaffold.py` excludes the 404 page `/<lang>/404/` of each second language from A8, A13, A15, and A23.

## Checks of sitebrowse.py

| ID | Check |
|---|---|
| B1 | axe-core with the tags wcag2a, wcag2aa, wcag21aa, wcag22aa: 0 violations of any impact, in the light and the dark theme. A moderate or minor violation of a WCAG rule is a failure too |
| B2 | At 320 px and at 1440 px, no page scrolls sideways |
| B3 | Diagrams fit their column at 820 px and wider. SVG text is 14 px or more at 1440 px and 12 px or more at 390 px. The message names the SVG file. One SVG in a scroll box (`ds-figure--scroll`) scrolls on purpose: B3 measures its text at the width of the box content, its natural width |
| B4 | Contrast of body text, muted text, links, navigation items, and callout text, in both themes |
| B5 | The skip link is the first Tab stop. Each focus is visible and not under the sticky header |
| B6 | At 390 px, each template has a visible menu button. It opens and closes with Enter and Escape, `aria-expanded` or the popover state changes, and the focus returns |
| B7 | Ctrl+K and `/` open the search. A click at 1440 px and a tap at 390 px on the search box of the start page and the 404 page open it. Each known query (with Dutch word forms) gives the expected page first, with result text in the page language |
| B8 | Navigation links, buttons, and tabs are 24 by 24 px or larger |
| B9 | The text spacing of WCAG 1.4.12 clips no text |
| B10 | Print: no navigation, no cut table, link targets shown |
| B11 | The theme choice stays across pages, with no flash of the wrong theme |
| B12 | Lighthouse (mobile) on the start page and one long page: LCP 2.5 s or less, CLS 0.1 or less. Without Lighthouse, Chromium measures LCP and CLS with a slow network and CPU, and the finding names the method |
| B13 | Screenshots at 390, 820, and 1440 px, light and dark, of each template, and the open menu at 390 px, for the visual review. Also 4 compare sheets (`compare-<width>-<theme>.png`) at 820 and 1440 px. "compare" is no page: a sheet has the top 360 px of each template, one under the other, with the name of the template. A red line marks the x of the column of a doc page with the page navigation. A text column that starts left or right of the line on one template is a B20 finding |
| B14 | Manual profile: at 390 px, the start page shows its "Wat wil je doen?" choices (or the older "Waar begin je?") in the first screen. A warning when the start page is higher than 3200 px, or the draft line of a preview build higher than 48 px. At 1440 px, the hero of the start page is 360 px high or less (`site-rules.md`, section 8), else an error |
| B15 | At 390 px, each table fits its box or its box scrolls. A row that shows as a table row is 200 px high or less, and a cell is 80 px wide or more. A stack of cards passes |
| B16 | Each search term of a page (`search_terms`) and each search word of `task-test.md` finds a page with the Pagefind index of the site. No hit is an error. The answer page out of the first 5 results is a warning |
| B17 | Each question of `task-test.md`, typed as a whole sentence in the search box, shows its answer page in the first 3 results, else an error. Each synonym of `src/search.json` (a banned word of `style.md`) gives the same first page as its term. Each synonym of the Synonyms table of `task-test.md` shows the first page of its word in the first 3 results. One line counts the questions that pass |
| B18 | At 390, 820, and 1440 px, each screen image in `main` (`.ds-figure--screen img`, `img[data-zoom]`) shows whole. An ancestor that cuts it (overflow hidden or clip, `clip-path`, `contain: paint`) is an error. Another element over a point of a 5 by 5 grid inside it, or a part outside the viewport, is an error too |
| B19 | In light and dark, no element in the templates has a border-radius and a border of more than 1 px on one side only. B19 reads the computed style. A35 checks the CSS text |
| B20 | At 820, 1152, 1440, and 1920 px, B20 compares the main column of each page with the column of a page with the page navigation. The left edge and the width must be the same, within 1 px. B20 checks each page in light and the templates in dark. It compares the pages with a sidebar and the pages without a sidebar apart. It skips the API reference page |
| B21 | A page with 3 or more sections (h2) shows its page navigation ("Op deze pagina") at the top at 390, 820, and 1440 px. It is on the screen, not hidden, and not under another element. A page with these sections and no page navigation fails too. A start page or an overview page lists topics, not sections: B21 skips it. On the templates, Tab from the top reaches it |

## Fixes

Fix the cause in the site, then run the script again.

| Finding | Fix |
|---|---|
| A4, A12 on the 404 page | Use the `404.mdx` of the scaffold: it has a description and a link to the start page |
| A5 | Give the image `alt` (empty for a decorative image), `width`, and `height`. Remove `loading="lazy"` from the first image |
| A9, A10, A11, A24 on a page | The page text belongs to `doc-manual`. List the finding for it, with the page and the line |
| A13 | `public/robots.txt` of the scaffold. Starlight writes the sitemap when `site` in `astro.config.mjs` has the URL (`scaffold.py --site-url`) |
| A18, A19 | The front matter of the page needs `type`, and `last_validated` when the status is ready. `Head.astro` writes the meta tags |
| A26 | Add the missing key to `src/content/i18n/nl.json`. `check-i18n.mjs` tells if Starlight knows the key |
| A27 | Remove the request to the other host. Fonts come from the pinned `@fontsource-variable` packages |
| A28 | Set the accent, the font, and the radius in `tokens.css` with `scaffold.py --accent`, or from `DESIGN.md` |
| B1, B4 | Change the token in `tokens.css`, not one component. Then check each ratio of `site-rules.md` section 3 |
| B7 | Add the query and its page to `search` in `sitecheck.json`, and check the Dutch Pagefind keys |
| A10 on a comment, A30 | The page text belongs to `doc-manual`. A comment of a `.md` page leaves the HTML through `src/docs-html.mjs`: check that the build ran it |
| A29 | Run `scaffold.py --meta --force` again, so that `astro.config.mjs` gets the sidebar of `plan.md` |
| A31 | `src/route-data.ts` of the scaffold gives the start page one title |
| B6 | Use the start page and the 404 page of the scaffold: they are doc pages with the menu, not splash pages |
| B15 | `src/docs-html.mjs` and `content.css` of the scaffold make the box and the cards. A table in raw HTML needs the same box |
| B16 | Add the word to `search_terms` of the answer page. That belongs to `doc-manual`: list it with the page |
| B19 | Give the box a full 1 px border, or make the marker straight with `border-radius: 0` (A35) |
| B20 | Use the column rules of `theme.css` of the scaffold ("TOC rail"). From 1152 px, the main pane of each page keeps the place of the rail, also without a rail. A site fix in `site.css` that centres or moves the column must apply to each page type. Check it on the compare sheets of B13 |
| B21 | Remove each rule that hides the page navigation until a scroll, or under a width. `theme.css` of the scaffold shows it from the top at each width |
| B18 | Remove the clip or the overlay in `src/styles/`: the zoom sign stands under the image, and a plate is as wide as its screen. An image wider than the column needs `max-width: 100%` |
| B17 | Add the words of the question to `search_terms` of the answer page (`doc-manual`). The search terms and the h1 weigh more than the body text (`data-pagefind-weight`). A word of the reader that the set does not use goes into the column banned of the Terms table of `style.md`. Then run `scaffold.py --meta-only` |
| A32 | Make the crop again with `crops.py`: the whole element with a margin of 12 px, at device scale 2. The image belongs to `doc-manual` |
| A16, A17 | A16: resize the image to 1200 px wide, compress it with `pngquant`, or save it as WebP. A16 and A5 accept WebP, and `build_site.py` reads its size. A large illustration belongs to `doc-manual`. A17: remove the script, or load it only on the page that needs it |
| B2 at 1440 px, B14 hero | Give the image of the hero `max-width: 100%`, `height: auto`, and a `max-height` (`site_theme.py` of the static profile). Keep the lead to one or two lines |
| B3 | Ask `doc-manual` for the `-narrow` and `-wide` pair of `diagram.py`. One wide SVG without the pair goes into a scroll box (static profile). Then its text needs 14 px or more at its natural width |
| A33 | Build without `DOCS_SHOW_DRAFTS`, or finish the page with `doc-manual` (G-release) |
| A34 | Run `scaffold.py --meta-only`, so that `src/nav.json` has the sections and their overview routes |
| A35 | Give the box a full 1 px border in a tint of the role colour, with an icon and a bold label (GitHub Primer). A straight marker gets `border-radius: 0` (GOV.UK inset text) |
| A30 in the head, `robots.txt`, or the sitemap | Give `scaffold.py --site-url` the real URL, then run `scaffold.py --meta-only`. Without a URL, `site_url` stays `open` in `style.md`, and the release waits |
| A10 on a placeholder of a missing screen | The image belongs to `doc-manual`: list the page and the text of the comment |
