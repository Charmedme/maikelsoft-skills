# Profiles

Read this file in step 1. It gives the profiles, the questions to ask, and the pins. The design values are in `site-rules.md`.

## Contents

- The profiles
- Where the profiles differ
- Sidebar sections
- The questions of step 2
- Pins (step 3 and Upgrade)

## The profiles

Both profiles use Starlight on Astro, with the exact pins of `assets/versions.json`. Select the profile from the doc set: `docs/_meta/manual/` gives `manual`, and `docs/_meta/developer/` gives `developer`. Ask only when the request and the repository fit both.

| Profile | Reader | Default for | `scaffold.py` |
|---|---|---|---|
| `manual` | A person who uses the product | A user manual or help centre | `--profile manual` |
| `developer` | A developer who integrates with the API, SDK, or product | Developer docs | `--profile developer` |

This version has no Scalar page for the API reference and no static profile without Node. For a developer site, the API reference is the reference pages that `doc-manual` writes. For a project that forbids Node, say that this version cannot make the site, and stop.

## Where the profiles differ

| Aspect | manual | developer |
|---|---|---|
| Body text | 18 px, line height 1.7 | 16 px, line height 1.7 |
| Line length | 60-75 characters (`max-width: 68ch`, about 680 px at 18 px) | Up to 85 characters |
| Text column | 680 px | 720 px |
| Start page | "Waar begin je?" (with "u": "Waar begint u?"): cards for each task or role, in the first screen at 390 px | Quickstart card first, then guides, API reference, SDKs, changelog |
| Signature element | The task path: numbered circles on a 2 px line | The first call card: a request and its response in the hero |
| Page actions | Check date, "Klopt er iets niet?" link | Last updated, edit link, copy page as Markdown |
| Extra parts | Glossary, print CSS | Code tabs, `llms.txt`, last-updated date from the Git history |

The pronoun of the Dutch start page comes from `pronoun` in `style.md`. `scaffold.py` reads it from `--meta`, or takes `--pronoun je|u`.

## Sidebar sections

The scaffold makes one sidebar group for each section folder that has pages. The scaffold uses this order:

| Profile | Folders (Dutch source) | Folders (English source) |
|---|---|---|
| `manual` | zo-werkt-het, aan-de-slag, processen, taken, beheer, naslag, problemen-oplossen, wat-is-er-nieuw, over | how-it-works, get-started, processes, tasks, administration, reference, troubleshooting, whats-new, about |
| `developer` | aan-de-slag, concepten, handleidingen, api-naslag, sdks, fouten-en-limieten, wijzigingen, migratiehandleidingen, ondersteuning | get-started, concepts, guides, api-reference, sdks, errors-and-limits, changelog, migration-guides, support |

A new section after the scaffold needs one line in `astro.config.mjs`, or a new run of `scaffold.py` with `--force`.

## The questions of step 2

Ask the open questions in one message, each with the recommended answer. Take an answer that `style.md` already has, and do not ask it again. Write the answers in the Design table of `docs/_meta/<set>/style.md`, and the other answers in the report.

| Question | Recommended answer | Goes to |
|---|---|---|
| Profile | From the meta folder of the set | `profile` in Design, `--profile` |
| Languages and the source language | `languages` and `source_language` of `style.md` | `--lang nl|en|both`, `--source` |
| Dutch pronoun | `pronoun` of `style.md`, else `je` | `--pronoun` |
| Public or internal | Public | The report: an internal site needs a host with sign-in, which the person sets up at the deploy |
| Versions | One version. Versions only when two major versions are live | The report |
| Brand colour | The accent of `DESIGN.md` or `tokens.json`, else #1F4FD1 | `accent` in Design, `--accent` |
| Font | Inter. Atkinson Hyperlegible Next for readers with low vision | `font` in Design, `--font` |
| Analytics | None | `analytics` in Design. A tool for analytics is a request to another host (A27), so it needs a decision of the owner |
| Who approves the design | The owner of the doc set | The G-design row of `approvals.md` |
| Site URL, owner, error report link, edit link | From the repository | `--site-url`, `--owner`, `--report-url`, `--repo-url` |

## Pins (step 3 and Upgrade)

`assets/versions.json` has the exact version, the URL, and the fetch date of each package, tool, and CI action. The scaffold writes these pins into `package.json` and the workflows. Do not change `versions.json` of the skill. An upgrade changes the pins of one site.

1. For each package of the profile, fetch the URL of `versions.json` with `WebFetch`. For an npm package, `https://registry.npmjs.org/<name>/latest` gives only the latest version.
2. Write a Pins table in the report: package, pin, latest version, URL, and fetch date.
3. Keep each pin in Set up mode. A newer version is a candidate for the Upgrade mode.

In Upgrade mode, for each package to upgrade:

1. Fetch the release notes. Write the breaking changes and the URL in the report.
2. Ask G-upgrade for the package, with the old and the new version.
3. After yes, set the exact new version in `package.json` of the site. Run `npm install` (the person approves the command) and `npm run build`. The build runs `check-i18n.mjs`, which finds a renamed UI key.
4. Run step 6 and step 7 again, because a new Starlight version can change the look.
