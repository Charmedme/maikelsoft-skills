# Changelog

This file records all notable changes to the ux-design plugin in the maikelsoft-skills marketplace.

The format follows [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/). The plugin uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.1.1] - 2026-12-21

### Changed

- The copy of `references/language.md` in each skill follows `shared/language.md` of dev-docs 2.2.0. Dutch text for end users uses the words of the product UI. New rules for Dutch spelling (woordenlijst.org, compounds), the decimal comma, dates, and one form of "je" or "u" in a document.

## [1.1.0] - 2026-12-11

### Changed

- The minimum Python version is now 3.12. Python 3.9 and 3.10 get no security updates. CI tests the scripts on Python 3.12 and 3.15.
- `web-accessibility`: EN 301 549 V4.1.1 is still not cited in the Official Journal of the EU. The forecast date is gone.
- `figma`: the call budget cites the Figma page "Rate limits & access".

## [1.0.0] - 2026-11-12

### Added

- The command `/ux-design` (skill `ux-design`): the design of one item with UI work before the build. It reads the ticket and makes the work folder `docs/work/<item>/` with `story.md`. It starts the `ux-designer` agent in design and mockup mode, and in prototype mode after a yes. It holds the stops for the style direction and for the key screens, and adds an `Approved:` line to `ux-design.md` after the approval. It sends the state examples that the Behaviour spec does not cover, the proposed decisions, and the opportunities to the product owner in one message. It ends with a `Next:` line.
- `/ux-review` is the command after the build. When a person starts it, it reads the design facts and finds the work folder and the base of the diff. It ends with the verdict and a `Next:` line. Without `ux-design.md`, it does an audit with the heuristics only.
- `/ux-design` and `/ux-review` read the role and the route of the person from the dev-setup plugin. Without dev-setup, they use the defaults.

### Changed

- **Breaking.** The `## Design` section moves from `CLAUDE.md` to `.claude/rules/delivery.md`, the file of the project facts. Action required: none for a running project. The agent, the commands, and the tool skills still read the section in `CLAUDE.md` when `delivery.md` has none. The setup step offers to move it.
- **Breaking.** `ux-setup` is out of the `/` menu. It is the setup step of this plugin: `/setup` of dev-setup and the ux-design commands start it. Action required: use `/setup`, or `/ux-design`, which asks the setup questions at its first run.
- **Breaking.** `ux-practice` is out of the `/` menu. It is the method of the `ux-designer` agent. Action required: use `/ux-design` for the design of an item.
- `setupscan.py` reads the `## Design` section in `.claude/rules/delivery.md` first, then in `CLAUDE.md`. The new field `design_section_file` gives the file.
- The agent reads the mockup tool and the design-system source from the `## Design` section, in the file where it is.

## [0.4.0] - 2026-10-28

### Added

- A new-direction mode. When a request asks for a new approach, the agent makes 3 or 4 style directions as one-screen moodboards. Then it stops with `NEEDS_HUMAN`, so the owner chooses a direction before the concepts. The option rubric gets a Difference criterion, and at least one concept has Difference 3.
- A hard gate after mockup pass 1 in full mode. Pass 1 makes the key screens at 390 and 820 px in the default state. Pass 2 makes all states after the owner gives the OK. The agent skips a gate only when the task gives the choice or the OK of the owner.
- An Element inventory in the design: each element that shows on more than one screen has one home and one component. The mockups mark it with `data-element` and `data-region`. The critique gives one score for the set of screens.
- A Non-text contrast table in the design (WCAG 1.4.11).
- Icon and toggle rules in `ux-patterns`: `PAT-ICON-01` to `PAT-ICON-10`, `PAT-TOGGLE-01`, and `PAT-TOGGLE-02`. The rules say when to use an icon only, an icon with a label, or text. New references: `icons.md` (the research, with sources) and `platform-web.md` (the web values).
- New checker rules in `uxcheck.py`:
  - `system`: `SYS-NONTEXT` and `SYS-SURFACE`.
  - `design`: `DS-MODE`, `DS-DIRECTION`, `DS-INVENTORY`, and `DS-NONTEXT`.
  - `mockup`: `MK-WIDTH`, `MK-NONTEXT`, `MK-SURFACE`, `MK-REGION`, `MK-REGION-MISSING`, and `TELL-21` to `TELL-30` for icons and toggles.

### Changed

- `uxcheck.py mockup` renders each frame at 390, 820, and 1440 px. Before, it rendered at 1440 px only.
- `TELL-08`: an emoji or an icon-font ligature does not count as an accessible name.
- The README and `ux-setup` say to run `/reload-plugins` after the install. The agent file says how to run as a general-purpose agent.

### Fixed

- The `web-accessibility` checklist said that `uxcheck.py system` checks WCAG 1.4.11. It checked text contrast only. The checklist now names the new rules.
- `uxcheck.py` gives a clean error for a missing file.

## [0.3.1] - 2026-10-25

### Changed

- The `openpencil` skill imports the checked HTML mockups with `opimport.py`. For each state, the script measures the rendered mockup in a browser with the snapshot extractor of OpenPencil, and imports it with `op import:snapshot`. It names each frame `<screen> / <state>` and exports a PNG of each frame. Before, the skill only loaded `openpencil-design`, and each run made its own workaround. The HTML import of OpenPencil breaks CSS tables.

## [0.3.0] - 2026-10-25

### Added

- The `ux-setup` skill. It scans the project for the design tools, the tokens, the brand files, the languages, and the run command. Then it asks one round of questions and writes the `## Design` section of `CLAUDE.md`. Each line is marked `found` or `guess`.
- The `figma` skill, on top of the official Figma plugin. It reads in a fixed order and keeps a call budget for the plan and the seat (`figmamap.py count`). It maps the Figma variables to the project tokens (`figmamap.py map`). It writes mockups only in a draft or duplicate file.
- The `claude-design` skill. It reads a Claude Design System as the design-system source. It turns checked HTML mockups into a Design canvas with one artboard for each state (`html2dc.py`). It makes a Design System from DTCG tokens.
- The `openpencil` skill: a pointer to the `openpencil-design` skill, with a check of the skill, the `op` CLI, and the running app.
- The `brand-rules` skill: `DESIGN.md` in the section order of the DESIGN.md format, and `PRODUCT.md` with a Words table. Also DTCG 2025.10 tokens with a usage note and contrast pairs. `brandcheck.py` checks the tokens, converts them to CSS and to the Claude Design format, and finds banned words in the UI text.
- The `web-accessibility` skill: a WCAG 2.2 AA checklist for the design and for the build, and the status of the EAA and EN 301 549.
- `uxcheck.py review` walks the focus with the Tab key at 1440 px. New rules: `RV-FOCUS-VISIBLE`, `RV-FOCUS-TRAP`, `RV-FOCUS-OBSCURED`, `RV-FOCUS-ORDER`, `RV-TABINDEX`, and `RV-MOTION`. `--no-keys` skips them.

### Changed

- The `ux-designer` agent inherits the tools of the session, except NotebookEdit. Before, its tool list did not include the Artifact tool and the MCP tools of Figma and OpenPencil.
- Mockup mode always makes and checks the HTML mockups first. For Claude Design, Figma, or OpenPencil, it then loads the tool skill.
- Design mode and review mode use the `web-accessibility` skill. When the `## Design` section is missing, the agent asks for `ux-setup`.

## [0.2.0] - 2026-10-25

### Added

- Prototype mode of the `ux-designer` agent, and the `ux-prototype` skill. A prototype uses the shared `proto-shell/1` standard: the same header, toolbar, variants, states, sizes, and Test mode in each prototype. The skill ranks the open questions by risk, adds the failure states of the path, and writes a test plan from a template.
- Review mode of the agent, and the `ux-review` skill. A walk file makes each state of the built app with Playwright and fake server answers. The checker makes screenshots at 390, 820, and 1440 px, and runs axe-core and the tell checks. Each finding has a severity, an origin, and an owner.
- `uxcheck.py review` for the walk file.

### Changed

- The tell checks skip elements that the user cannot see (opacity 0, `aria-hidden`).

## [0.1.0] - 2026-10-24

### Added

- The `ux-designer` agent with a design mode and a mockup mode.
- The `ux-practice` skill: the four phases, the design spec with a source tag for each decision, and the UX decision log. Also evidence tags, opportunities, light mode, and the checker `uxcheck.py` (modes `design`, `mockup`, and `system`).
- The `ux-patterns` skill: decision tables for 12 needs, from lists and filters to empty states and overview screens.
- The `ui-craft` skill: the visual method in a fixed order, the option and mockup rubrics, and the list of AI tells. Also the foundation for a project without a design system, and the audit of an existing design system.
- The `ux-states` skill: the core states, one state for each error kind, the business states, and a stress list.
- An eval set in `evals/ux-design/` with three fixtures (strong, empty, and faulty design system), a runner, scores, determinism, and blind pairwise graders.
