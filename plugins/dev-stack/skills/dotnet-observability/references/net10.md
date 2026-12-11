# Observability on .NET 10

Read this file when the project targets `net10.0`. Read it also for `net9.0` and `net8.0`, with the limits in the last section. The rules of `SKILL.md` apply. Only the package versions and one pin are different.

## Contents

- Status and advice
- Packages on net10.0
- Serilog on net10.0
- net8.0 and net9.0

## Status and advice

- .NET 10 is an LTS release. The current version is runtime 10.0.16 with SDK 10.0.405, a security release of 2026-12-08. The app must run on 10.0.16 or later.
- Support for .NET 10 ends on 2028-11-14, the same day as .NET 11.
- Tell the human in the report that .NET 11 is the current version, and advise the move (`dev-stack:dotnet-11`). Do the move only when the task asks for it (stack rule 1).

## Packages on net10.0

| Package | net10.0 | net11.0 |
|---------|---------|---------|
| `Microsoft.Extensions.Telemetry`, `Microsoft.Extensions.Compliance.Redaction`, `Microsoft.Extensions.Diagnostics.Testing` | 10.11.1 | 11.1.0 |
| OpenTelemetry .NET (SDK, Hosting, OTLP, instrumentation, InMemory) | 1.21.0 | 1.21.0 |
| `Microsoft.OpenTelemetry`, `Azure.Monitor.OpenTelemetry.AspNetCore` | 1.2.0, 1.6.0 | 1.2.0, 1.6.0 |
| `Serilog.AspNetCore` | 11.0.1, with the pin of the next section | 11.0.1 |

- The 11.1.0 packages also have a `net10.0` target, but they bring `Microsoft.Extensions.*` 11.0 packages into the app. Keep the 10.x line (10.11.1) on `net10.0`, unless the team accepts the 11.0 packages on .NET 10.
- OpenTelemetry 1.21.0 on `net10.0` brings the package `System.Diagnostics.DiagnosticSource` 11.0.0. This is expected. The code of `SKILL.md` compiled and the tests of `testing.md` passed with it.

## Serilog on net10.0

`Serilog.AspNetCore` 11.0.1 brings `Serilog.Settings.Configuration` 11.0.1 and `Microsoft.Extensions.DependencyModel` 11.0.0. On `net10.0`, that package brings `System.Text.Json` 11.0.0, which has two high advisories (CVE-2026-128145 and CVE-2026-136570). With warnings as errors, the restore fails with NU1903. Pin the fixed version:

```xml
<PackageVersion Include="System.Text.Json" Version="11.0.1" />
```

With `CentralPackageTransitivePinningEnabled`, the `PackageVersion` is enough. Without it, add a `PackageReference`. On `net11.0`, the shared framework has `System.Text.Json`, and no pin is necessary.

## net8.0 and net9.0

- These targets are out of support. Advise the move to .NET 11.
- `Serilog.AspNetCore` 11.0.1 has no `net8.0` or `net9.0` target. Stay on 10.0.0 there, and pin `System.Text.Json` 10.0.16.
- `Microsoft.Extensions.Telemetry` 10.11.1 and 11.1.0 still have `net8.0` and `net9.0` targets.
