# Design variants

This file describes the six design variants of doc-site. A variant gives a docs site one complete look: the colours, the fonts, the shapes, and the style of each part. The owner of a site selects one variant for that site. Each variant is an own design: it has no brand name, no logo, and no brand font. Without a variant, a site keeps the base design of `site-rules.md`.

## Contents

- [Use a variant](#use-a-variant)
- [Files](#files)
- [The six variants](#the-six-variants)
- [Rules that each variant keeps](#rules-that-each-variant-keeps)
- [Extra tokens](#extra-tokens)
- [Structure](#structure)
- [folio](#folio)
- [graphite](#graphite)
- [bloom](#bloom)
- [signal](#signal)
- [meadow](#meadow)
- [lumen](#lumen)
- [Checks](#checks)
- [Add or change a variant](#add-or-change-a-variant)

## Use a variant

Give the option `--variant <name>` to the script that makes the site. `python3 scripts/site_variant.py --list` prints each name with its use.

```sh
python3 scripts/scaffold.py --profile manual --lang nl --out docs-site --variant folio
python3 scripts/build_site.py --pages docs/manual --meta docs/_meta/manual --out docs-site --variant folio
```

| Subject | With `--variant` |
|---|---|
| Colours, fonts, radii | `tokens.css` and `tokens.json` of the site get the values of the variant |
| Starlight profile | `scaffold.py` writes `skin.css`, `variant.css`, and `fonts/` into `src/styles/variant/`. `astro.config.mjs` loads the two stylesheets after the design stylesheets, before `layout.css` and `site.css`. `package.json` has no font package |
| Static profile | `build_site.py` puts the skin into `assets/site.css` and the font files into `assets/fonts/`. The option `--fonts` is not necessary |
| Code blocks | The code themes and the syntax colours come from the `code-*` roles of the variant. In the Starlight profile, `ec.config.mjs` keeps the ground of the variant under each code theme. So the contrast of the syntax colours counts on that ground |
| `--design` | `calm` or `warm` still selects the parts of the start page. The variant gives the look |
| `--accent`, `--font` | They do not apply. `--font` together with `--variant` stops the script with exit 2 |
| `src/site.json` | The key `variant` has the name. `scaffold.py --verify-fonts` also checks the font files of the variant |

To change the variant of a site, run `scaffold.py` again with the same options, `--variant <name>`, and `--force`. Then do these 3 steps:

1. Read `src/styles/site.css`. Remove each colour fix that you made for the old look, because it can hide a part of the variant.
2. Build the site. Run `sitecheck.py` and `sitebrowse.py`.
3. Freeze `tokens.css` again (G-design), because its SHA-256 changed.

## Files

The variants are in `assets/variants/`.

| File | Content |
|---|---|
| `skin.css` | The skin hooks for all variants. Each rule puts one token on a part of the static profile and of the Starlight profile. The fallback of each token is the look of the base theme |
| `<name>/tokens.json` | The tokens of the variant in the DTCG format. They are the colour roles for light and dark, the fonts, the sizes for each profile, and the radii. The role names are the names of the base theme. `$extensions` has the package, the version, and the SHA-256 of each font file |
| `<name>/variant.css` | The font faces, the fallback faces with metric overrides, the type scale, the skin tokens, and the few rules that only this variant has. It has no colour value of a role |
| `<name>/fonts/` | The `woff2` files of the variant (Latin and Latin Extended) and the licence file of each font |

`variant.css` and `skin.css` change the skin only. They set no width, no grid, and no breakpoint. The structure of a variant comes from the layout options of `layout.md`: `tokens.json` names one value for each group (section "Structure"). The heading sizes follow the text size of the profile with one scale ratio. So a variant works with the manual profile and with the developer profile.

## The six variants

| Variant | Character | Best for | Accent (light, dark) |
|---|---|---|---|
| folio | Calm and editorial, set like a printed manual | Long reading: manuals, guides, concept pages | Petrol blue #0F6078, #7CC7DA |
| graphite | Crisp and technical, like a spec sheet | Developer docs, an API reference, a changelog | Red #C2300A, #FF8E6B |
| bloom | Friendly and light, with filled panels and no lines | A help centre for consumers and families | Rose #B31E7D, #FC9ACB |
| signal | Bold and square, with a dark navy header band | Enterprise products, admin manuals, pages with many tables | Azure #0D68A5, #67B9F7 |
| meadow | Soft and spacious, with green headings and dark code windows | Product docs with guides and code, a knowledge base | Leaf green #3E770E, #8ED55C |
| lumen | Dense, near black and white, with one golden marker | Technical docs with much code | Ink #0C0C0C, gold #FFCB2E |

The six variants differ in more than the accent. Each one has its own font pair and its own colours in a code block. Each one also has its own shape for a callout, a table, and a step number. In the dark theme, each page has its own ground: bloom has a dim grey page, meadow a slate page, and lumen a near-black page.

## Rules that each variant keeps

- **Contrast.** Each pair of the contrast list of `sitetokens.py` passes in light and in dark. Body text has 7:1 and other text 4.5:1. The border of a control and the focus ring have 3:1. The extra pairs of a variant pass too (section "Checks").
- **Neutral surfaces.** The page, the surfaces, and the lines are grey. graphite and the dark theme of meadow have a cool blue-grey tint inside the limit of the token check. No variant has a cream, brown, or olive surface. The warm colour of a variant is in its accent only.
- **No bar on one side.** No box has a thick border on one side. A callout has a full 1 px border, a rule above and a rule under it, or a tint with no border.
- **No gradient and no glow.** Each surface is one flat colour. A shadow is small and grey, and only the light theme has one.
- **Colour is not the only sign.** The active page in the menu also has a heavier weight. A link in text has an underline. A callout has an icon and a word.
- **Open fonts.** Each font has the SIL Open Font License 1.1. The site serves the files from its own host. Each font has a fallback face with metric overrides, so the text does not move when the font loads.

## Extra tokens

A variant has the colour roles of the base theme and these extra roles. `skin.css` uses each one with a fallback, so a variant can leave a role out.

| Token | Use | Check |
|---|---|---|
| `link` | The colour of a link in text | 4.5:1 on `bg`, `surface`, `sunken`, and each callout background |
| `focus` | The focus ring | 3:1 on `bg`, `surface`, `sunken`, `accent-soft` |
| `brand`, `on-brand` | The bright colour for a mark or a filled button, and the text on it | `on-brand` 4.5:1 on `brand` |
| `heading` | The colour of the headings (meadow) | 4.5:1 on `bg`, `surface`, `sunken`, and the hero |
| `header-*` | The roles inside the dark header band (signal) | Text 7:1, muted text 4.5:1, control border and focus 3:1 on `header-bg` |
| `code-*` | The roles inside a code block: the background, the text, the border, and four syntax colours. In meadow, and in the light theme of lumen, the code block is a dark window | Text 7:1, each syntax colour 4.5:1 on `code-bg` |

`$extensions` of `tokens.json` has the key `uses`. It names the text role and the background role that the skin puts together. There is one pair for the active menu item, one for a step number, and one for the main button. The check gives each of these pairs 4.5:1.

## Structure

Each variant has its own structure. The key `layout` in `$extensions` of `tokens.json` gives one value for each group of layout options (`layout.md`, "Layout options"). Each two variants differ in 3 groups or more.

| Variant | Header | Sidebar | Page navigation | Density | Start page | Cards | Title block |
|---|---|---|---|---|---|---|---|
| folio | Thin bar | Open groups with small labels | List under the title, no column on the right | Standard | Title and lead only, topics as rows | Rows | Rule, large lead |
| graphite | Thin bar | Each group in a box | Column on the right | Standard | A large search field first, topics in columns | Grid | Rule |
| bloom | Thin bar | List | Column on the right | Spacious | Panel with a screen image, topics as blocks | Grid | Large lead |
| signal | Band with a row of section tabs | The section of the page | Column on the right | Standard | Text panel, topics as blocks | Grid | Rule |
| meadow | Thin bar | List | List under the title on a filled ground, no column on the right | Spacious | Text panel, topics in columns | Large cards | Large lead |
| lumen | Thin bar | Tree with a guide line | Column on the right | Compact | A large search field first, topics as rows | Rows | Plain |

## folio

- **Character.** A quiet page that reads like a book. The headings are a display serif in medium weight, and the text is a text serif. Each part that the reader operates is a sans serif: the menu labels, the buttons, the table headers.
- **Best for.** Long reading: a manual, a guide, concept pages.
- **Colour.** White page, grey layers, one deep petrol blue for links and the active page. The strings in a code block are wine red.
- **Shape.** Radius 4 px and no shadow. A callout stands between two rules. A table has no box: a 2 px rule under its header. The step numbers have a ring, not a fill.
- **Type.** The lead of a page is italic. The small labels are capitals. The letters of the code font get the height of the letters of other code fonts (`font-size-adjust`).
- **Fonts.** Newsreader (headings), Gelasio 400 to 700 with italic (text), Libre Franklin (interface), Inconsolata (code). All OFL-1.1.
- **Contrast.** 142 pairs pass. Light: text 17.2:1, muted text 5.9:1 or more, accent 6.0:1 or more. Dark: text 14.9:1, muted text 6.5:1 or more, accent 7.3:1 or more.

## graphite

- **Character.** Precise, like a spec sheet. Hairlines make the boxes, the headings are tight, and the small labels use the code font.
- **Best for.** Developer docs, an API reference, a changelog.
- **Colour.** Cool blue-grey layers and one red for links, the active page, and the focus ring. A callout has the page background and a border in its status colour. The strings in a code block are blue.
- **Shape.** Radius 4, 6, and 8 px, and no shadow. A hairline stands above each section heading. The summary box has a fill and no border. Each step number stands in a dark circle. The icon of a card has no tile.
- **Section numbers.** On a page without a list of steps, each section heading has its number in the code font (01, 02). A page with steps has no section numbers, because the steps have the numbers there. A screen reader does not read the number.
- **Fonts.** Instrument Sans 400 to 700 (text, headings, interface), JetBrains Mono (code, labels). All OFL-1.1.
- **Contrast.** 142 pairs pass. Light: text 17.4:1, muted text 5.6:1 or more, accent 4.7:1 or more. Dark: text 16.5:1, muted text 7.1:1 or more, accent 6.8:1 or more.

## bloom

- **Character.** Friendly and light. A white page, one warm rose, and soft panels that have a fill and no line. Only a card lifts from the page.
- **Best for.** A help centre for consumers and families.
- **Colour.** White page and pure grey layers, so the page is warm but not brown. The rose for text is darker than the bright rose of the mark, because text needs 4.5:1. A note is blue, so a note and a danger callout never look the same. The dark theme has a dim grey page, not a near-black page, with lighter callout tints.
- **Shape.** Radius 10, 12, and 20 px. A callout, the summary box, and a code block have a fill and no border. A table has no box. A card has a soft shadow in the light theme and a grey fill in the dark theme.
- **Controls.** The active page in the menu and the buttons are pills. Each step number stands in a rose circle.
- **Fonts.** Figtree 300 to 900 (text, headings, interface), DM Mono 400 and 500 (code). All OFL-1.1.
- **Contrast.** 142 pairs pass. Light: text 15.7:1, muted text 4.9:1 or more, accent 5.2:1 or more. Dark: text 14.0:1, muted text 6.1:1 or more, accent 5.8:1 or more.

## signal

- **Character.** Bold and structured. A dark navy header band, square corners, flat grey layers, and one strong azure blue.
- **Best for.** Enterprise products, an admin manual, reference pages with many tables.
- **Colour.** White page with two grey layers. The header is navy in both themes, and the roles change inside it, so each control keeps its contrast. A blue rule closes the header.
- **Shape.** Radius 0. No shadow. The active page in the menu and the current section tab have a tint and bold text, and no coloured line. The label of a callout is a filled tag in the status colour. The step numbers are dark squares. A table has a grey header row.
- **Fonts.** Public Sans (text, headings, interface), Source Code Pro (code). All OFL-1.1.
- **Contrast.** 156 pairs pass. Light: text 18.9:1, muted text 6.6:1 or more, accent 4.6:1 or more. Dark: text 16.7:1, muted text 7.6:1 or more, accent 6.4:1 or more. Header: text 7:1 or more on the band.

## meadow

- **Character.** Soft and spacious. Much white, headings in forest green, a leaf green for the active parts, thin outlines, and a larger line height.
- **Best for.** Product docs that mix guides and code, a knowledge base.
- **Colour.** The headings are green. A link is text with a green line under it, so a heading and a link never look the same. The green for text is darker than the bright green of the mark. The dark theme has a slate page with a cool tint.
- **Code.** A code block is a dark window in both themes, with its own syntax colours. In the dark theme the window is lighter than the page.
- **Shape.** Radius 8, 12, and 16 px. A callout is a tint without a border. The summary box is an outline without a fill. A table has no box.
- **Controls.** The buttons are pills. The step numbers have a ring, not a fill.
- **Fonts.** Nunito Sans (text, headings, interface), Red Hat Mono (code). All OFL-1.1.
- **Contrast.** 152 pairs pass. Light: text 19.0:1, muted text 5.8:1 or more, accent 4.6:1 or more. Dark: text 15.9:1, muted text 6.8:1 or more, accent 8.0:1 or more.

## lumen

- **Character.** Dense and technical. Near black and white, with one golden yellow that works as a marker pen.
- **Best for.** Technical docs with much code: a CLI, a database, an SDK.
- **Colour.** In the light theme the accent is the text colour. The full yellow is only in the rule on top of the header, the mark, and the main button. A pale tint of the yellow marks the active page and the step numbers. In the dark theme the yellow is the colour of links and of the active page. In the light theme a code block is a dark window.
- **Shape.** Radius 4, 8, and 12 px. No shadow. The small labels use the code font. The rows of the menu and of a table are compact, and the line height is 1.5. A card has a grey fill.
- **Type.** The text font is narrow. So the running text gets a little more letter spacing, and a line keeps 75 characters or fewer.
- **Fonts.** Source Sans 3 (text, headings, interface), JetBrains Mono (code, labels). All OFL-1.1.
- **Contrast.** 144 pairs pass. Light: text 19.6:1, muted text 6.0:1 or more, links 16.1:1 or more. Dark: text 17.6:1, muted text 6.5:1 or more, accent 9.5:1 or more.

## Checks

`python3 scripts/site_variant.py --check` checks each variant, or the variants that you name. `--report <name>` prints each contrast pair of one variant with its ratio. `scaffold.py` and `build_site.py` run the same check before they write a site, and stop with exit 2 when it fails.

| Check | Result for each of the six variants |
|---|---|
| The contrast list of `sitetokens.py`, light and dark, with the rules for a neutral role | Each pair passes. Each neutral role is inside the limits for a tint |
| The pairs of the extra roles and of `uses` | Each pair passes |
| The roles | Light and dark have the same roles, and each value is a hex colour |
| The font files | Each file has the SHA-256 of `tokens.json`, and each font has its licence file |
| A35 of `sitecheck_css.py` on `skin.css` with `variant.css` | No finding |
| Skin only | `skin.css` and `variant.css` have no width, no grid, no breakpoint, and no file from another host |
| The layout options | Each value is a name of `layout.md`, and `options.css` has its block |
| File length | Each `variant.css`, each `tokens.json`, and `skin.css` has fewer than 500 lines |

`tests/test_site_variant.py` runs these checks for each variant. It also makes a Starlight project and a static site with each variant, and it plants each kind of fault in a copy. A built site with a variant gets `sitecheck.py` and `sitebrowse.py` as each other site.

## Add or change a variant

1. Make or change the folder `assets/variants/<name>/` with `tokens.json`, `variant.css`, and `fonts/`. A name has small letters, digits, and hyphens.
2. Give each role of the base theme a value for light and for dark. Keep the page, the surfaces, and the lines grey or cool.
3. Use only fonts with an open licence. Put the licence file of each font into `fonts/`, and the SHA-256 of each font file into `tokens.json`.
4. Keep `variant.css` skin only. Put a new skin hook into `skin.css`, with the base look as its fallback.
5. Run `python3 scripts/site_variant.py --check <name>` until it prints `pass`. The tests take each folder of `assets/variants/`.
6. Build one site of each profile with the variant, and look at it in light and in dark.
