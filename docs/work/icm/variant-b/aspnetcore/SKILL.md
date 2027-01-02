---
name: aspnetcore
description: Host-level .NET code for ASP.NET Core 11 and worker services, with a reference for ASP.NET Core 10. Covers the Generic Host, DI lifetimes, options, middleware order, minimal API endpoints, ProblemDetails, typed HTTP clients with resilience, health checks, background services, and the wiring of CORS, rate limits, and authentication. Use when the user writes or reviews Program.cs, endpoints, controllers, middleware, DI registrations, options classes, HttpClient code, BackgroundService or IHostedService, or health checks in a project with Microsoft.NET.Sdk.Web or Microsoft.Extensions.Hosting. Not for C# language rules (dev-stack:csharp), security rules (dev-stack:secure-coding), OpenAPI and versioning detail (dev-stack:aspnetcore-openapi), the move of a project to .NET 11 (dev-stack:dotnet-11), FluentValidation rules (dev-stack:fluentvalidation), EF Core (dev-stack:efcore), logging setup (dev-stack:dotnet-observability), or Aspire AppHost wiring.
metadata:
  verified: "2026-12-11"
  versions: ".NET 11 (11.0.1, SDK 11.0.101), ASP.NET Core 11, Microsoft.Extensions.Http.Resilience 11.1.0. Reference for .NET 10 (10.0.16, SDK 10.0.405), ASP.NET Core 10, and Microsoft.Extensions.Http.Resilience 10.11.1 in references/net10.md"
---

# ASP.NET Core and the Generic Host

This skill covers code that needs a host: `IServiceCollection`, `IHost`, `HttpContext`, or an endpoint. Code for a plain class library is `dev-stack:csharp`. The security rules are in `dev-stack:secure-coding`. The HTTP contract (URLs, status codes, errors, paging) is in `dev-stack:api-design`. This skill wires them.

Run steps 1 to 4 for each task that writes code. Run step 5 for a review. End each task with step 6. Read only the file and the section that an Inputs table names for the task.

## Step 1: Version gate and project style

### Inputs

| Source | File/Location | Section/Scope | Why |
|--------|---------------|---------------|-----|
| Stack rules | `references/stack-rules.md` | Full file | The common rules of each dev-stack skill |
| Project | `*.csproj` files, `Directory.Build.props` | `TargetFramework` and the `Sdk` attribute | The version gate |
| Project | `Program.cs` and one existing feature | Full file | The project style wins in existing code (stack rule 3) |
| Reference | `references/net10.md` | Full file, only for `net10.0`, `net9.0`, or `net8.0` | What is different on ASP.NET Core 10 |

### Process

1. Read `references/stack-rules.md`.
2. Read the version gate:
   - Read `TargetFramework` in the `*.csproj` files and in `Directory.Build.props`, and the `Sdk` attribute.
   - `net11.0`: use this file. The app runs on runtime 11.0.1 or later, a security release of 2026-12-08. Check the base image tag or the runtime version in CI.
   - `net10.0`, `net9.0`, or `net8.0`: use this file, then `references/net10.md`. It lists the rules that are different, the runtime minimum, and the limits on `net8.0` and `net9.0`. It also gives the advice for the human: the move to .NET 11 (`dev-stack:dotnet-11`).
   - Do a move only when the task asks for it (stack rule 1).
   - A ServiceDefaults project (Aspire) exists: it already adds resilience, health checks, and OpenTelemetry. Do not add them a second time. Use the `aspire` skill for that project.
3. Read `Program.cs` and one existing feature before you write. The project style wins in existing code (stack rule 3).

Done when you can name the target framework, the endpoint style (minimal APIs or controllers), the validation library, and the error style of the project.

### Outputs

| Artifact | Location | Format |
|----------|----------|--------|
| Project facts | Your notes for steps 2 to 6 | The target framework, the endpoint style, the validation library, and the error style |

## Step 2: Defaults for new code

### Inputs

| Source | File/Location | Section/Scope | Why |
|--------|---------------|---------------|-----|
| Team | `docs/dev-team/decisions.md` | The accepted decisions | An accepted decision wins (stack rule 4) |
| Reference | `references/decisions.md` | "Defaults" | The default of each area. Read it before you write new code |
| Reference | `references/decisions.md` (API decisions) or `references/decisions-config.md` (CFG decisions, API-12 to API-16) | The section of the decision ID | When new code needs a decision |

### Process

1. Existing code keeps its style.
2. For new code, use the accepted decision in `docs/dev-team/decisions.md`, else ask the human (stack rule 4).

### Outputs

| Artifact | Location | Format |
|----------|----------|--------|
| Decisions | The report (stack rule 8) | The "Decisions" table: accepted or assumed |

## Step 3: Write the code

### Inputs

Read the row that matches the task.

| Source | File/Location | Section/Scope | Why |
|--------|---------------|---------------|-----|
| Template | `references/program-template.md` | Full file: packages, `Program.cs`, index of the parts | Before a new `Program.cs`. All code compiled |
| Template | `references/template-feature.md` | The section | Before a new endpoint group, options class, typed client, or health check |
| Template | `references/template-services.md` | The section | Before a new exception handler, background service, or resilience setting of one client |
| Template | `references/template-worker-controller.md` | "Worker service (no web)" or "Controller" | Before a new worker, or code in an existing controller |
| Reference | `references/never-write.md` | Full file | The wrong code and the correct code |
| Reference | `references/hosting-di-options.md` | The section | To register services or bind options |
| Reference | `references/options-packages-hosted.md` | The section | To inject options, validate options async, write a hosted service, or change a package |
| Reference | `references/endpoints-errors.md` | The section | To write an endpoint, a request or response type, or the ProblemDetails setup |
| Reference | `references/exception-handlers.md` | Full file | To write error handling (`IExceptionHandler`, `StatusCodeSelector`) |
| Reference | `references/validation-json.md` | The section | To write validation, JSON settings, or controller code, or to change the OpenAPI setup |
| Reference | `references/http-resilience.md` | The section | When the code calls another HTTP API |
| Reference | `references/pipeline-wiring.md` | The section | To wire the pipeline order, forwarded headers, HTTPS, CORS, authentication, authorization, rate limits, or concurrency limits |
| Reference | `references/health-uploads-proxy.md` | The section | To wire health endpoints or file uploads. To check Kestrel behind a proxy, or logging and telemetry |
| Reference | `references/sources.md` | The section | The primary sources and the date of each check |

### Process

1. Read the Inputs rows of the task.
2. Write the code with the rules of the section "Rules". Write the correct code of `references/never-write.md`, not the wrong code.

### Outputs

| Artifact | Location | Format |
|----------|----------|--------|
| Code change | The project | Code in the project style that follows the rules |

## Checkpoints

| After Step | Agent Presents | Human Decides |
|------------|----------------|---------------|
| 2 | A decision that new code needs and that has no accepted answer: the question, the options, and the recommendation of `references/decisions.md` | The answer. When nobody can answer, use the recommendation and mark it "assumed" (stack rule 4) |
| 3 | A new package | Approval (`references/stack-rules.md`, section 5) |

## Rules

### Host and DI

1. Use `WebApplication.CreateBuilder` for web apps and `Host.CreateApplicationBuilder` for workers. `WebHost` and `WebHostBuilder` are obsolete since .NET 10. A `Startup` class still works, but it is the old model.
2. Register the services of a feature in `AddX(this IServiceCollection)` and map its endpoints in `MapX(this IEndpointRouteBuilder)`. `Program.cs` then stays short.
3. Turn on `ValidateScopes` and `ValidateOnBuild` in each environment with `builder.Host.UseDefaultServiceProvider`. Production turns them off by default, so a captive dependency shows only under load.
4. A singleton or a hosted service does not take a scoped service. Create a scope per unit of work with `IServiceScopeFactory.CreateAsyncScope()`.
5. Do not call `BuildServiceProvider()` during registration. It makes a second container with its own singletons. Use the `(sp, ...) =>` factory overloads or `IOptions<T>`.

### Configuration and options

6. Bind each settings section to an options class: `AddOptions<T>().BindConfiguration(section).ValidateDataAnnotations().ValidateOnStart()`. Bad configuration then stops the start, not the first request. For a check with I/O at the start, add an `IAsyncValidateOptions<T>` validator (`references/options-packages-hosted.md`).
7. Mark nested objects with `[ValidateObjectMembers]` and lists with `[ValidateEnumeratedItems]`. Without them, the validator skips the members. For trimming or native AOT, use a source-generated `[OptionsValidator]`.
8. Read `IOptions<T>` for values that do not change, `IOptionsMonitor<T>` in a singleton that must see changes. Use `IOptionsSnapshot<T>` only in scoped services.
9. A JSON `null` in configuration binds as `null` (or `default(T)` for a value type). It does not keep the default value of the class. An empty string in a later provider replaces the value of an earlier provider. Do not use `null` or an empty string for "use the default" or "not set", and validate required values.
10. Keep secrets out of `appsettings.json`. Read them from user-secrets in Development and from environment variables, orchestrator secrets, or a vault in production.

### Pipeline order

11. Add middleware in this order: `UseForwardedHeaders` (behind a proxy), `UseExceptionHandler`, `UseStatusCodePages`, `UseHsts`, `UseHttpsRedirection`, `UseCors`, `UseAuthentication`, `UseAuthorization`, `UseRateLimiter`, then the endpoints. The order is the behavior: a wrong order gives a wrong client IP, failed CORS preflights, or unprotected endpoints.

### Endpoints

12. Write new endpoints as minimal APIs. In a project with controllers, add controllers. Do not mix the two styles in one project.
13. Return `TypedResults`. Declare more than one outcome with a `Results<T1, T2>` return type. A ternary with `TypedResults` and no declared return type does not compile (CS1678, CS1661).
14. Take a `CancellationToken` in each handler and pass it to each I/O call (CA2016).
15. A create returns 201 with a `Location` header (`TypedResults.Created`, `CreatedAtRoute`). A delete returns 204.
16. Use `sealed record` types for requests and responses, and `DateTimeOffset` for instants. Do not expose EF entities, because they leak fields and change the contract with each schema change.
17. Call handler classes directly and map with a static `ToResponse()` method or a constructor. MediatR and AutoMapper are not allowed (stack rule 5).
18. Configure JSON with `ConfigureHttpJsonOptions` for minimal APIs and `AddJsonOptions` for controllers. They are two different option objects. In an existing API, keep the JSON settings, because a change breaks clients.

### Errors

19. Register `AddProblemDetails()`, `UseExceptionHandler()`, and `UseStatusCodePages()`. Then each error is `application/problem+json`, and endpoints need no try/catch.
20. Return expected failures as results: `TypedResults.NotFound()`, or `TypedResults.Problem` with status 409 and a `code` extension. Throw exceptions only for bugs and infrastructure failures.
21. Map infrastructure exceptions to a status code in one `IExceptionHandler`, or with `ExceptionHandlerOptions.StatusCodeSelector`.
22. When `TryHandleAsync` returns `true`, the middleware does not log the exception. It also does not add `error.type` to the metric. Log in the handler, or set `SuppressDiagnosticsCallback = _ => false`.
23. Do not put `exception.Message` or a stack trace in a response. Do not call `UseDeveloperExceptionPage()`: `WebApplication` turns it on in Development.

### Validation

24. Minimal APIs: call `builder.Services.AddValidation()` and put DataAnnotations on the request records. Invalid input then gets a 400 ProblemDetails. The source generator sees only the types of the assembly that calls `AddValidation`. Mark a type of another assembly `[ValidatableType]` (stable since ASP.NET Core 11). Keep I/O out of request validation, also when async validation attributes are available.
25. When the project uses FluentValidation: inject `IValidator<T>`, call `ValidateAsync` with the token, and return `TypedResults.ValidationProblem(result.ToDictionary())`. For minimal APIs, use one small generic endpoint filter (`references/validation-json.md`). Do not use the package `FluentValidation.AspNetCore`: its owner deprecated it. Rules for validators: `dev-stack:fluentvalidation`.
26. Validate one contract with one library. Two libraries give two error formats.

### Outbound HTTP

27. Use typed clients from `AddHttpClient<TClient>()`. Do not create `new HttpClient()` per call, because it exhausts sockets.
28. Do not inject a typed client into a singleton. The singleton keeps one handler and does not see DNS changes. In a singleton, inject `IHttpClientFactory` and create a named client per call.
29. Add one resilience handler per client: `ConfigureHttpClientDefaults(b => b.AddStandardResilienceHandler())`. A second handler on a client stacks, and a test counted 16 attempts, not 4 attempts. To change one client, first call `RemoveAllResilienceHandlers()` (experimental, EXTEXP0001). Then add the handler of the client.
30. Turn off retries for calls that are not idempotent: `options.Retry.DisableForUnsafeHttpMethods()`. The standard handler retries POST by default and can write twice.
31. Keep `HttpClient.Timeout` (100 s default) above the total timeout of the pipeline (30 s default), or set `Timeout.InfiniteTimeSpan`.
32. Do not add `Microsoft.Extensions.Http.Polly` to new code. It pins Polly 7. Use `Microsoft.Extensions.Http.Resilience`.

### Health, background work, shutdown

33. Liveness runs no checks (`Predicate = _ => false`). Readiness runs the checks with the tag `ready`. Mark both `AllowAnonymous()` and `ShortCircuit()`, and keep them off the public ingress. On a handler method, the attribute `[ShortCircuit]` does the same as `.ShortCircuit()`.
34. `ExecuteAsync` runs fully on a background thread, so code before the first `await` no longer delays the start. Put work that must finish before the app takes traffic in `StartAsync`.
35. In a `BackgroundService` loop, use `PeriodicTimer(period, timeProvider)`, one scope per iteration, and a catch per iteration that lets `OperationCanceledException` pass. An unhandled exception stops the host. `RunAsync` then throws that exception, and the process exits with a code that is not 0.
36. Pass `stoppingToken` to each call. Keep shutdown work under `HostOptions.ShutdownTimeout` (30 s default) and under the grace period of the orchestrator.
37. For work that starts in a request and ends later, write to a `Channel<T>` that a `BackgroundService` reads. `Task.Run` from a request loses the work on shutdown and loses the request scope.

### Cross-cutting wiring

The security rules for these parts are in `dev-stack:secure-coding`. This skill gives the place in the pipeline (rule 11). Read `references/pipeline-wiring.md` (file uploads: `references/health-uploads-proxy.md`) before you wire one of these parts: it has the code and the reasons.

38. Behind a proxy, configure `KnownIPNetworks` or `KnownProxies` and call `UseForwardedHeaders` first. `KnownNetworks` is obsolete (ASPDEPR005).
39. CORS: one named policy with exact origins from configuration. Call `UseCors` before `UseAuthorization`.
40. Authorization: a fallback policy `RequireAuthenticatedUser()`, named policies, and `AllowAnonymous()` on public endpoints.
41. Rate limiting: `RejectionStatusCode = 429` (the default is 503), and `RequireRateLimiting` on login, export, upload, and expensive endpoints. For a limit on parallel requests, use a concurrency policy: ASP.NET Core 11 removed `UseConcurrencyLimiter()` (CS1061).
42. File uploads: follow `dev-stack:secure-coding`.

### OpenAPI and versioning

43. Use `AddOpenApi()` and `MapOpenApi()` in Development. Do not add Swashbuckle to a new project (API-09). Do not call `.WithOpenApi()` (ASPDEPR002). When you change the OpenAPI setup, read `references/validation-json.md`, section "OpenAPI and versioning". It has the status code metadata and the OpenAPI 3.2 limit of `Asp.Versioning.OpenApi`. Detail, Scalar, and versioning: `dev-stack:aspnetcore-openapi`.

### Packages and telemetry

Read `references/options-packages-hosted.md`, sections "Packages in the shared framework" and "Package versions", when you add, update, or pin a package.

44. On `net11.0`, do not reference a `Microsoft.Extensions.*` library that is in the shared framework (for example `Microsoft.Extensions.Options`). The restore gives NU1510.
45. Keep the packages of `dotnet/extensions` (`Microsoft.Extensions.Http.Resilience`, `Microsoft.Extensions.TimeProvider.Testing`) on their own version line: 11.1.0 on `net11.0`, not the runtime version 11.0.1.
46. Pin each vulnerable transitive package that the audit shows in `Directory.Packages.props` (`CentralPackageTransitivePinningEnabled`).
47. The hosting `Activity` has the OpenTelemetry HTTP server tags. Update `OpenTelemetry.Instrumentation.AspNetCore` to its latest version, else the tags come two times. Logging and tracing setup: `dev-stack:dotnet-observability`.

## Step 4: Check

Run the tools in this order before you give the output. Fix each error. For each warning, fix it or give the reason.

### Audit

| Check | Pass Condition |
|-------|----------------|
| 1. To build with the analyzers, run `dotnet build -warnaserror`. | 0 warnings and 0 errors |
| 2. To check the format, run `dotnet format --verify-no-changes`. | Exit code 0 |
| 3. To run the rule check of this skill, run `python3 <skill folder>/scripts/stackcheck.py --root <repo>`. In an existing project, add `--changed <base branch>`. | `stackcheck: 0 errors` |
| 4. To find deprecated and vulnerable packages, run `dotnet list package --deprecated --vulnerable --include-transitive`. | No rows |
| 5. To run the tests, run `dotnet test`. | All green, including one test that starts the host with `ValidateOnBuild` and one HTTP test per new endpoint (`test-stack:dotnet-testing`) |

### Outputs

| Artifact | Location | Format |
|----------|----------|--------|
| Check results | The report (stack rule 8) | The "Checks" table |

## Step 5: Review checklist

### Inputs

| Source | File/Location | Section/Scope | Why |
|--------|---------------|---------------|-----|
| Reference | `references/review-checklist.md` | "Short list" first, then the full list | When you review a change |
| Reference | `references/never-write.md` | Full file | The wrong code to find |

### Process

1. Run the tools of step 4 first.
2. Check each item of the short list, then the full list.

### Outputs

| Artifact | Location | Format |
|----------|----------|--------|
| Findings | The report after a review (stack rule 8) | The "Findings" table |

## Step 6: Report

### Inputs

| Source | File/Location | Section/Scope | Why |
|--------|---------------|---------------|-----|
| Stack rules | `references/stack-rules.md` | Section 8 | The report form |
| Language | `references/language.md` | Full file | The rules for text output |

### Outputs

| Artifact | Location | Format |
|----------|----------|--------|
| Report | The answer to the human | The report of stack rule 8: the same headings in the same order on each run |
