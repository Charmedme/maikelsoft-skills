# Changelog

This file records all notable changes to the frontend-stack plugin in the maikelsoft-skills marketplace.

The format follows [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/). The plugin uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.2.1] - 2026-12-21

### Changed

- The copy of `references/language.md` in each skill follows `shared/language.md` of dev-docs 2.2.0. Dutch text for end users uses the words of the product UI. New rules for Dutch spelling (woordenlijst.org, compounds), the decimal comma, dates, and one form of "je" or "u" in a document.

## [1.2.0] - 2026-12-11

### Changed

- The minimum Python version is now 3.12. Python 3.9 and 3.10 get no security updates. CI tests the scripts on Python 3.12 and 3.15.
- `angular`: Angular 22.3.3 with TypeScript 6.0 (Angular does not support TypeScript 7), angular-eslint 22.8.0, axe-core 4.14.1, and Vitest 5.1.2. Angular 21 is in LTS until June 2027, and Angular 20 has no support since 2026-11-28: the skill tells the human and advises Angular 22.
- `web-security`: the lists are checked again on 2026-12-11. OWASP Top 10 2025, ASVS 5.0.0, and CWE Top 25 2025 are still current.
- `webmcp`: the draft of 2026-12-08 (`getTools()`, `waitForToolsUntil()`), @w3c/webmcp-polyfill 0.2.2, and webmcp-types 0.2.1.

## [1.1.1] - 2026-11-21

### Changed

- The description of `angular` sends end-to-end tests with Playwright to `test-stack:playwright`.

## [1.1.0] - 2026-11-19

### Added

- `webmcp` (preview): tools for browser agents with WebMCP. Covers the feature check, `document.modelContext.registerTool` with an `AbortSignal`, and tool design and hints. Also a confirmation that the agent cannot complete itself, the built-in API of Angular 22, and the W3C polyfill on request. The API is a Community Group draft and can change.

### Changed

- `angular` sends browser security to `frontend-stack:web-security`, and tools for browser agents to `webmcp`.

## [1.0.0] - 2026-11-18

The first version. The skills come from dev-stack 1.3.0.

### Added

- `angular`: moved from dev-stack 1.3.0 without a change to its rules.
- `web-security`: the browser part of `dev-stack:secure-coding`, with the reference `frontend.md` and the tool rules `SC-TS-*` and `SC-NG1-TRUST-HTML`.
- `modern-web`: sends HTML, CSS, and client-side JavaScript work to Modern Web Guidance of Google Chrome. It starts that skill when it is installed, and else gives the install command and uses its `npx` search. It holds no web guidance of its own.

[Unreleased]: https://github.com/Charmedme/maikelsoft-skills/compare/frontend-stack-v1.2.0...HEAD
[1.2.0]: https://github.com/Charmedme/maikelsoft-skills/compare/frontend-stack-v1.1.1...frontend-stack-v1.2.0
[1.1.1]: https://github.com/Charmedme/maikelsoft-skills/compare/frontend-stack-v1.1.0...frontend-stack-v1.1.1
[1.1.0]: https://github.com/Charmedme/maikelsoft-skills/compare/frontend-stack-v1.0.0...frontend-stack-v1.1.0
[1.0.0]: https://github.com/Charmedme/maikelsoft-skills/releases/tag/frontend-stack-v1.0.0
