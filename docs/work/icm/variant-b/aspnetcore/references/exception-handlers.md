# Exception handlers

Detail for `IExceptionHandler`, the log of a handled exception, and `StatusCodeSelector`. Each code block compiled with SDK 11.0.101 on `net11.0` and with SDK 10.0.405 on `net10.0`, with `-warnaserror`.

## IExceptionHandler

Use an `IExceptionHandler` to map infrastructure exceptions to a status code. Return `false` for an exception that the handler does not know: the next handler or the default 500 response takes it.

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

- Write the response through `IProblemDetailsService`, so `CustomizeProblemDetails` also runs.
- Do not use `exception.Message` as the detail. The message can contain SQL, paths, or personal data.
- Register more than one handler when needed. They run in registration order.

## Handled exceptions are not logged

Since .NET 10, when `TryHandleAsync` returns `true`, the exception handler middleware does not:

- log `UnhandledException`,
- write the `HandledException` event,
- add the `error.type` tag to the `http.server.request.duration` metric.

What to do: log the exception in the handler, as the example does. Or keep the old behavior for each handled exception with `SuppressDiagnosticsCallback = _ => false` (next section).

## StatusCodeSelector

When only the status code changes, `StatusCodeSelector` is shorter than a handler:

```csharp
using Microsoft.AspNetCore.Diagnostics;

namespace Api.Snippets;

public static class ErrorSetup
{
    // Alternative to an IExceptionHandler when only the status code changes.
    public static IApplicationBuilder UseApiExceptionHandler(this IApplicationBuilder app) =>
        app.UseExceptionHandler(new ExceptionHandlerOptions
        {
            StatusCodeSelector = exception => exception switch
            {
                TimeoutException => StatusCodes.Status504GatewayTimeout,
                _ => StatusCodes.Status500InternalServerError,
            },
            // Keep the framework log and the error.type metric for handled exceptions (changed in .NET 10).
            SuppressDiagnosticsCallback = _ => false,
        });
}
```
