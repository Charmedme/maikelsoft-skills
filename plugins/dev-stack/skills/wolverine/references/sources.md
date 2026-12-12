# Sources

Checked on 2026-10-19, 2026-10-25, 2026-11-23, and 2026-12-11. The facts of this skill come from these primary sources. Look them up again when `metadata.verified` in `SKILL.md` is older than 6 months.

## Contents

- Versions
- Wolverine documentation
- Checked by compile and run
- Checked on 2026-10-25
- Checked on 2026-12-11
- Credits

## Versions

| Item | Version on 2026-12-11 | Source |
|------|-----------------------|--------|
| WolverineFx | 6.68.2 (2026-12-10), MIT, `net9.0` and `net10.0` only (no `net11.0` build). JasperFx 2.102.0. Minimum 6.51.3 for the RabbitMQ transport with the durable inbox (GH-5123) | [nuget.org WolverineFx](https://www.nuget.org/packages/WolverineFx), [release V6.68.2](https://github.com/JasperFx/wolverine/releases/tag/V6.68.2) |
| WolverineFx.RabbitMQ, .EntityFrameworkCore, .Postgresql | 6.68.2. `WolverineFx.RabbitMQ` declares `RabbitMQ.Client` 7.2.2. `WolverineFx.EntityFrameworkCore` declares EF Core 10.0.4 on `net10.0` | [nuget.org](https://www.nuget.org/packages?q=WolverineFx) |
| WolverineFx.RuntimeCompilation | 6.68.2 | [nuget.org](https://www.nuget.org/packages/WolverineFx.RuntimeCompilation) |
| JasperFx | 2.102.0 (with WolverineFx 6.68.2). JasperFx 3.x is for Wolverine 7 | [nuget.org JasperFx](https://www.nuget.org/packages/JasperFx) |
| Wolverine 5 | End of life October 2026 | [Support policy](https://wolverinefx.net/introduction/support-policy.html) |
| WolverineFx 7 | 7.0.0-rc.10 on 2026-12-10, `net10.0` and `net11.0`. This skill does not cover it yet. | [nuget.org WolverineFx](https://www.nuget.org/packages/WolverineFx) |
| CritterWatch | Commercial monitoring by JasperFx (context only) | [JasperFx products](https://jasperfx.net/our-products/) |

## Wolverine documentation

- [Migration guide, key changes in 6.0](https://wolverinefx.net/guide/migration.html): service location, RuntimeCompilation, forwarders, .NET 8.
- [Message handlers](https://wolverinefx.net/guide/handlers/): discovery, parameters, return values.
- [Cascading messages](https://wolverinefx.net/guide/handlers/cascading.html)
- [Durable outbox and inbox](https://wolverinefx.net/guide/durability/)
- [EF Core integration](https://wolverinefx.net/guide/durability/efcore/): `AddDbContextWithWolverineIntegration`, `IDbContextOutbox<T>`, transactions.
- [Error handling](https://wolverinefx.net/guide/handlers/error-handling.html)
- [RabbitMQ transport](https://wolverinefx.net/guide/messaging/transports/rabbitmq/): quorum queues, channel creation, dead letters, listener modes.
- [Message identity and versioning](https://wolverinefx.net/guide/messages.html)
- [Code generation](https://wolverinefx.net/guide/codegen.html): `TypeLoadMode`, `codegen write`, `CritterStackDefaults`.
- [Test support, tracked sessions](https://wolverinefx.net/guide/testing.html)
- [llms-full.txt](https://wolverinefx.net/llms-full.txt): the full documentation in one file.

## Checked by compile and run

On 2026-10-19 with SDK 10.0.402, WolverineFx 6.51.0, PostgreSQL 18.6, and `rabbitmq:4.3-management-alpine`:

- Compiled: each C# block in `SKILL.md` and the references, with `-warnaserror` and `AnalysisLevel` latest-recommended.
- Run: the `Program.cs` of `configuration.md` with `WebApplicationFactory`. A tracked session handled a cancel command. A business error ran one time and went to the error queue. The cancel queue was a quorum queue. A message saved while the broker was down reached the exchange after a service restart.
- Run: a plain `AddDbContext` failed the first message. A policy for all exceptions retried the business error. Without the durable outbox, the restart lost the message.
- Run: an app that ends with `RunJasperFxCommands(args)` failed under `WebApplicationFactory` with "The server has not been started" until the test set `JasperFxEnvironment.AutoStartHost = true`.
- Run: the default exchange type of `ToRabbitExchange` is fanout.
- From the research of the same day (compiled and run): Wolverine excludes a handler that returns a primitive. `InvokeAsync<int>` throws `IndeterminateRoutesException`. Dynamic mode without RuntimeCompilation does not start. Static mode without generated files throws `MissingPreBuiltTypesException`. The RabbitMQ listener default is `Inline` with prefetch 100.

## Checked on 2026-10-25

With SDK 10.0, WolverineFx 6.53.0, no database and no broker:

| Fact | How | Source |
|------|-----|--------|
| A handler that injects a typed `HttpClient` throws `InvalidServiceLocationException`. This is true for `AddHttpClient<IFoo, Foo>()` with and without a configure lambda. The host starts. The error comes on the first message. | Run | [Migration guide](https://wolverinefx.net/guide/migration.html), [DeepWiki JasperFx/wolverine](https://deepwiki.com/JasperFx/wolverine) |
| `opts.CodeGeneration.AlwaysUseServiceLocationFor<IFoo>()` fixes it. A handler that injects `IHttpClientFactory` works without it. | Run | The same |
| An `IForwardsTo<V2>` type without `RegisterMessageForwarder<V1, V2>()` has no handler: `InvokeAsync(v1)` throws `IndeterminateRoutesException`. With the registration, the V2 handler runs. | Run | [Message identity and versioning](https://wolverinefx.net/guide/messages.html) |
| `[MessageIdentity]` is in the namespace `Wolverine.Attributes`. | Compile | The same |
| `.ExternallyOwned()` exists on `ToRabbitQueue` and `ListenToRabbitQueue`. With it, `AutoProvision()` does not declare, purge, or delete the queue (GH-3064). | Compile, source | [RabbitMqQueue.cs](https://github.com/JasperFx/wolverine/blob/main/src/Transports/RabbitMQ/Wolverine.RabbitMQ/Internal/RabbitMqQueue.cs) |
| A declaration with other arguments than the existing queue fails with `PRECONDITION_FAILED`, and Wolverine retries the broker start. | Run with RabbitMQ 4.3 in the hard case `wolverine-hard` (2026-10-21) | `evals/dev-stack/cases/wolverine-hard.json` |
| 6.51.3 (2026-10-23) fixes message loss of the durable inbox on RabbitMQ quorum queues (GH-5123). Listener returns used up the delivery limit of 20. It adds `DeliveryLimit(n)`, `DeliveryLimitForDurableQuorumQueues(n)`, and a startup warning. 6.51.0 to 6.51.2 have the defect. | Release notes | [V6.51.3](https://github.com/JasperFx/wolverine/releases/tag/V6.51.3), [Quorum queues and the durable inbox](https://wolverinefx.net/guide/messaging/transports/rabbitmq/object-management.html) |
| 6.52.0: recurring schedules more often than every 15 minutes run on a timer agent. Outgoing envelopes that Azure Service Bus, SNS, or Kafka cannot map go to the dead letters (not RabbitMQ). Named-connection overloads for each transport and message store. 6.53.0: an Azure Service Bus fix only. No change to the service location, forwarder, code generation, or RabbitMQ facts of this skill. | Release notes | [V6.52.0](https://github.com/JasperFx/wolverine/releases/tag/V6.52.0) |
| 6.54.0 to 6.56.0 (2026-10-25 to 2026-10-27) add dead-letter failure groups. The normal schema migration adds 7 nullable columns on `wolverine_dead_letters` and a new `wolverine_dead_letter_history` table. Also shutdown fixes, Kafka and HTTP transport fixes, JasperFx 2.96.0. No change to the RabbitMQ facts of this skill. `DeliveryLimitForDurableQuorumQueues(-1)` and `DeliveryLimit(-1)` compile with 6.56.0 (2026-10-27). | Release notes, compile | [Wolverine releases](https://github.com/JasperFx/wolverine/releases) |
| The docs of 6.65.1 (2026-11-23) agree with most facts of this skill. They correct three rules: `InvokeAsync` applies `Retry` and `RetryWithCooldown` inline, `InboxStaleTime` is not necessary outside `ServerlessWithOutbox`, and quorum queues are an option, not the default. A plain `AddDbContext<T>` throws `InvalidServiceLocationException` on the first message, and `optionsLifetime: Singleton` works. | Docs, source, run with 6.65.1 | [Error handling](https://wolverinefx.net/guide/handlers/error-handling.html), [Quorum queues](https://wolverinefx.net/guide/messaging/transports/rabbitmq/object-management.html) |

DeepWiki says that the service location error comes at host start. The run shows it on the first message in `Dynamic` mode. The skill follows the run.

## Checked on 2026-12-11

With SDK 11.0.101 (runtime 11.0.1) and SDK 10.0.405 (runtime 10.0.16), WolverineFx 6.68.2, `RabbitMQ.Client` 7.3.0 pinned, PostgreSQL 18.7, and `rabbitmq:4.4.1-management-alpine`:

| Fact | How | Source |
|------|-----|--------|
| The `Program.cs` of `configuration.md` compiles with warnings as errors on `net11.0` (EF Core 11.0.1, Npgsql 11.0.0) and on `net10.0` (EF Core 10.0.16, Npgsql 10.0.4). | Compile | Lab |
| On `net11.0`, NuGet takes the `net10.0` build of WolverineFx 6.68.2, and EF Core 11 satisfies its EF Core 10.0.4 dependency. | `dotnet package list --include-transitive` | Lab |
| On both targets: a command went through the quorum queue `orders-api.cancel-order` (`x-delivery-limit` -1) and the durable inbox. The handler saved the change, and the cascading message reached the exchange and a bound queue. | Run | Lab |
| An `NpgsqlException` (missing table) gave a scheduled retry. The retry passed after the table was created. | Run | Lab |
| A declaration of an exchange with another type failed with `PRECONDITION_FAILED`, and Wolverine retried the broker start (up to 20 attempts). The HTTP endpoints did not answer during the retries. | Run | Lab |
| `WolverineFx.RabbitMQ` 6.68.2 alone resolves `RabbitMQ.Client` 7.2.2. With a direct reference, 7.3.0. | `dotnet package list --include-transitive` | Lab |
| Release notes 6.66.0 to 6.68.2: the table "Upgrades in 6.x" in `configuration.md`. | Release notes | [Wolverine releases](https://github.com/JasperFx/wolverine/releases) |
| WolverineFx 7.0.0-rc.10 targets `net10.0` and `net11.0`, with EF Core 11.0.0 on `net11.0`. | nuspec | [nuget.org WolverineFx](https://www.nuget.org/packages/WolverineFx) |

## Credits

- Wolverine documentation (JasperFx/wolverine, MIT): paraphrased, linked above. A line for `plugins/dev-stack/CREDITS.md` is needed.
- No text from the paid JasperFx AI skills. Ideas only from codewithmukesh/dotnet-claude-kit (license not stated).
