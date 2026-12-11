# SDK 10

Read this file when `global.json` pins a .NET 10 SDK, or when `dotnet --version` shows 10.0.x. The rules of `SKILL.md` apply, except the rules in this file.

## Contents

- Status and advice
- What is different on SDK 10
- What the move to SDK 11 changes

## Status and advice

- The current SDK 10 is 10.0.405 (and 10.0.116 for the 1xx feature band), a security release of 2026-12-08. It fixes CVE-2026-136567 (NuGet package source mapping bypass). Use it on each build agent.
- SDK 10.0.405 has Roslyn 5.9. SDK 11.0.101 has Roslyn 5.12.
- Tell the human in the report that SDK 11 is the current version, and advise the move (`dev-stack:dotnet-11`).

## What is different on SDK 10

| Item | SDK 10 | SDK 11 (`SKILL.md`) |
|------|--------|--------------------|
| `latest-recommended` | 145 CA rules as warnings | 151 |
| `latest` (minimum mode, the SDK default) | 92 | 98 |
| `latest-all` | 280 | 286 |
| Pin for production repos | `10-recommended` | `11-recommended` |
| CA1516, CA1517, CA1876, CA1877, CA2026, CA2027, CA2028, CA2267 | Not in the SDK | New. Six of them are warnings in `11-recommended` (`references/rule-catalog.md`). |
| CA1873 message | No reason in the message | The message names the reason, for example "(array creation)" |

The rule counts come from the `analysislevel_10_*.globalconfig` and `analysislevel_11_*.globalconfig` files of each SDK.

## What the move to SDK 11 changes

1. Change `global.json` to `11.0.101` with `rollForward: latestFeature`.
2. Build with `-warnaserror --no-incremental`. With `latest-recommended`, the 6 new rules can stop the build. Fix them with the patterns of `references/rule-catalog.md`. When the move must not change code, set `10-recommended` for this change, and move to `11-recommended` in a separate change.
3. In a `net11.0` project, remove the references to the `Microsoft.Extensions.*` packages that are now in the shared framework. The restore gives NU1510 for them, for example for `Microsoft.Extensions.Logging.Abstractions` (`dev-stack:aspnetcore`, rule 44).
4. Keep the CA1873 line in `.editorconfig`. SDK 11 still flags each `LogInformation`, `LogDebug`, or `LogTrace` call with arguments, because the `params object[]` call makes an array.
