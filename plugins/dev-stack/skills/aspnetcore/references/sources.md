# Sources: aspnetcore

The author checked all facts on 2026-10-16, unless a line says otherwise. The last check is in the section "Checked on 2026-12-11". On 2026-10-16, the author compiled the code with .NET SDK 10.0.402, `Microsoft.Extensions.Http.Resilience` 10.11.0, `Microsoft.AspNetCore.OpenApi` 10.0.13, `Microsoft.AspNetCore.Authentication.JwtBearer` 10.0.13, and `FluentValidation.DependencyInjectionExtensions` 12.2.0.

## Contents

- Versions and support
- Host, DI, options
- Endpoints, errors, validation
- HTTP and resilience
- Pipeline and wiring
- .NET 11
- Checked in this session
- Checked on 2026-11-19
- Checked on 2026-12-11
- Credits

## Versions and support

- .NET support policy (.NET 10 LTS and .NET 11 STS to 2028-11-14. .NET 8 and 9 ended on 2026-11-10): https://dotnet.microsoft.com/en-us/platform/support/policy/dotnet-core
- Release metadata: https://builds.dotnet.microsoft.com/dotnet/release-metadata/10.0/releases.json and https://builds.dotnet.microsoft.com/dotnet/release-metadata/11.0/releases.json
- Breaking changes in ASP.NET Core 11: https://learn.microsoft.com/aspnet/core/breaking-changes/11/overview
- Breaking changes in .NET 11: https://learn.microsoft.com/dotnet/core/compatibility/11
- `IAsyncValidateOptions<TOptions>.ValidateAsync`: https://learn.microsoft.com/dotnet/api/microsoft.extensions.options.iasyncvalidateoptions-1.validateasync?view=net-11.0
- Breaking changes in .NET 10: https://learn.microsoft.com/dotnet/core/compatibility/10
- Breaking changes in ASP.NET Core 10: https://learn.microsoft.com/aspnet/core/breaking-changes/10/overview
- What is new in ASP.NET Core 10: https://learn.microsoft.com/aspnet/core/release-notes/aspnetcore-10.0

## Host, DI, options

- Generic Host and shutdown: https://learn.microsoft.com/aspnet/core/fundamentals/host/generic-host
- DI overview and scope validation: https://learn.microsoft.com/dotnet/core/extensions/dependency-injection/overview
- Scoped services in a BackgroundService: https://learn.microsoft.com/dotnet/core/extensions/scoped-service
- BackgroundService change in .NET 10: https://learn.microsoft.com/dotnet/core/compatibility/extensions/10.0/backgroundservice-executeasync-task
- Options pattern: https://learn.microsoft.com/dotnet/core/extensions/options
- Options validation source generator: https://learn.microsoft.com/dotnet/core/extensions/options-validation-generator
- Null values in configuration (.NET 10): https://learn.microsoft.com/dotnet/core/compatibility/extensions/10.0/configuration-null-values-preserved
- Safe storage of app secrets: https://learn.microsoft.com/aspnet/core/security/app-secrets

## Endpoints, errors, validation

- APIs overview (minimal APIs or controllers): https://learn.microsoft.com/aspnet/core/fundamentals/apis
- Minimal API validation: https://learn.microsoft.com/aspnet/core/fundamentals/minimal-apis#validation-support-in-minimal-apis
- Validation in ASP.NET Core: https://learn.microsoft.com/aspnet/core/fundamentals/validation
- Minimal API filters: https://learn.microsoft.com/aspnet/core/fundamentals/minimal-apis/min-api-filters
- Error handling in APIs: https://learn.microsoft.com/aspnet/core/fundamentals/error-handling-api
- IExceptionHandler diagnostics change (.NET 10): https://learn.microsoft.com/aspnet/core/breaking-changes/10/exception-handler-diagnostics-suppressed
- JSON web defaults: https://learn.microsoft.com/dotnet/standard/serialization/system-text-json/configure-options
- WithOpenApi deprecated (ASPDEPR002): https://learn.microsoft.com/aspnet/core/diagnostics/aspdepr002
- FluentValidation 12 and the deprecated ASP.NET Core package: https://github.com/FluentValidation/FluentValidation, https://www.nuget.org/packages/FluentValidation.AspNetCore
- Andrew Lock, "Is the result pattern worth it?" (2024-10-29): https://andrewlock.net/working-with-the-result-pattern-part-4-is-the-result-pattern-worth-it

## HTTP and resilience

- HTTP resilience: https://learn.microsoft.com/dotnet/core/resilience/http-resilience
- HttpClient guidelines: https://learn.microsoft.com/dotnet/fundamentals/networking/http/httpclient-guidelines
- IHttpClientFactory: https://learn.microsoft.com/dotnet/core/extensions/httpclient-factory
- HttpClient timeouts and TimeoutRejectedException: https://learn.microsoft.com/microsoft-cloud/dev/dev-proxy/concepts/dotnet-httpclient-timeouts
- HttpStandardResilienceOptions: https://learn.microsoft.com/dotnet/api/microsoft.extensions.http.resilience.httpstandardresilienceoptions
- Package data (versions, dependencies, licenses): https://api.nuget.org/v3-flatcontainer/

## Pipeline and wiring

- Middleware order: https://learn.microsoft.com/aspnet/core/fundamentals/middleware/
- Kestrel security considerations: https://learn.microsoft.com/aspnet/core/fundamentals/servers/kestrel/security-considerations
- KnownNetworks obsolete (ASPDEPR005): https://learn.microsoft.com/aspnet/core/breaking-changes/10/ipnetwork-knownnetworks-obsolete
- CORS: https://learn.microsoft.com/aspnet/core/security/cors
- Rate limiting: https://learn.microsoft.com/aspnet/core/performance/rate-limit
- Policy-based authorization: https://learn.microsoft.com/aspnet/core/security/authorization/policies
- JWT bearer configuration: https://learn.microsoft.com/aspnet/core/security/authentication/configure-jwt-bearer-authentication
- Health checks: https://learn.microsoft.com/aspnet/core/host-and-deploy/health-checks
- File uploads: https://learn.microsoft.com/aspnet/core/mvc/models/file-uploads

## .NET 11

- What is new in ASP.NET Core 11: https://learn.microsoft.com/aspnet/core/release-notes/aspnetcore-11
- Breaking changes in ASP.NET Core 11: https://learn.microsoft.com/aspnet/core/breaking-changes/11/overview
- Breaking changes in .NET 11: https://learn.microsoft.com/dotnet/core/compatibility/11
- RunAsync throws on a failed BackgroundService: https://learn.microsoft.com/dotnet/core/compatibility/extensions/11/ihost-runasync-stopasync-throw-backgroundservice-failure
- Synchronous access to async-validated options throws: https://learn.microsoft.com/dotnet/core/compatibility/extensions/11/async-options-validation-sync-access
- Microsoft.Extensions packages in the shared framework: https://learn.microsoft.com/dotnet/core/compatibility/extensions/11/extensions-in-shared-framework
- ConcurrencyLimiter removed: https://learn.microsoft.com/aspnet/core/breaking-changes/11/concurrencylimiter-removed. The page names ASP0025 for the obsolete warning. That is wrong: ASP0025 is "Use AddAuthorizationBuilder". The `[Obsolete]` attribute on `UseConcurrencyLimiter` in the release/8.0 source has no diagnostic ID, so the warning is CS0618 (checked 2026-10-27).
- Kestrel protocol compliance: https://learn.microsoft.com/aspnet/core/breaking-changes/11/kestrel-strict-protocol-compliance
- Hosting OpenTelemetry tags: https://learn.microsoft.com/aspnet/core/breaking-changes/11/http-activity-otel-semconv
- Microsoft.OpenApi 3.x: https://learn.microsoft.com/aspnet/core/breaking-changes/11/microsoft-openapi-3x

## Checked in this session

The author checked these facts again with a build or a run on 2026-10-16:

- The template builds with `-warnaserror` and `AnalysisLevel=latest-recommended`.
- A missing `Payment:BaseUrl` stops the start with `OptionsValidationException` (`ValidateOnStart`).
- With the fallback policy, `/healthz/live` returns 200 without a token, and an unknown path returns a 401 `application/problem+json` body with `traceId`.
- `AddValidation` validates positional record parameters with and without the `property:` target.
- A ternary of two `TypedResults` in a lambda without a declared return type fails with CS1678 and CS1661.
- `BuildServiceProvider()` in `Program.cs` gives ASP0000. The same call in an `AddX` extension method gives no warning.
- `.WithOpenApi()` gives ASPDEPR002, and `WebHost` gives ASPDEPR008, both as warnings in a default build.
- `DisableForUnsafeHttpMethods()` needs `using Microsoft.Extensions.Http.Resilience;` and gives no EXTEXP0001 diagnostic with version 10.11.0. The research said it was experimental: that is not true for 10.11.0.
- `RemoveAllResilienceHandlers()` gives EXTEXP0001 as an error with version 10.11.0.
- A client with a handler from `ConfigureHttpClientDefaults` and a second `AddStandardResilienceHandler` made 16 attempts against an always-failing handler. With `RemoveAllResilienceHandlers()` first, or with one handler, it made 4.
- The .NET 11 facts come from the RC 2 documentation pages listed in the ".NET 11" section.

## Checked on 2026-10-27

- .NET 10.0.14 and SDK 10.0.403 (2026-10-25, security release), .NET 11 RC 3: release metadata https://dotnetcli.blob.core.windows.net/dotnet/release-metadata/10.0/releases.json and the 11.0 file.
- `WebHostBuilder` gives ASPDEPR004, `WebHost` and `IWebHost` give ASPDEPR008: https://learn.microsoft.com/aspnet/core/breaking-changes/10/webhostbuilder-deprecated
- ASP.NET Core supports a `Startup` class, but Microsoft does not recommend it: https://learn.microsoft.com/aspnet/core/fundamentals/startup
- On nuget.org: Microsoft.AspNetCore.OpenApi, Microsoft.AspNetCore.Authentication.JwtBearer, and Microsoft.Extensions.Http.Polly 10.0.14. Microsoft.Extensions.Http.Resilience 10.11.0 and FluentValidation.DependencyInjectionExtensions 12.2.0 are still the latest.

## Checked on 2026-11-19

- .NET 10.0.15 and SDK 10.0.404 (2026-11-10, security release). .NET 11.0.0 and SDK 11.0.100 are GA since 2026-11-10: the same release metadata files.
- On nuget.org: Microsoft.AspNetCore.OpenApi 10.0.15 and 11.0.0. Microsoft.AspNetCore.OpenApi 11.0.0 depends on Microsoft.OpenApi `[3.11.0, 4.0.0)`. Asp.Versioning.OpenApi 10.2.3 is still the latest and allows Microsoft.OpenApi below 3.0 only. Microsoft.Extensions.Http.Resilience 11.0.0 exists for .NET 11.
- On SDK 11.0.100 (compile check of the stack split, phase 2): `app.UseConcurrencyLimiter()` and `services.AddConcurrencyLimiter()` give CS1061. `AddRateLimiter` with `RateLimitPartition.GetConcurrencyLimiter` and `UseRateLimiter` builds with 0 warnings.

## Checked on 2026-12-11

- .NET 11.0.1 with SDK 11.0.101, and .NET 10.0.16 with SDK 10.0.405 and 10.0.116 (2026-12-08, security release): the release metadata files.
- On nuget.org (flat container and registration API): Microsoft.AspNetCore.OpenApi 11.0.1 (depends on Microsoft.OpenApi `[3.11.0, 4.0.0)`) and 10.0.16. Microsoft.Extensions.Http.Resilience 11.1.0 (2026-12-08, assets for `net8.0` to `net11.0`) and 10.11.1 (2026-11-20). Microsoft.AspNetCore.Authentication.JwtBearer 11.0.1 and 10.0.16. Asp.Versioning.OpenApi 10.2.3 is still the latest, `net10.0` only, Microsoft.OpenApi `[2.7.5, 3.0.0)`.
- GHSA-jhxf-6qff-p2jg (CVE-2026-128145, 2026-12-10): Microsoft.Bcl.Cryptography up to 10.0.15 and 11.0.0 are vulnerable. `dotnet nuget why` showed the path JwtBearer, Microsoft.IdentityModel.Protocols.OpenIdConnect 8.19.2, Microsoft.IdentityModel.Tokens 8.19.2, Microsoft.Bcl.Cryptography 10.0.2. Microsoft.IdentityModel.Tokens 8.25.0 still depends on Microsoft.Bcl.Cryptography 10.0.2. https://github.com/advisories/GHSA-jhxf-6qff-p2jg
- Compile check on 2026-12-11 with `-warnaserror` and `AnalysisLevel latest-recommended`. The check ran on SDK 11.0.101 (`net11.0`, the 11.x packages) and on SDK 10.0.405 (`net10.0`, the 10.x packages). Each block of `program-template.md` (API, worker, and controller projects) builds with 0 warnings. So does each type and statement block of `hosting-di-options.md`, `endpoints-errors.md`, `http-resilience.md`, and `pipeline-wiring.md`. The async options validator builds on `net11.0` only (CS0246 on `net10.0`), as the file says. Without the pin of `Microsoft.Bcl.Cryptography`, the restore of the API project failed with NU1903 on both SDKs.
- `RemoveAllResilienceHandlers` still gives EXTEXP0001 with 11.1.0 and 10.11.1. `DisableForUnsafeHttpMethods` gives none.
- `[ShortCircuit]` on a handler method and `IAsyncValidateOptions<T>` build on SDK 11.0.101, and give CS0246 on `net10.0`. `options.AddConcurrencyLimiter` on `RateLimiterOptions` builds on both. `JsonSerializerDefaults.Strict` exists on both.
- A run on runtime 11.0.1: a failed `BackgroundService` makes `RunAsync` throw. On runtime 10.0.16, `RunAsync` returns normally.

## Credits

- github.com/dotnet/skills, skill `dotnet-webapi` (MIT, .NET team): the base for the endpoint rules. https://github.com/dotnet/skills. This skill paraphrases these parts:
  - `TypedResults` with a declared `Results<...>` type, and the ternary compile trap.
  - The status code table.
  - `sealed record` request and response types, and `DateTimeOffset` in contracts.
  - `AddValidation` for .NET 10 minimal APIs.
  - No Swashbuckle in new .NET 9+ projects.
  - An `IExceptionHandler` that logs before it returns `true`.
  - Strict JSON settings only for new projects.
- Not taken from `dotnet-webapi`: "an interface for each service" and "exception handlers in a `Middleware/` folder".
- The earlier own skill `dotnet-modern`: this skill includes its DI and options parts. Its language parts moved to `dev-stack:csharp`.
