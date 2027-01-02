# Program template: worker and controller

Part of the program template for a new API (.NET 11). Each block compiled with SDK 11.0.101 on `net11.0` and with SDK 10.0.405 on `net10.0`, `-warnaserror`, and `AnalysisLevel=latest-recommended` (2026-12-11). The code is the same on both targets.

## Contents

- Worker service (no web)
- Controller (existing controller code only)

## Worker service (no web)

`Host.CreateApplicationBuilder` gives the same configuration, logging, and DI without Kestrel.

```csharp
using Worker;

var builder = Host.CreateApplicationBuilder(args);

builder.Services.Configure<HostOptions>(options =>
{
    // Keep under the grace period of the orchestrator (Kubernetes default: 30 s).
    options.ShutdownTimeout = TimeSpan.FromSeconds(25);
    options.BackgroundServiceExceptionBehavior = BackgroundServiceExceptionBehavior.StopHost;
});
builder.Services.AddSingleton(TimeProvider.System);
builder.Services.AddHostedService<CacheWarmer>();

var host = builder.Build();
await host.RunAsync();
```

```csharp
namespace Worker;

// Since .NET 10, ExecuteAsync runs on a background thread. Work that must finish before
// the host starts goes in StartAsync.
public sealed partial class CacheWarmer(ILogger<CacheWarmer> logger) : BackgroundService
{
    public override async Task StartAsync(CancellationToken cancellationToken)
    {
        await WarmAsync(cancellationToken);
        await base.StartAsync(cancellationToken);
    }

    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        try
        {
            await Task.Delay(Timeout.InfiniteTimeSpan, stoppingToken);
        }
        catch (OperationCanceledException) when (stoppingToken.IsCancellationRequested)
        {
            LogStopping();
        }
    }

    private static Task WarmAsync(CancellationToken cancellationToken) => Task.CompletedTask;

    [LoggerMessage(Level = LogLevel.Information, Message = "Cache warmer stops")]
    private partial void LogStopping();
}
```

## Controller (existing controller code only)

Use this shape when the project already has controllers (decision API-01). `[ApiController]` turns on model validation and the ProblemDetails 400 response.

```csharp
using System.Text.Json.Serialization;
using Mvc.Features.Invoices;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddProblemDetails();
builder.Services.AddControllers()
    .AddJsonOptions(options =>
    {
        // Controllers use their own JSON options object, not ConfigureHttpJsonOptions.
        options.JsonSerializerOptions.Converters.Add(new JsonStringEnumConverter());
        options.JsonSerializerOptions.NumberHandling = JsonNumberHandling.Strict;
    });
builder.Services.AddScoped<InvoiceHandler>();

var app = builder.Build();

app.UseExceptionHandler();
app.UseStatusCodePages();
app.MapControllers();

app.Run();
```

```csharp
using System.ComponentModel.DataAnnotations;
using Microsoft.AspNetCore.Mvc;

namespace Mvc.Features.Invoices;

public sealed record InvoiceResponse(Guid Id, decimal Amount);

public sealed record CreateInvoiceRequest([property: Range(0.01, 1_000_000)] decimal Amount);

public sealed class InvoiceHandler
{
    public Task<InvoiceResponse?> FindAsync(Guid id, CancellationToken cancellationToken) =>
        Task.FromResult<InvoiceResponse?>(null);

    public Task<InvoiceResponse> CreateAsync(CreateInvoiceRequest request, CancellationToken cancellationToken) =>
        Task.FromResult(new InvoiceResponse(Guid.CreateVersion7(), request.Amount));
}

// Existing controller code base: [ApiController] gives model validation and ProblemDetails for 400.
[ApiController]
[Route("api/invoices")]
public sealed class InvoicesController(InvoiceHandler invoices) : ControllerBase
{
    [HttpGet("{id:guid}", Name = "GetInvoice")]
    [ProducesResponseType<InvoiceResponse>(StatusCodes.Status200OK)]
    [ProducesResponseType(StatusCodes.Status404NotFound)]
    public async Task<ActionResult<InvoiceResponse>> GetById(Guid id, CancellationToken cancellationToken) =>
        await invoices.FindAsync(id, cancellationToken) is { } invoice ? Ok(invoice) : NotFound();

    [HttpPost]
    [ProducesResponseType<InvoiceResponse>(StatusCodes.Status201Created)]
    [ProducesResponseType<ValidationProblemDetails>(StatusCodes.Status400BadRequest)]
    public async Task<ActionResult<InvoiceResponse>> Create(
        CreateInvoiceRequest request, CancellationToken cancellationToken)
    {
        var invoice = await invoices.CreateAsync(request, cancellationToken);
        return CreatedAtRoute("GetInvoice", new { id = invoice.Id }, invoice);
    }
}
```
