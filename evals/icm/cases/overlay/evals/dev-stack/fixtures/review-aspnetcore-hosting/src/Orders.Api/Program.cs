using System.Net;
using System.Threading.RateLimiting;
using Microsoft.AspNetCore.HttpOverrides;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Http.Resilience;
using Orders.Api.Data;
using Orders.Api.Errors;
using Orders.Api.Health;
using Orders.Api.Orders;
using Orders.Api.Partners;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddProblemDetails();
builder.Services.AddValidation();
builder.Services.AddSingleton(TimeProvider.System);
builder.Services.AddExceptionHandler<DomainExceptionHandler>();

builder.Services.AddOptions<OrdersOptions>()
    .BindConfiguration(OrdersOptions.SectionName)
    .ValidateDataAnnotations()
    .ValidateOnStart();

builder.Services.Configure<PartnerOptions>(builder.Configuration.GetSection(PartnerOptions.SectionName));

builder.Services.AddDbContext<OrdersDbContext>(options =>
    options.UseNpgsql(builder.Configuration.GetConnectionString("Orders")));

builder.Services.AddHttpClient<PartnerWebhookClient>()
    .AddStandardResilienceHandler(options => options.Retry.DisableForUnsafeHttpMethods());
builder.Services.AddSingleton<PartnerNotifier>();

builder.Services.Configure<HostOptions>(options => options.ShutdownTimeout = TimeSpan.FromSeconds(60));

builder.Services.Configure<ForwardedHeadersOptions>(options =>
{
    options.ForwardedHeaders = ForwardedHeaders.XForwardedFor | ForwardedHeaders.XForwardedProto;
    options.KnownNetworks.Add(new Microsoft.AspNetCore.HttpOverrides.IPNetwork(IPAddress.Parse("10.0.0.0"), 8));
});

builder.Services.AddCors(options => options.AddPolicy("partners", policy =>
    policy.SetIsOriginAllowed(_ => true).AllowCredentials().AllowAnyHeader().AllowAnyMethod()));

builder.Services.AddRateLimiter(options =>
    options.AddPolicy("partner-api", context => RateLimitPartition.GetFixedWindowLimiter(
        context.Connection.RemoteIpAddress?.ToString() ?? "unknown",
        _ => new FixedWindowRateLimiterOptions { PermitLimit = 100, Window = TimeSpan.FromMinutes(1) })));

builder.Services.AddHealthChecks()
    .AddCheck<DatabaseHealthCheck>("database", tags: ["ready"]);

var app = builder.Build();

app.UseExceptionHandler();
app.UseStatusCodePages();
app.UseCors("partners");
app.UseRateLimiter();
app.UseForwardedHeaders();

app.MapHealthChecks("/healthz/live", new() { Predicate = _ => false }).AllowAnonymous().ShortCircuit();
app.MapHealthChecks("/healthz/ready", new() { Predicate = check => check.Tags.Contains("ready") })
    .AllowAnonymous().ShortCircuit();

app.MapOrders();
app.MapPartners();

await app.RunAsync();
