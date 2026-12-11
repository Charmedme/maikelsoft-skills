# .NET 10 test projects

Read this file when the test project targets `net10.0`. Read it also for `net9.0` and `net8.0`. The rules of `SKILL.md` apply, except the rules in this file.

## Contents

- Status and advice
- Packages and settings that are different
- global.json on net10.0
- .NET 8 and .NET 9
- Build check

## Status and advice

- .NET 10 is an LTS release. The current version is runtime 10.0.16 with SDK 10.0.405, a security release of 2026-12-08. SDK 10.0.405 also fixes CVE-2026-136567, a bypass of NuGet package source mapping. Update the SDK on each build agent.
- Support for .NET 10 ends on 2028-11-14. Support for .NET 11 ends on the same day.
- Tell the human in the report that .NET 11 is the current version, and advise the move (`dev-stack:dotnet-11`). Do the move only when the task asks for it (stack rule 1).
- A test project must target the same .NET version as the project under test, or a later one.

## Packages and settings that are different

| Item | `net11.0` (`SKILL.md`) | `net10.0` |
|------|------------------------|-----------|
| `global.json` SDK | `11.0.101` | `10.0.405` |
| `Microsoft.AspNetCore.Mvc.Testing` | 11.0.1 | 10.0.16. Version 11.0.1 has only a `net11.0` asset, and the restore fails on `net10.0`. |
| `Microsoft.Extensions.TimeProvider.Testing` | 11.1.0 | 10.11.1. Version 11.1.0 also has a `net10.0` asset and works too. |
| Test configuration in `WebApplicationFactory` | `UseSetting` or `ConfigureWebApplicationBuilder` | `UseSetting` only. `ConfigureWebApplicationBuilder` does not exist in version 10. |
| `dotnet test --timeout` and `--maximum-failed-tests` | Apply to the whole run | Go to each test app as MTP options. Each app counts on its own. |
| `DOTNET_TEST_RUNNER` environment variable | Selects the runner for one session | Not on SDK 10. Use the runner in `global.json`. |

MSTest 4.5.3, `xunit.v3` 4.0.4, FluentAssertions 7.2.2, AwesomeAssertions 9.6.0, NSubstitute 6.2.0, Testcontainers 4.17.0, and Respawn 7.0.0 are the same on `net10.0` and `net11.0`.

## global.json on net10.0

```json
{
  "sdk": {
    "version": "10.0.405",
    "rollForward": "latestFeature"
  },
  "msbuild-sdks": {
    "MSTest.Sdk": "4.5.3"
  },
  "test": {
    "runner": "Microsoft.Testing.Platform"
  }
}
```

The SDK 10 also refuses the VSTest path for an MTP project. Keep the `test` section.

## .NET 8 and .NET 9

- .NET 8 and .NET 9 are out of support since 2026-11-10. They get no security fixes. Tell the human, and advise the move to .NET 11.
- MSTest 4 and `xunit.v3` 4.x still run on `net8.0` and `net9.0`. MSTest 5 drops them. xUnit plans to drop them in version 5.
- `Microsoft.AspNetCore.Mvc.Testing` 8.x and 9.x get no fixes. `UseKestrel(0)` and `StartServer()` exist only in version 10 and later.

## Build check

On 2026-12-11, the projects of `examples/` ran on SDK 10.0.405 with `net10.0`, `Microsoft.AspNetCore.Mvc.Testing` 10.0.16, `Microsoft.Extensions.TimeProvider.Testing` 10.11.1, and `Npgsql` 10.0.4. The build had 0 warnings with `-warnaserror`, and all 54 tests passed against a real Docker daemon.
