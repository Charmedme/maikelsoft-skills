# Health checks, uploads, proxy, telemetry

Where health checks, short-circuit endpoints, and file uploads go, Kestrel behind a proxy, and the logging and telemetry of the pipeline. The security rules for uploads are in `dev-stack:secure-coding`. Each code block compiled with SDK 11.0.101 on `net11.0` and with SDK 10.0.405 on `net10.0`. The attribute `[ShortCircuit]` needs `net11.0`.

## Health checks

Decision API-16:

```csharp
builder.Services.AddHealthChecks()
    .AddCheck<PaymentApiHealthCheck>("payment-api", tags: ["ready"]);

app.MapHealthChecks("/healthz/live", new() { Predicate = _ => false }).AllowAnonymous().ShortCircuit();
app.MapHealthChecks("/healthz/ready", new() { Predicate = check => check.Tags.Contains("ready") })
    .AllowAnonymous().ShortCircuit();
```

- Liveness runs no checks. It answers "the process runs". A dependency check on liveness makes the orchestrator restart all pods when the database is slow.
- Readiness runs the checks with the tag `ready`. It answers "send me traffic".
- Keep each check cheap, with a short timeout. A health check runs every few seconds.
- With a fallback policy, mark both endpoints `AllowAnonymous()`. A run of the template returned 200 on `/healthz/live` without a token.
- Keep them off the public ingress, or bind them to an internal port with `RequireHost`:

```csharp
namespace Api.Snippets;

public static class HealthSetup
{
    // Health endpoints on an internal port only, so the public ingress cannot reach them.
    public static void MapInternalHealth(this WebApplication app)
    {
        app.MapHealthChecks("/healthz/live", new() { Predicate = _ => false })
            .RequireHost("*:8081").AllowAnonymous().ShortCircuit();
        app.MapHealthChecks("/healthz/ready", new() { Predicate = check => check.Tags.Contains("ready") })
            .RequireHost("*:8081").AllowAnonymous().ShortCircuit();
    }
}
```

The probe settings for Kubernetes are in `dev-stack:kubernetes`.

## Short-circuit endpoints

`.ShortCircuit()` runs the endpoint right after routing and skips the later middleware (authentication, CORS, rate limiting). Use it for health checks and `robots.txt`. Do not use it on an endpoint that needs a user. On a handler method or a controller, the attribute `[ShortCircuit]` does the same (ASP.NET Core 11).

## File uploads

Size limits, file signatures, storage outside the web root, and malware scans are in `dev-stack:secure-coding`. The host parts:

- Kestrel `MaxRequestBodySize` is 30,000,000 bytes by default. Set a smaller limit per endpoint.
- Stream large files. Do not copy a whole upload into a `MemoryStream`.
- Put a rate limit policy on the upload endpoint.

```csharp
using Microsoft.AspNetCore.Mvc;

namespace Api.Snippets;

public static class UploadSetup
{
    // A smaller body limit for one endpoint than the Kestrel default (30,000,000 bytes).
    public static void MapUpload(this IEndpointRouteBuilder app) =>
        app.MapPost("/api/files", (IFormFile file) => TypedResults.Accepted((string?)null))
            .WithMetadata(new RequestSizeLimitAttribute(5_000_000))
            .RequireRateLimiting("per-user");
}
```

## Kestrel behind a proxy

- HTTP/2 and HTTP/3: Kestrel 11 rejects a request with `Connection`, `Proxy-Connection`, `Keep-Alive`, `TE` (other than `trailers`), `Transfer-Encoding`, or `Upgrade` as malformed.
- HTTP/1.1: a request with both `Content-Length` and `Transfer-Encoding` still runs, but Kestrel closes the connection after the response (a defense against request smuggling). Earlier versions get the same change in servicing updates.
- What to do: check the gateways and proxies that translate HTTP/1.1 to HTTP/2. Clients that follow the HTTP standard see no change.
- Response compression always adds `Vary: Accept-Encoding` when it is on.

## Logging and telemetry

The logging pipeline (ILogger, `[LoggerMessage]`, Serilog, OpenTelemetry, Application Insights) is in `dev-stack:dotnet-observability`. The host rules here:

- Log with `[LoggerMessage]` methods, as in the template.
- An `IExceptionHandler` that returns `true` must log the exception (since .NET 10, `references/exception-handlers.md`).
- The hosting `Activity` has the OpenTelemetry HTTP server tags (`http.request.method`, `http.route`, `http.response.status_code`). `OpenTelemetry.Instrumentation.AspNetCore` is no longer necessary for these tags. Update it to the latest version, else the tags come two times.
- `http.server.request.duration` has an `error.type` dimension for 5xx responses. Check the cardinality budget of the metrics backend.
- `Activity.StatusDescription` no longer contains the exception message.
- An Aspire ServiceDefaults project already adds OpenTelemetry, health checks, and resilience. Do not add them a second time.
