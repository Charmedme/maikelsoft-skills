# Options in use, packages, and hosted services

Detail for the options interfaces, null values in configuration, async options validation, packages, hosted services, and shutdown. Each code block compiled with SDK 11.0.101 on `net11.0` and with SDK 10.0.405 on `net10.0`, with `-warnaserror`. The section "Async options validation" needs `net11.0`.

## Contents

- Which options interface to inject
- Null values and empty strings in configuration
- Async options validation
- Packages in the shared framework
- Package versions
- Hosted services and BackgroundService
- ExecuteAsync runs in the background
- A failed background service stops the host
- Shutdown
- Old method

## Which options interface to inject

| Interface | Lifetime | Sees changes | Use in |
|-----------|----------|--------------|--------|
| `IOptions<T>` | singleton | no | most services |
| `IOptionsSnapshot<T>` | scoped | per request | scoped services that need the value of this request |
| `IOptionsMonitor<T>` | singleton | yes, `CurrentValue` and `OnChange` | singletons and hosted services that must see changes |

Do not inject `IOptionsSnapshot<T>` into a singleton. `ValidateScopes` reports it.

## Null values and empty strings in configuration

Before .NET 10, the binder skipped a `null` value, and the JSON provider changed `null` to an empty string. Since .NET 10, the binder binds `null`:

- A reference type or a nullable value type gets `null`. The property loses the default value from the class.
- A non-nullable value type (`int`, `bool`, an enum) gets `default(T)`, without an exception. An `int` gets 0 and a `DayOfWeek` gets `Sunday`.
- An empty JSON array binds as an empty array, not as `null`.

What to do:

1. Remove `null` entries that mean "use the default".
2. Validate the required values (`[Required]`, `[Range]`), so a `null` that becomes 0 stops the start.
3. To tell "missing" from a real value, make the property nullable and check it.
4. Do not use an empty string for "not set". An empty string in a later provider (for example an environment variable) replaces the value of an earlier provider (`appsettings.json`).

## Async options validation

On `net11.0`, a validator can do I/O at the start: implement `IAsyncValidateOptions<T>`. `ValidateOnStart` runs it before the host takes traffic.

```csharp
using Microsoft.Extensions.Options;

namespace Api.Snippets;

public sealed class QueueOptions
{
    public const string SectionName = "Queue";

    [System.ComponentModel.DataAnnotations.Required]
    public required string Name { get; set; }
}

// Checks at the start that the queue exists. The sync Validate covers the sync read paths.
public sealed class QueueExistsValidator : IAsyncValidateOptions<QueueOptions>
{
    public ValidateOptionsResult Validate(string? name, QueueOptions options) => ValidateOptionsResult.Skip;

    public async Task<ValidateOptionsResult> ValidateAsync(
        string? name, QueueOptions options, CancellationToken cancellationToken = default)
    {
        await Task.Yield(); // Replace with the I/O call, for example a check that the queue exists.
        return string.IsNullOrWhiteSpace(options.Name)
            ? ValidateOptionsResult.Fail("Queue:Name is empty.")
            : ValidateOptionsResult.Success;
    }
}

public static class QueueSetup
{
    public static IServiceCollection AddQueue(this IServiceCollection services)
    {
        services.AddOptions<QueueOptions>()
            .BindConfiguration(QueueOptions.SectionName)
            .ValidateDataAnnotations()
            .ValidateOnStart();
        services.AddSingleton<IValidateOptions<QueueOptions>, QueueExistsValidator>();
        return services;
    }
}
```

- `IAsyncValidateOptions<T>` derives from `IValidateOptions<T>`. A class must also implement `Validate(string? name, T options)`. Return `ValidateOptionsResult.Skip` when the check needs I/O.
- A synchronous read (`IOptions<T>.Value`, `IOptionsMonitor<T>.CurrentValue`, `IOptionsSnapshot<T>.Value`) of an options type with only async validators throws `OptionsValidationException`. Call `ValidateOnStart()`, and read the options only after the host started.
- `IOptionsSnapshot<T>` in a later scope and `IOptionsMonitor<T>` after a change create the options synchronously. When these paths matter, keep at least one synchronous validator (for example DataAnnotations).
- The `[OptionsValidator]` generator reports SYSLIB1205 for an explicit `Validate` implementation.

## Packages in the shared framework

On `net11.0`, these 9 libraries are in the shared framework:

- `Microsoft.Extensions.Caching.Abstractions`
- `Microsoft.Extensions.Configuration.Abstractions`
- `Microsoft.Extensions.DependencyInjection.Abstractions`
- `Microsoft.Extensions.Diagnostics.Abstractions`
- `Microsoft.Extensions.FileProviders.Abstractions`
- `Microsoft.Extensions.Hosting.Abstractions`
- `Microsoft.Extensions.Logging.Abstractions`
- `Microsoft.Extensions.Options`
- `Microsoft.Extensions.Primitives`

A project that targets only `net11.0` and references one of them gets NU1510. Remove the `PackageReference`, and the `PackageVersion` in `Directory.Packages.props` when no other project needs it. A project with `<TargetFrameworks>net10.0;net11.0</TargetFrameworks>` gets no warning: keep the reference there.

## Package versions

- The packages of `dotnet/extensions` (`Microsoft.Extensions.Http.Resilience`, `Microsoft.Extensions.TimeProvider.Testing`) have their own version line: 11.1.0 on `net11.0`, and 10.11.1 on `net10.0`. They do not follow the runtime version 11.0.1.
- Pin each vulnerable transitive package that the audit shows in `Directory.Packages.props`, with `CentralPackageTransitivePinningEnabled`. Example: `Microsoft.AspNetCore.Authentication.JwtBearer` 11.0.1 brings `Microsoft.Bcl.Cryptography` 10.0.2 (CVE-2026-128145, NU1903). Pin `Microsoft.Bcl.Cryptography` 11.0.1. The full file is in `references/program-template.md`.

## Hosted services and BackgroundService

- Register with `AddHostedService<T>()`. Hosted services start in registration order, before Kestrel takes requests, and stop in reverse order.
- An unhandled exception in `ExecuteAsync` stops the host (`BackgroundServiceExceptionBehavior.StopHost`, the default). Catch per iteration and let `OperationCanceledException` pass.
- Use `PeriodicTimer(period, timeProvider)` for a periodic loop. It does not overlap ticks, it stops with the token, and `FakeTimeProvider` controls it in tests.
- For work that starts in a request and ends later, write to a `Channel<T>` (bounded, with a full mode) that a `BackgroundService` reads. `Task.Run` from a request has no scope after the request, and the host does not wait for it on shutdown.
- For work that must survive a restart, use a persistent job store (decision CFG-07).

The full loop is in `references/template-services.md`, section "Background service".

## ExecuteAsync runs in the background

Before .NET 10, the code of `ExecuteAsync` up to the first `await` ran during the start and delayed the other services. Since .NET 10, the host runs all of `ExecuteAsync` as a background task.

What to do: put work that must finish before the app takes traffic (cache warm-up, a migration check) in `StartAsync`, then call `base.StartAsync`. Example: `references/template-worker-controller.md`, section "Worker service".

## A failed background service stops the host

When a `BackgroundService` fails and `BackgroundServiceExceptionBehavior` is `StopHost` (the default), `RunAsync`, `StopAsync`, and `WaitForShutdownAsync` throw on .NET 11. One failed service rethrows its exception. More than one gives an `AggregateException`. The process exits with a code that is not 0. A test on runtime 11.0.1 showed the throw. On runtime 10.0.16, `RunAsync` returned normally.

- Do nothing in most apps: the orchestrator sees the failure and restarts the pod.
- Keep the catch per iteration (`SKILL.md`, rule 35): a failed iteration must not stop the host.
- Change a test that expects `RunAsync` to return after a failure.

## Shutdown

1. The host receives SIGTERM, starts `ApplicationStopping`, and Kestrel stops new requests.
2. The host cancels `stoppingToken` and waits for each hosted service, up to `HostOptions.ShutdownTimeout` (30 s by default).
3. After the timeout, the host stops without the rest of the work.

Rules:

- Pass `stoppingToken` to each call in the loop.
- Keep `ShutdownTimeout` below the grace period of the orchestrator (Kubernetes: `terminationGracePeriodSeconds`, 30 s by default), else the orchestrator kills the process first.
- Make the work idempotent, because a stop can come between two steps.

## Old method

Code from before .NET 6 has a `Startup` class with `ConfigureServices` and `Configure`, and a `Program` with `Host.CreateDefaultBuilder().ConfigureWebHostDefaults(...)`. It still runs. Keep it in an existing project unless the task asks for the change. To move it, put the `ConfigureServices` body in `builder.Services` calls and the `Configure` body after `builder.Build()`, in the same order.
