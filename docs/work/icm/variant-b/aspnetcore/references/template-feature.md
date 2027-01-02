# Program template: feature, options, typed client

Part of the program template for a new API (.NET 11). Each block compiled with SDK 11.0.101 on `net11.0` and with SDK 10.0.405 on `net10.0`, `-warnaserror`, and `AnalysisLevel=latest-recommended` (2026-12-11). The code is the same on both targets.

## Contents

- Feature endpoints and handler
- Options class
- Typed client and health check

## Feature endpoints and handler

One static class per feature. Named static handler methods, so XML comments reach OpenAPI and tests can call them. `Results<...>` declares each outcome.

```csharp
using System.ComponentModel.DataAnnotations;
using Microsoft.AspNetCore.Http.HttpResults;

namespace Api.Features.Orders;

public enum OrderStatus { Draft, Placed, Shipped }

public sealed record OrderResponse(Guid Id, string Sku, int Quantity, OrderStatus Status, DateTimeOffset CreatedAt);

public sealed record CreateOrderRequest(
    [property: Required, MaxLength(32)] string Sku,
    [property: Range(1, 1000)] int Quantity);

public static class OrderEndpoints
{
    public static IServiceCollection AddOrders(this IServiceCollection services) =>
        services.AddScoped<OrderHandler>();

    public static IEndpointRouteBuilder MapOrders(this IEndpointRouteBuilder app)
    {
        var group = app.MapGroup("/api/orders").WithTags("Orders");

        group.MapGet("/{id:guid}", GetById).WithName("GetOrder");
        group.MapPost("/", Create)
            .WithName("CreateOrder")
            .RequireAuthorization("orders:write")
            .RequireRateLimiting("per-user");
        group.MapPost("/{id:guid}/cancel", Cancel).WithName("CancelOrder");

        return app;
    }

    private static async Task<Results<Ok<OrderResponse>, NotFound>> GetById(
        Guid id, OrderHandler orders, CancellationToken cancellationToken) =>
        await orders.FindAsync(id, cancellationToken) is { } order
            ? TypedResults.Ok(order)
            : TypedResults.NotFound();

    private static async Task<Created<OrderResponse>> Create(
        CreateOrderRequest request, OrderHandler orders, CancellationToken cancellationToken)
    {
        var order = await orders.CreateAsync(request, cancellationToken);
        return TypedResults.Created($"/api/orders/{order.Id}", order);
    }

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
}

public enum CancelResult { Done, NotFound, AlreadyShipped }

public sealed class OrderHandler(TimeProvider time)
{
    public Task<OrderResponse?> FindAsync(Guid id, CancellationToken cancellationToken) =>
        Task.FromResult<OrderResponse?>(null);

    public Task<OrderResponse> CreateAsync(CreateOrderRequest request, CancellationToken cancellationToken) =>
        Task.FromResult(new OrderResponse(Guid.CreateVersion7(), request.Sku, request.Quantity,
            OrderStatus.Placed, time.GetUtcNow()));

    public Task<CancelResult> CancelAsync(Guid id, CancellationToken cancellationToken) =>
        Task.FromResult(CancelResult.NotFound);
}
```

## Options class

```csharp
using System.ComponentModel.DataAnnotations;

namespace Api.Infrastructure;

public sealed class PaymentOptions
{
    public const string SectionName = "Payment";

    [Required]
    public required Uri BaseUrl { get; set; }

    [Range(1, 60)]
    public int TimeoutSeconds { get; set; } = 10;
}
```

## Typed client and health check

The typed client gets its settings from `IOptions<T>` in the constructor. The resilience handler comes from `ConfigureHttpClientDefaults` in `Program.cs`.

```csharp
using Microsoft.Extensions.Diagnostics.HealthChecks;
using Microsoft.Extensions.Options;

namespace Api.Infrastructure;

public sealed record PaymentResult(string Id, string Status);

public sealed class PaymentClient
{
    private readonly HttpClient _http;

    public PaymentClient(HttpClient http, IOptions<PaymentOptions> options)
    {
        _http = http;
        _http.BaseAddress = options.Value.BaseUrl;
    }

    public Task<PaymentResult?> GetAsync(string id, CancellationToken cancellationToken) =>
        _http.GetFromJsonAsync<PaymentResult>($"payments/{Uri.EscapeDataString(id)}", cancellationToken);

    public async Task<bool> PingAsync(CancellationToken cancellationToken)
    {
        using var response = await _http.GetAsync("health", cancellationToken);
        return response.IsSuccessStatusCode;
    }
}

public sealed class PaymentApiHealthCheck(PaymentClient client) : IHealthCheck
{
    public async Task<HealthCheckResult> CheckHealthAsync(
        HealthCheckContext context, CancellationToken cancellationToken = default) =>
        await client.PingAsync(cancellationToken)
            ? HealthCheckResult.Healthy()
            : HealthCheckResult.Unhealthy("Payment API does not respond.");
}
```
