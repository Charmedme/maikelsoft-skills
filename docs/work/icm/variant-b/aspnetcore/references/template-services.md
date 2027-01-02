# Program template: exception handler, background service, resilience

Part of the program template for a new API (.NET 11). Each block compiled with SDK 11.0.101 on `net11.0` and with SDK 10.0.405 on `net10.0`, `-warnaserror`, and `AnalysisLevel=latest-recommended` (2026-12-11). The code is the same on both targets.

## Contents

- Exception handler
- Background service
- Shared resilience settings for one client

## Exception handler

```csharp
using Microsoft.AspNetCore.Diagnostics;

namespace Api.Infrastructure;

public sealed class ConcurrencyConflictException(string message) : Exception(message);

// Maps known infrastructure exceptions to a status code. Unknown exceptions go to the default 500 handler.
internal sealed partial class ApiExceptionHandler(
    IProblemDetailsService problemDetails, ILogger<ApiExceptionHandler> logger) : IExceptionHandler
{
    public async ValueTask<bool> TryHandleAsync(
        HttpContext httpContext, Exception exception, CancellationToken cancellationToken)
    {
        if (exception is not ConcurrencyConflictException)
        {
            return false;
        }

        // Since .NET 10, the middleware does not log an exception that a handler handles. Log it here.
        LogConflict(exception, httpContext.Request.Path);

        httpContext.Response.StatusCode = StatusCodes.Status409Conflict;
        return await problemDetails.TryWriteAsync(new ProblemDetailsContext
        {
            HttpContext = httpContext,
            Exception = exception,
            ProblemDetails =
            {
                Title = "The resource was changed by another request.",
                Extensions = { ["code"] = "concurrency.conflict" },
            },
        });
    }

    [LoggerMessage(Level = LogLevel.Warning, Message = "Concurrency conflict on {Path}")]
    private partial void LogConflict(Exception exception, string path);
}
```

## Background service

```csharp
namespace Api.Infrastructure;

public interface IOutbox
{
    Task PublishPendingAsync(CancellationToken cancellationToken);
}

public sealed class Outbox : IOutbox
{
    public Task PublishPendingAsync(CancellationToken cancellationToken) => Task.CompletedTask;
}

public sealed partial class OutboxPublisher(
    IServiceScopeFactory scopes, TimeProvider time, ILogger<OutboxPublisher> logger) : BackgroundService
{
    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        using var timer = new PeriodicTimer(TimeSpan.FromSeconds(10), time);
        while (await timer.WaitForNextTickAsync(stoppingToken))
        {
            try
            {
                await using var scope = scopes.CreateAsyncScope();
                var outbox = scope.ServiceProvider.GetRequiredService<IOutbox>();
                await outbox.PublishPendingAsync(stoppingToken);
            }
            catch (Exception ex) when (ex is not OperationCanceledException)
            {
                LogPublishFailed(ex);
            }
        }
    }

    [LoggerMessage(Level = LogLevel.Error, Message = "Outbox publish failed")]
    private partial void LogPublishFailed(Exception exception);
}
```

## Shared resilience settings for one client

Retries off for unsafe methods, and shorter timeouts. `Program.cs` already adds a default handler to each client, so this client removes it first. Else the two handlers stack (16 attempts instead of 4). `RemoveAllResilienceHandlers` is experimental (EXTEXP0001) in 11.1.0 and 10.11.1. `DisableForUnsafeHttpMethods` is stable.

```csharp
using Microsoft.Extensions.Http.Resilience;

namespace Api.Infrastructure;

public sealed class ShippingClient(HttpClient http)
{
    public Task<HttpResponseMessage> BookAsync(HttpContent body, CancellationToken cancellationToken) =>
        http.PostAsync("bookings", body, cancellationToken);
}

public static class ResilienceSetup
{
    public static IServiceCollection AddShipping(this IServiceCollection services)
    {
        var shipping = services.AddHttpClient<ShippingClient>(
            client => client.BaseAddress = new Uri("https://shipping.example"));

        // Program.cs adds a standard handler to each client. A second handler stacks:
        // 4 attempts become 16. Remove the default first. The API is experimental in 11.1.0.
#pragma warning disable EXTEXP0001 // RemoveAllResilienceHandlers: replace the default handler for this client only.
        shipping.RemoveAllResilienceHandlers();
#pragma warning restore EXTEXP0001

        shipping.AddStandardResilienceHandler(options =>
        {
            // POST is not idempotent here: no retry for unsafe methods.
            options.Retry.DisableForUnsafeHttpMethods();
            options.TotalRequestTimeout.Timeout = TimeSpan.FromSeconds(20);
            options.AttemptTimeout.Timeout = TimeSpan.FromSeconds(5);
        });
        return services;
    }
}
```
