# Site rules: the design system of the docs site

Read this file in step 1 of each mode. It gives the design system of the scaffold and the rubric of the visual review. Beauty is a requirement: the site must look like a designed product, not like a default theme with a new colour. The values are the defaults. A brand changes the colour values and the font (step 4). It does not change the roles, the scales, or the components.

## Contents

- 1 Visual target
- 2 Fonts
- 3 Colour roles
- 4 Type, spacing, shape
- 5 Layout
- 6 Components
- 6a Design profiles: calm and warm
- 7 Diagrams
- 8 Start page and landing page
- 9 Visual review
- 10 Scaffold

## 1. Visual target

These 4 kinds of site set the defaults.

| Site | Why | Values that the design uses |
|---|---|---|
| Site A: a developer site on Starlight | A calm developer site on the same generator | Inter, 16/28 px body, 648 px text box, 84 characters per line, sidebar 300 px |
| Site B: a product docs site | Strong identity with few means | Inter, 15/24 px, UI crops instead of full screenshots, TOC rail 250 px |
| Site C: a public service guide | The model for a manual journey | 19/25 px body, one column, numbered steps on a line |
| Site D: a Dutch public design handbook | Dutch public text for all readers | 19.2/28.8 px body, 76 characters per line |

## 2. Fonts

- **Decision:** Inter Variable for text and JetBrains Mono Variable for code, in both profiles. Both are OFL-1.1, from `@fontsource-variable/inter` and `@fontsource-variable/jetbrains-mono`. Four of the measured sites use Inter, and it has clear forms at 15-19 px.
- **Self-hosted.** The scaffold copies the `woff2` files into the build. No font comes from a font service, because such a request sends the IP address of each reader to another party (check A27).
- **Fallback.** A local fallback face with `size-adjust` and the ascent and descent overrides, so that the swap does not move the text. `fonts.css` of the scaffold has the values, and B12 checks CLS.
- **Option.** For a manual for readers with low vision, `style.md` can select Atkinson Hyperlegible Next (OFL-1.1) with `--font atkinson`. The scales stay the same.
- **Warm type pair.** `--design warm` sets a type pair of its own. Fraunces Variable (OFL-1.1, `@fontsource-variable/fraunces`) is the heading font. It shows the headings, the site name, the card titles, and the step numbers. The text font is Atkinson Hyperlegible Next Variable. In this font a capital I and a small l look different, for a child and for a reader with low vision.
- **Heading token.** The site loads the file `soft.css` of Fraunces (the weight axis and the SOFT axis) and sets the SOFT axis to its maximum. The token `--ds-font-display` holds the heading font. In the calm design it is the text font.
- **Pins.** `assets/versions.json` has the SHA-256 of each `woff2` file of each font package. `scaffold.py --verify-fonts` checks only the packages of the `package.json` of the site. The fallback faces of `fonts.css` have the metric overrides of each font: Atkinson against Liberation Sans, Fraunces (weight 600, SOFT 100) against Liberation Serif Bold.

## 3. Colour roles

Each role is a semantic token in `tokens.css` and in the DTCG file `tokens.json`. The ratios use the WCAG formula. B4 checks them again in the browser.

**Cool neutrals.** The neutrals are near grey and slightly cool, as the cool grey scales of common design systems. The formula is OKLCH with one fixed hue of 268 degrees and a fixed lightness `L` and chroma `C` for each role (next table). The neutrals do not take the hue of the accent: in run 2, an orange brand could tint the page brown. In dark, each raised part is a step of 0.03 to 0.04 in lightness above the part under it (R3-07).

**Near grey (NEUTRAL).** `bg`, `surface`, `sunken`, and `border` have an OKLCH chroma of 0.011 or less, in light and in dark, for each design. Each neutral role has a chroma of 0.02 or less, and `bg` 0.005 or less. A role with a chroma above 0.005 has a hue from 240 to 290. The report ends with the line "warmest neutral hue" (R3-06, R3-09). The light page is almost white, and the dark page is almost black, never brown or olive. The reason: the cream surfaces of the old warm design (chroma 0.02 at hue 75, dark `bg` #16120D) read as "brownish grey" to the owner.

Design systems advise care with saturated greys for an app background, most of all in dark mode. A large design system uses #FFFFFF and #F4F4F4 in light, and #161616 and #262626 in dark. `sitetokens.py` stops with exit 1 when a role has more chroma.

**Each pair, each theme.** `python3 scripts/sitetokens.py --accent <hex> --design <design> --format report` prints each pair of the ratio list with its ratio and `pass` or `FAIL`, for light and dark. Put this output in the report of the site. The list has text, muted, accent, and `border-strong` on the page surfaces. It also has text on `accent-soft` and `note-bg`, each callout, each section colour, and the hero.

For each hue from 0 to 345 degrees, in steps of 15 degrees, in both designs, the lowest ratios are these:

- text on `bg`: 16.9 (light) and 15.6 (dark)
- muted on `surface`: 6.0 and 8.1
- muted on `sunken`: 5.6 and 7.5
- `border-strong` on `bg`: 3.8 and 4.3
- `border` on `bg`: 1.55 and 1.79 (the list asks 1.5)
- `surface` on `bg`: 1.09 and 1.09 (the list asks 1.08)

**Visible layers.** A card, the hero, and the sidebar differ from the page by a surface step of 1.08:1 or more. A line between parts has 1.5:1 or more on `bg`. The reason: with a step of 1.05 and a line of 1.35:1, the light theme of run 1 looked flat, "white on white" (review C). A design system uses a border of 1.43:1 and Starlight a gray of 1.76:1 (research-run2.md).

So each brand hue keeps the contrast rules.

| Role | Light: L, C | Dark: L, C | Default light | Default dark | Use and contrast (default) |
|---|---|---|---|---|---|
| `bg` | 0.992, 0.0015 | 0.183, 0.004 | #FCFCFD | #111214 | Page background |
| `surface` | 0.962, 0.004 | 0.222, 0.005 | #F1F2F5 | #1A1B1D | Sidebar, code, table header, cards: 1.09 on `bg` |
| `sunken` | 0.940, 0.005 | 0.255, 0.006 | #EAEBEF | #212326 | Inline code, the hover of a nav item |
| `border` | 0.852, 0.007 | 0.370, 0.008 | #CCCED3 | #3E4044 | Lines between parts only (no meaning): 1.54 and 1.80 on `bg` |
| `border-strong` | 0.600, 0.013 | 0.585, 0.013 | #7D8088 | #787C84 | Borders of controls: 3.85 and 4.48 on `bg` |
| `text` | 0.225, 0.012 | 0.944, 0.004 | #191C22 | #EBECEF | Body text: 16.6 and 15.9 on `bg`, 15.3 on `surface` (light) |
| `muted` | 0.475, 0.016 | 0.775, 0.011 | #585C66 | #B3B6BD | Meta text, captions: 6.5 and 9.2 on `bg` |

| Role | Light | Dark | Use and contrast |
|---|---|---|---|
| `accent` | #1F4FD1 | #82A8FF | Links, active item, focus ring, primary button: 6.7 and 8.2 on `bg` |
| `accent-soft` | #EAF0FF | #1B2640 | Background of the active nav item: accent text on it 5.9 and 6.4 |
| `on-accent` | #FFFFFF | #0D1017 | Text on the primary button: 6.8 and 8.2 |
| `note` | #1F4FD1 on #EEF3FF | #9DBBFF on #16213A | Callout: 6.1 and 8.4 |
| `tip` | #13703A on #EAF7EF | #74D39C on #122A1D | Callout: 5.6 and 8.4 |
| `caution` | #8A5A00 on #FFF6E0 | #F0C35A on #2D2310 | Callout: 5.5 and 9.3 |
| `danger` | #B42318 on #FEF0EE | #FF9C92 on #33171A | Callout: 5.9 and 8.2 |

A brand accent replaces #1F4FD1. `scaffold.py --accent` then derives the dark accent, `accent-soft`, and the neutrals, and checks each ratio of this table. An accent under 4.5:1 on `bg` gets a darker lightness until it passes.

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
| Body | 18 | 16 | 400 | 1.6 |
| Lead under the h1 | 20 | 18 | 400 | 1.6 |
| Start page title (display) | 44 | 40 | 700 | 1.2 |
| h1 | 37 (31 on mobile) | 33 (28 on mobile) | 700 | 1.2 |
| h2 | 26 | 23 | 600 | 1.2 |
| h3 | 22 | 19 | 600 | 1.2 |
| Small (captions, meta) | 15 | 14 | 400 | 1.4 |
| Code | 15 | 14 | 400 | 1.6 |

The sizes follow one scale with the ratio 1.2 from the body size (a fluid type scale uses 1.2 to 1.25, R3-03). Running text keeps the measure of `layout.md`: 32 times the body size (576 px manual, 512 px developer). So a line has about 66 characters and 75 at most. The site uses 3 weights only: 400, 600, and 700. Letter spacing: -0.01em on h1 and h2, 0 on body text.

- **Spacing.** A 4 px scale: the token `--ds-space-N` is N x 4 px (4, 8, 12, 16, 20, 24, 32, 40, 48, 64). A margin or a padding of the stylesheets takes a token, not a loose value. So does a gap (R3-04). Paragraph gap 16 px (manual 20). 48 px before an h2, 32 px before an h3, 12 px between a heading and its text.
- **Radius.** 6 px for controls and nav items, 8 px for code blocks and callouts, 12 px for cards.
- **Borders.** 1 px `border`. No border around the text column.
- **Shadow.** None at rest. A card on hover in light mode: `0 1px 2px rgb(16 24 40 / 6%), 0 4px 12px rgb(16 24 40 / 8%)`. In dark mode, no shadow: the border changes to `accent`.
- **Focus.** A 2 px `accent` ring with a 2 px offset on each control.
- **Motion.** Transitions of 150 ms on colour and shadow only, and none with `prefers-reduced-motion`.

## 5. Layout

`references/layout.md` has the layout system: four rules, the tokens, the breakpoints and the content that sets them, and the width of each block. `layout.css` of the scaffold applies it, and `site_theme.py` for the static profile. In short:

- The content starts one gutter after the sidebar, on each page type. It never moves to the middle.
- The content area grows to the TOC column, else to the right page padding, up to `--ds-content-max` (960 px).
- Running text keeps the measure (about 66 characters). Tables, screen images, diagrams, code, and card grids can use the whole content area. They start at the text edge and grow to the right.
- Breakpoints come from the content: the sidebar from 800 px, the TOC column from 1152 px. Card grids drop a column under `--ds-card-min`, and a table becomes a stack under 36rem of content area.

| Width | Layout |
|---|---|
| 1152 px and more | Sidebar 280 px, the content area, the TOC column of 240 px. The content area is 564 px at 1152 px and 960 px at most. A page without the TOC column has a wider content area, with the same left edge |
| 800-1151 px | Sidebar and the content area. The TOC is a disclosure bar under the header, with the Starlight UI string of the page language ("Op deze pagina", "On this page"). It shows from the top of the page and is in the Tab order (B21) |
| below 800 px | One column. The sidebar is a drawer behind "Menu". The header is one row |
| 390 px and less | Side padding 16 to 18 px (the gutter). Code scrolls in its own box. A table of 3 or more columns is a stack of cards under 36rem of content area. A table of 2 columns scrolls in a labelled box |

**A step with a screen image.** The image stands under the text of its step, at each width, inside the text column. It shows at its CSS width: half the pixels of a `-2x` file, with the density descriptor `2x` in `srcset`, so it is sharp. It is 416 px high or less (352 px on a page for a child), and never wider than the column.

So a crop of 420 CSS px or more shows at 420 px or more at 1440 px. `src/docs-html.mjs` writes the shown size in `width` and `height`, and the CSS keeps `height: auto` without `width: auto`. So a lazy image keeps its space before it loads, and the page does not shift (B12).

The zoom button shows all of it. A short step has no empty band beside it, and the page has one right edge. An image on the line under a step (in the list item) and an image after a blank line give the same figure.
## 6. Components

The scaffold gives these components and no others. A page uses only these.

| Component | Spec |
|---|---|
| Header | 60 px high, `bg` with a bottom border. Site name in 17 px semibold, a search box with the hint "Ctrl K", the theme switch, the language switch. The chrome budget: one bar of 80 px or less (B24), and no second bar that stays at the top (B25). No announcement strip, sign-up button, or product badge. No fixed box over the text (B26), and at most 8 Tab stops before the content (B5). Under 400 px, the site name is one step smaller and can take two lines: it is never cut |
| Sidebar | `surface` background. Group labels 15 px semibold `text`, sentence case. Items of 15 px (manual 16) with radius 6 and a padding of 6 by 12 px. A section of `plan.md` with 2 or more pages is a group. A section of one page is a direct link with the page title, in plan order, except a section for a child (A29). With more than 12 pages, only the group of the current page is open |
| Active nav item | `accent-soft` background, `accent` text, and weight 600, so that colour is not the only sign. No coloured edge: no bar on the side and no inset `box-shadow` line. On a rounded item, both bend into a curved shape (A35, B19). Square corners are no fix. A page of a track shows its step number in `muted` in front of its link |
| Title block | h1, a lead of one sentence, a meta row in 14 px `muted`. The meta row shows only real values: the check date only on a page with `status: ready`, and the edit link and "copy as Markdown" for developer docs. A preview build (`DOCS_SHOW_DRAFTS=1`) shows one slim phase line on each page: a tag "Concept" and 8 words, one line at 390 px. A 1 px rule, no panel, no badge. A release build shows no line. `sitecheck.py --release` stops a release build with a draft page or the bar (A33) |
| Step label | A page of a track shows "Stap 2 van 3" ("Step 2 of 3") above the h1, in 14 px semibold `muted`. The numbers come from the column `track` of `plan.md` (A41). The next link of the page goes to the next page of the track |
| Heading link | Each h2 and h3 of the page text has a link to itself after it, with a name for a screen reader (A45). The sign shows on hover and on focus |
| Old-version banner | An old build shows one banner above the title on each page: the version and a link to the newest version. A 1 px `border-strong` box in 14 px text, not fixed (A42, B26) |
| Callout | 4 kinds only: note, tip, caution, danger. A full 1 px border in a tint of the status colour and the tint background, no thick bar on one side (A35). An icon of 18 px and the label word in semibold. Padding 16 px and radius 8. One per screen at most |
| Steps | Numbers of 28 px in a circle of `accent-soft`, a 2 px line between steps, the result line in `muted` under the step |
| Code block | `surface` background, radius 8, a title bar with the file name or the language, a copy button. The theme of section 3, not a stock theme. Each syntax colour has 4.5:1 or more on the code background (B4). The copy button copies no prompt sign |
| Table | Header row on `surface`, 15 px (developer 14), a 1 px line under each row, no zebra rows, no cell borders. Each table is in a box with `role="region"`, a label from the header row, and a fade at the edge when it scrolls. Under 600 px, a table of 3 or more columns is a stack of cards (B15). Each row is a card, with the column name above each value |
| Card | Radius 12, a 1 px border, and a padding of 20 px. At least 240 px wide in a grid. A Lucide icon of 24 px in `accent` (`@lucide/astro` 1.94.0, ISC, stroke 1.75), a title of 18 px semibold, one line in `muted`. The whole card is one link. On hover: the border becomes `accent` |
| Figure | The image or diagram, a caption in 15 px `muted`, an optional long description in a `details` element. A diagram pair of `diagram.py` shows the file of the active site theme, and the wide file from 1152 px. In Markdown, an image `<name>-narrow-light.svg` gives the same pair. A screen image has the frame and the zoom of "Screen images" under this table |
| Breadcrumb | 14 px `muted`, a `/` separator in `border-strong`: the start page and the group. Each item is a link: the group links to the overview page of its section, in `accent`. The h1 names the page, so the trail stops at the group. It wraps and never cuts a word. A page on the top level of the sidebar shows only the start page. Then the h1 of each doc page starts at the same height |
| Overview page of a section | `/<section>/` for each sidebar group of 2 or more pages without a page at that route (`src/pages/[...overview].astro`). The h1 is the section name, and task pages get a numbered card in plan order, and problem pages a "?" under "Lukt iets niet?". A panel in that colour shows the illustration of the slot, if there is one. On the overview of a section for a child, each card has a face: the first screen image of the page, else the icon. Each card has the first sentence of the description of its page, and a group of 5 pages or more shows its count (A40). It is not in the search index |
| TOC rail | Only on a page with 3 h2 headings or more, at each width (`route-data.ts`). On such a page, the rail or the bar shows from the top of the page at each width, and Tab reaches it (B21). Never hide it until a scroll: run 3 did, and a keyboard user at the top of the page could not reach it. 240 px. Heading "On this page" from the UI strings, 13 px semibold `muted`. Items 14 px `muted`, the current item `accent` with a 2 px left bar |
| Previous and next | Two cards of the card spec, side by side at 820 px and more, one column below. The label (Vorige, Volgende) in 13 px `muted`, the title in 16 px semibold. They follow `plan.md` and stay inside the pages of one reader: a page for a child never leads to a page for a parent |
| Footer | 14 px `muted`: the version and the link "Klopt er iets niet?" or "Report an error", each only when the site has a real value. With 2 live versions or more, the footer has the version picker (`version_links` of `style.md`). It is a list of links to the build of each version, with the version of this build in bold. The owner is on the page "Over deze handleiding" |
| Search dialog | A box of 640 px or less, radius 12, `bg`, a 1 px `border`. Results with the title in 15 px semibold and a snippet with the hit in `accent-soft`. Above the snippet, the path of the page (its section) in 13 px `muted` (B7). Escape closes it, and the focus returns. Before the search, `src/pagefind-ui.mjs` drops the question words of `src/search.json` and replaces a banned word of the Terms table of `style.md` with its term. So a whole question finds its page (B17) |
| Language switch | A select in the header with the language names in their own language (Nederlands, English). It opens the same page in the other language |
| 404 page | The site language, the h1 "Pagina niet gevonden" or "Page not found", the search box, and links to the start page and the top tasks. The page shows no task without a page yet |
| Tabs, details, badge, kbd, UI label | Starlight components with the tokens. A badge only for "Optioneel" or "Optional", "Beta", or a version |
| Page for a child | `reader: child`: body text 20 px, step circles of 36 px in `accent` with `on-accent` numbers, a screen image under each step. Each target is 44 px or more: the cards, previous and next, the breadcrumb, and a link alone in its paragraph |

**Screen images.** A screen image gets a 1 px frame and a soft shadow in light mode. In dark mode it gets a 6 px ring in `sunken` and one filter, `--ds-shot-filter` of `content.css`, so a light screen does not glare. The design sets only the brightness: 90% in calm, 85% in warm (`--ds-shot-brightness`). No other stylesheet sets a filter on a screen. The zoom sign stands under the image, never over it (B18).

**Screen pairs and missing screens.** Two images in one paragraph, the second with `-dark` in its name, are a screen pair for the two themes. A file with `-2x` in its name (the crop helper `crops.py`) shows at half its pixel size, so it is sharp. A zoom button opens the full image in a dialog, and `pngcheck.py` (A32) stops a crop that is near-empty or cut.

**A missing screen.** A missing screen has the comment of `doc-contract.md` (`<!-- TODO: screen: <what the step shows> (OPEN-n) -->`). `src/docs-html.mjs` turns it into a hidden mark (`data-ds-todo`), so the reader sees only the text step. A visible "Schermbeeld volgt later" read as a promise that nobody keeps (reviews of runs 2 and 3). `sitecheck.py --release` stops a build with the mark (A10).

**Signature of both profiles.** A 3 px `accent` line on top of the header, an `accent` line above each h2 of the start page, and the section colours. On a doc page the h2 has no line, because 8 lines on one page read as decoration (review C of demo 2). With the task path and the brand-tinted neutrals, a site never looks like a stock theme.

## 6a. Design profiles: calm and warm

`scaffold.py --design` selects one profile. Both keep the roles, the scales, and the contrast rules of sections 3 and 4. `sitetokens.py` checks each ratio again, also of the extra roles.

| Aspect | calm (default) | warm (`--design warm`) |
|---|---|---|
| For | Work tools, developer docs, internal manuals | Apps for families and consumers, and sets with a page for a child |
| Neutrals | The hue of the accent, near grey | The same as calm: no cream and no brown surface (NEUTRAL) |
| `accent-2` | The accent | Coral, or teal for a warm brand: the icon of the second audience on the start page (4.5:1 or more on `bg`, `surface`, `accent-2-soft`) |
| `sun`, `sun-soft` | `border`, `surface` | `sun`: a soft yellow in an illustration only, never a surface or text. `sun-soft`: the hero tint, the accent hue at L 0.948 and C 0.030 (dark: 0.255 and 0.035), a visible step from the page. `muted` has 4.5:1 or more on it |
| Radius (control, block, card) | 6, 8, 12 px | 10, 14, 20 px |
| Type | Inter for the text and the headings | Fraunces (SOFT 100) for the headings, the site name, the card titles, and the step numbers. Atkinson Hyperlegible Next for the text (section 2) |
| Start hero | A tinted panel, the illustration "pages on a path" | One flat `sun-soft` panel, no gradient. In the dark theme a mix of `surface` and `accent-soft`, not `surface`: the hero never has the surface of the cards (TELL-12). The screen of the hero has no line at the bottom, a soft fade, and its caption under it |
| Audience cards | An icon tile and a 1 px border that turns `accent` on hover | Filled `surface` panels without a line, a round icon on `bg`, the title in the heading font. The icon of the second card is in `accent-2`. One column from 800 px to 1151 px, so a task is one line. The underline of a card link shows on hover and focus |
| All topics | Tiles with a border | An index: no tiles, a 1 px line above each entry, the icon on a round `accent-soft` tint. One column under 600 px and from 800 px to 1151 px |
| Summary box | A box with a 1 px border | A quiet panel: `surface` with a 1 px border on each side, no side bar (run 3) |
| Screen image of a step | A 1 px frame and a soft shadow, at its CSS width | A light `surface` plate: the screen at its CSS width plus the edge, the caption under it. Under 600 px the plate has an edge of 8 px, so the screen gets the width. The plate is as wide as the step text, with the screen in the centre (demo 3b). In the dark theme the screen has 85% brightness |
| Help line | A box with a 1 px border | A closing line under a 1 px rule, no panel, so the hero is the one warm surface |
| Sidebar | `surface`, the active item in `accent-soft` | `bg` with a 1 px line, so `surface` marks only the panels with content. The active item is an `accent-soft` sheet |
| Section colours `tone-1` to `tone-6` | Tone 1 is the accent, tone 2 the second accent. The other 4 take hues 40 degrees or more from both, at 75% of the warm chroma | The same, with the full chroma |

**Where the warm design lives.** The calm values are in the shared stylesheets. `scaffold.py --design warm` adds `src/styles/warm.css` to `customCss` after `sections.css`, and the font packages of section 2 to `package.json`. So a calm site never loads a warm rule or a warm font.

**One job for each surface.** Each surface of the warm design has one job. `sun-soft` marks the hero of the start page, and in the dark theme a mix of `surface` and `accent-soft` does. `surface` fills the panels that hold content: the cards and the plates. A 1 px line marks the index and the previous and next cards. So no two kinds of block look the same (TELL-12).

**Section colours.** `scaffold_plan.py` gives each section of `plan.md` a tone: tone 2 for a section for a child, else the next tone in plan order. The icon line of the topic tile and the overview page use it. The tile and the icon tile have one tint (`accent-soft`) for all sections, so that 9 tiles are no rainbow. Each card arrow is the Lucide `arrow-right`, and the previous and next cards read from the left at each width. Each tone has 4.5:1 or more on `bg`, `surface`, and its soft tint, and a word or an icon always comes with it.

## 7. Diagrams

`doc-manual` makes the diagrams of the pages. The site shows them with these rules. Mermaid is not used, because it needs a plugin, and its default output does not follow these rules.

- SVG for the text column: natural width 720 px or less, text drawn at 14 px in Inter. A diagram wider than the column shrinks to 86 % at most. Then its frame scrolls sideways (`overflow-x: auto` on the frame, `min-width` of 86 % of the natural width on the image). No text shows under 12 px.
- Lines 1.5 px in `muted`. Boxes with radius 8 and a `surface` fill. One element in `accent`: the element that the text is about.
- A status colour only with its word. A legend below the drawing for each sign.
- `diagram.py` of `doc-manual` writes hex colours from `tokens.json`, a light and a dark file, each wide (680 px) and narrow (340 px). A page shows them with the `Figure` component (`light`, `dark`, `wide`, `wideDark`), so the diagram follows the site theme, not the system theme.
- A flow has a vertical variant for screens under 600 px. A board has a list alternative.

## 8. Start page and landing page

**Manual start page.** `scaffold.py --meta` makes `index.mdx` from `index.md` of the set (`manual-pages.md` of `doc-manual`, "Start page"). No text of another product: each line comes from the set, or from the neutral texts of `assets/pages/start.json`.

- The hero has the h1 (`title` of `index.md`) and the lead (the summary line, with the product name in `accent`). It also has the one search box of the page and one picture, and it is 360 px high or less. The picture is the hero image of `index.md` or the illustration of the design profile, and it shows from 960 px. A product screen shows its top left part at 320 px wide, with a soft fade at the bottom, so its text stays readable. The caption of the hero image ("Voorbeeld" for a design) shows under it.
- A click or a tap on the search box opens the search dialog (B7).
- "Wat wil je doen?" ("Wat wilt u doen?", "What do you want to do?"): one card for each audience of `index.md`, each with its tasks in the words of the reader. Together 8 to 12 tasks: the scaffold gives a note outside this range.
- The main topics of `index.md`: an H2, the summary, and its link, in two columns from 800 px. Without main topics, "Alle onderwerpen" lists each section with its page count, its colour, and its icon. Then a reader who does not know the task word can browse.
- The help line of `index.md`, then "Wat is er nieuw" when the sample data has entries.
- The start page is a doc page with the sidebar and the menu button, not a splash page (B6). Its tab title is the site title once (A31).

**Developer landing page.**

- A short hero: the h1, one lead line, and two buttons: "Quickstart" (primary, `accent`) and "API reference" (secondary, border). The hero is 320 px high or less and has no picture.
- Four cards: Get started, Guides, API reference, SDKs.
- Then the last 3 changelog entries with their dates.

**Signature element of each profile.** Each profile has one element that makes the site its own. The visual review checks it.

- **Manual: the task path.** A 2 px line in `accent-soft` with numbered circles of 28 px. It runs along the steps of a how-to page and the tasks of a process page. On the start page it shows only with the steps of the sample data. The lead line is 22 px (19 on mobile), with the product name in `accent`.
- **Developer: the first call card.** In the hero, on the right at 1024 px and more, and under the buttons below that. A code card with two tabs (request, response). It shows the real first call of the quickstart, in the code theme of section 3 (colour roles). Its title bar has a tint of `accent-soft` and the HTTP method as a badge.

**Illustration slot.** A site can give each section its own picture: `src/illustrations/<key>.svg` (or `.png`, `.webp`), with the key of the section (`kinderen` for `/kinderen/`). The topic tile and the overview page show it. Without the file, the topic tile shows the icon of the section on its tint. The overview page then has no panel, because an empty panel is decoration.

**Illustration rule.** An illustration on a start page is flat, with the token colours and the neutrals. It has no text and no sign that carries meaning (lesson 1), and the component hides it from assistive technology. A task page has no decorative picture. A screen image of a step is not decoration: `doc-manual` adds it (`image-rules.md`).

**Languages.** A site with one language has one root locale and no language picker. With more languages:

- The source language is the root locale (no URL prefix). Each other language has its folder (`/en/`, `/de/`) and a label in its own language in the picker ("Deutsch", not "German"). `scaffold.py --lang nl,en,de` writes the locales, and `scaffold_langs.py` has the labels.
- Starlight sets `lang` on each page and adds the `hreflang` links to each translation and `x-default`. With `--site-url`, these links are absolute (Google Search Central). A23 checks the pairs.
- A page that is not translated yet shows the source page with the notice of the key `i18n.untranslatedContent`. In English: "This page is not translated yet. You read the page in its source language." The Dutch text is in `nl.json`.
- Pagefind makes a search index for each `lang`, so the search of a language finds only its own pages (A36).
- The menu and the breadcrumb of each language take the title of each translated page, and the column `section_<lang>` of `plan.md` for a group (`section_en`). A source label on a link to a translated page fails A37. In run 2, the English menu was half Dutch (reviews A and C).
- The start page of a second language comes from `docs/<set>/<lang>/index.md` when it exists: its texts, its links, and the alt text of the hero. Without it, the page keeps the source texts with links into the language folder.
- Each language has its own 404 page (`/en/404/`). The host shows the root 404 page for each missing address. So that page has one line in each other language, with `lang` (WCAG 3.1.2) and a link to the start page of the language.
- The search of each language has its own synonyms: the column `lang` of the Synonyms table of `task-test.md`, and `banned_<lang>` of the Terms table.
- Each language has its UI strings in `src/content/i18n/<lang>.json`. A language without its own file gets a copy of `en.json`, and the scaffold says to translate it.

## 9. Visual review

Step 7 of `doc-site`, and the Visual review mode. A fresh reviewer scores the screenshots. The reviewer did not build the site, so that it reads the design as a new visitor.

**Screenshot set.** 5 templates at 390, 820, and 1440 px, light and dark: 30 images. The templates: the start page, a how-to page, a process or concept page, a reference page with a table, the 404 page. Each of these adds 6 images: a child page, a section overview, the API page, and a second start page. Each set adds the open menu at 390 px, light and dark: 2 images. B13 writes the list of the files to `shots.txt`.

**Sweep sheets.** B13 also makes 2 sweep sheets, `sweep-light.png` and `sweep-dark.png`. A sheet has one row for each template and one column for each width from 320 to 1920 px. A blue line marks the left edge of the content, a red line the right edge, and a green line the measure. One shot alone does not show how the layout changes between widths and page types.

`scaffold.py --meta` writes the routes as `templates` in `sitecheck.json`. Without them, `sitebrowse.py` takes the same kinds by doc type. `sitebrowse.py --checks B13` makes the set (step 7 of `SKILL.md`).

**Rubric.** If the session has the skill `ux-design:ui-craft`, the reviewer uses its mockup rubric (Hierarchy, Alignment, Rhythm, Density, Consistency, Content fit) and its set-level pass. Without that skill, the reviewer uses the built-in rubric: the same 6 criteria, each scored 1 to 3.

| Criterion | 3 | 2 | 1 |
|---|---|---|---|
| Hierarchy | The eye goes to the h1, then the lead, then the content | One template has a weak or a competing focus | No clear order |
| Alignment | Each block is on the grid of section 5 | One block is off the grid | Many blocks are off the grid |
| Rhythm | The spacing follows the 4 px scale of section 4 on each template | One template has a gap that is not on the scale | The spacing changes at random |
| Density | Each width shows enough content and enough white space | One width is too full or too empty | Each width has too much or too little content |
| Consistency | Each component looks the same on each template and in each theme | One component differs | Many components differ |
| Content fit | The layout fits the text: no cut text, no overflow, no orphan word in a title | One template has a fit problem | The layout breaks the text |

Both rubrics add 3 docs criteria:

| Criterion | 3 | 2 | 1 |
|---|---|---|---|
| Reading comfort | Body size and line length match section 4, at each width | One template is too wide or too small | The text is hard to read at one width |
| Calm | One accent, one callout per screen, at most one picture. No promotion or sign-up item in the header, and no fixed box over the text. At 390 px, the first screen shows the h1, the lead, and the start of the text | One screen has a second callout or a strong colour | The page is busy or decorated, or the chrome takes the first screen |
| Identity | 3 or more of 5 own choices. The choices: tinted neutrals with the accent, the font, the radius and cards, the code theme, the signature element | 1 or 2 own choices | No own choice: the site looks like a generic docs site (a stock Starlight, Docusaurus, or Material theme) |

**Bar.** No criterion scores 1, Identity scores 3, and the average of the 9 criteria is 2.7 or more. An average of 2.5 can come by chance, and it does not make a site beautiful (review A of demo 4). Score each profile of the site on its own. G-design opens only at the bar. Up to 3 design rounds can change the CSS and the components of the site (step 7 of `SKILL.md`).

**Accessibility is no design choice.** A design round, a reviewer, or an owner row never trades WCAG 2.2 AA or the keyboard against a score or a look. A fix that makes a B check of an accessibility rule fail is no fix: undo it. An owner row that asks for such a look goes into the report as a conflict, and the site keeps the accessible form.

**The fixed reviewer set.** Each round has the same set of reviewers: one for the light screenshots and one for the dark screenshots of each profile. Each reviewer is a fresh agent, but the brief and the rubric stay the same in each round. Start the reviewers in batches of 2 ("Batches of 2" in `gates.md`).

**The design log.** Write each fix of a design round as a row in `docs/_meta/<set>/design-log.md`: the round, the finding, the fix, the criterion, and the file. Each new reviewer gets the log with the brief. A later round never undoes a fix of the log, unless its criterion gets the score 1 again. A finding that asks for such an undo goes into the report as a conflict with the log, and the site keeps the fix. So two rounds cannot swap the same choice back and forth (D11 of demo 4: top-aligned cards in round 1, stretched cards in round 3).

**Owner rows.** A row with the round `owner` is a choice of the owner, for example "the plate and the cards of version 3b". No round undoes it, also not at the score 1: the conflict goes into the report. The one exception is an accessibility failure ("Accessibility is no design choice").

**A stalled average.** When the average is the same in two rounds in a row, the next brief names the weakest criterion. That is the lowest score, and on a tie the first criterion of the rubric. That round fixes only findings of this criterion.

**The walkthrough brief.** Step 7 gives a fresh agent this brief, with the tasks of `index.md` filled in:

```text
You are a fresh reader. You did not build this site, and you know nothing about the product.
Open <preview URL> at 390 by 844 px. Use only the site: the menu, the links, and the search.
Do these 3 tasks as a <audience>: <task 1>, <task 2>, <task 3>.
For each task, report: the pages that you opened, the search words, the time in clicks, and the
step where you stopped, or the answer that you found. Do not change a file.
```

Run it once for each audience. A task passes when the agent finds the page and the step that answers it.

**The brief.** Give the reviewer this brief, with the paths filled in:

```text
You are a fresh reviewer. You did not build this site.
Input: the screenshots in <folder> (name: <template>-<width>-<theme>.png, list: <folder>/shots.txt) and the sections 4 to 9 of <path of site-rules.md>.
Open each file of shots.txt: each template, at each width, in light and in dark. Do not score from a sample.
Judge the layout across the sweep sheets (sweep-light.png, sweep-dark.png) with the rules of <path of layout.md>: one blue line (left edge) on each template at each width, the content to the red line, the running text to the green line, each breakpoint change as layout.md says. A template off the blue line scores Alignment 1. An empty band, a jump between two widths, or a block that does not grow scores Density or Content fit 2 or 1.
Rubric: if you have the skill ux-design:ui-craft, load it and use its mockup rubric and its set-level pass. Else use the built-in rubric of section 9. Add the 3 docs criteria of section 9.
Question: "Score each criterion 1, 2, or 3, with one reason for each score. Give the average. Name each screenshot with a problem. Name each AI tell that you see."
Design log: <path of design-log.md>. Do not ask to undo a fix of the log, unless its criterion scores 1.
Focus (only after a stalled average): give findings for the criterion <weakest criterion> only.
Chrome: name each promotion or sign-up item in the header, and each fixed box over the text. At 390 px, name each template where the first screen does not show the h1, the lead, and the start of the text.
Use only the input. Do not change a file.
Report: a table with criterion, score, and reason, then the average, then each finding as: screenshot, problem, fix.
End with the list of the files that you opened.
```

- When the skill `ux-design:ui-craft` is in the session, the reviewer also checks the AI tells of its `references/tells.md`.
- For Identity, give the reviewer screenshots of a stock Starlight site when you have them. Else the reviewer counts the 5 own choices.
- Leave out the line Focus when the average is not stalled. Leave out the line Design log in round 1, when the log is empty.

## 10. Scaffold

`scaffold.py` writes this tree (about 60 to 70 files). The components of section 6 are in `src/components/`.

```text
docs-site/
├── astro.config.mjs          locales (root nl, en), sidebar, redirects, links validator, TOC h2-h3, component overrides
├── ec.config.mjs             the code theme of section 3 for Expressive Code
├── package.json, .npmrc      exact pins of assets/versions.json, save-exact, scripts build, check, preview
├── sitecheck.json            excluded routes per check, the image and JS budgets, search queries, templates
├── src/content.config.ts     docs schema: type, owner, last_validated, audience, and status are required
├── src/route-data.ts         drafts and pages without a file out of the sidebar, previous and next per reader, one tab title
├── src/content/docs/         pages of the root language, en/ for English, index.mdx, 404.mdx
├── src/content/i18n/nl.json  Dutch UI strings, with the Pagefind and Expressive Code keys
├── src/components/           Head (meta tags), Search (Ctrl K and /), PageTitle, Breadcrumb, Card, Footer, and more
├── src/styles/               tokens.css (frozen at G-design), theme.css, components.css, content.css, layout.css, print.css,
│                             site.css (the fixes of this site: written once, never again, also not with --force)
├── tokens.json               the DTCG copy of the tokens
├── public/                   favicon.svg, robots.txt
├── scripts/                  doccheck.py, pagecheck.py, pagecheck_rules.py, pagecheck_readers.py, mdxstrip.py,
│                             sitecheck.py, sitecheck_rules.py, sitecheck_nav.py, sitecheck_css.py, sitebrowse.py, sitebrowse_js.py,
│                             sitecheck_structure.py, sitebrowse_search.py, sitebrowse_layout.py, sitebrowse_sweep.py,
│                             sitebrowse_chrome.py, pngcheck.py, check-i18n.mjs
└── .github/workflows/        docs.yml (each pull request), docs-links.yml (lychee, weekly), in the Git root
```

- The developer profile adds the `starlight-llms-txt` plugin and the last-updated date. With `--openapi`, it also adds `src/pages/reference/api.astro`, `src/components/ApiReference.astro`, `src/styles/scalar.css`, and `scripts/copy-scalar.mjs` (`profiles.md`, "The API reference page").
- `scripts/check-i18n.mjs` runs before each build. It fails on a key of `nl.json` that the installed Starlight does not know, because a wrong key fails without an error.
- `--samples` adds example pages with `status: draft` for the visual review.
- `src/nav.json` has the groups of reader child and the planned links of `plan.md` for `src/route-data.ts`. `src/docs-html.mjs` rewrites the built HTML: no HTML comment, the table boxes, the screen figures, the first image eager.
- `src/site-pages.ts` knows the routes of the pages and the sections of `nav.json`. `src/pages/[...overview].astro` makes the overview pages. `src/styles/sections.css` styles the sections, the screen images, and the draft bar of a preview build. `src/pagefind-ui.mjs` and `src/search.json` give the search box its question words and synonyms.
- `src/styles/start.css` styles the start page. `src/components/` adds `StartHero`, `TopicList`, `HelpLine`, `Illustration`, and `Figure` with the picture pair.
