# Changelog

This file records all notable changes to the test-stack plugin in the maikelsoft-skills marketplace.

The format follows [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/). The plugin uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.2.2] - 2026-12-21

### Changed

- The copy of `references/language.md` in each skill follows `shared/language.md` of dev-docs 2.2.0. Dutch text for end users uses the words of the product UI. New rules for Dutch spelling (woordenlijst.org, compounds), the decimal comma, dates, and one form of "je" or "u" in a document.

## [1.2.1] - 2026-12-16

### Changed

- `dotnet-testing`: `SKILL.md` is shorter, under 20,000 bytes. After a compaction, Claude Code keeps only the first 5,000 tokens of a skill. The defaults table moved to `references/decisions.md`, section "Defaults". Each rule is still in the skill.

## [1.2.0] - 2026-12-11

### Changed

- The minimum Python version is now 3.12. Python 3.9 and 3.10 get no security updates. CI tests the scripts on Python 3.12 and 3.15.
- `playwright`: use Node.js 24 or later. Node.js 22 gets no updates after April 2027. Node.js 26 is the current LTS.
- `dotnet-testing`, `reqnroll`, `migrate-fluentassertions`: .NET 11 (SDK 11.0.101) is the default for new test projects. The new `dotnet-testing/references/net10.md` has the differences for .NET 10. xunit.v3 4.0.4, Microsoft.AspNetCore.Mvc.Testing 11.0.1, TimeProvider.Testing 11.1.0, Stryker.NET 5.2.0, and postgres:18.7-alpine.
- `playwright`: Playwright 1.66.0 for TypeScript, with its three breaking changes. Microsoft.Playwright 1.65.2 for .NET, because NuGet has no 1.66 yet. @playwright/mcp 0.0.87 and @playwright/cli 0.1.26.

## [1.1.0] - 2026-11-21

### Added

- `playwright`: browser tests with Playwright 1.65. It has one guide for Playwright Test in TypeScript and one for Playwright for .NET with MSTest 4 or xUnit v3. A third guide covers Playwright MCP and `playwright-cli` for coding agents. It covers locators, web-first assertions, a sign-in setup project, test data, and the app under test with `UseKestrel(0)` and `StartServer()`. Browser settings on Microsoft.Testing.Platform, traces, and CI are in it too.
- `playwright`, MSTest 4: the skill uses `Microsoft.Playwright.MSTest.v4`. The old package builds, but the run finds 0 tests.
- `reqnroll`: acceptance tests with Reqnroll 3 on MSTest 4 or xUnit v3, with the Gherkin rules. It covers declarative steps, context injection, and a browser context for each scenario with a trace only for a failed scenario. It also covers the move from SpecFlow.

### Changed

- `dotnet-testing` covers xUnit v3 4.x next to MSTest 4. It reads the framework of the project and uses the matching guide. A new project still uses MSTest 4. The xUnit guide has the move from xUnit v2.
- `dotnet-testing`: MSTest 4.5.3. A `DataRow` value for a `decimal` parameter fails at run time, also an `int` value without a warning. The skill gives the forms that work. Also new: analyzers MSTEST0084 to 0089, and `dotnet test --no-build` on Microsoft.Testing.Platform.

## [1.0.0] - 2026-11-18

The first version. The skills come from dev-stack 1.3.0.

### Added

- `dotnet-testing`: moved from dev-stack 1.3.0 without a change to its rules.
- `migrate-fluentassertions`: moved from dev-stack 1.3.0 without a change to its rules.

[Unreleased]: https://github.com/Charmedme/maikelsoft-skills/compare/test-stack-v1.2.1...HEAD
[1.2.1]: https://github.com/Charmedme/maikelsoft-skills/compare/test-stack-v1.2.0...test-stack-v1.2.1
[1.2.0]: https://github.com/Charmedme/maikelsoft-skills/compare/test-stack-v1.1.0...test-stack-v1.2.0
[1.1.0]: https://github.com/Charmedme/maikelsoft-skills/compare/test-stack-v1.0.0...test-stack-v1.1.0
[1.0.0]: https://github.com/Charmedme/maikelsoft-skills/releases/tag/test-stack-v1.0.0
