# Design system of the docs site

This file belongs to [the concept](concept.md). It is the source of `references/site-rules.md` and `references/site-checks.md` of `doc-site`. Beauty is a requirement: the site must look like a designed product, not like a default theme with a new colour. The values below are the defaults. A brand changes the colour values and the font through `ux-design:brand-rules` or `style.md`. It does not change the roles, the scales, or the components.

## 1. Visual target

Research B measured these 4 sites on 2026-12-20 (B §4.1). Their values set the defaults.

| Site | Why | Values that the design uses |
|---|---|---|
| Site A (a developer docs site built on Starlight) | A calm developer site on the same generator | Inter, 16/28 px body, 648 px text box, 84 characters per line, sidebar 300 px |
| Site B (a product docs site) | Strong identity with few means | Inter, 15/24 px, UI crops instead of full screenshots, TOC rail 250 px |
| Site C (a government design system) | The model for a manual journey | 19/25 px body, one column, numbered steps on a line |
| Site D (a Dutch public design system handbook) | Dutch public text for all readers | 19.2/28.8 px body, 76 characters per line |

## 2. Fonts

- **Decision:** Inter Variable for text and JetBrains Mono Variable for code, in both profiles. Both are OFL-1.1, from `@fontsource-variable/inter` and `@fontsource-variable/jetbrains-mono`. Four of the measured sites use Inter, and it has clear forms at 15-19 px.
- **Self-hosted.** The scaffold copies the `woff2` files into the build. No font comes from a font service, because such a request sends the IP address of each reader to another party (check A27).
- **Fallback.** A local fallback face with `size-adjust` and the ascent and descent overrides, so that the swap does not move the text. Package P6 computes the values from the font metrics, and B12 checks CLS.
- **Option.** For a manual for readers with low vision, `style.md` can select Atkinson Hyperlegible Next (OFL-1.1). The scales stay the same.

## 3. Colour roles

Each role is a semantic token in `tokens.css` and in the DTCG file `tokens.json`. The concept lead computed the ratios with the WCAG formula. B4 checks them again in the browser.

**Brand-tinted neutrals.** The neutrals take the hue of the accent, so that each site has its own grey. The formula is OKLCH: the hue `H` of the accent, and a fixed lightness `L` and chroma `C` for each role (next table). For the default accent #1F4FD1, the hue is 264 degrees.

The concept lead computed the palette for each hue from 0 to 345 degrees, in steps of 15 degrees. The lowest ratios over all hues are these:

- text on `bg`: 16.9 (light) and 15.6 (dark)
- muted on `surface`: 6.5 and 8.1
- `border-strong` on `bg`: 3.8 and 4.0

So each brand hue keeps the contrast rules.

| Role | Light: L, C | Dark: L, C | Default light | Default dark | Use and contrast (default) |
|---|---|---|---|---|---|
| `bg` | 0.995, 0.003 | 0.175, 0.014 | #FCFDFF | #0D1017 | Page background |
| `surface` | 0.975, 0.010 | 0.215, 0.016 | #F3F7FE | #161921 | Sidebar, code, table header, cards |
| `sunken` | 0.950, 0.014 | 0.250, 0.018 | #EAEFF8 | #1D222A | Inline code, the hover of a nav item |
| `border` | 0.890, 0.018 | 0.340, 0.022 | #D5DBE7 | #323844 | Lines between parts only (no meaning, 1.37 and 1.62) |
| `border-strong` | 0.600, 0.025 | 0.560, 0.025 | #798090 | #6D7584 | Borders of controls: 3.89 and 4.10 on `bg` |
| `text` | 0.220, 0.025 | 0.935, 0.010 | #151A26 | #E6EAF0 | Body text: 17.1 and 15.8 on `bg`, 16.2 and 14.6 on `surface` |
| `muted` | 0.460, 0.030 | 0.760, 0.022 | #505869 | #AAB1C0 | Meta text, captions: 7.0 and 8.8 on `bg` |

| Role | Light | Dark | Use and contrast |
|---|---|---|---|
| `accent` | #1F4FD1 | #82A8FF | Links, active item, focus ring, primary button: 6.7 and 8.2 on `bg` |
| `accent-soft` | #EAF0FF | #1B2640 | Background of the active nav item: accent text on it 5.9 and 6.4 |
| `on-accent` | #FFFFFF | #0D1017 | Text on the primary button: 6.8 and 8.2 |
| `note` | #1F4FD1 on #EEF3FF | #9DBBFF on #16213A | Callout: 6.1 and 8.4 |
| `tip` | #13703A on #EAF7EF | #74D39C on #122A1D | Callout: 5.6 and 8.4 |
| `caution` | #8A5A00 on #FFF6E0 | #F0C35A on #2D2310 | Callout: 5.5 and 9.3 |
| `danger` | #B42318 on #FEF0EE | #FF9C92 on #33171A | Callout: 5.9 and 8.2 |

A brand accent replaces #1F4FD1. Step 4 of `doc-site` then derives the dark accent, `accent-soft`, and the neutrals, and checks each ratio of this table. An accent under 4.5:1 on `bg` gets a darker lightness until it passes.

Rules: one accent colour. A status colour appears only in a callout or a badge, always with an icon and a word. Each link in running text has an underline. Body text on any surface has 7:1 or more.

**Code theme from the tokens.** The site has its own syntax theme, not a stock theme. All ratios are on `surface`:

| Token kind | Light | Dark | Contrast |
|---|---|---|---|
| Keyword | `accent` #1F4FD1 | #82A8FF | 6.3 and 7.5 |
| String | `tip` #13703A | #74D39C | 5.7 and 9.7 |
| Number, constant | `caution` #8A5A00 | #F0C35A | 5.5 and 10.6 |
| Function | OKLCH(0.47, 0.16, H + 60) #84328C | OKLCH(0.80, 0.11, H + 60) #E1A5E6 | 6.9 and 9.0 |
| Comment | `muted` #505869 | #AAB1C0 | 6.7 and 8.2 |
| Other text | `text` #151A26 | #E6EAF0 | 16.2 and 14.6 |

## 4. Type, spacing, and shape

| Role | Manual (px) | Developer (px) | Weight | Line height |
|---|---|---|---|---|
| Body | 18 | 16 | 400 | 1.7 |
| Lead under the h1 | 20 | 18 | 400 | 1.6 |
| h1 | 36 (30 on mobile) | 32 (28 on mobile) | 700 | 1.2 |
| h2 | 26 | 25 | 650 | 1.3 |
| h3 | 21 | 20 | 600 | 1.35 |
| Small (captions, meta) | 15 | 14 | 400 | 1.5 |
| Code | 15 | 14.5 | 400 | 1.6 |

Each size is a set value, not a ratio. Letter spacing: -0.01em on h1 and h2, 0 on body text.

- **Spacing.** A 4 px scale: 4, 8, 12, 16, 24, 32, 48, 64. Paragraph gap 16 px (manual 20). 48 px before an h2, 32 px before an h3, 12 px between a heading and its text.
- **Radius.** 6 px for controls and nav items, 8 px for code blocks and callouts, 12 px for cards.
- **Borders.** 1 px `border`. No border around the text column.
- **Shadow.** None at rest. A card on hover in light mode: `0 1px 2px rgb(16 24 40 / 6%), 0 4px 12px rgb(16 24 40 / 8%)`. In dark mode, no shadow: the border changes to `accent`.
- **Focus.** A 2 px `accent` ring with a 2 px offset on each control.
- **Motion.** Transitions of 150 ms on colour and shadow only, and none with `prefers-reduced-motion`.

## 5. Layout

The breakpoints are the breakpoints of Starlight: 50rem (800 px) for the sidebar and 72rem (1152 px) for the TOC rail. An earlier version of this file had 1024 px and 1280 px. Package P6 kept the Starlight values, and package P7 changed this table to match them (2026-12-21). Other values need copies of Starlight components, and such a copy breaks at a Starlight upgrade.

| Width | Layout |
|---|---|
| 1152 px and more | Sidebar 280 px, text column (manual 680 px, developer 720 px), TOC rail 240 px, gaps 48 px, total 1440 px or less, centred |
| 800-1151 px | Sidebar and text. The TOC is a disclosure above the text, with the Starlight UI string of the page language ("Op deze pagina", "On this page") |
| below 800 px | One column. The sidebar is a drawer behind "Menu". The header is one row |
| 390 px and less | Side padding 16 px. Tables and code scroll in their own box |

The screenshot at 820 px shows the sidebar and the TOC disclosure, not the TOC rail.
## 6. Components

The scaffold gives these components and no others. A page uses only these.

| Component | Spec |
|---|---|
| Header | 60 px high, `bg` with a bottom border. Site name in 17 px semibold, a search box with the hint "Ctrl K", the theme switch, the language switch |
| Sidebar | `surface` background. Group labels 13 px semibold `muted`, sentence case. Items of 15 px (manual 16) with a padding of 6 by 12 px and radius 6 |
| Active nav item | `accent-soft` background, `accent` text, weight 600, and a 3 px bar on the left, so that colour is not the only sign |
| Title block | h1, a lead of one sentence, a meta row (check date, edit link, copy as Markdown for developer docs) in 14 px `muted` |
| Callout | 4 kinds only: note, tip, caution, danger. A 4 px left border in the status colour and the tint background. An icon of 18 px and the label word in semibold. Padding 16 px and radius 8. One per screen at most |
| Steps | Numbers of 28 px in a circle of `accent-soft`, a 2 px line between steps, the result line in `muted` under the step |
| Code block | `surface` background, radius 8, a title bar with the file name or the language, a copy button. The theme of section 3, not a stock theme. Each syntax colour has 4.5:1 or more on the code background (B4). The copy button copies no prompt sign |
| Table | Header row on `surface`, 15 px (developer 14), a 1 px line under each row, no zebra rows, no cell borders. A scroll box with a fade at the edge on small screens |
| Card | Radius 12, a 1 px border, and a padding of 20 px. At least 240 px wide in a grid. A Lucide icon of 24 px in `accent` (`@lucide/astro` 1.94.0, ISC, stroke 1.75), a title of 18 px semibold, one line in `muted`. The whole card is one link. On hover: the border becomes `accent` |
| Figure | The image or diagram, a caption in 15 px `muted`, an optional long description in a `details` element |
| Breadcrumb | 14 px `muted`, a `/` separator in `border-strong`, the last item in `text` and not a link. One line, cut with an ellipsis on mobile |
| TOC rail | 240 px. Heading "On this page" from the UI strings, 13 px semibold `muted`. Items 14 px `muted`, the current item `accent` with a 2 px left bar |
| Previous and next | Two cards of the card spec, side by side at 820 px and more, one column below. The label (Vorige, Volgende) in 13 px `muted`, the title in 16 px semibold |
| Footer | `surface`, 14 px `muted`: owner, check date, version, the link "Klopt er iets niet?" or "Report an error" |
| Search dialog | A box of 640 px or less, radius 12, `bg`, a 1 px `border`. Results with the title in 15 px semibold and a snippet with the hit in `accent-soft`. Escape closes it, and the focus returns |
| Language switch | A select in the header with the language names in their own language (Nederlands, English). It opens the same page in the other language |
| 404 page | The site language, the h1 "Pagina niet gevonden" or "Page not found", the search box, and links to the start page and the top tasks |
| Tabs, details, badge, kbd, UI label | Starlight components with the tokens. A badge only for "Optioneel" or "Optional", "Beta", a version, "Concept" or "Draft" |

## 7. Diagrams

These rules hold in each phase. In phase 1 the agent writes the SVG from the template in `image-rules.md`. From phase 3, `diagram.py` makes it from a spec. Mermaid is not used, because it needs a plugin, and its default output does not follow these rules (grill G40).

- SVG for the text column: natural width 720 px or less, text 14 px or more in Inter.
- Lines 1.5 px in `muted`. Boxes with radius 8 and a `surface` fill. One element in `accent`: the element that the text is about.
- A status colour only with its word. A legend below the drawing for each sign.
- The colours come from CSS variables, so the diagram works in both themes.
- A flow has a vertical variant for screens under 600 px. A board has a list alternative.

## 8. Start page and landing page

**Manual start page (one per audience).**

- First screen at 390 px: the h1 (the product name and "handleiding"), one line about the product, and the heading "Waar begin je?" (with "u": "Waar begint u?").
- Below it: one card per audience or role (6 or fewer). Each card gives 3 top tasks as links. A product with one audience gets one card per top task.
- With 2 or more audiences, each card links to the start page of that audience. That page has the same form, with its own top tasks.
- After the cards: the search box in full width, then "Wat is er nieuw" with the last 3 entries.
- At most one picture: 320 px high or less, on the right of the title at 1024 px and more, hidden below 600 px.

**Developer landing page.**

- A short hero: the h1, one lead line, and two buttons: "Quickstart" (primary, `accent`) and "API reference" (secondary, border). The hero is 320 px high or less and has no picture.
- Four cards: Get started, Guides, API reference, SDKs.
- Then the last 3 changelog entries with their dates.

**Signature element of each profile.** Each profile has one element that makes the site its own. The visual review checks it.

- **Manual: the task path.** One motif in three places: a 2 px line in `accent-soft` with numbered circles of 28 px. It runs along the steps of a how-to page, along the process diagram, and on the start page. On the start page it shows the first 3 steps of "Aan de slag" under the lead line. The lead line is 24 px (20 on mobile), with the product name in `accent`.
- **Developer: the first call card.** In the hero, on the right at 1024 px and more, and under the buttons below that. A code card with two tabs (request, response). It shows the real first call of the quickstart, in the code theme of section 3 (colour roles). Its title bar has a tint of `accent-soft` and the HTTP method as a badge.

**Illustration rule.** A picture on a start page is flat, with 2 token colours and the neutrals. It has no text and no sign that carries meaning (lesson 1), and its alt text is empty. A task page has no decorative picture.

## 9. The Scalar page

The page maps the Scalar variables to the tokens:

| Scalar variable | Token |
|---|---|
| `--scalar-color-1`, `--scalar-color-2` | `text`, `muted` |
| `--scalar-background-1`, `--scalar-background-2` | `bg`, `surface` |
| `--scalar-color-accent` | `accent` |
| `--scalar-font`, `--scalar-font-code` | Inter, JetBrains Mono |
| `--scalar-radius` | 6 px |

A small script sets the Scalar dark mode class from `data-theme`. Package P8 checked the variable names against `@scalar/api-reference` 1.89.0 (lesson 12): each name of this table exists in its CSS. The checks axe (B1), contrast (B4), and keyboard (B5) run on this page in both themes.

## 10. Visual review

Step 7 of `doc-site`. A fresh reviewer gets only the screenshots and this file.

**Screenshot set.** The set has 5 templates at 390, 820, and 1440 px, light and dark. The templates: start page, how-to page, process or concept page, reference page with a table and code, 404 page. Phase 3 adds the Scalar page. That is 30 images, or 36 with the Scalar page.

**Rubric.** If the session has `ux-design:ui-craft`, the reviewer uses its mockup rubric (Hierarchy, Alignment, Rhythm, Density, Consistency, Content fit) and its set-level pass. Without that skill, the built-in rubric has the same 6 criteria with the same scores. Both add 3 docs criteria:

| Criterion | 3 | 2 | 1 |
|---|---|---|---|
| Reading comfort | Body size and line length match section 4, at each width | One template is too wide or too small | The text is hard to read at one width |
| Calm | One accent, one callout per screen, at most one picture | One screen has a second callout or a strong colour | The page is busy or decorated |
| Identity | 3 or more of 5 own choices. The choices: tinted neutrals with the accent, the font, the radius and cards, the code theme, the signature element | 1 or 2 own choices | No own choice: the site looks like a generic docs site (a stock Starlight, Docusaurus, or Material theme) |

For Identity, the reviewer also gets the default screenshots of Starlight, Docusaurus, and Material from research B (`shots/`) and compares with them. Each score has one reason. **Bar:** no criterion scores 1, and the average is 2.5 or more. The skill fixes each score under the bar, at most 2 loops. Then it asks G-design with the screenshots and the scores. The skill also checks the AI tells of `ui-craft` (`references/tells.md`) when the skill is there.

## Scaffold

```text
docs-site/
├── astro.config.mjs          locales (root nl, en), sidebar, redirects, links validator, TOC h2-h3, customCss
├── package.json              exact pins, scripts build, check, preview
├── sitecheck.json            excluded routes per check, the image and JS budgets
├── src/content.config.ts     docs schema with the front-matter fields
├── src/content/docs/         pages of the root language, en/ for English
├── src/content/i18n/nl.json  UI strings with the 5 Pagefind keys
├── src/components/           Head.astro (meta tags, draft badge), Search.astro (accessible name)
├── src/assets/               screenshots (source) and diagrams (SVG)
├── src/styles/               tokens.css (frozen at G-design), fonts.css, print.css
├── tokens.json               the DTCG copy of the tokens
├── public/                   favicon, robots.txt, social image
├── scripts/                  doccheck.py, pagecheck.py, pagecheck_rules.py, sitecheck.py, sitecheck_rules.py, sitebrowse.py
└── .github/workflows/        docs.yml (each pull request), docs-links.yml (lychee, weekly)
```

The developer profile adds `src/pages/reference/api.astro` (Scalar), `openapi/`, `sdks/<language>/`, `changelog.md`, `migrations/`, and the `starlight-llms-txt` plugin. The scripts folder also gets `mdxstrip.py`.

## 11. Site checks

From B §7.4, with the limits. `sitecheck.py` reads the built HTML with the standard library.

| ID | Check |
|---|---|
| A1, A2 | Exactly one h1. No skipped heading level |
| A3 | `<html lang>` has a value, and the value is the locale of the folder |
| A4 | `<title>` is unique and 60 characters or fewer. Meta description of 100-160 characters |
| A5 | Each `img` has `alt`, `width`, and `height`. The first image is not `loading=lazy` |
| A6 | Each inline `svg` has `role=img` and a title, or `aria-hidden` |
| A7, A8 | Each internal link and anchor resolves. Each page is in the sidebar or has a link to it |
| A9 | Outside `pre` and `code`: no local path or machine data (`/home/`, `/Users/`, `C:\`, `file://`, `localhost`, `.cache/tmp`). Inside `pre` and `code`: only a local path, a key pattern, or `file://`. Examples in the grill file |
| A10 | Outside `pre` and `code`: no placeholder or internal marker (`TODO`, `TBD`, `FIXME`, `lorem`, `TEST-FIX`, "komt hier zodra", `XXX`, `{{`). Code is not read. Examples in the grill file |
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

`sitebrowse.py` needs Playwright and axe-core. It gives exit code 3 when they are missing.

| ID | Check |
|---|---|
| B1 | axe-core with the tags wcag2a, wcag2aa, wcag21aa, wcag22aa: 0 serious or critical violations, in the light and the dark theme |
| B2 | At 320 px, no page scrolls sideways |
| B3 | Diagrams fit their column at 820 px and wider. SVG text is 14 px or more at 1440 px and 12 px or more at 390 px |
| B4 | Contrast of body text, muted text, links, navigation items, and callout text, in both themes |
| B5 | The skip link is the first Tab stop. Each focus is visible and not under the sticky header |
| B6 | At 390 px, the menu button opens and closes with Enter and Escape, `aria-expanded` changes, and the focus returns |
| B7 | Ctrl+K and `/` open the search. Each known query (with Dutch word forms) gives the expected page first, with result text in the page language |
| B8 | Navigation links, buttons, and tabs are 24 by 24 px or larger |
| B9 | The text spacing of WCAG 1.4.12 clips no text |
| B10 | Print: no navigation, no cut table, link targets shown |
| B11 | The theme choice stays across pages, with no flash of the wrong theme |
| B12 | Lighthouse (mobile) on the start page and one long page: LCP 2.5 s or less, CLS 0.1 or less |
| B13 | Screenshots at 390, 820, and 1440 px, light and dark, of each template, for the visual review |
| B14 | At 390 px, the start page shows its "Waar begin je?" choices in the first screen |

## 12. Changes after the demo (package Q2, release 2.4.0)

The demo of 2.3.0 scored about 5 of 10 in three reviews, and 3 of 10 for children. Package Q2 changes the site side. `site-rules.md` of `doc-site` has the full rules. These rules replace the older text of sections 6, 8, and 10 where they differ.

| Part | Rule now | Reason |
|---|---|---|
| Navigation | The sidebar and previous and next follow the rows of `plan.md`. A section with `reader: child` is a group of its own, and previous and next stay inside one reader | Demo defects 4, 10, 11: the sidebar was alphabetical, and a child page led to a parent page |
| Start page | From `index.md` of the set: lead, hero image, one card for each audience with 8 to 12 tasks together, all topics, help line. A doc page with the menu, not a splash page | Demo defect 5 and reviews A, B, C: sample text of another product, no menu on the start page |
| Facts | Version, owner, and the error link only with a real value. No draft badge. The check date only on a page with `status: ready` | Demo defect 6 and lesson 14 |
| Design profiles | `calm` (default) and `warm` for apps for families and consumers: cream surfaces, a second accent for the second audience, larger radii, an illustration. Both have the header line and the h2 mark as signature | Reviews A and C: "a stock Starlight theme with a purple colour" |
| Child pages | 20 px body text and larger step circles | Review B: children scored 3 of 10 |
| Mobile | A table of 3 or more columns is a stack of cards under 600 px. The breadcrumb stops at the group and wraps. The bar "Op deze pagina" only with 3 or more sections | Reviews A, B, C: cut tables and "St..." |
| Images | `Figure` shows the light or dark file of `diagram.py` for the site theme, and the wide file from 1152 px. A screen gets a frame and a zoom dialog. The first image loads eager | P9 open points 1 and 2, demo defect 7 |
| HTML rewrite | Astro 7 renders Markdown with Sätteri, which runs no rehype plugin. `src/docs-html.mjs` rewrites the built HTML: no HTML comment, table boxes, screen figures | Review A: TODO comments in the HTML |
| Checks | A10 also reads HTML comments and `OPEN-n`. A29 sidebar order, A30 example domains, A31 repeated title. B6 on each template, B15 tables at 390 px, B16 search terms and task questions | Reviews A and B: "0 errors" did not mean that the site worked |
| Visual review | G-design opens only at the bar. Up to 3 design rounds can change the site CSS. A fresh agent does 3 tasks for each audience at 390 px before G-design | Review A finding 10, review C finding 10 |
