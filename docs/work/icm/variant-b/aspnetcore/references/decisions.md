# Team decisions: aspnetcore

The decisions that a team makes one time for new host and API code. Ask each decision when the work first needs it (stack rule 4). Existing code keeps its own style. Source: the defaults research of 2026-10-16. API-09 (OpenAPI) and API-10 (versioning) are in `dev-stack:aspnetcore-openapi`. CFG-04 (time source) is in `dev-stack:csharp`.

Batch the questions: ask API-01, APD-01, API-03, API-11, APD-02, API-05, and API-08 together as one "first endpoint" question. Ask the others one by one when the work needs them.

## Contents

- API-01. Minimal APIs or controllers
- API-17. URL style (moved: APD-01 in `dev-stack:api-design`)
- API-03. Request and response contracts
- API-11. JSON settings
- API-04. Error contract (moved: APD-02 in `dev-stack:api-design`)
- API-05. Expected failures: exceptions or result values
- API-08. Request validation
- API-02. Endpoint organization
- API-06. Mediator or direct calls
- API-07. Object mapping
- CFG-01. Options pattern and validation: in `references/decisions-config.md`
- CFG-02. Secrets: in `references/decisions-config.md`
- CFG-08. Authentication model: in `references/decisions-config.md`
- CFG-09. Authorization model: in `references/decisions-config.md`
- API-12. Pagination style (moved: APD-03 in `dev-stack:api-design`): in `references/decisions-config.md`
- API-16. Health endpoint paths: in `references/decisions-config.md`
- CFG-06. HTTP resilience defaults: in `references/decisions-config.md`
- CFG-05. Outbound HTTP clients: in `references/decisions-config.md`
- API-15. CORS policy: in `references/decisions-config.md`
- API-14. Rate limiting: in `references/decisions-config.md`
- API-13. Idempotency for POST (moved: APD-04 in `dev-stack:api-design`): in `references/decisions-config.md`
- CFG-07. Background jobs: in `references/decisions-config.md`
- CFG-03. Feature flags: in `references/decisions-config.md`
- CFG-10. Localization of backend messages: in `references/decisions-config.md`
- Defaults

## API-01. Minimal APIs or controllers

- Question: Do we write new endpoints as minimal APIs or as controllers?
- Ask when: the first endpoint.
- Options: Minimal APIs: `MapGet`, `MapGroup`, `TypedResults`. Controllers: `[ApiController]` classes.
- Recommended: Minimal APIs. Microsoft recommends them for new projects, `dotnet new webapi` creates them, and the built-in `AddValidation` works only for minimal APIs.
- Choose another option when: OData, MVC model binder or filter extensibility, application parts, or an existing controller code base.
- Depends on: none.
- Revisit when: never for new code.
- Check: judge (no mix of both styles in one project).
- Detect: ASP-DET-API-01

## API-17. URL style

Moved to `dev-stack:api-design` as APD-01. A project that accepted API-17 keeps its answer. The wiring stays in this skill.

## API-03. Request and response contracts

- Question: Do endpoints use their own request and response types, or return domain or EF entities?
- Ask when: the first endpoint with a body.
- Options: A `sealed record` per request and per response. One shared record per resource for request and response. Entities directly.
- Recommended: A `sealed record` per request and per response, in the feature folder. Entities cause over-posting, change the contract with each schema change, and can loop through navigation properties.
- Choose another option when: an internal admin tool can share one record per resource. Public endpoints use separate records.
- Depends on: API-01.
- Revisit when: never.
- Check: judge.
- Detect: none

## API-11. JSON settings

- Question: Do we keep the web JSON defaults and add enums as strings and strict number handling?
- Ask when: the first request or response type with an enum or a number.
- Options: Web defaults only (camelCase, case-insensitive read, numbers readable from strings, enums as numbers). Web defaults plus `JsonStringEnumConverter` and `NumberHandling = Strict`. Snake case (`JsonNamingPolicy.SnakeCaseLower`).
- Recommended: Web defaults plus `JsonStringEnumConverter` and `NumberHandling = Strict`, and `DateTimeOffset` for instants. String enums are readable, and strict numbers give `"type": "integer"` in the OpenAPI schema.
- Choose another option when: the clients expect snake case (Python or Ruby). An existing API keeps its settings, because a change breaks clients.
- Depends on: API-01.
- Revisit when: a new major version of System.Text.Json changes the web defaults. `JsonSerializerDefaults.Strict` exists since .NET 10 (checked by compile on 10.0.405 and 11.0.101), but it is not the web preset.
- Check: judge.
- Detect: ASP-DET-API-11

## API-04. Error contract

Moved to `dev-stack:api-design` as APD-02. A project that accepted API-04 keeps its answer. The wiring stays in this skill.

## API-05. Expected failures: exceptions or result values

- Question: For expected failures (not found, conflict, rule broken), do we return result values or throw exceptions, and do we use a result library?
- Ask when: the first handler that can fail for a business reason.
- Options: `TypedResults` unions at the endpoint and a small own result from the handler (a C# `union` on `net11.0`, `null`, or a closed record set). Custom exceptions mapped in one `IExceptionHandler`. ErrorOr. FluentResults, Ardalis.Result, or OneOf.
- Recommended: No library. Endpoints return `Results<...>` unions, and handlers return a small own result. On `net11.0`, that result is a C# `union` of case records (`dev-stack:csharp`). Exceptions are only for bugs and infrastructure failures. Plain status results with pattern matching cover most cases in idiomatic C#.
- Choose another option when: many layers pass errors up (ErrorOr, the only one of the four libraries with a release in the last 12 months). An existing code base that uses exceptions for flow keeps them, with one `IExceptionHandler` map.
- Depends on: APD-02.
- Revisit when: ASP.NET Core maps a C# `union` to `Results<...>` without code.
- Check: judge.
- Detect: ASP-DET-API-05

## API-08. Request validation

- Question: Do we validate requests with the built-in `AddValidation` (DataAnnotations), or with FluentValidation?
- Ask when: the first request type with a rule.
- Options: Built-in `builder.Services.AddValidation()` with DataAnnotations and `IValidatableObject`. FluentValidation with an explicit `ValidateAsync` call or a small endpoint filter. Manual checks in the handler.
- Recommended: FluentValidation when the project already uses it. Else the built-in `AddValidation` for shape rules (required, length, range, format). It is source-generated, needs no package, and writes a ProblemDetails 400.
- Choose another option when: many conditional or cross-field rules (FluentValidation). Controllers: the built-in validation does not apply, so use `[ApiController]` model validation or FluentValidation.
- Depends on: API-01, APD-02.
- Revisit when: the built-in validation gets a feature that the project needs. Since ASP.NET Core 11, it has async rules and localized messages.
- Check: tool (ASP-FV-AUTOVALIDATION, ASP-PKG-FV-ASPNETCORE) and judge (one library per contract).
- Detect: ASP-DET-API-08

## API-02. Endpoint organization

- Question: Do we map endpoints with a plain `MapGroup` extension per feature, or with a library?
- Ask when: the second endpoint.
- Options: A static `MapX(this IEndpointRouteBuilder)` per feature with `MapGroup` and named static handler methods. One class per endpoint with an own small `IEndpoint` interface and an assembly scan. FastEndpoints. Carter.
- Recommended: A static `MapX` per feature with `MapGroup` and named static handler methods. It needs no package, keeps the standard OpenAPI metadata, and XML comments reach OpenAPI only from named methods.
- Choose another option when: the team wants one file per endpoint (own `IEndpoint`, still no library). FastEndpoints only when the team already knows it.
- Depends on: API-01.
- Revisit when: the mapping lines in `Program.cs` grow past one screen.
- Check: judge.
- Detect: ASP-DET-API-02

## API-06. Mediator or direct calls

- Question: Do endpoints call handler classes directly, or through a mediator library?
- Ask when: the first endpoint with logic beyond one query.
- Options: No mediator: the endpoint injects a handler class and calls it. Mediator (martinothamar, MIT, source-generated). Wolverine as mediator. MediatR is not allowed (team decision Q28a: license change since version 13).
- Recommended: No mediator. One handler class per use case, injected into the endpoint, and cross-cutting code in endpoint filters. A mediator hides the path from endpoint to handler.
- Choose another option when: the team wants in-process notifications and pipeline behaviors across many handlers (Mediator by martinothamar). The service already uses Wolverine for messaging (Wolverine).
- Depends on: API-01.
- Revisit when: the same cross-cutting code repeats in many endpoint filters.
- Check: tool (ASP-PKG-MEDIATR).
- Detect: ASP-DET-API-06

## API-07. Object mapping

- Question: Do we map between entities and response types by hand, or with Mapperly?
- Ask when: the first response type built from an entity.
- Options: Manual: a static `ToResponse()` method or a constructor. Mapperly (source generator, Apache-2.0). AutoMapper is not allowed (team decision Q28a: license change since version 15).
- Recommended: Manual mapping. The compiler checks it, a debugger can step through it, and a LINQ projection (`Select(x => new OrderResponse(...))`) lets EF read only the needed columns.
- Choose another option when: many large, flat mappings make manual code a real burden (Mapperly, which reports missing members at build time).
- Depends on: API-03.
- Revisit when: mapping code passes about 10% of a feature.
- Check: tool (ASP-PKG-AUTOMAPPER).
- Detect: ASP-DET-API-07

## Defaults

| Area | Default | ID |
|------|---------|----|
| Endpoints | Minimal APIs | API-01 |
| Organization | Static `MapX` per feature, `MapGroup`, named static handler methods | API-02 |
| Contracts | `sealed record` per request and per response, no entities | API-03 |
| Errors | ProblemDetails everywhere, extension `code`, `traceId` | APD-02 |
| Expected failures | `TypedResults` union, no result library | API-05 |
| Handlers | Direct handler class, no mediator (MediatR is not allowed) | API-06 |
| Mapping | Manual, Mapperly for large mappings (AutoMapper is not allowed) | API-07 |
| Validation | `AddValidation` for shape rules, FluentValidation when the project uses it | API-08 |
| JSON | Web defaults, `JsonStringEnumConverter`, `NumberHandling.Strict`, `DateTimeOffset` | API-11 |
| Paging | Offset with a maximum page size and a stable sort | APD-03 |
| Idempotency | Natural (client id or unique key), key header only for external side effects | APD-04 |
| Rate limiting | Built-in limiter, 429, named policies on sensitive endpoints | API-14 |
| CORS | Same origin, else one named policy with exact origins | API-15 |
| Health | `/healthz/live` and `/healthz/ready` | API-16 |
| URLs | `/api/orders/{id}/line-items`, actions as `POST /api/orders/{id}/cancel` | APD-01 |
| Options | Typed options, DataAnnotations, `ValidateOnStart` | CFG-01 |
| Secrets | User-secrets in Development, environment or orchestrator secrets in production | CFG-02 |
| Feature flags | Plain options, Microsoft.FeatureManagement for rollouts | CFG-03 |
| Outbound HTTP | Typed client | CFG-05 |
| Resilience | Standard handler on all clients, no retry for unsafe methods | CFG-06 |
| Background work | `BackgroundService`, Hangfire when a job must survive a restart | CFG-07 |
| Authentication | JWT bearer from the IdP of the organization, browser SPA through a BFF | CFG-08 |
| Authorization | Fallback policy "authenticated user", named policies | CFG-09 |
| Messages | Stable `code` plus English `detail`, the client translates | CFG-10 |
