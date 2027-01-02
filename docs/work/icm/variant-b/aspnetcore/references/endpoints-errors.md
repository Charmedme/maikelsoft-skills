# Endpoints, errors, validation, JSON

Detail for minimal API endpoints, request and response types, ProblemDetails, exception handlers, validation, and JSON settings. Each code block compiled with SDK 11.0.101 on `net11.0` and with SDK 10.0.405 on `net10.0`, with `-warnaserror`. The full feature example is in `references/template-feature.md`, section "Feature endpoints and handler".

## Contents

- Endpoint shape
- TypedResults and Results unions
- Status codes
- Request and response types
- Handlers and mapping
- Endpoint filters
- Errors: the ProblemDetails setup
- Expected failures
- IExceptionHandler: in `references/exception-handlers.md`
- Handled exceptions are not logged: in `references/exception-handlers.md`
- StatusCodeSelector: in `references/exception-handlers.md`
- Validation with AddValidation: in `references/validation-json.md`
- Validation with FluentValidation: in `references/validation-json.md`
- JSON settings: in `references/validation-json.md`
- Controllers in an existing code base: in `references/validation-json.md`
- OpenAPI and versioning: in `references/validation-json.md`

## Endpoint shape

- One static class per feature with `MapX(this IEndpointRouteBuilder)` and a `MapGroup` for the shared prefix, tags, and policies.
- Named static handler methods, not long lambdas. XML comments on named methods reach OpenAPI, a stack trace shows the method name, and a unit test can call the method.
- Give each endpoint a stable name with `.WithName("GetOrder")`. Client generators and `CreatedAtRoute` use it.
- Put shared metadata on the group: `.RequireAuthorization(...)`, `.RequireRateLimiting(...)`, `.ProducesProblem(...)`.
- Bind parameters from the route, the query, the body, and DI. Use `[AsParameters]` to group many query parameters in one record.

## TypedResults and Results unions

`TypedResults.Ok(x)` returns `Ok<T>`. `Results.Ok(x)` returns `IResult`. The typed form gives OpenAPI the response type and lets a unit test check the result without a server.

When a handler has more than one outcome, declare the union:

```csharp
private static async Task<Results<Ok<OrderResponse>, NotFound>> GetById(
    Guid id, OrderHandler orders, CancellationToken cancellationToken) =>
    await orders.FindAsync(id, cancellationToken) is { } order
        ? TypedResults.Ok(order)
        : TypedResults.NotFound();
```

A lambda with a ternary of two `TypedResults` and no declared return type does not compile. The compiler cannot find a common type and tries `RequestDelegate`: the build gives CS1678 and CS1661.

`TypedResults.Problem(...)` in a union does not add the status code to the OpenAPI document. Add `.ProducesProblem(409)` on the endpoint or the group.

For a handler with many outcomes (about 7 or more), `IResult` with `Results.X` is acceptable. Declare the status codes with `.Produces<T>(200)` and `.ProducesProblem(...)`. Suppress `ASP-RESULTS-UNTYPED` on that line with a reason.

## Status codes

| Operation | Success | Common errors |
|-----------|---------|---------------|
| GET one item | 200 | 404 |
| GET list | 200 (empty list, not 404) | 400 (bad paging) |
| POST create | 201 with `Location` | 400, 409 |
| POST action (`/orders/{id}/cancel`) | 200 or 204 | 404, 409 |
| PUT replace | 200 or 204 | 400, 404, 409 |
| PATCH | 200 | 400, 404, 409 |
| DELETE | 204 | 404, 409 |
| Any | | 401 no user, 403 no permission, 429 rate limit |

## Request and response types

```csharp
public sealed record OrderResponse(Guid Id, string Sku, int Quantity, OrderStatus Status, DateTimeOffset CreatedAt);

public sealed record CreateOrderRequest(
    [property: Required, MaxLength(32)] string Sku,
    [property: Range(1, 1000)] int Quantity);
```

- One record per request and per response (decision API-03). A request has no `Id` or `CreatedAt` that the server sets, so a client cannot over-post them.
- `DateTimeOffset` for instants. It keeps the offset and writes ISO 8601 with the offset.
- `AddValidation` reads the attributes on positional record parameters with or without `property:`. A run confirmed both forms. Use `property:` when the attributes must also show on the property, for example for MVC.
- Add `<summary>` comments to public request and response types when the project generates OpenAPI from XML comments (`dev-stack:aspnetcore-openapi`).

## Handlers and mapping

- The endpoint injects one handler class per use case and calls it (decision API-06). The handler holds the logic and the data access. MediatR is not allowed.
- Map by hand: a static `ToResponse()` extension method, a constructor, or a LINQ projection `Select(x => new OrderResponse(...))` that lets EF read only the needed columns. For large mappings, Mapperly (decision API-07). AutoMapper is not allowed.

## Endpoint filters

An endpoint filter runs before and after one endpoint or a group. Use it for cross-cutting work: validation, an idempotency key, audit. It replaces a mediator pipeline behavior.

```csharp
group.MapPost("/", Create).AddEndpointFilter<ValidationFilter<CreateOrderRequest>>();
```

Filters run in the order of the `AddEndpointFilter` calls. A filter on a group runs before a filter on an endpoint.

## Errors: the ProblemDetails setup

```csharp
builder.Services.AddProblemDetails(options =>
    options.CustomizeProblemDetails = context =>
        context.ProblemDetails.Extensions["traceId"] = context.HttpContext.TraceIdentifier);
builder.Services.AddExceptionHandler<ApiExceptionHandler>();

var app = builder.Build();

app.UseExceptionHandler();
app.UseStatusCodePages();
```

- `UseExceptionHandler` catches each unhandled exception and writes a ProblemDetails 500 response.
- `UseStatusCodePages` gives a ProblemDetails body to an empty error response, for example a bare `TypedResults.NotFound()` or the 401 from authentication.
- `CustomizeProblemDetails` adds fields to each ProblemDetails. A run of the template returned `{"title":"Unauthorized","status":401,"traceId":"..."}` with `Content-Type: application/problem+json`.
- No try/catch in endpoints. A local try/catch is right only to change one known exception into one result.

## Expected failures

An expected failure is a result, not an exception (decision API-05). The handler returns a small result, and the endpoint maps it:

```csharp
private static async Task<Results<NoContent, NotFound, ProblemHttpResult>> Cancel(
    Guid id, OrderHandler orders, CancellationToken cancellationToken) =>
    await orders.CancelAsync(id, cancellationToken) switch
    {
        CancelResult.Done => TypedResults.NoContent(),
        CancelResult.NotFound => TypedResults.NotFound(),
        _ => TypedResults.Problem(
            statusCode: StatusCodes.Status409Conflict,
            title: "The order is already shipped.",
            extensions: new Dictionary<string, object?> { ["code"] = "order.already_shipped" }),
    };
```

The `code` extension is stable. Clients act on it and translate it (decisions APD-02, CFG-10). The `title` is English text for people.
