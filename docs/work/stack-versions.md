# Technologies and versions of the skills and the eval fixtures

Status: history. The maintenance round of 2026-12-11 replaced the facts and the decision in this file. Now .NET 11 leads in the skills, and the fixtures use SDK 10.0.405. The skills hold the current versions.

Date: 2026-11-27. Decision of the owner on this date: the skills and the fixtures stay on .NET 10 for now. Use this file to check each version against its source.

How a script made this file:

- It read each version from the repository: the project, props, global.json, Dockerfile, and package.json files under evals/.
- It also read the text of each skill under plugins/*/skills/.
- The newest versions come from the NuGet API and the npm registry on 2026-11-27. The links go to the source.
- docs/work/dotnet-11/facts.md has the release notes, the advisories, and the .NET 11 status of each package.

## Platform

| Item | Version in the repository | Newest | Source |
|---|---|---|---|
| .NET SDK in global.json (eval fixtures) | 10.0.402 (51 files) | SDK 10.0.404 and runtime 10.0.15 (.NET 10, LTS, support until 2028-11-14). SDK 11.0.100 and runtime 11.0.0 (.NET 11, STS) | [.NET 10 releases.json](https://dotnetcli.blob.core.windows.net/dotnet/release-metadata/10.0/releases.json), [.NET 11 releases.json](https://dotnetcli.blob.core.windows.net/dotnet/release-metadata/11.0/releases.json) |
| Target framework (eval projects) | net10.0 (66) | net10.0 (LTS), net11.0 (STS) | [support policy](https://dotnet.microsoft.com/platform/support/policy/dotnet-core) |
| C# | 14 (with .NET 10) | 15 (with .NET 11) | [What is new in C# 15](https://learn.microsoft.com/dotnet/csharp/whats-new/csharp-15) |

## NuGet packages

A version under "Skills name" is a version that a skill text names. Some of these are on purpose: a trap, a minimum version, or the history of a fix. "Newest 10.x" is the newest stable version with major version 10, for packages that follow the .NET version.

| Package | Fixtures pin | Skills name | Newest stable | Newest 10.x | Newest prerelease | Source |
|---|---|---|---|---|---|---|
| Asp.Versioning.Http | 10.2.3 | - | 10.2.3 | 10.2.3 | - | [nuget](https://www.nuget.org/packages/Asp.Versioning.Http) |
| Asp.Versioning.OpenApi | 10.2.3 | 10.2.3 | 10.2.3 | 10.2.3 | - | [nuget](https://www.nuget.org/packages/Asp.Versioning.OpenApi) |
| Aspire.Hosting.AppHost | - | 17.0.0 | 17.0.0 | - | - | [nuget](https://www.nuget.org/packages/Aspire.Hosting.AppHost) |
| AwesomeAssertions | - | 9.3, 9.6, 9.6.0 | 9.6.0 | - | - | [nuget](https://www.nuget.org/packages/AwesomeAssertions) |
| Azure.Monitor.OpenTelemetry.AspNetCore | 1.6.0 | 1.6, 1.6.0 | 1.6.0 | - | - | [nuget](https://www.nuget.org/packages/Azure.Monitor.OpenTelemetry.AspNetCore) |
| Dapper | 2.1.89 | 2.1.89 | 2.1.100 | - | - | [nuget](https://www.nuget.org/packages/Dapper) |
| Elastic.Clients.Elasticsearch | 9.5.3 | 8.19, 9.5.3 | 9.5.3 | - | - | [nuget](https://www.nuget.org/packages/Elastic.Clients.Elasticsearch) |
| FileSignatures | 7.3.0 | 7.3.0 | 7.3.0 | - | - | [nuget](https://www.nuget.org/packages/FileSignatures) |
| FluentAssertions | 7.2.2 | 5.10.3, 6.12.2, 7.1, 7.1.0, 7.2.2, 8.0, 8.0.0 | 8.11.0 | - | - | [nuget](https://www.nuget.org/packages/FluentAssertions) |
| FluentValidation | 12.2.0 | 12.0, 12.2.0 | 12.2.0 | 10.4.0 | - | [nuget](https://www.nuget.org/packages/FluentValidation) |
| FluentValidation.AspNetCore | 11.3.1 | 11.3.1 | 11.3.1 | 10.4.0 | - | [nuget](https://www.nuget.org/packages/FluentValidation.AspNetCore) |
| FluentValidation.DependencyInjectionExtensions | 12.2.0 | 12.2.0 | 12.2.0 | 10.4.0 | - | [nuget](https://www.nuget.org/packages/FluentValidation.DependencyInjectionExtensions) |
| MailKit | 4.15.0, 4.15.1, 4.18.1 | 4.15.1, 4.16.0, 4.18.1, 4.18.2, 5.0 | 5.0.0 | - | - | [nuget](https://www.nuget.org/packages/MailKit) |
| Meziantou.Analyzer | - | 3.0.303, 3.0.304, 3.0.317 | 3.0.342 | - | - | [nuget](https://www.nuget.org/packages/Meziantou.Analyzer) |
| Microsoft.AspNetCore.Authentication.JwtBearer | 10.0.13, 10.0.15 | 10.0.13, 11.0.0 | 11.0.0 | 10.0.15 | - | [nuget](https://www.nuget.org/packages/Microsoft.AspNetCore.Authentication.JwtBearer) |
| Microsoft.AspNetCore.JsonPatch.SystemTextJson | 10.0.15 | - | 11.0.0 | 10.0.15 | - | [nuget](https://www.nuget.org/packages/Microsoft.AspNetCore.JsonPatch.SystemTextJson) |
| Microsoft.AspNetCore.Mvc.Testing | 10.0.13, 10.0.15 | 10.0.13, 10.0.14, 10.0.15 | 11.0.0 | 10.0.15 | - | [nuget](https://www.nuget.org/packages/Microsoft.AspNetCore.Mvc.Testing) |
| Microsoft.AspNetCore.OpenApi | 10.0.13 | 10.0.13, 10.0.14, 10.0.15, 11.0.0 | 11.0.0 | 10.0.15 | - | [nuget](https://www.nuget.org/packages/Microsoft.AspNetCore.OpenApi) |
| Microsoft.AspNetCore.SignalR.Client | 10.0.15 | - | 11.0.0 | 10.0.15 | - | [nuget](https://www.nuget.org/packages/Microsoft.AspNetCore.SignalR.Client) |
| Microsoft.CodeAnalysis.NetAnalyzers | 9.0.0 | 10.0.403 | 11.0.100 | 10.0.404 | - | [nuget](https://www.nuget.org/packages/Microsoft.CodeAnalysis.NetAnalyzers) |
| Microsoft.Data.SqlClient | 7.1.1 | 6.1.7, 7.1 | 8.0.0 | - | - | [nuget](https://www.nuget.org/packages/Microsoft.Data.SqlClient) |
| Microsoft.EntityFrameworkCore | 10.0.15 | - | 11.0.0 | 10.0.15 | - | [nuget](https://www.nuget.org/packages/Microsoft.EntityFrameworkCore) |
| Microsoft.EntityFrameworkCore.Design | 10.0.13 | - | 11.0.0 | 10.0.15 | - | [nuget](https://www.nuget.org/packages/Microsoft.EntityFrameworkCore.Design) |
| Microsoft.EntityFrameworkCore.InMemory | 10.0.13 | - | 11.0.0 | 10.0.15 | - | [nuget](https://www.nuget.org/packages/Microsoft.EntityFrameworkCore.InMemory) |
| Microsoft.EntityFrameworkCore.Relational | 10.0.13, 10.0.15 | - | 11.0.0 | 10.0.15 | - | [nuget](https://www.nuget.org/packages/Microsoft.EntityFrameworkCore.Relational) |
| Microsoft.EntityFrameworkCore.SqlServer | 10.0.13 | 10.0, 10.0.13 | 11.0.0 | 10.0.15 | - | [nuget](https://www.nuget.org/packages/Microsoft.EntityFrameworkCore.SqlServer) |
| Microsoft.Extensions.ApiDescription.Server | 10.0.13 | 10.0.13, 10.0.15 | 11.0.0 | 10.0.15 | - | [nuget](https://www.nuget.org/packages/Microsoft.Extensions.ApiDescription.Server) |
| Microsoft.Extensions.Caching.Hybrid | 10.11.0 | 10.11.0 | 11.0.1 | 10.11.1 | - | [nuget](https://www.nuget.org/packages/Microsoft.Extensions.Caching.Hybrid) |
| Microsoft.Extensions.Caching.StackExchangeRedis | 10.0.13 | 10.0.13, 10.0.14 | 11.0.0 | 10.0.15 | - | [nuget](https://www.nuget.org/packages/Microsoft.Extensions.Caching.StackExchangeRedis) |
| Microsoft.Extensions.Compliance.Redaction | 10.11.0 | - | 11.0.1 | 10.11.1 | - | [nuget](https://www.nuget.org/packages/Microsoft.Extensions.Compliance.Redaction) |
| Microsoft.Extensions.Diagnostics.Testing | 10.11.0 | 10.11 | 11.0.1 | 10.11.1 | - | [nuget](https://www.nuget.org/packages/Microsoft.Extensions.Diagnostics.Testing) |
| Microsoft.Extensions.Hosting | 10.0.13 | - | 11.0.0 | 10.0.15 | - | [nuget](https://www.nuget.org/packages/Microsoft.Extensions.Hosting) |
| Microsoft.Extensions.Http.Resilience | 10.11.0 | 10.11.0, 11.0.0 | 11.0.1 | 10.11.1 | - | [nuget](https://www.nuget.org/packages/Microsoft.Extensions.Http.Resilience) |
| Microsoft.Extensions.Telemetry | 10.11.0 | 10.11.0 | 11.0.1 | 10.11.1 | - | [nuget](https://www.nuget.org/packages/Microsoft.Extensions.Telemetry) |
| Microsoft.Extensions.TimeProvider.Testing | 10.11.0 | 10.11.0 | 11.0.1 | 10.11.1 | - | [nuget](https://www.nuget.org/packages/Microsoft.Extensions.TimeProvider.Testing) |
| Microsoft.OpenApi | - | 2.0, 2.12.2, 2.13.0, 2.7.5, 3.11, 3.11.1 | 3.11.1 | - | - | [nuget](https://www.nuget.org/packages/Microsoft.OpenApi) |
| Microsoft.OpenTelemetry | 1.2.0 | 1.2, 1.2.0 | 1.2.0 | - | 1.3.0-beta.1 | [nuget](https://www.nuget.org/packages/Microsoft.OpenTelemetry) |
| Microsoft.Playwright | - | 1.65.1 | 1.65.1 | - | - | [nuget](https://www.nuget.org/packages/Microsoft.Playwright) |
| MimeKit | 4.18.1 | 4.15.0, 4.15.1, 4.17.0, 4.18.1, 4.18.2 | 5.0.0 | - | - | [nuget](https://www.nuget.org/packages/MimeKit) |
| ModelContextProtocol | - | 2.1.0, 2.4.0 | 2.4.0 | - | - | [nuget](https://www.nuget.org/packages/ModelContextProtocol) |
| Newtonsoft.Json | 12.0.3, 13.0.4 | - | 13.0.4 | 10.0.3 | 14.0.1-beta2 | [nuget](https://www.nuget.org/packages/Newtonsoft.Json) |
| Npgsql | 10.0.4 | 10.0.3 | 11.0.0 | 10.0.4 | - | [nuget](https://www.nuget.org/packages/Npgsql) |
| Npgsql.EntityFrameworkCore.PostgreSQL | 10.0.3, 10.0.4 | 11.0.0-rc.3 | 11.0.0 | 10.0.4 | - | [nuget](https://www.nuget.org/packages/Npgsql.EntityFrameworkCore.PostgreSQL) |
| NSubstitute | 6.2.0 | 6.2.0 | 6.2.0 | - | - | [nuget](https://www.nuget.org/packages/NSubstitute) |
| OpenTelemetry | - | 1.18 | 1.21.0 | - | - | [nuget](https://www.nuget.org/packages/OpenTelemetry) |
| PuppeteerSharp | 25.14.0 | 25.14.0, 25.15.0 | 25.18.1 | 10.1.4 | - | [nuget](https://www.nuget.org/packages/PuppeteerSharp) |
| RabbitMQ.Client | 7.2.2 | 7.2, 7.2.2 | 7.3.0 | - | - | [nuget](https://www.nuget.org/packages/RabbitMQ.Client) |
| Reqnroll | - | 3.1, 3.2, 3.2.1, 3.3.4, 4.0 | 3.3.4 | - | - | [nuget](https://www.nuget.org/packages/Reqnroll) |
| Respawn | - | 7.0.0 | 7.0.0 | - | - | [nuget](https://www.nuget.org/packages/Respawn) |
| Roslynator.Analyzers | 5.0.1 | 5.0.1 | 5.0.1 | - | - | [nuget](https://www.nuget.org/packages/Roslynator.Analyzers) |
| Scalar.AspNetCore | 2.18.0 | 2.18.3, 3.0.2 | 3.3.0 | - | - | [nuget](https://www.nuget.org/packages/Scalar.AspNetCore) |
| SecurityCodeScan.VS2019 | 5.6.7 | - | 5.6.7 | - | - | [nuget](https://www.nuget.org/packages/SecurityCodeScan.VS2019) |
| Serilog.AspNetCore | 10.0.0 | 10.0 | 11.0.0 | 10.0.0 | - | [nuget](https://www.nuget.org/packages/Serilog.AspNetCore) |
| SonarAnalyzer.CSharp | 10.35.0.4138 | 10.35.0 | 10.37.0.15768 | 10.37.0.15768 | - | [nuget](https://www.nuget.org/packages/SonarAnalyzer.CSharp) |
| StackExchange.Redis | 2.13.17, 3.4.5 | 2.7.27, 3.4.20, 3.4.5 | 3.4.35 | - | 4.0.165-alpha | [nuget](https://www.nuget.org/packages/StackExchange.Redis) |
| Swashbuckle.AspNetCore | 10.3.0 | 10.3.1, 11.0.1 | 11.0.1 | 10.3.1 | - | [nuget](https://www.nuget.org/packages/Swashbuckle.AspNetCore) |
| System.Security.Cryptography.Pkcs | 10.0.13 | 10.0, 10.0.0, 10.0.13, 10.0.14, 9.0.11 | 11.0.0 | 10.0.15 | - | [nuget](https://www.nuget.org/packages/System.Security.Cryptography.Pkcs) |
| Testcontainers.Mailpit | 4.16.0 | 4.16.0 | 4.17.0 | - | - | [nuget](https://www.nuget.org/packages/Testcontainers.Mailpit) |
| Testcontainers.MsSql | 4.16.0 | 4.16.0 | 4.17.0 | - | - | [nuget](https://www.nuget.org/packages/Testcontainers.MsSql) |
| Testcontainers.PostgreSql | 4.16.0, 4.17.0, 4.9.0 | 4.16.0 | 4.17.0 | - | - | [nuget](https://www.nuget.org/packages/Testcontainers.PostgreSql) |
| Testcontainers.RabbitMq | 4.16.0 | 4.16.0 | 4.17.0 | - | - | [nuget](https://www.nuget.org/packages/Testcontainers.RabbitMq) |
| Testcontainers.Redis | 4.16.0 | 4.16.0 | 4.17.0 | - | - | [nuget](https://www.nuget.org/packages/Testcontainers.Redis) |
| WolverineFx | 6.51.0 | 6.51.0, 6.51.3, 6.53.0, 6.55.0, 6.65.1 | 6.65.1 | - | 7.0.0-rc.1 | [nuget](https://www.nuget.org/packages/WolverineFx) |
| WolverineFx.EntityFrameworkCore | 6.51.0 | - | 6.65.1 | - | 7.0.0-rc.1 | [nuget](https://www.nuget.org/packages/WolverineFx.EntityFrameworkCore) |
| WolverineFx.Postgresql | 6.51.0 | - | 6.65.1 | - | 7.0.0-rc.1 | [nuget](https://www.nuget.org/packages/WolverineFx.Postgresql) |
| WolverineFx.RabbitMQ | 6.51.0 | - | 6.65.1 | - | 7.0.0-rc.1 | [nuget](https://www.nuget.org/packages/WolverineFx.RabbitMQ) |
| WolverineFx.RuntimeCompilation | 6.51.0 | - | 6.65.1 | - | 7.0.0-rc.1 | [nuget](https://www.nuget.org/packages/WolverineFx.RuntimeCompilation) |
| xunit.v3 | - | 4.0, 4.0.3 | 4.0.3 | - | - | [nuget](https://www.nuget.org/packages/xunit.v3) |

## npm packages (Angular fixtures)

| Package | Fixtures pin | Newest | Source |
|---|---|---|---|
| @angular/build | ^22.2.5 | 22.3.0 | [npm](https://www.npmjs.com/package/@angular/build) |
| @angular/cli | ^22.2.5 | 22.3.0 | [npm](https://www.npmjs.com/package/@angular/cli) |
| @angular/core | ^22.2.0 | 22.3.0 | [npm](https://www.npmjs.com/package/@angular/core) |
| @eslint/js | ^10.0.1 | 10.0.1 | [npm](https://www.npmjs.com/package/@eslint/js) |
| @jsverse/transloco | ~8.4.0 | 8.4.0 | [npm](https://www.npmjs.com/package/@jsverse/transloco) |
| @playwright/test | ^1.56.0 | 1.65.1 | [npm](https://www.npmjs.com/package/@playwright/test) |
| angular-eslint | 22.6.0 | 22.8.0 | [npm](https://www.npmjs.com/package/angular-eslint) |
| eslint | ^10.12.0 | 10.16.0 | [npm](https://www.npmjs.com/package/eslint) |
| jsdom | ^30.0.0 | 31.0.1 | [npm](https://www.npmjs.com/package/jsdom) |
| prettier | ^3.8.1 | 3.10.1 | [npm](https://www.npmjs.com/package/prettier) |
| react | ^19.1.0 | 19.3.1 | [npm](https://www.npmjs.com/package/react) |
| react-dom | ^19.1.0 | 19.3.1 | [npm](https://www.npmjs.com/package/react-dom) |
| rxjs | ~7.8.0 | 7.8.2 | [npm](https://www.npmjs.com/package/rxjs) |
| tslib | ^2.3.0 | 2.9.1 | [npm](https://www.npmjs.com/package/tslib) |
| typescript | ~6.0.2 | 7.0.2 | [npm](https://www.npmjs.com/package/typescript) |
| typescript-eslint | 8.71.0 | 8.74.0 | [npm](https://www.npmjs.com/package/typescript-eslint) |
| vite | ^7.1.0 | 8.4.0 | [npm](https://www.npmjs.com/package/vite) |
| vitest | ^5.0.0 | 5.1.2 | [npm](https://www.npmjs.com/package/vitest) |
| zone.js | ~0.16.0 | 0.16.3 | [npm](https://www.npmjs.com/package/zone.js) |

## Container images

| Image and tag | Where | Source |
|---|---|---|
| axllent/mailpit:v1.31.6 | evals/dev-stack | [tags](https://hub.docker.com/r/axllent/mailpit) |
| axllent/mailpit:v1.32.0 | plugins/dev-stack | [tags](https://hub.docker.com/r/axllent/mailpit) |
| elasticsearch:9.5.5 | evals/dev-stack, plugins/dev-stack | [tags](https://hub.docker.com/_/elasticsearch) |
| mcr.microsoft.com/dotnet/aspnet:10.0 | evals/dev-stack, plugins/dev-stack | [tags](https://mcr.microsoft.com/v2/dotnet/aspnet/tags/list) |
| mcr.microsoft.com/dotnet/aspnet:10.0-noble-chiseled | plugins/dev-stack | [tags](https://mcr.microsoft.com/v2/dotnet/aspnet/tags/list) |
| mcr.microsoft.com/dotnet/aspnet:10.0.0-rc.1 | evals/dev-stack | [tags](https://mcr.microsoft.com/v2/dotnet/aspnet/tags/list) |
| mcr.microsoft.com/dotnet/aspnet:10.0.15 | evals/dev-stack | [tags](https://mcr.microsoft.com/v2/dotnet/aspnet/tags/list) |
| mcr.microsoft.com/dotnet/sdk:10.0 | evals/dev-stack, plugins/dev-stack | [tags](https://mcr.microsoft.com/v2/dotnet/sdk/tags/list) |
| mcr.microsoft.com/dotnet/sdk:10.0.100-rc.1 | evals/dev-stack | [tags](https://mcr.microsoft.com/v2/dotnet/sdk/tags/list) |
| mcr.microsoft.com/mssql/server:2025-CU10-ubuntu-24.04 | plugins/test-stack | [tags](https://mcr.microsoft.com/v2/mssql/server/tags/list) |
| mcr.microsoft.com/mssql/server:2025-CU9-ubuntu-24.04 | evals/dev-stack | [tags](https://mcr.microsoft.com/v2/mssql/server/tags/list) |
| postgres:15 | plugins/test-stack | [tags](https://hub.docker.com/_/postgres) |
| postgres:18.6 | plugins/dev-stack | [tags](https://hub.docker.com/_/postgres) |
| postgres:18.6-alpine | evals/dev-stack, evals/review-flow, plugins/test-stack | [tags](https://hub.docker.com/_/postgres) |
| postgres:latest | evals/dev-stack | [tags](https://hub.docker.com/_/postgres) |
| rabbitmq:4.3-management-alpine | evals/dev-stack, plugins/dev-stack, plugins/test-stack | [tags](https://hub.docker.com/_/rabbitmq) |
| redis:8.2 | plugins/test-stack | [tags](https://hub.docker.com/_/redis) |
| valkey/valkey:9.1 | evals/dev-stack, plugins/dev-stack | [tags](https://hub.docker.com/r/valkey/valkey) |

