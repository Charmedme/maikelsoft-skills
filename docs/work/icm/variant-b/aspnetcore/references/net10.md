# ASP.NET Core 10 and .NET 10

Read this file when the project targets `net10.0`. Read it also for `net9.0` and `net8.0`, with the limits of the version gate in `SKILL.md`. The rules of `SKILL.md` apply, except the rules in this file.

## Contents

- Status and advice
- Rules that are different
- Packages on net10.0
- What the move to .NET 11 changes

## Status and advice

- .NET 10 is an LTS release. The current version is runtime 10.0.16 with SDK 10.0.405, a security release of 2026-12-08. The app must run on 10.0.16 or later: check the base image tag (`mcr.microsoft.com/dotnet/aspnet:10.0`) and the runtime in CI.
- Support for .NET 10 ends on 2028-11-14, the same day as .NET 11.
- .NET 8 and .NET 9 are out of support since 2026-11-10 and get no security fixes. Tell the human, and advise the move to the current version. Until the move, use this file without `AddValidation` (rule 24). Also leave out the .NET 10 behavior of rules 9, 22, and 34.
- Tell the human in the report that .NET 11 is the current version, and advise the move. The steps are in `dev-stack:dotnet-11`. Do the move only when the task asks for it (stack rule 1).
- Stay on `net10.0` for now when the API uses `Asp.Versioning.OpenApi` with an OpenAPI document. Version 10.2.3 allows only `Microsoft.OpenApi` below 3.0, and ASP.NET Core 11 needs 3.x (`dev-stack:aspnetcore-openapi`).

## Rules that are different

| Rule of `SKILL.md` | On `net10.0` |
|------------------|--------------|
| 6 | No async options validation: `IAsyncValidateOptions<T>` does not exist. Do an I/O check at the start in `StartAsync` of a hosted service, or in a readiness health check. |
| 24 | `[ValidatableType]` and `[SkipValidation]` of `Microsoft.Extensions.Validation` are experimental and give the error ASP0029: suppress it at the attribute with a reason (`#pragma warning disable ASP0029`). A project with `.razor` files is different for `[ValidatableType]`: the Razor SDK adds its own internal copy and a global using. There, write the attribute without `using Microsoft.Extensions.Validation;`. Then ASP0029 does not occur, and that extra using gives CS0104 (an ambiguous reference). `[SkipValidation]` needs the suppression in each project (tested on SDK 10.0.405). No async validation attributes and no built-in localization of the messages. |
| 33 | No `[ShortCircuit]` attribute. Use `.ShortCircuit()` on the endpoint. |
| 35 | When a `BackgroundService` fails, the host stops, but `RunAsync` returns normally (tested on runtime 10.0.16). The exit code can be 0. Set the exit code yourself when the orchestrator must see the failure. |
| 41 | The `ConcurrencyLimiter` middleware is a separate package and obsolete (CS0618). Do not add it. Use the concurrency policy of the rate limiter, as on `net11.0` (`references/pipeline-wiring.md`). |
| 43 | `Microsoft.AspNetCore.OpenApi` 10 writes OpenAPI 3.1 with `Microsoft.OpenApi` 2.x. |
| 44 | The 9 `Microsoft.Extensions.*` libraries are packages on `net10.0`. Keep their references. |
| 45 | `Microsoft.Extensions.Http.Resilience` 10.11.1, or 11.1.0 (it has a `net10.0` asset). |
| 46 | `JwtBearer` 10.0.16 brings `Microsoft.Bcl.Cryptography` 10.0.2 too. Pin `Microsoft.Bcl.Cryptography` 10.0.16. |
| 47 | The hosting `Activity` has no HTTP server tags by default. `OpenTelemetry.Instrumentation.AspNetCore` adds them. |

The other rules of `SKILL.md` are the same on `net10.0`. The code of `references/program-template.md` and of the parts in its index compiles on `net10.0` with the package versions of the next section.

## Packages on net10.0

```xml
<ItemGroup>
  <PackageVersion Include="Microsoft.AspNetCore.OpenApi" Version="10.0.16" />
  <PackageVersion Include="Microsoft.Extensions.Http.Resilience" Version="10.11.1" />
  <PackageVersion Include="Microsoft.AspNetCore.Authentication.JwtBearer" Version="10.0.16" />
  <!-- Transitive pin (CentralPackageTransitivePinningEnabled): CVE-2026-128145 in 10.0.2. -->
  <PackageVersion Include="Microsoft.Bcl.Cryptography" Version="10.0.16" />
</ItemGroup>
```

- The `Microsoft.AspNetCore.*` and `Microsoft.Extensions.*` packages of the runtime use the runtime version (10.0.16).
- `global.json` pins SDK `10.0.405` (`dev-stack:csharp`, `references/net10.md`).

## What the move to .NET 11 changes

These changes happen at the move. The steps are in `dev-stack:dotnet-11`.

- `RunAsync` throws when a `BackgroundService` fails. A test that expects a normal return fails.
- An app that still calls `UseConcurrencyLimiter()` does not build (CS1061).
- The OpenAPI document moves to OpenAPI 3.2 and `Microsoft.OpenApi` 3.x. Transformers and snapshot tests change.
- Kestrel rejects HTTP/2 and HTTP/3 requests with connection-specific headers.
- A reference to one of the 9 shared framework libraries gives NU1510.
