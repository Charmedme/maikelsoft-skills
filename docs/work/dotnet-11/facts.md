# .NET 11 fact base

Status: history. The maintenance round of 2026-12-11 replaced the facts and the decision in this file. Now .NET 11 leads in the skills, and the fixtures use SDK 10.0.405. The skills hold the current versions.

Status: checked on 2026-11-27. This file is the fact base for two moves (owner decision of 2026-11-27). The stack skills get .NET 11 as the main version. The eval fixtures move to `net11.0` with SDK 11.0.100.

Each row gives its source. The column "Checked" gives the date of the check. "Measured" means a build on this machine with SDK 11.0.100 and runtime 11.0.0 from `~/.dotnet` (section "Measured on SDK 11.0.100"). The file `inventory.md` in this folder lists what must change.

## Contents

- Release and support
- Container images
- C# 15
- Runtime and libraries
- SDK and tools
- ASP.NET Core 11 and OpenAPI
- EF Core 11
- System.Text.Json and Microsoft.Extensions
- Packages
- Measured on SDK 11.0.100
- Packages without GA support for net11.0
- Corrections to the current skills
- Conflicts between sources and open points

## Release and support

| Fact | Source | Checked |
|------|--------|---------|
| .NET 11.0.0 is GA since 2026-11-10: runtime 11.0.0, ASP.NET Core 11.0.0, SDK 11.0.100, C# 15.0. The release is a security release with 22 CVEs. | [.NET 11 release metadata](https://builds.dotnet.microsoft.com/dotnet/release-metadata/11.0/releases.json), [11.0.0 release notes](https://github.com/dotnet/core/blob/main/release-notes/11.0/11.0.0/11.0.0.md), [GA announcement](https://github.com/dotnet/announcements/issues/497) | 2026-11-27 |
| .NET 11 is STS. Microsoft supports an STS release for two years (24 months). End of support: 2028-11-14. | [releases index](https://builds.dotnet.microsoft.com/dotnet/release-metadata/releases-index.json), [support policy](https://dotnet.microsoft.com/platform/support/policy/dotnet-core), [releases and support](https://learn.microsoft.com/dotnet/core/releases-and-support) | 2026-11-27 |
| .NET 10 is LTS. Latest patch 10.0.15 with SDK 10.0.404 and 10.0.115 (2026-11-10, security release). End of support: 2028-11-14, the same day as .NET 11. | [.NET 10 release metadata](https://builds.dotnet.microsoft.com/dotnet/release-metadata/10.0/releases.json), [lifecycle](https://learn.microsoft.com/lifecycle/products/microsoft-net-and-net-core) | 2026-11-27 |
| The patches before 10.0.15: 10.0.14 with SDK 10.0.403 (2026-10-25) and 10.0.13 with SDK 10.0.402 (2026-10-13). Both are security releases. | [.NET 10 release metadata](https://builds.dotnet.microsoft.com/dotnet/release-metadata/10.0/releases.json) | 2026-11-27 |
| .NET 8 (8.0.34) and .NET 9 (9.0.23) are out of support since 2026-11-10. | [releases index](https://builds.dotnet.microsoft.com/dotnet/release-metadata/releases-index.json) | 2026-11-27 |
| The release before GA was 11.0.0-rc.3 (SDK 11.0.100-rc.3, 2026-10-25). The release metadata gives C# 15.0 for RC 3 and GA, and C# 14.0 for RC 1 and RC 2. | [.NET 11 release metadata](https://builds.dotnet.microsoft.com/dotnet/release-metadata/11.0/releases.json) | 2026-11-27 |
| Visual Studio 18.12.0 includes .NET 11.0.0. The 11.0.0 notes list no known issues. | [11.0.0 release notes](https://github.com/dotnet/core/blob/main/release-notes/11.0/11.0.0/11.0.0.md), [known issues](https://github.com/dotnet/core/blob/main/release-notes/11.0/known-issues.md) | 2026-11-27 |
| This machine has SDK 10.0.400, 10.0.403, and 11.0.100, and runtime 10.0.11, 10.0.14, and 11.0.0. It does not have SDK 10.0.404 or runtime 10.0.15. | `ls ~/.dotnet/sdk ~/.dotnet/shared/Microsoft.NETCore.App` | 2026-11-27 |

## Container images

| Fact | Source | Checked |
|------|--------|---------|
| `aspnet:11.0`, `aspnet:11.0.0`, and `latest` point to `11.0.0-resolute` (Ubuntu 26.04). The amd64 digest of `11.0` and `11.0-resolute` is the same. | [aspnet tags](https://mcr.microsoft.com/v2/dotnet/aspnet/tags/list), [README.aspnet.md](https://github.com/dotnet/dotnet-docker/blob/main/README.aspnet.md) | 2026-11-27 |
| The 11.0 images have no `noble` tag. Variants: `11.0-resolute`, `11.0-resolute-chiseled` (also `-extra`, `-composite`, `-composite-extra`), `11.0-alpine` (`alpine3.24`), `11.0-azurelinux3.0`, `11.0-azurelinux4.0` (with `-distroless` variants). | [aspnet tags](https://mcr.microsoft.com/v2/dotnet/aspnet/tags/list) | 2026-11-27 |
| `sdk:11.0` and `sdk:11.0.100` point to Ubuntu 26.04 (resolute). There is also `sdk:11.0-aot`. | [sdk tags](https://mcr.microsoft.com/v2/dotnet/sdk/tags/list), [README.sdk.md](https://github.com/dotnet/dotnet-docker/blob/main/README.sdk.md) | 2026-11-27 |
| `aspnet:10.0` and `10.0.15` point to `10.0.15-noble` (Ubuntu 24.04). `10.0-noble-chiseled` and `10.0-resolute` exist. `sdk:10.0` points to `10.0.404` on noble. | [aspnet tags](https://mcr.microsoft.com/v2/dotnet/aspnet/tags/list), [README.aspnet.md](https://github.com/dotnet/dotnet-docker/blob/main/README.aspnet.md) | 2026-11-27 |
| Prerelease tags exist, for example `aspnet:11.0.0-rc.1` and `sdk:11.0.100-rc.1`. 11.0.0-rc.2 was a security release (CVE-2026-66822 and others). | [aspnet tags](https://mcr.microsoft.com/v2/dotnet/aspnet/tags/list), [.NET 11 release metadata](https://builds.dotnet.microsoft.com/dotnet/release-metadata/11.0/releases.json) | 2026-11-27 |
| The 11.0.0 container notes say "no container image changes" for GA. The default tag for a .NET 10 image became Ubuntu in .NET 10. | [11.0.0 containers.md](https://github.com/dotnet/core/blob/main/release-notes/11.0/11.0.0/containers.md), [default images use Ubuntu](https://learn.microsoft.com/dotnet/core/compatibility/containers/10.0/default-images-use-ubuntu) | 2026-11-27 |

## C# 15

C# 15 is the default language version for `net11.0` with SDK 11.0.100.

| Fact | Source | Checked |
|------|--------|---------|
| GA in C# 15: union types (`union`), closed hierarchies (`closed`), and collection expression arguments (`with(...)`). Also GA: extension indexers, labeled `break` and `continue`, and non-virtual static interface members on older runtimes. | [New in C# 15](https://learn.microsoft.com/dotnet/csharp/whats-new/csharp-15), [RC 1 C# notes](https://github.com/dotnet/core/blob/main/release-notes/11.0/preview/rc1/csharp.md) | 2026-11-27 |
| Still preview: memory safety. It needs `<LangVersion>preview</LangVersion>` and the feature flag `updated-memory-safety-rules`. The `unsafe(expr)` expression needs preview and `AllowUnsafeBlocks`. | [New in C# 15](https://learn.microsoft.com/dotnet/csharp/whats-new/csharp-15) | 2026-11-27 |
| Moved to C# 16: pointer types without an unsafe context, `safe` as a contextual keyword, and `unsafe` on more members. | [Compiler breaking changes after C# 14](https://learn.microsoft.com/dotnet/csharp/whats-new/breaking-changes/compiler%20breaking%20changes%20-%20dotnet%2011) | 2026-11-27 |
| The compiler has 8 breaking changes since C# 14. The list follows this table. | [Compiler breaking changes after C# 14](https://learn.microsoft.com/dotnet/csharp/whats-new/breaking-changes/compiler%20breaking%20changes%20-%20dotnet%2011) | 2026-11-27 |
| The rename to `@union` or `@closed` is necessary only in a type declaration context. An identifier with that name in other places still compiles. | Same source | 2026-11-27 |

Compiler breaking changes since C# 14:

- `union` in a type declaration context gives CS9370.
- `closed` in a type declaration context gives CS9380 or CS1519.
- `with(...)` as a collection expression element binds as constructor arguments. To call a method named `with`, write `@with(...)`.
- `(X.Y) when` in a switch arm parses as a constant pattern plus a `when` clause.
- `nameof(this.P)` in an attribute does not compile.
- Dynamic `&&` and `||` with an interface-typed left operand give CS7083.
- A `ref readonly` local function or delegate needs `InAttribute`, else CS0518.
- A collection expression of a span type has a declaration-block safe context.

## Runtime and libraries

| Fact | Source | Checked |
|------|--------|---------|
| CPU baseline for x86 and x64 is now x86-64-v2 (SSE4.2, POPCNT) on Linux, Windows, and macOS. An older CPU fails at start with "The current CPU is missing one or more of the baseline instruction sets." ReadyToRun code targets x86-64-v3 on Linux and Windows. | [Minimum hardware requirements](https://learn.microsoft.com/dotnet/core/compatibility/jit/11/minimum-hardware-requirements), [New in the .NET 11 runtime](https://learn.microsoft.com/dotnet/core/whats-new/dotnet-11/runtime) | 2026-11-27 |
| Arm64 on Linux: minimum unchanged (armv8.0-a). For Windows Arm64, two Learn pages do not agree (section "Conflicts between sources"). | Same sources | 2026-11-27 |
| Runtime async: turn it on with `<Features>runtime-async=on</Features>`, without `EnablePreviewFeatures`. Microsoft compiles the .NET libraries with it. .NET 11 removes `DOTNET_RuntimeAsync` and `UNSUPPORTED_RuntimeAsync`. To turn it off for a project, set `<UseRuntimeAsync>false</UseRuntimeAsync>`. | [New in the .NET 11 runtime](https://learn.microsoft.com/dotnet/core/whats-new/dotnet-11/runtime), [Preview 4 runtime notes](https://github.com/dotnet/core/blob/main/release-notes/11.0/preview/preview4/runtime.md) | 2026-11-27 |
| JIT: more bounds-check removal, devirtualization of generic virtual methods and default interface methods. Float conversions to small integer types now saturate. No GC feature change, only a start fix for machines with more than 1024 CPUs. | [New in the .NET 11 runtime](https://learn.microsoft.com/dotnet/core/whats-new/dotnet-11/runtime) | 2026-11-27 |
| The core libraries have behavior changes that can break tests. The list follows this table. | [Breaking changes in .NET 11](https://learn.microsoft.com/dotnet/core/compatibility/11) | 2026-11-27 |
| Networking: HttpClient metrics use observable counters. `SslStream` server AIA downloads are off by default. Uri parsing changed. | [Breaking changes in .NET 11](https://learn.microsoft.com/dotnet/core/compatibility/11) | 2026-11-27 |
| Cryptography: .NET 11 removes DSA on macOS. HKDF uses CNG on Windows. The Linux AIA fetch limit is 2. | [Breaking changes in .NET 11](https://learn.microsoft.com/dotnet/core/compatibility/11) | 2026-11-27 |
| Microsoft marks the breaking-change page "work in progress, not a complete list" (`ms.date` 2026-06-04, updated 2026-11-23). | [Breaking changes in .NET 11](https://learn.microsoft.com/dotnet/core/compatibility/11) | 2026-11-27 |

Behavior changes in the core libraries that can break tests:

- `DateOnly` and `TimeOnly` `TryParse` and `TryParseExact` throw `ArgumentException` for an invalid `DateTimeStyles` value or format. Before, they returned `false`.
- `Math.Round` and `MathF.Round` with digits round correctly. The last digit can change.
- `decimal` and `BigInteger` conversions from floating point round correctly.
- ZIP reads check CRC32. A damaged entry throws.
- `DeflateStream` and `GZipStream` write a header for an empty payload.
- Named mutexes default to user scope on Unix.
- `Environment.GetCommandLineArgs()[0]` keeps the apphost name.

## SDK and tools

| Fact | Source | Checked |
|------|--------|---------|
| `AnalysisLevel` default: it matches the target framework. For the newest released TFM of the SDK it is `latest`. SDK 11 fixes a bug: `AnalysisLevel=latest` used the .NET 9 rules. | [MSBuild properties](https://learn.microsoft.com/dotnet/core/project-sdk/msbuild-props), [New in the .NET 11 SDK](https://learn.microsoft.com/dotnet/core/whats-new/dotnet-11/sdk) | 2026-11-27 |
| Analyzer changes: CA1873 reports fewer cases and gives the reason. CA1515, CA1034, and CA1859 got fixes. New SDK warning NETSDK1235. The only new rule that is a warning by default: CA2267 (whitespace in file-based program directives). CA2026 and CA1876 are suggestions by default in .NET 11. | [New in the .NET 11 SDK](https://learn.microsoft.com/dotnet/core/whats-new/dotnet-11/sdk), [code analysis overview](https://learn.microsoft.com/dotnet/fundamentals/code-analysis/overview) | 2026-11-27 |
| Microsoft.CodeAnalysis.NetAnalyzers 11.0.100 is the analyzer package of this SDK (2026-11-10). | [nuget microsoft.codeanalysis.netanalyzers](https://api.nuget.org/v3-flatcontainer/microsoft.codeanalysis.netanalyzers/index.json) | 2026-11-27 |
| NuGet audit: `NuGetAuditMode` is `all` (direct and transitive) for `net10.0` and later, and `NuGetAuditLevel` is `low`. .NET 11 does not change these defaults. The NuGet notes for 11.0.0 say "no noteworthy changes" after RC 2. | [Auditing packages](https://learn.microsoft.com/nuget/concepts/auditing-packages), [11.0.0 nuget.md](https://github.com/dotnet/core/blob/main/release-notes/11.0/11.0.0/nuget.md) | 2026-11-27 |
| Package pruning is on by default for `net10.0` and later. These 9 libraries are now in the shared framework: `Microsoft.Extensions.Caching.Abstractions`, `Configuration.Abstractions`, `DependencyInjection.Abstractions`, `Diagnostics.Abstractions`, `FileProviders.Abstractions`, `Hosting.Abstractions`, `Logging.Abstractions`, `Options`, `Primitives`. A direct reference in a project that targets only `net11.0` gives NU1510. A project with `net10.0;net11.0` gets no NU1510. | [Extensions in the shared framework](https://learn.microsoft.com/dotnet/core/compatibility/extensions/11/extensions-in-shared-framework) | 2026-11-27 |
| The SDK has more breaking changes. The list follows this table. | [Breaking changes in .NET 11](https://learn.microsoft.com/dotnet/core/compatibility/11), [New in the .NET 11 SDK](https://learn.microsoft.com/dotnet/core/whats-new/dotnet-11/sdk) | 2026-11-27 |
| `dotnet test`: `global.json` `"test": {"runner": "Microsoft.Testing.Platform"}` (since SDK 10). `DOTNET_TEST_RUNNER` (`VSTest` or `Microsoft.Testing.Platform`) overrides `global.json` for the session. New MTP options: `--no-dependencies`, `--timeout` (exit code 3), `--maximum-failed-tests` (exit code 13), `--results-directory-layout per-module`. The xUnit v3 template uses MTP by default. VSTest mode still exists. | [New in the .NET 11 SDK](https://learn.microsoft.com/dotnet/core/whats-new/dotnet-11/sdk), [global.json](https://learn.microsoft.com/dotnet/core/tools/global-json), [dotnet test](https://learn.microsoft.com/dotnet/core/testing/unit-testing-with-dotnet-test) | 2026-11-27 |
| Containers: `dotnet test` in a container needs a writable VSTest artifacts directory. `dotnet publish` for containers supports multi-arch builds with Podman and `SOURCE_DATE_EPOCH`. | [Breaking changes in .NET 11](https://learn.microsoft.com/dotnet/core/compatibility/11), [New in the .NET 11 SDK](https://learn.microsoft.com/dotnet/core/whats-new/dotnet-11/sdk) | 2026-11-27 |

Other SDK breaking changes:

- Restore does not search the global packages folder for a higher version.
- NU1703 and NU5052 change.
- The NativeAOT CLI is on by default. `DOTNET_CLI_ENABLEAOT=false` turns it off.
- VSTest no longer ships Newtonsoft.Json.
- The template engine no longer supports `netstandard2.0`.
- `dnx` scripts bypass `global.json`.

## ASP.NET Core 11 and OpenAPI

| Fact | Source | Checked |
|------|--------|---------|
| New: automatic CSRF middleware, so the Blazor Web App template has no `UseAntiforgery()`. Also new: async validation, C# union support, OpenAPI 3.2 by default, and HTTP QUERY. Also new: Zstandard compression, native OpenTelemetry tracing, and an MCP server template. `[ValidatableType]` and `[SkipValidation]` are no longer experimental, so remove ASP0029 suppressions. | [New in ASP.NET Core 11](https://learn.microsoft.com/aspnet/core/release-notes/aspnetcore-11) | 2026-11-27 |
| ASP.NET Core 11 removes APIs and changes behavior. The lists follow this table. | [Breaking changes in ASP.NET Core 11](https://learn.microsoft.com/aspnet/core/breaking-changes/11/overview) | 2026-11-27 |
| OpenAPI: `Microsoft.AspNetCore.OpenApi` 11.0.0 depends on `Microsoft.OpenApi` `[3.11.0, 4.0.0)`. The default `OpenApiVersion` is `OpenApi3_2`. The document keeps all `ProducesResponseType` entries for one status code. The server URL has no trailing slash. | [nuspec microsoft.aspnetcore.openapi 11.0.0](https://api.nuget.org/v3-flatcontainer/microsoft.aspnetcore.openapi/11.0.0/microsoft.aspnetcore.openapi.nuspec), [OpenAPI 3.2 default](https://learn.microsoft.com/aspnet/core/breaking-changes/11/openapi-version-default-3-2), [Microsoft.OpenApi 3.x](https://learn.microsoft.com/aspnet/core/breaking-changes/11/microsoft-openapi-3x) | 2026-11-27 |
| `Microsoft.OpenApi` 3.11.1 is the newest GA (2026-11-16, assets `net8.0` and `netstandard2.0`). | [nuget microsoft.openapi](https://api.nuget.org/v3-flatcontainer/microsoft.openapi/index.json) | 2026-11-27 |
| Measured: `WithOpenApi` still compiles on ASP.NET Core 11 (fixture `review-aspnetcore-openapi-hard` with its `NoWarn` for ASPDEPR002). | Build on SDK 11.0.100 | 2026-11-27 |

ASP.NET Core 11 removes these APIs:

- The `ConcurrencyLimiter` middleware: `UseConcurrencyLimiter` and `AddConcurrencyLimiter`.
- The MVC compatibility options: `SetCompatibilityVersion`, `CompatibilityVersion`, and `MvcCompatibilityOptions`.
- Obsolete Blazor APIs, `ImageTagHelper` members, and `ModelMetadataIdentity.ForProperty`.

ASP.NET Core 11 changes this behavior:

- OpenTelemetry semantic-convention tags are on by default. The activity gets `error.type`, and it no longer gets `StatusDescription`.
- Kestrel rejects connection-specific headers on HTTP/2 and HTTP/3. It closes an HTTP/1.1 connection with both Content-Length and Transfer-Encoding.
- HttpSys channel binding is on by default.
- OIDC `max_age` validates `auth_time`.
- The response always has `Vary: Accept-Encoding`.
- SqlClient Entra ID authentication needs the separate package `Microsoft.Data.SqlClient.Extensions.Azure`.

## EF Core 11

| Fact | Source | Checked |
|------|--------|---------|
| EF Core 11.0.0 is GA (2026-11-10). All runtime packages target only `net11.0`. "EF11 requires the .NET 11 SDK to build and requires the .NET 11 runtime to run." The EF Core 11 overview page still says "in development". | [nuget microsoft.entityframeworkcore](https://api.nuget.org/v3-flatcontainer/microsoft.entityframeworkcore/index.json), [New in EF Core 11](https://learn.microsoft.com/ef/core/what-is-new/ef-core-11.0/whatsnew) | 2026-11-27 |
| Measured: EF Core 10.0.13 builds in a `net11.0` project (34 fixtures, section "Measured on SDK 11.0.100"). Microsoft does not document this case. | Build on SDK 11.0.100 | 2026-11-27 |
| EF Core 11 has breaking changes for relational providers. The list follows this table. | [EF Core 11 breaking changes](https://learn.microsoft.com/ef/core/what-is-new/ef-core-11.0/breaking-changes) | 2026-11-27 |
| New: complex types and JSON on TPT and TPC, and keys and indexes on complex types. Also new: `FullJoin`, `MaxBy`, `MinBy`, `VECTOR_SEARCH`, JSON indexes, and a `dotnet ef` config file. | [New in EF Core 11](https://learn.microsoft.com/ef/core/what-is-new/ef-core-11.0/whatsnew) | 2026-11-27 |
| `Microsoft.EntityFrameworkCore.SqlServer` 11.0.0 depends on `Microsoft.Data.SqlClient` 7.1.1 and `System.Security.Cryptography.Pkcs` 10.0.13. `Microsoft.EntityFrameworkCore.Design` 11.0.0 depends on `Microsoft.CodeAnalysis.*` 5.9.0. EF Core moves to SqlClient 8 only in 12.0 (PR 39584). | [nuspec EF Core SqlServer 11.0.0](https://api.nuget.org/v3-flatcontainer/microsoft.entityframeworkcore.sqlserver/11.0.0/microsoft.entityframeworkcore.sqlserver.nuspec), [efcore PR 39584](https://github.com/dotnet/efcore/pull/39584) | 2026-11-27 |
| `dotnet-ef` 11.0.0 is GA (2026-11-10). | [nuget dotnet-ef](https://api.nuget.org/v3-flatcontainer/dotnet-ef/index.json) | 2026-11-27 |

EF Core 11 breaking changes for relational providers:

- The Tools and Tasks packages no longer bring `Microsoft.EntityFrameworkCore.Design`. Add it directly.
- EF Core 11 removes `EFOptimizeContext`. Use `EFScaffoldModelStage` and `EFPrecompileQueriesStage`.
- The default compatibility level of `UseSqlServer` is 160 (SQL Server 2022). Before, it was 150.
- `Migrate` throws when the project has no migrations. `RelationalEventId.MigrationsNotFound` suppresses it.
- The class name of a migration includes the ID.
- Split queries throw `DbQueryConcurrencyException` when the data changes between the queries.
- EF Core does not load `SqlVector<T>` properties by default.
- EF Core 11 uses SqlClient 7.
- Owned JSON collections without a key are obsolete.

## System.Text.Json and Microsoft.Extensions

| Fact | Source | Checked |
|------|--------|---------|
| System.Text.Json 11: C# union serialization, `JsonUnionAttribute`, `InferClosedTypePolymorphism`, JSON Lines with `SerializeAsyncEnumerable(topLevelValues: true)`, `JsonNamingPolicy.PascalCase`, type-level `[JsonIgnore]`, `[JsonInclude]` on non-public members in source generation. The breaking-change list has no System.Text.Json entry. | [New in .NET 11 libraries](https://learn.microsoft.com/dotnet/core/whats-new/dotnet-11/libraries), [Breaking changes in .NET 11](https://learn.microsoft.com/dotnet/core/compatibility/11) | 2026-11-27 |
| Hosting: `IHost.RunAsync`, `StopAsync`, and `WaitForShutdownAsync` throw when a `BackgroundService` fails and `BackgroundServiceExceptionBehavior` is `StopHost` (the default). One failure rethrows its exception. More failures give an `AggregateException`. | [IHost.RunAsync throws](https://learn.microsoft.com/dotnet/core/compatibility/extensions/11/ihost-runasync-stopasync-throw-backgroundservice-failure) | 2026-11-27 |
| DI: a scope disposal tries each service. One failure rethrows it. More failures give an `AggregateException`. | [DI disposal exceptions](https://learn.microsoft.com/dotnet/core/compatibility/extensions/11/dependency-injection-disposal-exceptions) | 2026-11-27 |
| Configuration: in chained configuration (`AddConfiguration`, `ChainedConfigurationProvider`) an empty string now replaces the earlier value. `null` still means "not set". The change is only for chained configuration. | [Chained configuration empty string](https://learn.microsoft.com/dotnet/core/compatibility/extensions/11/chained-configuration-empty-string) | 2026-11-27 |
| Other Extensions changes: `ChangeToken.OnChange` binds an async lambda to the new `Task` overload. An explicit `Validate` gives SYSLIB1205. `IStartupValidator` is obsolete, so use `IAsyncStartupValidator`. New: `[ConfigurationIgnore]`, generic `[LoggerMessage]`, and MemoryCache metrics. | [Breaking changes in .NET 11](https://learn.microsoft.com/dotnet/core/compatibility/11), [New in .NET 11 libraries](https://learn.microsoft.com/dotnet/core/whats-new/dotnet-11/libraries) | 2026-11-27 |
| Versions: Microsoft.Extensions packages from dotnet/runtime are 11.0.0. The packages from dotnet/extensions moved from 10.11.x to 11.0.x: 11.0.1 on 2026-11-21 (`Caching.Hybrid`, `Http.Resilience`, `Telemetry`, `Compliance.Redaction`, `Diagnostics.Testing`, `TimeProvider.Testing`). | [11.0.0 release notes](https://github.com/dotnet/core/blob/main/release-notes/11.0/11.0.0/11.0.0.md), [nuget microsoft.extensions.caching.hybrid](https://api.nuget.org/v3-flatcontainer/microsoft.extensions.caching.hybrid/index.json) | 2026-11-27 |
| The `HybridCache` type is in `Microsoft.Extensions.Caching.Abstractions.dll` in .NET 11 (shared framework). The package `Microsoft.Extensions.Caching.Hybrid` 11.0.1 for `net11.0` depends only on `Caching.Memory`. | [HybridCache API](https://learn.microsoft.com/dotnet/api/microsoft.extensions.caching.hybrid.hybridcache?view=net-11.0), [nuget microsoft.extensions.caching.hybrid](https://api.nuget.org/v3-flatcontainer/microsoft.extensions.caching.hybrid/index.json) | 2026-11-27 |
| `Microsoft.Extensions.Caching.StackExchangeRedis` 11.0.0 still declares `StackExchange.Redis` `>= 2.7.27` for each TFM. | [nuspec 11.0.0](https://api.nuget.org/v3-flatcontainer/microsoft.extensions.caching.stackexchangeredis/11.0.0/microsoft.extensions.caching.stackexchangeredis.nuspec) | 2026-11-27 |

## Packages

The NuGet facts come from `https://api.nuget.org/v3-flatcontainer/<id>/index.json`, the registration index (dates, deprecation, advisories), and the `.nuspec` of the newest version (target frameworks and dependencies). "Lower asset" means that the package has no `net11.0` asset and NuGet uses a `net10.0`, `net8.0`, or `netstandard` asset.

| Package | Used now | Newest GA (date) | Assets | Status for net11.0 | Changes that matter | Source | Checked |
|---|---|---|---|---|---|---|---|
| `Microsoft.AspNetCore.*` (OpenApi, Authentication.JwtBearer, Mvc.Testing, JsonPatch.SystemTextJson, SignalR.Client, Components.QuickGrid) | 10.0.13 to 10.0.15 | 11.0.0 (2026-11-10) | `net11.0` (SignalR.Client also `netstandard2.0`, `net462`) | GA, `net11.0` asset | OpenApi 11 needs `Microsoft.OpenApi` 3.x. The 10.0.x packages target only `net10.0`. | [nuget microsoft.aspnetcore.openapi](https://api.nuget.org/v3-flatcontainer/microsoft.aspnetcore.openapi/index.json) | 2026-11-27 |
| `Microsoft.EntityFrameworkCore`, `.Design`, `.Relational`, `.SqlServer`, `.Sqlite`, `.InMemory` | 10.0.13 to 10.0.15 | 11.0.0 (2026-11-10) | `net11.0` only (`.Tools`: `net10.0`) | GA, `net11.0` asset | See EF Core 11. 10.0.x stays the line for `net10.0`. | [nuget microsoft.entityframeworkcore](https://api.nuget.org/v3-flatcontainer/microsoft.entityframeworkcore/index.json) | 2026-11-27 |
| `dotnet-ef` (tool) | 10.0.13, 10.0.14 | 11.0.0 (2026-11-10) | tool | GA | Change `.config/dotnet-tools.json` together with EF Core. | [nuget dotnet-ef](https://api.nuget.org/v3-flatcontainer/dotnet-ef/index.json) | 2026-11-27 |
| `Microsoft.Extensions.ApiDescription.Server` | 10.0.13, 10.0.15 | 11.0.0 (2026-11-10) | build tool | GA | Measured: 10.0.13 in a `net11.0` project fails the build (MSB3073, no `tools/net11.0/GetDocument.Insider.dll`). Move it with the target framework. | [nuget microsoft.extensions.apidescription.server](https://api.nuget.org/v3-flatcontainer/microsoft.extensions.apidescription.server/index.json) | 2026-11-27 |
| `Microsoft.Extensions.Caching.StackExchangeRedis`, `.Hosting` | 10.0.13, 10.0.14 | 11.0.0 (2026-11-10) | `net10.0`, `net11.0`, `netstandard2.0` | GA, `net11.0` asset | Caching.StackExchangeRedis 11.0.0 still pulls `StackExchange.Redis` 2.7.27. | [nuget microsoft.extensions.caching.stackexchangeredis](https://api.nuget.org/v3-flatcontainer/microsoft.extensions.caching.stackexchangeredis/index.json) | 2026-11-27 |
| `Microsoft.Extensions.Caching.Hybrid`, `.Http.Resilience`, `.Telemetry`, `.Compliance.Redaction`, `.Diagnostics.Testing`, `.TimeProvider.Testing` | 10.11.0 | 11.0.1 (2026-11-21) | `net8.0` to `net11.0`, `netstandard2.0` | GA, `net11.0` asset | The 10.11.x line ends. The new line is 11.0.x for each TFM. | [nuget microsoft.extensions.http.resilience](https://api.nuget.org/v3-flatcontainer/microsoft.extensions.http.resilience/index.json) | 2026-11-27 |
| `System.Security.Cryptography.Pkcs` | 10.0.0 (trap), 10.0.13, 10.0.14 | 11.0.0 (2026-11-10) | `net10.0`, `net11.0`, `netstandard2.0` | GA, `net11.0` asset | The fixed versions of GHSA-846f-f764-76mx (high) are 8.0.2, 9.0.21, 10.0.13, and 11.0.0-rc.2. NuGet flags 10.0.0 with GHSA-846f-f764-76mx and GHSA-2fmv-rv2c-59x7. | [GHSA-846f-f764-76mx](https://github.com/advisories/GHSA-846f-f764-76mx), [nuget system.security.cryptography.pkcs](https://api.nuget.org/v3-flatcontainer/system.security.cryptography.pkcs/index.json) | 2026-11-27 |
| `Microsoft.Data.SqlClient` | 6.1.7, 7.1.1 | 8.0.0 (2026-11-26), and 7.1.2 (2026-11-13) | 8.0.0: `net10.0`, `net462`, `netstandard2.0` (reference only) | GA, lower asset | 8.0.0 needs .NET 10 or later. Breaking: `UseOverallConnectTimeoutForPoolWait` is true, `MultiSubnetFailover` defaults to true for eligible TCP connections, Azure.Identity 1.21.0 or later, SQL Server 2005 support removed, version mismatch warning SQLCLIENT001. 7.1.2 moves Pkcs to 8.0.2 and 9.0.21 (fixes GHSA-846f-f764-76mx). EF Core 11 uses 7.1.1. Issue 5034: async queries use 20 to 35 % more CPU on .NET 11 on Windows (open). | [SqlClient v8.0.0](https://github.com/dotnet/SqlClient/releases/tag/v8.0.0), [v7.1.2](https://github.com/dotnet/SqlClient/releases/tag/v7.1.2), [issue 5034](https://github.com/dotnet/SqlClient/issues/5034) | 2026-11-27 |
| `Npgsql` | 10.0.3, 10.0.4 | 11.0.0 (2026-11-20), and 10.0.4 (same day) | 11.0.0: `net10.0` only | GA, lower asset | Npgsql 11 drops `net8.0` and `net9.0`, merges `Npgsql.DependencyInjection` into `Npgsql`, removes multiplexing (`Multiplexing` and `Write Coalescing Buffer Threshold Bytes` in a connection string) and the large object API. The pool metric tag defaults to `Application Name`. | [Npgsql v11.0.0](https://github.com/npgsql/npgsql/releases/tag/v11.0.0), [Npgsql 11 notes](https://github.com/npgsql/npgsql/blob/main/docs/release-notes/11.0.md) | 2026-11-27 |
| `Npgsql.EntityFrameworkCore.PostgreSQL` | 10.0.3, 10.0.4 | 11.0.0 (2026-11-20) | `net11.0` only, needs EF Core `[11.0.0, 12.0.0)` | GA, `net11.0` asset | Default PostgreSQL version 16 (was 14). 40001 and 40P01 in `SaveChanges` throw `DbUpdateConcurrencyException`. The non-retrying strategy no longer wraps transient errors in `InvalidOperationException`. The provider renames `NpgsqlServiceCollectionExtensions`. | [EFCore.PG v11.0.0](https://github.com/npgsql/efcore.pg/releases/tag/v11.0.0), [EFCore.PG 11 notes](https://github.com/npgsql/efcore.pg/blob/main/docs/release-notes/11.0.md) | 2026-11-27 |
| `MSTest.Sdk`, `MSTest`, `MSTest.Analyzers` | 3.11.1 (trap), 4.0.2, 4.5.1, 4.5.2, 4.5.3 | 4.5.3 (2026-11-11) | `net8.0`, `net9.0`, `net462` | GA, lower asset | NuGet marks 4.0.2, 4.5.1, and 4.5.2 as deprecated ("Legacy"). 4.5.3 has fixes only. No 4.x note names .NET 11. MSTest 5.0 (not released) targets .NET 10 and 11 and removes `StringAssert`, `CollectionAssert`, and `DataTestMethod`. | [testfx changelog](https://github.com/microsoft/testfx/blob/main/docs/Changelog.md), [nuget mstest.sdk](https://api.nuget.org/v3-flatcontainer/mstest.sdk/index.json) | 2026-11-27 |
| `Microsoft.Testing.Platform` | 2.5.3 | 2.5.3 (2026-11-11) | `net8.0`, `net9.0`, `netstandard2.0` | GA, lower asset | MTP 3.0 (not released) targets .NET 10 and 11. | [MTP changelog](https://github.com/microsoft/testfx/blob/main/docs/Changelog-Platform.md) | 2026-11-27 |
| `Microsoft.NET.Test.Sdk` | 18.10.2, 18.11.0 | 18.12.0 (2026-11-11) | `net8.0`, `net462` | GA, lower asset | MSTest.Sdk 4.5.3 selects 18.10.2. | [nuget microsoft.net.test.sdk](https://api.nuget.org/v3-flatcontainer/microsoft.net.test.sdk/index.json) | 2026-11-27 |
| `xunit.v3` | 4.0.3 | 4.0.3 (2026-11-09) | `net8.0`, `net472` | GA, lower asset | 4.0 makes MTP v2 the default, adds new orderers, and makes the parallel settings of `CollectionBehavior` obsolete. Issue 3674 (closed 2026-11-19): xUnit officially supports .NET 11. | [xunit 4.0.0](https://xunit.net/releases/v3/4.0.0), [issue 3674](https://github.com/xunit/xunit/issues/3674) | 2026-11-27 |
| `xunit` (v2) | 2.9.3 | 2.9.3 | none | deprecated ("Legacy") | Use xunit.v3. | [nuget xunit](https://api.nuget.org/v3-flatcontainer/xunit/index.json) | 2026-11-27 |
| `FluentAssertions` | 7.2.2 | 7.2.2 is the newest 7.x (2026-03-16), and 8.11.0 (2026-09-14) | `net6.0`, `netstandard2.0` | GA, lower asset | 8.x uses the Xceed Community License (non-commercial use). 7.2.2 builds with the .NET 11 SDK. | [FA 7.2.2](https://github.com/fluentassertions/fluentassertions/releases/tag/7.2.2), [FA 8.11.0 license](https://github.com/fluentassertions/fluentassertions/blob/8.11.0/LICENSE) | 2026-11-27 |
| `AwesomeAssertions` | 9.6.0 | 9.6.0 (2026-08-20) | `net8.0`, `net6.0`, `netstandard2.0` | GA, lower asset | No breaking entry in 9.4 to 9.6. Apache-2.0. | [AwesomeAssertions 9.6.0](https://github.com/AwesomeAssertions/AwesomeAssertions/releases/tag/9.6.0) | 2026-11-27 |
| `NSubstitute` | 6.2.0 | 6.2.0 (2026-08-11) | `net8.0`, `netstandard2.0` | GA, lower asset | A `net11.0` asset is only in open PR 1001. | [NSubstitute PR 1001](https://github.com/nsubstitute/NSubstitute/pull/1001) | 2026-11-27 |
| `Testcontainers.*` | 4.9.0 (trap), 4.16.0, 4.17.0 | 4.17.0 (2026-11-16) | `net8.0`, `net9.0`, `net10.0`, `netstandard2.x` | GA, lower asset | Breaking in 4.17.0: one connection string provider for each container. Keep all `Testcontainers.*` packages on one version (issue 1823). The parameterless builder constructors are obsolete (CS0618). .NET 11 support is only in open PR 1835. | [Testcontainers 4.17.0](https://github.com/testcontainers/testcontainers-dotnet/releases/tag/4.17.0), [PR 1835](https://github.com/testcontainers/testcontainers-dotnet/pull/1835) | 2026-11-27 |
| `Respawn` | 7.0.0 | 7.0.0 (2025-11-30) | `netstandard2.1` | GA, lower asset | No .NET 11 statement. | [Respawn v7.0.0](https://github.com/jbogard/Respawn/releases/tag/v7.0.0) | 2026-11-27 |
| `Reqnroll`, `Reqnroll.MsTest`, `Reqnroll.xunit.v3` | 3.3.4 | 3.3.4 (2026-03-23) | `netstandard2.0` | GA, lower asset | MSTest v4 support since 3.2.0. No .NET 11 statement. | [Reqnroll v3.3.4](https://github.com/reqnroll/Reqnroll/releases/tag/v3.3.4) | 2026-11-27 |
| `Microsoft.Playwright`, `.MSTest.v4`, `.Xunit.v3` | 1.65.1 | 1.65.1 (2026-11-18) | `netstandard2.0` | GA, lower asset | 1.65.0 breaking: actions wait for elements that are not inert. Cookie matching follows RFC 6265. Playwright does not send proxy credentials to websites. Node.js 26 needs `libatomic1` on Linux. 1.65.1: Chromium 159.0.8154.6. | [playwright-dotnet v1.65.0](https://github.com/microsoft/playwright-dotnet/releases/tag/v1.65.0) | 2026-11-27 |
| `FluentValidation`, `.DependencyInjectionExtensions` | 12.2.0 | 12.2.0 (2026-10-10) | `net8.0` | GA, lower asset | No .NET 11 statement. NuGet marks `FluentValidation.AspNetCore` 11.3.1 as deprecated. | [FluentValidation 12.2.0](https://github.com/FluentValidation/FluentValidation/releases/tag/12.2.0) | 2026-11-27 |
| `WolverineFx.*` | 6.51.0, 6.51.3 | 6.65.1 (2026-11-23), and 7.0.0-rc.1 (2026-11-24, prerelease) | 6.65.1: `net9.0`, `net10.0` | no `net11.0` asset (section "Packages without GA support") | 6.64.2 and earlier fail at host start with Npgsql 11 (`MissingMethodException get_Multiplexing`, issue 5725). 6.65.0 fixes it. 7.0 targets `net10.0` and `net11.0`. | [issue 5725](https://github.com/JasperFx/wolverine/issues/5725), [V7.0.0-rc.1](https://github.com/JasperFx/wolverine/releases/tag/V7.0.0-rc.1) | 2026-11-27 |
| `RabbitMQ.Client` | 7.2.2 | 7.3.0 (2026-11-23) | `net8.0`, `netstandard2.0` | GA, lower asset | 7.2.x and 6.x are end of life. 4 advisories (GHSA-7xr9-fg47-hh5x and GHSA-5wrf-cc49-8x6j high) affect 7.2.2 and lower. Only 7.3.0 fixes them. On 2026-11-27 NuGet does not flag 7.2.2 yet. 7.3.0 adds new `[Obsolete]` items (fail a warnings-as-errors build) and TLS behavior changes. | [v7.3.0](https://github.com/rabbitmq/rabbitmq-dotnet-client/releases/tag/v7.3.0), [advisories](https://github.com/rabbitmq/rabbitmq-dotnet-client/security/advisories) | 2026-11-27 |
| `StackExchange.Redis` | 2.7.27 (trap), 2.13.17 (trap), 3.4.5, 3.4.20 | 3.4.35 (2026-11-12) | `net8.0`, `net10.0`, `net461`, `net472`, `netstandard2.0` | GA, lower asset | The repository moved to seredis/StackExchange.Redis. 3.0 mirrors the API of 2.13.17 with RESP3 by default. `net11.0` work exists only in the v4 alpha. | [3.4.35](https://github.com/seredis/StackExchange.Redis/releases/tag/3.4.35), [3.0.0](https://github.com/seredis/StackExchange.Redis/releases/tag/3.0.0) | 2026-11-27 |
| `Elastic.Clients.Elasticsearch` | 9.5.3 | 9.5.3 (2026-09-28) | `net8.0` to `net10.0`, `netstandard2.x` | GA, lower asset | Each 9.5.x patch has breaking type changes from the code generator. | [9.5.3](https://github.com/elastic/elasticsearch-net/releases/tag/9.5.3) | 2026-11-27 |
| `MailKit`, `MimeKit` | 4.15.0 and 4.15.1 (traps), 4.18.1, 4.18.2 | 5.0.0 (2026-11-10) | `net8.0`, `net10.0`, `netstandard2.x`, `net4x` | GA, lower asset | 5.0 is a major release. MailKit has no BouncyCastle dependency and depends on `MimeKit.Core`. S/MIME, PGP, DKIM, and ARC need `MimeKit.Cryptography` and `CryptographyModule.Initialize()`. Sizes are `long`. MimeKit.Cryptography 5.0.0 depends on Pkcs 10.0.13. GHSA-9j88-vvj5-vhgr (MailKit below 4.16.0) and GHSA-g7hc-96xr-gvvx (MimeKit 4.15.0 and lower). | [MailKit release notes](https://github.com/jstedfast/MailKit/blob/master/ReleaseNotes.md), [MimeKit release notes](https://github.com/jstedfast/MimeKit/blob/master/ReleaseNotes.md) | 2026-11-27 |
| `PuppeteerSharp` | 25.14.0, 25.15.0 | 25.18.1 (2026-11-18) | `net8.0`, `net10.0`, `netstandard2.0` | GA, lower asset | Default Chrome build 157.0.8103.78 (25.14.0: 155.0.8059.79). 25.17.0 removes `--disable-field-trial-config`. | [Chrome.cs at v25.18.1](https://github.com/hardkoded/puppeteer-sharp/blob/v25.18.1/lib/PuppeteerSharp/BrowserData/Chrome.cs) | 2026-11-27 |
| `OpenTelemetry`, `.Extensions.Hosting`, `.Exporter.OpenTelemetryProtocol`, `.Instrumentation.AspNetCore`, `.Http`, `.Runtime` | 1.20.1 | 1.21.0 (2026-11-11) | `net10.0`, `net11.0`, `netstandard2.0` | GA, `net11.0` asset | Instrumentation.AspNetCore 1.21.0 drops `net8.0` and `net9.0` and reads the tags of the ASP.NET Core 11 activity. Issue 6092 (open): differences from the semantic conventions. | [AspNetCore instrumentation changelog](https://github.com/open-telemetry/opentelemetry-dotnet-contrib/blob/main/src/OpenTelemetry.Instrumentation.AspNetCore/CHANGELOG.md) | 2026-11-27 |
| `OpenTelemetry.Instrumentation.EntityFrameworkCore` | none | no GA (1.21.0-beta.2) | `net10.0`, `net11.0` | prerelease only | Use only after a decision of the human. | [nuget opentelemetry.instrumentation.entityframeworkcore](https://api.nuget.org/v3-flatcontainer/opentelemetry.instrumentation.entityframeworkcore/index.json) | 2026-11-27 |
| `Azure.Monitor.OpenTelemetry.AspNetCore` | 1.6.0 | 1.6.0 (2026-07-27) | `net8.0`, `net10.0`, `netstandard2.0` | GA, lower asset, known .NET 11 bug | With DiagnosticSource 11 (built into .NET 11) the trace-based logs sampler drops each log in a sampled trace (issue 65038). The fix is only in `Azure.Monitor.OpenTelemetry.Exporter` 1.11.0-beta.1. | [issue 65038](https://github.com/Azure/azure-sdk-for-net/issues/65038) | 2026-11-27 |
| `Microsoft.OpenTelemetry` | 1.2.0 | 1.2.0 (2026-10-15) | `net8.0`, `netstandard2.0` | GA, lower asset | Depends on `Azure.Monitor.OpenTelemetry.Exporter` 1.10.0. Whether it has the logs bug of issue 65038 is not verified. | [nuget microsoft.opentelemetry](https://api.nuget.org/v3-flatcontainer/microsoft.opentelemetry/index.json) | 2026-11-27 |
| `Scalar.AspNetCore` | 2.18.0, 2.18.3 | 3.3.0 (2026-11-26) | `net10.0`, `net11.0` | GA, `net11.0` asset | 2.21.0 added `net11.0`. 3.0.0 (2026-11-16) drops `net8.0` and `net9.0`. | [Scalar .NET changelog](https://github.com/scalar/scalar/blob/main/integrations/dotnet/aspnetcore/CHANGELOG.md) | 2026-11-27 |
| `Asp.Versioning.Http`, `.Mvc`, `.OpenApi` | 10.2.3 | 10.2.3 (2026-08-22) | `net10.0` only | conflict (section "Packages without GA support") | `Asp.Versioning.OpenApi` needs `Microsoft.OpenApi` `[2.7.5, 3.0.0)`. Measured: NU1107 with `Microsoft.AspNetCore.OpenApi` 11.0.0. | [issue 1239](https://github.com/dotnet/aspnet-api-versioning/issues/1239) | 2026-11-27 |
| `Swashbuckle.AspNetCore` | 10.3.0, 10.3.1 | 11.0.1 (2026-11-12) | `net10.0`, `net11.0` | GA, `net11.0` asset | 11.0 targets .NET 10 and 11 and uses `Microsoft.OpenApi` 3.x on both. Swashbuckle 11 with `Microsoft.AspNetCore.OpenApi` 10.x gives NU1107 (issue 4284). | [migrating to v11](https://github.com/domaindrivendev/Swashbuckle.AspNetCore/blob/master/docs/migrating-to-v11.md) | 2026-11-27 |
| `Serilog.AspNetCore`, `Serilog.Extensions.Logging` | 10.0.0 | 11.0.0 (2026-11-18) | `net10.0`, `net11.0` | GA, `net11.0` asset | Updates for .NET 11. | [serilog-aspnetcore v11.0.0](https://github.com/serilog/serilog-aspnetcore/releases/tag/v11.0.0) | 2026-11-27 |
| `Roslynator.Analyzers`, `roslynator.dotnet.cli` | 5.0.1, CLI 1.0.1 | 5.0.1, CLI 1.0.1 (2026-10-04) | analyzer | GA | No .NET 11 issue found. The minimum Roslyn version is not stated. | [Roslynator v5.0.0](https://github.com/dotnet/roslynator/releases/tag/v5.0.0) | 2026-11-27 |
| `Meziantou.Analyzer` | 3.0.303, 3.0.317 | 3.0.342 (2026-11-22) | analyzer (roslyn5.9 build) | GA | New MA0244 and MA0245 for the .NET 11 change of float and double to decimal conversion. | [issue 1746](https://github.com/meziantou/Meziantou.Analyzer/issues/1746) | 2026-11-27 |
| `Microsoft.VisualStudio.Threading.Analyzers` | 18.12.1 | 18.12.1 (2026-10-26) | analyzer | GA | No Roslyn minimum stated. | [vs-threading v18.12.1](https://github.com/microsoft/vs-threading/releases/tag/v18.12.1) | 2026-11-27 |
| `Microsoft.CodeAnalysis.BannedApiAnalyzers` | 5.6.0 | 5.6.0 (2026-07-02) | analyzer | GA, no new build for SDK 11 | SDK 11.0.100 ships Roslyn 5.12. No compiler issue found. | [roslyn issue 86395](https://github.com/dotnet/roslyn/issues/86395) | 2026-11-27 |
| `Aspire.*` | 13.6.5, 17.0.0 | 17.0.0 (2026-11-18) | `Aspire.Hosting`: `net10.0`. `Aspire.Hosting.AppHost` and client packages: `net10.0`, `net11.0` | GA, minimum .NET 10 | Aspire 17 deprecates `AddProject`, `AddCSharpApp`, and `Aspire.AppHost.Sdk`. Open issues with `net11.0` apps: 22199 (milestone 17.1), 19045. GHSA-f7vh-h5g3-7jrh affects `Aspire.Hosting` below 13.6.5. `Aspire.Npgsql` 17.0.0 depends on `Npgsql.DependencyInjection` 10.0.3. | [Aspire v17.0.0](https://github.com/microsoft/aspire/releases/tag/v17.0.0), [issue 22199](https://github.com/microsoft/aspire/issues/22199) | 2026-11-27 |
| `Microsoft.Orleans.*` | 10.4.2 | 10.4.2 (2026-10-30) | `net8.0`, `net10.0` | no `net11.0` asset (section "Packages without GA support") | PR 11679 (merged 2026-11-12, not released) moves Orleans to `net10.0` and `net11.0`. | [Orleans PR 11679](https://github.com/dotnet/orleans/pull/11679) | 2026-11-27 |
| `ModelContextProtocol`, `.AspNetCore` | 2.1.0, 2.4.0 | 2.4.0 (2026-11-07) | `net8.0`, `net9.0`, `net10.0`, `netstandard2.0` | GA, lower asset, no statement | 2.4.0: the legacy OAuth metadata fallback needs an opt-in. Property names match case-sensitively. | [csharp-sdk v2.4.0](https://github.com/modelcontextprotocol/csharp-sdk/releases/tag/v2.4.0) | 2026-11-27 |
| `Newtonsoft.Json` | 12.0.3 (trap), 13.0.4 | 13.0.4 (2025-09-16) | `net6.0`, `netstandard2.0`, others | GA, lower asset | GHSA-5crp-9r3c-p9vr (CVE-2024-21907, high) affects versions below 13.0.1. | [GHSA-5crp-9r3c-p9vr](https://github.com/advisories/GHSA-5crp-9r3c-p9vr) | 2026-11-27 |
| Other packages of the fixtures and skills | see inventory | Dapper 2.1.100, NSwag.AspNetCore 14.8.0, bunit 2.15.2, Verify.MSTest 33.7.3, csharpier 1.4.1, dotnet-stryker 5.1.0, coverlet.collector 10.1.1, Microsoft.Identity.Client 4.92.0, SonarAnalyzer.CSharp 10.37.0.15768, FileSignatures 7.3.0, Microsoft.ApplicationInsights 3.2.0 | NSwag, bunit, and Verify have `net11.0` | GA | No change that the skills need. | [nuget dapper](https://api.nuget.org/v3-flatcontainer/dapper/index.json) | 2026-11-27 |

## Measured on SDK 11.0.100

Method: I copied each of the 49 fixtures with a .NET project in `evals/dev-stack/fixtures` to a scratch folder. I built each copy with `dotnet build -warnaserror --no-incremental` in 3 variants:

- Baseline: no change, SDK 10.0.403 (the fixture pins 10.0.402 with `rollForward: latestFeature`).
- Target framework only: `net11.0` and `global.json` SDK 11.0.100. The packages stay.
- Full move: also the Microsoft packages 11.0.0 (dotnet/extensions packages 11.0.1), `Npgsql` and EFCore.PG 11.0.0, `Testcontainers.*` 4.17.0, Pkcs 11.0.0, `MSTest.Sdk` 4.5.3, and `dotnet-ef` 11.0.0. The other packages stay.

The build does not run the tests, the probes, or Docker.

| Result | Fixtures | Checked |
|--------|----------|---------|
| Build passes in both .NET 11 variants. | 31 fixtures, for example `orders-api`, `mailkit-hard`, `redis-hard`, `rabbitmq-hard`, `puppeteersharp-hard`, `sqlserver-hard`, `elasticsearch-hard` | 2026-11-27 |
| Build fails with the same planted errors in each variant. SDK 11 adds no new analyzer error to these fixtures. | 13 fixtures (list after this table) | 2026-11-27 |
| New failure, target framework only: MSB3073. `Microsoft.Extensions.ApiDescription.Server` 10.0.13 has no `tools/net11.0/GetDocument.Insider.dll`. The full move (11.0.0) passes. | `review-aspnetcore-openapi-hard` | 2026-11-27 |
| New failure, full move: NU1107. `Asp.Versioning.OpenApi` 10.2.3 needs `Microsoft.OpenApi` below 3.0.0, `Microsoft.AspNetCore.OpenApi` 11.0.0 needs 3.11.0 or later. | `review-aspnetcore-openapi` | 2026-11-27 |
| New failure, full move: NU1608 (7 warnings as errors). `WolverineFx.RuntimeCompilation` pulls `JasperFx.RuntimeCompiler` 5.0.0, which needs `Microsoft.CodeAnalysis.*` exactly 5.0.0. `Microsoft.EntityFrameworkCore.Design` 11.0.0 needs 5.9.0. WolverineFx 6.65.1 gives the same result. With EF Core 10 (target framework only) the build passes. | `wolverine-hard`, `review-wolverine`, `review-wolverine-hard` | 2026-11-27 |
| New failure, full move: CS0246 `ExpectedException`. The fixture pins `MSTest.Sdk` 3.11.1 on purpose. The full move sets 4.5.3, which removes the attribute. With the target framework only, the planted NU1903 for `SSH.NET` 2025.1.0 (from Testcontainers 4.9.0) stays. | `dotnet-testing-trap` | 2026-11-27 |
| No fixture gets NU1510. No fixture references one of the 9 libraries that moved into the shared framework. | all | 2026-11-27 |
| EF Core 10.0.13 and Microsoft.AspNetCore.* 10.0.13 restore and build in a `net11.0` project. | 34 fixtures that build in the variant "target framework only" | 2026-11-27 |

The 13 fixtures with planted build errors, and the errors in each variant:

- `dotnet-analyzers-trap`: MA0002, MA0004, MA0048.
- `kiosk` and `review-secure-coding`: CA1873.
- `review-aspnetcore`: ASP0000.
- `review-aspnetcore-openapi`: CS0234, CS0246, CS0535 (the full move gives NU1107 first).
- `review-csharp`: CA1711, CA1873, CA2254.
- `review-dotnet-observability`: CA1001, CA1305, CA1873, CA2254.
- `review-dotnet-analyzers`: CA2007, RCS1161, RCS1170, RCS1201, S1144.
- `review-dotnet-testing`: MSTEST0017, MSTEST0044.
- `review-efcore`: CA1304, CA1311, CA1862, EF1002.
- `review-puppeteersharp`: CS0618.
- `review-rabbitmq`: CA2012, CS0618.
- `secure-coding-trap`: NU1902 and NU1903 for MailKit 4.15.0, MimeKit 4.15.0, and Pkcs 10.0.0.

Not built: `review-kiosk-base` (no project file at the root, it is a base for the `review-kiosk-*` overlays), the selftest overlays, `evals/delivery`, `evals/dev-setup`, `evals/product-flow`, and `evals/review-flow`.

## Packages without GA support for net11.0

| Package | Problem | What a project does meanwhile | Source | Checked |
|---------|---------|-------------------------------|--------|---------|
| `Asp.Versioning.OpenApi` 10.2.3 | `net10.0` only. It needs `Microsoft.OpenApi` 2.x (2.7.5 to below 3.0.0), and `Microsoft.AspNetCore.OpenApi` 11 needs 3.x. Restore fails with NU1107. A direct reference to `Microsoft.OpenApi` 3.11.1 gives NU1608 (measured by the main session). Note: `Asp.Versioning.Http` 10.2.3 and `Asp.Versioning.Mvc.ApiExplorer` 10.2.1 build on `net11.0` next to `Microsoft.AspNetCore.OpenApi` 11 (measured). On 2026-11-19 the maintainer wrote that the release is "a few weeks out". | Keep a versioned API with an OpenAPI document on .NET 10. Or move without `Asp.Versioning.OpenApi`: the issue thread shows a workaround with `IAdditionalOpenApiDocumentNameResolver`. Do not use the community fork without a decision. | [issue 1239](https://github.com/dotnet/aspnet-api-versioning/issues/1239), [issue 1226](https://github.com/dotnet/aspnet-api-versioning/issues/1226) | 2026-11-27 |
| `WolverineFx.*` 6.65.1 | No `net11.0` asset and no stated EF Core 11 support. With `WolverineFx.RuntimeCompilation` and EF Core Design 11 the restore gives NU1608 (measured). 7.0 (`net10.0`, `net11.0`) is at rc.1. | The cause is `JasperFx.RuntimeCompiler` 5.1.0: it brings `Microsoft.CodeAnalysis` 5.0.0, which needs the Roslyn packages at exactly 5.0.0, and EF Core Design 11 brings 5.9.0. Direct references to the three Roslyn packages `Microsoft.CodeAnalysis`, `.Scripting`, and `.CSharp.Scripting` at 5.9.0 remove the error. Then Wolverine 6.65.1 with EF Core 11 and Npgsql 11 builds on `net11.0` with `-warnaserror` (measured by the main session, build only, no run). 7.0.0-rc.1 builds on `net11.0` without a change (measured). Other choices: keep EF Core 10 and Npgsql 10 with Wolverine 6 (measured: the build passes), or use `TypeLoadMode.Static` without `RuntimeCompilation`. | [V7.0.0-rc.1](https://github.com/JasperFx/wolverine/releases/tag/V7.0.0-rc.1), [issue 5725](https://github.com/JasperFx/wolverine/issues/5725), measured | 2026-11-27 |
| `Microsoft.Orleans.*` 10.4.2 | No `net11.0` asset. The maintainers merged the move in main, but they did not release it. A `net11.0` project with `Microsoft.Orleans.Server` 10.4.2 builds through the `net10.0` asset (measured by the main session). | The current skill says that a silo on `net11.0` builds and passes an `InProcessTestCluster` test (check on 2026-11-19). Use 10.4.2 through the `net10.0` asset, or stay on .NET 10. | [PR 11679](https://github.com/dotnet/orleans/pull/11679) | 2026-11-27 |
| `Aspire.Hosting` 17.0.0 | `net10.0` only, minimum .NET 10. `Aspire.Hosting.AppHost` 17.0.0 has a `net11.0` asset, and a `net11.0` project with it builds (measured by the main session, build only). Open bugs for `net11.0` apps (22199, 19045). | Keep the AppHost on `net10.0`. The orchestrated apps can target `net11.0`. | [Aspire v17.0.0](https://github.com/microsoft/aspire/releases/tag/v17.0.0) | 2026-11-27 |
| `Azure.Monitor.OpenTelemetry.AspNetCore` 1.6.0 | Works through the `net10.0` asset, but drops logs in sampled traces on .NET 11 (issue 65038). The fix is in a prerelease exporter. | Keep an app that needs these logs on .NET 10, or turn off `EnableTraceBasedLogsSampler` after a test. A workaround of the maintainer is not documented. | [issue 65038](https://github.com/Azure/azure-sdk-for-net/issues/65038) | 2026-11-27 |
| `OpenTelemetry.Instrumentation.EntityFrameworkCore` | Only prerelease versions (1.21.0-beta.2). This was also the case on .NET 10. | Use the prerelease only after a decision of the human. | [nuget](https://api.nuget.org/v3-flatcontainer/opentelemetry.instrumentation.entityframeworkcore/index.json) | 2026-11-27 |
| Packages with no `net11.0` asset and no stated conflict (list after this table) | NuGet uses a `net10.0`, `net8.0`, or `netstandard` asset. | Use them. Most of them restore and build in the fixtures (measured). Only xunit.v3 states .NET 11 support. | Package table | 2026-11-27 |

Packages with no `net11.0` asset and no stated conflict:

- `ModelContextProtocol` 2.4.0
- `Testcontainers` 4.17.0 (PR 1835 for .NET 11 is open)
- `NSubstitute` 6.2.0 (PR 1001 for .NET 11 is open)
- `FluentValidation` 12.2.0, `Respawn` 7.0.0, `Reqnroll` 3.3.4
- `RabbitMQ.Client` 7.3.0, `StackExchange.Redis` 3.4.35, `Elastic.Clients.Elasticsearch` 9.5.3
- `MailKit` and `MimeKit` 5.0.0, `PuppeteerSharp` 25.18.1
- `AwesomeAssertions` 9.6.0, `FluentAssertions` 7.2.2, `MSTest` 4.5.3, `xunit.v3` 4.0.3
- `Microsoft.Data.SqlClient` 8.0.0, `Npgsql` 11.0.0

## Corrections to the current skills

These facts of the skills (verified 2026-11-19) changed or were not exact.

| Skill text | Fact on 2026-11-27 | Source |
|------------|--------------------|--------|
| `dotnet-11` and `efcore`: "EFCore.PG 11 is at 11.0.0-rc.3, no GA" | `Npgsql.EntityFrameworkCore.PostgreSQL` 11.0.0 and `Npgsql` 11.0.0 are GA since 2026-11-20. The blocker is gone. | [EFCore.PG v11.0.0](https://github.com/npgsql/efcore.pg/releases/tag/v11.0.0) |
| `dotnet-11`: "An empty string in a later configuration provider now replaces the value of an earlier provider" | Only for chained configuration (`AddConfiguration`). | [Chained configuration empty string](https://learn.microsoft.com/dotnet/core/compatibility/extensions/11/chained-configuration-empty-string) |
| `dotnet-11`: "An identifier or method with that name (`union`, `closed`) does not compile" | Only in a type declaration context. `with(...)` only as a collection expression element. | [Compiler breaking changes after C# 14](https://learn.microsoft.com/dotnet/csharp/whats-new/breaking-changes/compiler%20breaking%20changes%20-%20dotnet%2011) |
| `dotnet-11`: SqlClient 7 makes `ActiveDirectoryPassword` obsolete | Not checked in this fact base. SqlClient 8.0.0 is GA since 2026-11-26. EF Core 11 stays on 7.1.1. | [SqlClient v8.0.0](https://github.com/dotnet/SqlClient/releases/tag/v8.0.0) |
| `puppeteersharp`: `aspnet:10.0` is Ubuntu 24.04 | True for 10.0. `aspnet:11.0` is Ubuntu 26.04 (resolute). There is no `11.0-noble-chiseled`. The chiseled tag is `11.0-resolute-chiseled`. | [aspnet tags](https://mcr.microsoft.com/v2/dotnet/aspnet/tags/list) |
| `mailkit`, shared `stack-rules.md`: MailKit and MimeKit 4.18.2 are the current versions | 5.0.0 is GA since 2026-11-10 with breaking changes. 4.18.2 has no advisory. | [MailKit release notes](https://github.com/jstedfast/MailKit/blob/master/ReleaseNotes.md) |
| `rabbitmq`: RabbitMQ.Client 7.2.2 | 7.3.0 since 2026-11-23. 7.2.x is end of life and has 4 advisories that 7.3.0 fixes. | [v7.3.0](https://github.com/rabbitmq/rabbitmq-dotnet-client/releases/tag/v7.3.0) |

## Conflicts between sources and open points

Conflicts:

- Windows Arm64 baseline: the runtime page says "armv8.0-a + LSE", the breaking-change page says that the minimum stays armv8.0-a. Both pages have `ms.date` 2026-11-10.
- EF Core 10 end of support: the EF Core releases page says 2028-11-10, the lifecycle page says 2028-11-14 for .NET 10.
- `Microsoft.OpenApi` version of ASP.NET Core 11: the breaking-change page says "3.x", a section of New features says 3.3.1, the nuspec says `[3.11.0, 4.0.0)`. The nuspec is the dependency that NuGet uses.
- SqlClient Azure extension: the ASP.NET Core page shows `Microsoft.Data.SqlClient.Extensions.Azure` 1.0.0, the EF Core page shows 7.0.0. NuGet has 8.0.0 as the newest.
- Wolverine 7 migration guide: "Npgsql 9.x to 10.x", but 7.0.0-beta.1 moved to Npgsql 11.0.0.

Not verified:

- The run-time behavior on `net11.0` of the packages without a `net11.0` asset. Examples: Wolverine 6, Orleans 10.4.2, MCP 2.4.0, Testcontainers 4.17.0, NSubstitute 6.2.0, FluentValidation 12.2.0. The measured builds do not run the tests.
- WolverineFx.EntityFrameworkCore 6.65.1 with EF Core 11 at run time.
- `Aspire.Npgsql` 17.0.0 (depends on `Npgsql.DependencyInjection` 10.0.3) next to `Npgsql` 11.0.0, which merged that package.
- The apt package names for the Chrome libraries on Ubuntu 26.04 (`aspnet:11.0`). The PuppeteerSharp Dockerfiles of the fixtures install them for Ubuntu 24.04.
- Whether HybridCache 11 adds a backplane or distributed invalidation. The trap of `redis-hard` rests on "HybridCache 10.11.0 has no backplane".
- The .NET 10 behavior "an `IExceptionHandler` that returns true suppresses the log" on .NET 11. No ASP.NET Core 11 breaking change names it.
- The minimum Roslyn version of Roslynator 5.0.1, Meziantou 3.0.342, VS Threading 18.12.1, and BannedApiAnalyzers 5.6.0. The analyzer fixtures build on SDK 11.0.100 with the same results as on SDK 10.0.403.
- The default container image of `evals/dev-stack/run.py`: the eval harness was not run.
- The release dates of Wolverine 7.0, Asp.Versioning 11, Orleans with `net11.0`, and an MCP SDK with `net11.0`.
