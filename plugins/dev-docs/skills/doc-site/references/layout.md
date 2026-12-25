# Layout system

Read this file before you change the layout of a site, or when B20, B22, or B23 of `sitebrowse.py` gives a finding. It gives the four rules of the layout, the tokens, the breakpoints and how they come from the content, and the behavior of each block. `layout.css` of the scaffold (Starlight) and the `LAYOUT` block of `site_theme.py` (static profile) apply it. The tokens have the same values in both files.

## Contents

- The rules
- Tokens
- Breakpoints
- Blocks in the content area
- Layout options
- Zoom, reflow, and text spacing
- Change the layout of a site
- Checks

## The rules

1. **One left edge.** The content starts one gutter after the sidebar. Without the sidebar (under 800 px), it starts one gutter after the screen edge. This is the same on each page type: a doc page, the start page, an overview, the 404 page. The bar "On this page" under 1152 px starts at the same edge. The content never moves to the middle of the screen. Reason: the eye finds the start of each page at the same place. A page with fewer elements does not float.
2. **The content area grows to the next element on the right.** On a page with the "On this page" column, the content area ends one gutter before that column. Without it, the content area ends one gutter before the screen edge. On a wide screen, `--ds-content-max` stops the content area. The free space is then on the right of the page. Reason: the space of the screen goes to the content, and the reading position stays the same on each screen.
3. **Running text keeps the measure. A wide block uses the content area.** Paragraphs, lists, headings, callouts, and the title block keep the width `--ds-measure`, about 66 characters. The text in a card of a wide grid keeps it too. A wide block can use the whole content area. Wide blocks are tables, screen images, diagrams, code, and card grids. They start at the same left edge as the text and grow to the right. Reason: a line of 45 to 75 characters is easy to read. A reader scans a table or a screen image, and does not read it line by line. A centred block gives a second left edge, so wide blocks do not centre.
4. **A breakpoint comes from the content.** A breakpoint is where the content breaks. A column gets narrower than its minimum, or a line gets fewer than 45 characters. A block that finds its own width uses an intrinsic rule and no media query. Examples are a grid with `minmax()` and a container query.

## Tokens

All values are in `layout.css` (first block) and in `LAYOUT` of `site_theme.py`. A test keeps the two equal.

| Token | Value | Why |
|---|---|---|
| `--ds-gutter` | `clamp(1rem, 0.5714rem + 2.1429vw, 2.5rem)`: 16 px at 320 px to 40 px at 1440 px | The space between the sidebar and the content, between the content and the TOC column, and the page padding. A linear `clamp()` between two widths: no step at a breakpoint |
| `--ds-measure` | `calc(32 * var(--ds-text-body))`: 576 px for the manual profile (18 px), 512 px for the developer profile (16 px) | About 66 characters on a line, 75 at most. The range for running text is 45 to 75 characters. WCAG 1.4.8 asks for 80 at most |
| `--ds-content-max` | `60rem` (960 px) | The widest content area. Strong documentation sites have their widest block at 768 to 960 px on a screen of 1920 px. A wider table or screen image is harder to scan |
| `--ds-toc-width` | `15rem` (240 px) | The "On this page" column. Its text is 200 px wide: a heading of 3 or 4 words on one or two lines |
| `--ds-card-min` | `14rem` (224 px) | The narrowest card of a card grid and of the topics of the start page: an icon, a title of 3 words, and an arrow |
| `--ds-cell-min` | `12rem` (192 px) | The narrowest column of a table with 3 or more columns. Under 3 of them (36rem), the table becomes a stack |
| `--ds-column` | `var(--ds-measure)` | The older name of the measure. Older rules of the scaffold use it |

The sidebar keeps the Starlight value `--sl-sidebar-width: 17.5rem` (280 px) of `tokens.css`.

## Breakpoints

A media query cannot read a token, so each breakpoint is a fixed value in rem. This table gives the value and the content that sets it. G is the gutter at that width. The examples use the manual profile (body 18 px, measure 576 px).

| Breakpoint | What changes | How the content sets it |
|---|---|---|
| Under 36rem of content area (container query) | A table of 3 or more columns becomes a stack of cards | 3 columns of `--ds-cell-min` do not fit. Under this width the table cells wrap one word on a line |
| 50rem (800 px) | The sidebar shows, the menu button hides. The search button of the header shows its label | The sidebar (280 px) and 2 G (52 px) leave 467 px of content. That is about 57 characters, more than 45. The script of the Starlight sidebar uses the same value, so this value stays |
| 64rem (1024 px) | The search button shows the shortcut `Ctrl K` | The header has room for the shortcut beside the label |
| 64rem to 72rem, and from 80rem | A diagram pair shows the wide file (680 px), else the narrow file (340 px) | The content area has 680 px or more on each page. From 72rem the TOC column takes 240 px, so the wide file comes back at 80rem. A media query cannot see the content area, so `src/docs-html.mjs` and `Figure.astro` use this media list. The static profile uses a container query of 42.5rem |
| 72rem (1152 px) | The "On this page" column shows. Under 72rem it is the bar at the top of the content | The sidebar, the TOC column, 2 G, and the measure need 1164 px. At 1152 px the content area is 564 px: 98% of the measure |
| 82.5rem (1320 px) without the TOC column, 97.5rem (1560 px) with it | The content area reaches `--ds-content-max`. Wider screens get free space on the right | 280 + 2 G (80) + 960, and 240 more with the TOC column |
| Intrinsic | A card grid drops a column | `repeat(auto-fit, minmax(min(var(--ds-card-min), 100%), 1fr))`: a column drops when a card gets narrower than 224 px |
| Intrinsic | Code and a table that does not fit scroll in their own box | The box is as wide as the content area. The page itself never scrolls sideways |

## Blocks in the content area

| Block | Width | Under its breakpoint |
|---|---|---|
| Running text: paragraphs, lists, headings, callouts, the title block, the draft line | `--ds-measure` | The content area |
| Step of a task | The text keeps the measure. A screen image, a diagram, a table, or code in a step can reach the right edge of the content area | The content area |
| Screen image | Its own CSS width (half the pixels of a `-2x` file), never wider than the content area | Smaller, with `max-width: 100%` |
| Diagram pair | The wide file of 680 px, or the narrow file of 340 px. Never scaled down | The narrow file |
| Table | The content area. A table wider than its box scrolls in the box | A stack of cards under 36rem of content area |
| Code | The content area. A long line scrolls in the box | The same |
| Card grid, topics of the start page | The content area | One column less for each 224 px that is missing |
| Hero of the start page | The content area | One column |
| Previous and next | The content area, two cards side by side | One card on each row under 51.25rem |

## Layout options

The parts of a site can have another structure, and the four rules stay. A layout option is one named value of one group. The first value of a group is the base layout. A design variant selects one value for each group (`variants.md`), so two variants differ in structure too, not only in colours and fonts.

| Group | Values | What changes |
|---|---|---|
| `header` | `bar`, `tabs` | `tabs`: from 800 px, the header has a second row with one tab for each section. A tab goes to the first page of its section. On a page of a section, the sidebar shows that section and the pages that are in no section. The header is 80 px high |
| `sidebar` | `list`, `labels`, `boxed`, `tree` | `labels`: each group is open, and its name is a small label. `boxed`: each closed group stands in its own box, and the open group has no box. `tree`: the pages of a group hang on a guide line under the name of the group |
| `outline` | `rail`, `inline` | `inline`: the page navigation is a list under the title of the page, at each width. There is no column on the right and no bar, so the content area grows to the page padding |
| `density` | `standard`, `compact`, `spacious` | The spacing tokens and the line height of the text. The text size and the measure stay |
| `hero` | `image`, `text`, `search`, `none` | The start of the start page. `text`: no picture. `search`: a large search field, no panel, no picture. `none`: the title and the lead only, and the search button of the header shows |
| `topics` | `columns`, `rows`, `blocks` | The topics of the start page: columns, rows with a rule between them, or blocks with their own ground, two on a row at most |
| `cards` | `grid`, `rows`, `large` | `rows`: a card is a row with its title on the left and its links on the right. In a content area under 42rem, the title stands above the links. `large`: a large card, two on a row at most |
| `title` | `plain`, `rule` | `rule`: a rule closes the title block of a page |
| `lead` | `normal`, `large` | `large`: the lead of a page is larger than the text |

**Where the options are.** `assets/layout/options.css` has one block for each value that is not a base value. Each rule has the selectors of both profiles. `LAYOUT_GROUPS` of `site_variant.py` has the groups and the values.

**What the scripts write.** `scaffold.py` copies the blocks of a site into `src/styles/structure.css`, after `layout.css` and before `site.css`. `build_site.py` puts them into `assets/site.css`. A site without a variant has the base layout and no such file. For `header=tabs`, `scaffold.py` also writes `src/components/Header.astro`, and `build_site.py` writes the tabs into each page.

For `outline=inline`, `PageTitle.astro` and `build_site.py` write the list. `src/site.json` has the values of the site in its key `layout`.

**What an option must keep.**

- A block changes no layout token of the first block of `layout.css`. The measure, the gutter, and the content width stay. The option `cards=large` changes `--ds-card-min` only.
- The content keeps one left edge on each page type, and the page never scrolls sideways.
- The page navigation shows from the top of the page at each width (B21). It is the column, the bar, or the list under the title. The option `outline=inline` sets `--ds-outline` on `:root`, and B21 and B23 read it.
- The header is 80 px high at most. Under 800 px, the tabs hide, and the menu button opens all sections.
- When the tabs do not fit their row, the row scrolls. The page does not. The script of the row puts the current tab in view, and each side with more tabs fades. A test with 9 sections at 800 and 1024 px: the row scrolls, the current tab shows whole, and the page has no sideways scroll. Above 7 sections, think of fewer sections before you use the tabs.
- In both profiles, the row of tabs is one Tab stop, and the arrow keys, Home, and End move between the tabs. So the header has 8 Tab stops or fewer (B5).
- The option `density` changes the static profile too: the margins and gaps of its rules use the space tokens.
- A box has a full border or no border. No box has a thick border on one side.

**Add a value.** Add the name to `LAYOUT_GROUPS`, and a block to `options.css` that starts with the line `/* @option <group>=<value>: <what it does> */`. Build one site of each profile with the value. Then run all checks of `sitebrowse.py`.

## Zoom, reflow, and text spacing

- **200% zoom** of a 1280 px window gives 640 CSS px: no sidebar, the menu button, the bar "On this page", one column (WCAG 1.4.4).
- **400% zoom** gives 320 CSS px: the same layout, and no sideways scroll of the page (WCAG 1.4.10). A table and code scroll in their own box. WCAG 1.4.10 allows this for content that needs two dimensions.
- **Text spacing** of WCAG 1.4.12 cuts no text and adds no sideways scroll. The values are line height 1.5, paragraph spacing 2, letter spacing 0.12, and word spacing 0.16, each times the font size.

## Change the layout of a site

- Put a fix of one site in `site.css`. To change a value, change the token on `:root` in `site.css`. Do not set a width, a margin, or a `max-width` on the content area of one page type. The checks read the token values from the page. So they check a site with other values against its own values.
- Do not centre the content area or one block of it. Rule 1 gives one left edge.
- Put a new wide block into the list of wide blocks of rule 3, in `layout.css` and in `site_theme.py`.

## Checks

`sitebrowse_sweep.py` has the checks of these rules. `site-checks.md` has the rows and the fixes.

- **B20 (edges):** the left edge of rule 1 (also of the bar "On this page") and the right edge of rule 2, within 1.5 px. At 390, 820, 1152, 1440, and 1920 px, on each page in light and each template in dark.
- **B22 (measure):** at 390, 1024, 1152, 1280, and 1440 px, each page. At 1024 and 1280 px, a TOC column or a panel beside the text can make the text too narrow. B22 reads the 4 longest paragraphs. A full line of more than 80 characters is an error, more than 75 a warning. With room for the measure, an average full line of fewer than 45 characters is an error. A text block wider than the measure is an error.
- **B23 (sweep):** each template from 320 to 1920 px in steps of 40 px. Also at 200% and 400% zoom, and with the text spacing of WCAG 1.4.12 at 320 and 1280 px. B23 finds these faults:
  - a sideways scroll of the page
  - content under the sidebar or under the TOC column
  - a breakpoint state that is not the state of the table above
  - an edge fault of B20
  - a card under the card minimum
  - a table that is wider than its box and does not scroll
- **Chrome budget (B24 to B26, `sitebrowse_chrome.py`):** the header is one bar of 80 px or less. Only the header stays at the top, with the bar "On this page" of a small screen as one band of 120 px or less. No fixed element covers the text.
- **B13 (sweep sheets):** `sweep-light.png` and `sweep-dark.png` have one row for each template and one column for each width. The widths are 320, 390, 640, 800, 1024, 1152, 1280, 1440, and 1920 px. A blue line marks the left edge of the content, a red line the right edge, and a green line the measure.
