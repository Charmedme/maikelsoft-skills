# Image rules

This file gives the rules for the images of a doc set: screenshots, diagrams, and the one decorative picture. The image rules of `doc-rules.md` (DR-14 to DR-18) apply too. Read this file before you make or change an image.

## Contents

- Kinds of image
- Screenshots
- Diagrams
- Board diagrams
- The SVG template
- Review rounds
- The row in images.md

## Kinds of image

| Kind | Use | Alt text |
|---|---|---|
| `screenshot` | A part of a screen that a step uses | What the part shows, 155 characters or fewer |
| `diagram` | A process, a flow, a board, or a method | What the diagram shows, 155 characters or fewer |
| `decorative` | Only on the start page, one at most | Empty |

- Do not use Mermaid. It needs a plugin, and its default output does not follow these rules.
- Do not use a generated picture, except the one decorative picture of the start page. That picture has no text and no sign that carries meaning.
- An image does not hold information that the text does not give. After a diagram, write one or two sentences that tell what it shows.

## Screenshots

1. Put the product in a fixed demo state: made-up names, `example.com` addresses, and no personal data. Sign in as the demo user one time and save the state, so that each screenshot uses the same state:

   ```sh
   npx playwright codegen --save-storage demo-state.json <url>
   ```

2. Make the screenshot with the Playwright command. Set the viewport to the part of the step, the language of the page, and the light colour scheme:

   ```sh
   npx playwright screenshot --viewport-size "800, 500" --lang nl-NL --color-scheme light --load-storage demo-state.json --wait-for-selector "<selector>" <url> img/<page>-<step>.png
   ```

3. When the part of the step is not at the top of the screen, use a Playwright script with `page.locator("<selector>").screenshot({ path })`. It crops the image to the element.
4. Make one screenshot for each language, from the UI in that language.

Use the Playwright version of the project (`npx playwright --version`). Do not install Playwright without the approval of the person. Done when each screenshot has its row in `images.md`.

The command is not in `allowed-tools`, so the person approves each run. The command runs a browser against the product, and the person knows which product and which data it opens.

## Diagrams

Write the diagram as an SVG file from the template of this file. When this skill has `scripts/diagram.py`, make the SVG from a spec with it.

- The natural width is 720 px or less. Text is 14 px or more, in Inter.
- Lines are 1.5 px in `muted`. Boxes have radius 8 and a `surface` fill.
- One element is in `accent`: the element that the text is about.
- A status colour appears only with its word.
- Each diagram has a title in the image, and a legend below the drawing for each sign.
- A flow has a vertical variant for screens under 600 px. A board has a list as alternative in the text.
- A process page has one diagram of the process. A method page of a subtopic has one diagram of the method.

## Board diagrams

A board diagram has these parts (lesson 5):

- The title says that it is one board: "Eén bord met vier kolommen" ("One board with four columns").
- Each column has its name as it shows in the product.
- A bracket above the columns shows the part of each column, for example "Backlog" and "Ontwikkeling".
- One card shows what a card has, with a label for each part: title, person, status.
- The legend explains each sign: the card, the bracket, and each colour or icon.

## The SVG template

Copy this template. Change the title, the boxes, the lines, and the legend. Keep the style block, because it gives the colours of the light and the dark theme.

```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 300" role="img" aria-labelledby="t">
  <title id="t">Eén bord met vier kolommen</title>
  <style>
    :root { --text: #151A26; --muted: #505869; --surface: #F3F7FE; --accent: #1F4FD1; }
    @media (prefers-color-scheme: dark) {
      :root { --text: #E6EAF0; --muted: #AAB1C0; --surface: #161921; --accent: #82A8FF; }
    }
    text { font-family: Inter, system-ui, sans-serif; font-size: 14px; fill: var(--text); }
    .box { fill: var(--surface); stroke: var(--muted); stroke-width: 1.5; }
    .key { stroke: var(--accent); stroke-width: 1.5; }
    .line { fill: none; stroke: var(--muted); stroke-width: 1.5; }
  </style>
  <text x="16" y="28" font-weight="600">Eén bord met vier kolommen</text>
  <path class="line" d="M16 52 V44 H344 V52" />
  <text x="150" y="40">Backlog</text>
  <rect class="box" x="16" y="60" width="160" height="160" rx="8" />
  <text x="28" y="84">Nieuw</text>
  <rect class="box key" x="28" y="100" width="136" height="56" rx="8" />
  <text x="40" y="124">Titel van het item</text>
  <!-- More columns. Then the legend, below the drawing: -->
  <text x="16" y="260">Rechthoek met rand in accentkleur: een kaart (één item).</text>
  <text x="16" y="284">Haak boven de kolommen: het deel van het bord.</text>
</svg>
```

The style block works when the page shows the SVG as an image. It follows the colour scheme of the system. `doc-site` maps the colours to the tokens of the site.

## Review rounds

An image request gets 2 review rounds at most (lesson 9). Each round has this order:

1. **Meaning.** Run the blind symbol test of `gates.md`. The fresh reviewer gets only the image, with no caption and no page. When the reviewer cannot name a sign, or names it wrong, add a legend. Or use a sign that readers know (lesson 1).
2. **Quality.** Check the width, the text size, the colours, the alt text, and the crop.

After round 2, stop. Write `verdict: open` when a finding is still open, and list the image in the report for the human. A pass of the blind test is a filter only: the human still reviews the image.

## The row in images.md

Write one row for each image in `images.md`, in the format of `style-template.md`. `rounds` is the number of review rounds, and `legend` is `yes` when the image has signs. `source` names the template or the screen and the demo state. `pagecheck.py` checks the row (PC-IMG).
