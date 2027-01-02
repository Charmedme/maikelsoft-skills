# Hosting, DI, and options

Detail for the host, the DI container, configuration, options, hosted services, and shutdown. Each code block compiled with SDK 11.0.101 on `net11.0` and with SDK 10.0.405 on `net10.0`, with `-warnaserror`. The section "Async options validation" (in `references/options-packages-hosted.md`) needs `net11.0`.

## Contents

- Host builders
- DI lifetimes
- Scope validation
- Registration style
- Configuration sources
- Options: bind and validate
- Nested options and source-generated validators
- Which options interface to inject: in `references/options-packages-hosted.md`
- Null values and empty strings in configuration: in `references/options-packages-hosted.md`
- Async options validation: in `references/options-packages-hosted.md`
- Packages in the shared framework: in `references/options-packages-hosted.md`
- Package versions: in `references/options-packages-hosted.md`
- Hosted services and BackgroundService: in `references/options-packages-hosted.md`
- ExecuteAsync runs in the background: in `references/options-packages-hosted.md`
- A failed background service stops the host: in `references/options-packages-hosted.md`
- Shutdown: in `references/options-packages-hosted.md`
- Old method: in `references/options-packages-hosted.md`

## Host builders

| App | Builder |
|-----|---------|
| Web API, web app | `WebApplication.CreateBuilder(args)` |
| Worker, queue consumer, console app with DI | `Host.CreateApplicationBuilder(args)` |
| Test of the web app | `WebApplicationFactory<Program>` (`test-stack:dotnet-testing`) |

Both builders give configuration (JSON, environment variables, user-secrets in Development, command line), logging, DI, and the host lifetime. `WebHost`, `WebHostBuilder`, and `IWebHost` are obsolete in .NET 10: `WebHostBuilder` gives ASPDEPR004, `WebHost` and `IWebHost` give ASPDEPR008.

## DI lifetimes

| Lifetime | One instance per | Use for |
|----------|------------------|---------|
| Singleton | app | stateless services, caches, `TimeProvider`, `IHttpClientFactory` consumers |
| Scoped | request, or `CreateAsyncScope()` | `DbContext`, unit of work, handlers that use a `DbContext` |
| Transient | resolve | light services with no state |

A service can take a dependency with the same or a longer lifetime. A singleton that takes a scoped service keeps one instance for all requests (captive dependency). A `DbContext` then sees many threads and returns old data.

A hosted service is a singleton. It creates a scope for each unit of work:

```csharp
await using var scope = scopes.CreateAsyncScope();
var outbox = scope.ServiceProvider.GetRequiredService<IOutbox>();
```

Use `CreateAsyncScope()`, not `CreateScope()`, because a scoped service can implement only `IAsyncDisposable`.

## Scope validation

Development turns on `ValidateScopes` and `ValidateOnBuild`. Production does not. Turn them on in each environment, so that a captive dependency or a missing registration stops the start:

```csharp
builder.Host.UseDefaultServiceProvider(options =>
{
    options.ValidateScopes = true;
    options.ValidateOnBuild = true;
});
```

`ValidateOnBuild` cannot see services that code resolves with `GetRequiredService` at run time, or factory registrations. A test that starts the host covers more (`test-stack:dotnet-testing`).

## Registration style

- One `AddX(this IServiceCollection)` method per feature, next to the feature. `Program.cs` calls it.
- Register a concrete class. Add an interface only at a real seam: I/O to replace in tests, or more than one implementation. An interface for each class adds files and no value.
- Read settings in a registration with the factory overload: `services.AddSingleton(sp => new X(sp.GetRequiredService<IOptions<XOptions>>().Value))`. Do not call `BuildServiceProvider()`: it makes a second container with a second set of singletons. The analyzer ASP0000 reports it only in some call sites, so `ASP-BUILD-PROVIDER` reports each one.
- Keyed services (`AddKeyedSingleton<T>("key")`, `[FromKeyedServices("key")]`) select one of several implementations of one interface.

## Configuration sources

The default order, from low to high priority: `appsettings.json`, `appsettings.{Environment}.json`, user-secrets (Development only), environment variables, command line. A later source overwrites an earlier one.

- Environment variables use `__` for the section separator: `Payment__BaseUrl`.
- Secrets: user-secrets in Development, environment variables or orchestrator secrets in production, or a vault provider (decision CFG-02). Not in `appsettings.json`, because the file goes into the repository and the image.
- Read `IConfiguration` only in `Program.cs` and in registration code. Services read typed options.

## Options: bind and validate

Bind a section to a class, validate it, and validate at the start:

```csharp
builder.Services.AddOptions<PaymentOptions>()
    .BindConfiguration(PaymentOptions.SectionName)
    .ValidateDataAnnotations()
    .ValidateOnStart();
```

`AddOptionsWithValidateOnStart<T>()` is a short form of `AddOptions<T>()...ValidateOnStart()`.

Without `ValidateOnStart`, validation runs at the first `.Value` read. The app starts, reports healthy, and fails on the first request that needs the setting. A run of the template with no `Payment:BaseUrl` stopped at the start with `OptionsValidationException: ... The BaseUrl field is required.`

For a rule across two properties, add `.Validate(o => o.Min <= o.Max, "Min must not be more than Max.")`, or implement `IValidatableObject` on the options class.

## Nested options and source-generated validators

DataAnnotations validation does not go into nested objects or lists by default. `[ValidateObjectMembers]` and `[ValidateEnumeratedItems]` turn it on. The `[OptionsValidator]` source generator writes the validator at build time, without reflection, so it works with trimming and native AOT:

```csharp
using System.ComponentModel.DataAnnotations;
using Microsoft.Extensions.Options;

namespace Api.Snippets;

public sealed class MailOptions
{
    public const string SectionName = "Mail";

    [Required]
    public required string Host { get; set; }

    [Range(1, 65535)]
    public int Port { get; set; } = 587;

    // Nested objects and lists are not validated unless you say so.
    [ValidateObjectMembers]
    public RetryOptions Retry { get; set; } = new();

    [ValidateEnumeratedItems]
    public List<Recipient> Admins { get; set; } = [];
}

public sealed class RetryOptions
{
    [Range(0, 10)]
    public int MaxAttempts { get; set; } = 3;
}

public sealed class Recipient
{
    [Required, EmailAddress]
    public required string Address { get; set; }
}

// Source-generated validator: no reflection, works with trimming and native AOT.
[OptionsValidator]
public sealed partial class MailOptionsValidator : IValidateOptions<MailOptions>;

public static class OptionsSetup
{
    public static IServiceCollection AddMail(this IServiceCollection services)
    {
        services.AddOptions<MailOptions>()
            .BindConfiguration(MailOptions.SectionName)
            .ValidateOnStart();
        services.AddSingleton<IValidateOptions<MailOptions>, MailOptionsValidator>();
        return services;
    }
}

// A singleton that must see configuration changes reads IOptionsMonitor<T>, not IOptionsSnapshot<T>.
public sealed class MailSender(IOptionsMonitor<MailOptions> options)
{
    public string CurrentHost => options.CurrentValue.Host;
}
```
