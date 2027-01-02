# Program template (.NET 11)

A complete `Program.cs` for a new API, with the files it uses. Each block compiled with SDK 11.0.101 on `net11.0` and with SDK 10.0.405 on `net10.0`, `-warnaserror`, and `AnalysisLevel=latest-recommended` (2026-12-11). The code is the same on both targets. A run confirmed the behavior: a missing `Payment:BaseUrl` stops the start, `/healthz/live` returns 200 without a token, and other paths return a 401 ProblemDetails.

Packages: `Microsoft.AspNetCore.OpenApi`, `Microsoft.Extensions.Http.Resilience`, `Microsoft.AspNetCore.Authentication.JwtBearer`. Each new package needs the approval of the human (`references/stack-rules.md`, section 5).

`Directory.Packages.props` for `net11.0`. The restore audit failed without the last line: `JwtBearer` 11.0.1 brings `Microsoft.Bcl.Cryptography` 10.0.2 through `Microsoft.IdentityModel` 8.19.2, and that version has CVE-2026-128145 (NU1903). On `net10.0`, use 10.0.16, 10.11.1, 10.0.16, and pin 10.0.16.

```xml
<ItemGroup>
  <PackageVersion Include="Microsoft.AspNetCore.OpenApi" Version="11.0.1" />
  <PackageVersion Include="Microsoft.Extensions.Http.Resilience" Version="11.1.0" />
  <PackageVersion Include="Microsoft.AspNetCore.Authentication.JwtBearer" Version="11.0.1" />
  <!-- Transitive pin (CentralPackageTransitivePinningEnabled): CVE-2026-128145 in 10.0.2. -->
  <PackageVersion Include="Microsoft.Bcl.Cryptography" Version="11.0.1" />
</ItemGroup>
```

## Contents

- Program.cs
- Feature endpoints and handler: in `references/template-feature.md`
- Options class: in `references/template-feature.md`
- Typed client and health check: in `references/template-feature.md`
- Exception handler: in `references/template-services.md`
- Background service: in `references/template-services.md`
- Shared resilience settings for one client: in `references/template-services.md`
- Worker service (no web): in `references/template-worker-controller.md`
- Controller (existing controller code only): in `references/template-worker-controller.md`

## Program.cs

The order of the `Use...` calls is the behavior. Change it only with a reason.

```csharp
using System.Text.Json.Serialization;
using System.Threading.RateLimiting;
using Api.Features.Orders;
using Api.Infrastructure;
using Microsoft.AspNetCore.HttpOverrides;
using Microsoft.AspNetCore.Authorization;

var builder = WebApplication.CreateBuilder(args);

// Catch captive dependencies and missing registrations at startup in each environment.
builder.Host.UseDefaultServiceProvider(options =>
{
    options.ValidateScopes = true;
    options.ValidateOnBuild = true;
});

// Errors: ProblemDetails for every error response.
builder.Services.AddProblemDetails(options =>
    options.CustomizeProblemDetails = context =>
        context.ProblemDetails.Extensions["traceId"] = context.HttpContext.TraceIdentifier);
builder.Services.AddExceptionHandler<ApiExceptionHandler>();

// Validation of minimal API parameters (DataAnnotations).
builder.Services.AddValidation();

// JSON for minimal APIs.
builder.Services.ConfigureHttpJsonOptions(options =>
{
    options.SerializerOptions.Converters.Add(new JsonStringEnumConverter());
    options.SerializerOptions.NumberHandling = JsonNumberHandling.Strict;
});

builder.Services.AddOpenApi();
builder.Services.AddSingleton(TimeProvider.System);

// Options: bind, validate, fail at startup.
builder.Services.AddOptions<PaymentOptions>()
    .BindConfiguration(PaymentOptions.SectionName)
    .ValidateDataAnnotations()
    .ValidateOnStart();

// Outbound HTTP: one resilience handler for each client.
builder.Services.ConfigureHttpClientDefaults(http => http.AddStandardResilienceHandler());
builder.Services.AddHttpClient<PaymentClient>();

// Health.
builder.Services.AddHealthChecks()
    .AddCheck<PaymentApiHealthCheck>("payment-api", tags: ["ready"]);

// Background work.
builder.Services.AddHostedService<OutboxPublisher>();
builder.Services.AddScoped<IOutbox, Outbox>();
builder.Services.AddOrders();
builder.Services.AddShipping();

// Behind a reverse proxy: trust only the known proxy network.
builder.Services.Configure<ForwardedHeadersOptions>(options =>
{
    options.ForwardedHeaders = ForwardedHeaders.XForwardedFor | ForwardedHeaders.XForwardedProto;
    options.KnownIPNetworks.Add(System.Net.IPNetwork.Parse("10.0.0.0/8"));
});

// CORS: one named policy, exact origins from configuration.
var origins = builder.Configuration.GetSection("Cors:Origins").Get<string[]>() ?? [];
builder.Services.AddCors(options =>
    options.AddPolicy("web", policy => policy.WithOrigins(origins).AllowAnyHeader().AllowAnyMethod()));

// Authentication and authorization: secure by default.
builder.Services.AddAuthentication().AddJwtBearer();
builder.Services.AddAuthorizationBuilder()
    .SetFallbackPolicy(new AuthorizationPolicyBuilder().RequireAuthenticatedUser().Build())
    .AddPolicy("orders:write", policy => policy.RequireClaim("scope", "orders.write"));

// Rate limiting: named policy on sensitive endpoints, 429 to the client.
builder.Services.AddRateLimiter(options =>
{
    options.RejectionStatusCode = StatusCodes.Status429TooManyRequests;
    options.AddPolicy("per-user", context => RateLimitPartition.GetFixedWindowLimiter(
        context.User.Identity?.Name ?? context.Connection.RemoteIpAddress?.ToString() ?? "anonymous",
        _ => new FixedWindowRateLimiterOptions { PermitLimit = 100, Window = TimeSpan.FromMinutes(1) }));
});

var app = builder.Build();

app.UseForwardedHeaders();
app.UseExceptionHandler();
app.UseStatusCodePages();
if (!app.Environment.IsDevelopment())
{
    app.UseHsts();
}
app.UseHttpsRedirection();
app.UseCors("web");
app.UseAuthentication();
app.UseAuthorization();
app.UseRateLimiter();

if (app.Environment.IsDevelopment())
{
    app.MapOpenApi().AllowAnonymous();
}

app.MapHealthChecks("/healthz/live", new() { Predicate = _ => false }).AllowAnonymous().ShortCircuit();
app.MapHealthChecks("/healthz/ready", new() { Predicate = check => check.Tags.Contains("ready") })
    .AllowAnonymous().ShortCircuit();

app.MapOrders();

app.Run();
```
