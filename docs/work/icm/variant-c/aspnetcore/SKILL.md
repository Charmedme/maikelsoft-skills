---
name: aspnetcore
description: Host-level .NET code for ASP.NET Core 11 and worker services, with a reference for ASP.NET Core 10. Covers the Generic Host, DI lifetimes, options, middleware order, minimal API endpoints, ProblemDetails, typed HTTP clients with resilience, health checks, background services, and the wiring of CORS, rate limits, and authentication. Use when the user writes or reviews Program.cs, endpoints, controllers, middleware, DI registrations, options classes, HttpClient code, BackgroundService or IHostedService, or health checks in a project with Microsoft.NET.Sdk.Web or Microsoft.Extensions.Hosting. Not for C# language rules (dev-stack:csharp), security rules (dev-stack:secure-coding), OpenAPI and versioning detail (dev-stack:aspnetcore-openapi), the move of a project to .NET 11 (dev-stack:dotnet-11), FluentValidation rules (dev-stack:fluentvalidation), EF Core (dev-stack:efcore), logging setup (dev-stack:dotnet-observability), or Aspire AppHost wiring.
metadata:
  verified: "2026-12-11"
  versions: ".NET 11 (11.0.1, SDK 11.0.101), ASP.NET Core 11, Microsoft.Extensions.Http.Resilience 11.1.0. Reference for .NET 10 (10.0.16, SDK 10.0.405), ASP.NET Core 10, and Microsoft.Extensions.Http.Resilience 10.11.1 in references/net10.md"
---

# ASP.NET Core and the Generic Host

This skill covers code that needs a host: `IServiceCollection`, `IHost`, `HttpContext`, or an endpoint. Code for a plain class library is `dev-stack:csharp`. The security rules are in `dev-stack:secure-coding`. The HTTP contract (URLs, status codes, errors, paging) is in `dev-stack:api-design`. This skill wires them.

## First

1. Read `references/stack-rules.md` (full file).
2. Read the version gate:
   - Read `TargetFramework` in the `*.csproj` files and in `Directory.Build.props`, and the `Sdk` attribute.
   - `net11.0`: use this file. The app runs on runtime 11.0.1 or later, a security release of 2026-12-08. Check the base image tag or the runtime version in CI.
   - `net10.0`, `net9.0`, or `net8.0`: use this file, then `references/net10.md` (full file). It lists the rules that are different, the runtime minimum, and the limits on `net8.0` and `net9.0`. It also gives the advice for the human: the move to .NET 11 (`dev-stack:dotnet-11`).
   - Do a move only when the task asks for it (stack rule 1).
   - A ServiceDefaults project (Aspire) exists: it already adds resilience, health checks, and OpenTelemetry. Do not add them a second time. Use the `aspire` skill for that project.
3. Read `Program.cs` and one existing feature before you write. The project style wins in existing code (stack rule 3).

Done when you can name the target framework, the endpoint style (minimal APIs or controllers), the validation library, and the error style of the project.

## Defaults for new code

Existing code keeps its style. For new code, use the accepted decision in `docs/dev-team/decisions.md`, else ask the human (stack rule 4). Before you write new code, read the default of each area in `references/decisions.md`, section "Defaults".

## Rules

### Host and DI

1. Use `WebApplication.CreateBuilder` for web apps and `Host.CreateApplicationBuilder` for workers. `WebHost` and `WebHostBuilder` are obsolete since .NET 10. A `Startup` class still works, but it is the old model.
2. Register the services of a feature in `AddX(this IServiceCollection)` and map its endpoints in `MapX(this IEndpointRouteBuilder)`. `Program.cs` then stays short.
3. Turn on `ValidateScopes` and `ValidateOnBuild` in each environment with `builder.Host.UseDefaultServiceProvider`. Production turns them off by default, so a captive dependency shows only under load.
4. A singleton or a hosted service does not take a scoped service. Create a scope per unit of work with `IServiceScopeFactory.CreateAsyncScope()`.
5. Do not call `BuildServiceProvider()` during registration. It makes a second container with its own singletons. Use the `(sp, ...) =>` factory overloads or `IOptions<T>`.

### Configuration and options

6. Bind each settings section to an options class: `AddOptions<T>().BindConfiguration(section).ValidateDataAnnotations().ValidateOnStart()`. Bad configuration then stops the start, not the first request. For a check with I/O at the start, add an `IAsyncValidateOptions<T>` validator (`references/hosting-di-options.md`, section "Async options validation").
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
25. When the project uses FluentValidation: inject `IValidator<T>`, call `ValidateAsync` with the token, and return `TypedResults.ValidationProblem(result.ToDictionary())`. For minimal APIs, use one small generic endpoint filter (`references/endpoints-errors.md`, section "Validation with FluentValidation"). Do not use the package `FluentValidation.AspNetCore`: its owner deprecated it. Rules for validators: `dev-stack:fluentvalidation`.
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

The security rules for these parts are in `dev-stack:secure-coding`. This skill gives the place in the pipeline (rule 11). Read `references/pipeline-wiring.md`, the section of that part, before you wire one of these parts: it has the code and the reasons.

38. Behind a proxy, configure `KnownIPNetworks` or `KnownProxies` and call `UseForwardedHeaders` first. `KnownNetworks` is obsolete (ASPDEPR005).
39. CORS: one named policy with exact origins from configuration. Call `UseCors` before `UseAuthorization`.
40. Authorization: a fallback policy `RequireAuthenticatedUser()`, named policies, and `AllowAnonymous()` on public endpoints.
41. Rate limiting: `RejectionStatusCode = 429` (the default is 503), and `RequireRateLimiting` on login, export, upload, and expensive endpoints. For a limit on parallel requests, use a concurrency policy: ASP.NET Core 11 removed `UseConcurrencyLimiter()` (CS1061).
42. File uploads: follow `dev-stack:secure-coding`.

### OpenAPI and versioning

43. Use `AddOpenApi()` and `MapOpenApi()` in Development. Do not add Swashbuckle to a new project (API-09). Do not call `.WithOpenApi()` (ASPDEPR002). When you change the OpenAPI setup, read `references/endpoints-errors.md`, section "OpenAPI and versioning". It has the status code metadata and the OpenAPI 3.2 limit of `Asp.Versioning.OpenApi`. Detail, Scalar, and versioning: `dev-stack:aspnetcore-openapi`.

### Packages and telemetry

Read `references/hosting-di-options.md`, sections "Packages in the shared framework" and "Package versions", when you add, update, or pin a package.

44. On `net11.0`, do not reference a `Microsoft.Extensions.*` library that is in the shared framework (for example `Microsoft.Extensions.Options`). The restore gives NU1510.
45. Keep the packages of `dotnet/extensions` (`Microsoft.Extensions.Http.Resilience`, `Microsoft.Extensions.TimeProvider.Testing`) on their own version line: 11.1.0 on `net11.0`, not the runtime version 11.0.1.
46. Pin each vulnerable transitive package that the audit shows in `Directory.Packages.props` (`CentralPackageTransitivePinningEnabled`).
47. The hosting `Activity` has the OpenTelemetry HTTP server tags. Update `OpenTelemetry.Instrumentation.AspNetCore` to its latest version, else the tags come two times. Logging and tracing setup: `dev-stack:dotnet-observability`.

## Never write

| Wrong | Correct |
|-------|---------|
| `Startup.cs`, `WebHost.CreateDefaultBuilder(args)` | `WebApplication.CreateBuilder(args)` in `Program.cs` |
| `services.BuildServiceProvider()` to read a setting | `(sp, x) => sp.GetRequiredService<IOptions<T>>().Value` |
| `services.Configure<T>(config.GetSection("X"))` without validation | `AddOptions<T>().BindConfiguration("X").ValidateDataAnnotations().ValidateOnStart()` |
| `configuration["Payment:Url"]` in a service | Inject `IOptions<PaymentOptions>` |
| Scoped `DbContext` in a singleton or `BackgroundService` constructor | `IServiceScopeFactory.CreateAsyncScope()` per unit of work |
| `Results.Ok(x)` and `IResult` everywhere | `TypedResults.Ok(x)` with `Results<Ok<T>, NotFound>` |
| `try { } catch (Exception ex) { return StatusCode(500, ex.Message); }` | `UseExceptionHandler()` and an `IExceptionHandler` |
| `Detail = exception.Message` | A fixed title and a stable `code` |
| Own exception middleware class | `IExceptionHandler` or `StatusCodeSelector` |
| `app.UseDeveloperExceptionPage();` | Nothing: Development has it by default |
| `AddFluentValidation()`, `AddFluentValidationAutoValidation()` | `ValidateAsync` in an endpoint filter |
| `using var client = new HttpClient();` in a method | Typed client from `AddHttpClient<T>()` |
| `.AddTransientHttpErrorPolicy(p => p.WaitAndRetryAsync(3, ...))` | `.AddStandardResilienceHandler()` |
| `services.AddStandardResilienceHandler()` | It extends `IHttpClientBuilder`: `AddHttpClient<T>().AddStandardResilienceHandler()` |
| Two resilience handlers on one client | One handler, or `RemoveAllResilienceHandlers()` first |
| `Task.Run(() => SendMailAsync())` in a handler | `Channel<T>` and a `BackgroundService` |
| `while (true) { ...; await Task.Delay(10000); }` | `PeriodicTimer` with `TimeProvider` and `stoppingToken` |
| `AddSwaggerGen()` and `.WithOpenApi()` in a new API | `AddOpenApi()`, `MapOpenApi()` |
| `app.UseConcurrencyLimiter()`, `services.AddConcurrencyLimiter(...)` | `AddRateLimiter` with a concurrency policy, and `UseRateLimiter()` |
| `<PackageReference Include="Microsoft.Extensions.Options" />` in a `net11.0` project | No reference: the shared framework has it |
| `Microsoft.Extensions.Http.Resilience` 11.0.1 "to match the runtime" | 11.1.0, the version line of `dotnet/extensions` |
| `KnownNetworks.Add(new IPNetwork(...))` | `KnownIPNetworks.Add(IPNetwork.Parse("10.0.0.0/8"))` |
| `AllowAnyOrigin()` with `AllowCredentials()` | `WithOrigins(origins)` from configuration |
| `public partial class Program { }` for tests | Not needed since .NET 10 |
| MediatR `ISender.Send(...)`, AutoMapper `IMapper.Map(...)` | Handler class, manual mapping or Mapperly |

## Check

Run the tools in this order. Fix each error. For each warning, fix it or give the reason.

1. To build with the analyzers, run `dotnet build -warnaserror`. Pass: 0 warnings and 0 errors.
2. To check the format, run `dotnet format --verify-no-changes`. Pass: exit code 0.
3. To run the rule check of this skill, run `python3 <skill folder>/scripts/stackcheck.py --root <repo>`. In an existing project, add `--changed <base branch>`. Pass: `stackcheck: 0 errors`.
4. To find deprecated and vulnerable packages, run `dotnet list package --deprecated --vulnerable --include-transitive`. Pass: no rows.
5. To run the tests, run `dotnet test`. Pass: all green, including one test that starts the host with `ValidateOnBuild` and one HTTP test per new endpoint (`test-stack:dotnet-testing`).

## Review checklist

The full list is in `references/review-checklist.md` (full file).

1. `Program.cs` uses `WebApplication.CreateBuilder` or `Host.CreateApplicationBuilder`. tool (ASPDEPR004, ASPDEPR008, ASP-WEBHOST)
2. No `BuildServiceProvider()` during registration. tool (ASP0000, ASP-BUILD-PROVIDER)
3. No scoped service in a singleton or hosted service, and `ValidateOnBuild` is on. judge
4. Each options class binds a section, validates it, and uses `ValidateOnStart`. tool (ASP-OPTIONS-NO-VALIDATE, ASP-OPTIONS-CONFIGURE-SECTION)
5. Middleware order matches rule 11. tool (ASP-ORDER-CORS, ASP-ORDER-AUTH, ASP-ORDER-FORWARDED) and judge
6. Handlers return `TypedResults` with a declared `Results<...>` type. tool (ASP-RESULTS-UNTYPED)
7. Each handler takes a `CancellationToken` and passes it on. tool (CA2016) and judge
8. Requests and responses are records, not entities. judge
9. Errors are ProblemDetails, and no response contains an exception message. tool (ASP-EXCEPTION-MESSAGE) and judge
10. An `IExceptionHandler` that returns `true` logs the exception. judge
11. No `new HttpClient(`, no typed client in a singleton. tool (ASP-NEW-HTTPCLIENT) and judge
12. One resilience handler per client, no retry for unsafe methods, no Polly 7. tool (ASP-PKG-HTTP-POLLY, ASP-POLLY-POLICY) and judge
13. Liveness has no checks, readiness has the `ready` checks. judge
14. A `BackgroundService` uses a scope and a catch per iteration and honors `stoppingToken`. judge
15. No deprecated FluentValidation integration, no MediatR, no AutoMapper. tool (ASP-PKG-FV-ASPNETCORE, ASP-FV-AUTOVALIDATION, ASP-PKG-MEDIATR, ASP-PKG-AUTOMAPPER)
16. No `UseConcurrencyLimiter`, no NU1510 reference on `net11.0`, no vulnerable transitive package. tool (ASP-CONCURRENCY-LIMITER, NU1510, NU1901 to NU1904)
17. A project on `net10.0` or older: the report advises the move to .NET 11. judge

## Report

End with the report of stack rule 8 (`references/stack-rules.md`, section "8. Report"): the same headings in the same order on each run.

## References

- `references/program-template.md`: read before you write a new `Program.cs`, endpoint group, typed client, exception handler, background service, or worker. Read the section of that part: "Program.cs", "Feature endpoints and handler", "Typed client and health check", "Exception handler", "Background service", or "Worker service (no web)". All code compiled.
- `references/hosting-di-options.md`: read when you register services, bind options (also async validation), write a hosted service, or remove a package that the shared framework has. Sections: "Host builders", "DI lifetimes", "Options: bind and validate", "Async options validation", "Hosted services and BackgroundService", "ExecuteAsync runs in the background", "A failed background service stops the host", "Shutdown", "Packages in the shared framework".
- `references/endpoints-errors.md`, sections "Endpoint shape", "Request and response types", "Errors: the ProblemDetails setup", "Validation with AddValidation", "JSON settings": read when you write an endpoint, a request or response type, error handling, validation, or JSON settings.
- `references/http-resilience.md` (full file): read when the code calls another HTTP API.
- `references/pipeline-wiring.md`, the section of the part ("Health checks", "Kestrel behind a proxy"): read when you wire a part of "Cross-cutting wiring" or health endpoints, or check Kestrel behind a proxy.
- `references/net10.md` (full file): read when the project targets `net10.0`, `net9.0`, or `net8.0`. It lists what is different on ASP.NET Core 10.
- `references/decisions.md`, section "Defaults", and the entry of the decision: read before you write new code, and when new code needs a decision.
- `references/review-checklist.md` (full file): read when you review a change.
- `references/sources.md` (full file): the primary sources and the date of each check.
- `references/stack-rules.md` (full file): the common rules of each dev-stack skill.
- `references/language.md` (full file): the rules for text output.
