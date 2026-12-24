# Research: the layout system of doc-site

Date: 2026-12-24. Reason: the owner asked for a wide layout after the run 3 demo. The content must start at one left edge and grow to the element on the right. It must keep readable lines and change at breakpoints that come from the content. The decisions are in `plugins/dev-docs/skills/doc-site/references/layout.md`. The coordinator keeps the sources, with their addresses, outside the repository (owner rule: no names or links of studied sites in the repository).

## Findings

| ID | Finding | Used in |
|---|---|---|
| L1 | Running text reads best at 45 to 75 characters on a line, with 66 as the ideal. A box of about 33em gives 66 characters. Usability research gives 50 to 75 characters. A typography guide allows 45 to 90 | `--ds-measure`: 32 times the body size |
| L2 | WCAG 1.4.8 (AAA) asks for 80 characters at most on a line | B22: an error above 80, a warning above 75 |
| L3 | A fluid value between two widths: `clamp(min, a + b vw, max)`, with the slope b equal to (max minus min) / (width2 minus width1). Space and type grow with the screen and need no step at a breakpoint | `--ds-gutter`: 16 px at 320 px to 40 px at 1440 px |
| L4 | Find a breakpoint, do not choose it: widen the window until the content breaks. A breakpoint for a device width breaks on the next device | The breakpoint table of `layout.md` |
| L5 | An intrinsic grid `repeat(auto-fit, minmax(min(X, 100%), 1fr))` drops a column when a cell gets narrower than X, with no media query. The `min()` stops an overflow in a narrow box | Card grids and start topics, `--ds-card-min` |
| L6 | A container query lets a block ask for the width of its container, not of the screen (`container-type: inline-size`, the unit `cqi`) | Table stack, wide blocks in a step (`100cqi`), diagram pair of the static profile |
| L7 | A text column with wider blocks that break out to one or both sides keeps one reading line. The wide block needs the room, the text does not | Rule 3: wide blocks grow to the right from the text edge |
| L8 | WCAG 1.4.10 (AA): content at 320 CSS px (1280 px at 400%) with no scroll in two directions. WCAG allows data tables, diagrams, and code to scroll in their own box. WCAG 1.4.4: text at 200%. WCAG 1.4.12: line height 1.5, paragraph spacing 2, letter spacing 0.12, word spacing 0.16 | B23: the zoom and text spacing runs |
| L9 | Starlight 0.43.3 sets `--sl-content-width` 45rem and `--sl-sidebar-width` 18.75rem. `TwoColumnContent.astro` gives the main pane of a page with a TOC a width that centres the text. It pushes the TOC to the screen edge (`margin-inline-start: auto`). `ContentPanel.astro` centres `.sl-container` under 72rem and moves it with `--sl-content-margin-inline` from 72rem. The sidebar script uses `matchMedia('(min-width: 50em)')` | `layout.css` replaces these widths. The breakpoints 50rem and 72rem stay, because the script and the utility classes of Starlight use them |

## Measurements of 8 documentation sites

Playwright, 2026-12-24, one long page of each site, viewport height 900 px. A cell gives the left x and the width in px of the longest paragraph. The names of the sites are in the report of the coordinator, not here.

| Site | 390 px | 1024 px | 1440 px | 1920 px | Sidebar from | TOC column from |
|---|---|---|---|---|---|---|
| Site A | 32 / 327 | 304 / 689 | 345 / 752 | 585 / 752 | 800 | 1152 |
| Site B | 16 / 358 | 366 / 618 | - | - | 1024 | none |
| Site C | 88 / 304 | 362 / 567 | 922 / 424 | 1162 / 439 | 1024 | none |
| Site D | 15 / 360 | 320 / 674 | 460 / 722 | 700 / 722 | 800 | none |
| Site E | 15 / 360 | 32 / 630 | 240 / 630 | 480 / 630 | - | 800 |
| Site F | 16 / 358 | 352 / 608 | 376 / 672 | 616 / 672 | 1024 | none |
| Site G | 24 / 342 | 324 / 676 | 358 / 716 | 598 / 716 | 1024 | 1280 |
| Site H | 16 / 358 | 316 / 692 | 336 / 720 | 576 / 720 | 800 | 1152 |

- The widest text paragraph is 630 to 752 px. Most sites keep the text near 66 to 90 characters.
- On a screen of 1920 px, 6 of 7 measured sites move the text to the middle. The text starts at 480 to 700 px. A dash: no measurement (the page did not load at that width). Site C has a second column of code, so its longest paragraph is in that column. 2 sites keep the sidebar at the left edge. No site lets running text grow past about 750 px.
- The widest content block at 1920 px is 768 to 960 px on most sites.
- A sidebar shows from 800 to 1024 px. A TOC column shows from 1152 to 1280 px, or never.

## Decisions

- One left edge on each page type, not a centred page: the owner rule. The free space of a wide screen goes to the right of the page.
- `--ds-content-max` is 960 px: the upper end of the widest blocks of the measured sites.
- The breakpoints 50rem and 72rem stay. The content gives nearly the same values (`layout.md`, "Breakpoints"), and the Starlight script and classes use them.
- Old sites without the layout tokens: the checks use the values of `layout.md`.
