# Configuration

The full `UseWolverine` setup for a web service with EF Core on PostgreSQL and the RabbitMQ transport, then the parts one by one. The code compiles with WolverineFx 6.68.2 and `RabbitMQ.Client` 7.3.0 pinned. The targets were `net11.0` (EF Core 11.0.1) and `net10.0` (EF Core 10.0.16). The line `.DeliveryLimitForDurableQuorumQueues(-1)` needs 6.51.3 or later. The `Program.cs` below passed these tests with a real RabbitMQ 4.3 broker (WolverineFx 6.51.0, 2026-10-19):

- A cancel command.
- A business error that is not retried.
- A quorum queue.
- A message that reached the exchange after the broker was down and the service restarted.

On 2026-12-11, the app ran on both targets with WolverineFx 6.68.2, PostgreSQL 18.7, and RabbitMQ 4.4.1. A cancel command went through the quorum queue and the durable inbox. The handler saved the change, and the cascading message reached the exchange. A missing table gave an `NpgsqlException`. The policy scheduled a retry, and the retry passed after the table was created.

## Contents

- Program.cs
- Message store and transactions
- RabbitMQ transport
- Listener modes
- Durability settings
- Code generation
- Upgrades in 6.x
- Tracing

## Program.cs

```csharp
var builder = WebApplication.CreateBuilder(args);

var ordersDb = builder.Configuration.GetConnectionString("Orders")
    ?? throw new InvalidOperationException("The connection string 'Orders' is missing.");
var rabbitMq = builder.Configuration.GetConnectionString("RabbitMq")
    ?? throw new InvalidOperationException("The connection string 'RabbitMq' is missing.");

builder.UseWolverine(opts =>
{
    opts.ServiceName = "orders-api";
    opts.ApplicationAssembly = typeof(Program).Assembly; // tests start the app from another assembly

    // The code generator must see through the DbContext registration (no service location).
    opts.Services.AddDbContextWithWolverineIntegration<OrdersDbContext>(o => o.UseNpgsql(ordersDb));
    opts.PersistMessagesWithPostgresql(ordersDb, "wolverine");
    opts.UseEntityFrameworkCoreTransactions();
    opts.Policies.AutoApplyTransactions();
    opts.Policies.UseDurableOutboxOnAllSendingEndpoints();
    opts.Policies.UseDurableInboxOnAllListeners();

    opts.UseRabbitMq(new Uri(rabbitMq))
        .UseQuorumQueues()
        // The durable inbox owns the retries. No broker limit on its quorum queues.
        .DeliveryLimitForDurableQuorumQueues(-1)
        .ConfigureChannelCreation(o =>
        {
            o.PublisherConfirmationsEnabled = true;
            o.PublisherConfirmationTrackingEnabled = true;
        })
        .CustomizeDeadLetterQueueing(new DeadLetterQueue("orders-api.dlq"))
        .AutoProvision();

    opts.PublishMessage<OrderPlaced>().ToRabbitExchange("orders.events");
    opts.ListenToRabbitQueue("orders-api.cancel-order");

    // Business errors: no retry.
    opts.Policies.OnException<OrderCancelRejectedException>().MoveToErrorQueue();

    // Transient errors (MSG-08).
    opts.Policies.OnException<NpgsqlException>()
        .RetryWithCooldown(50.Milliseconds(), 250.Milliseconds(), 1.Seconds())
        .Then.ScheduleRetry(10.Seconds(), 1.Minutes()).WithFullJitter()
        .Then.MoveToErrorQueue();
});

builder.Services.CritterStackDefaults(x =>
{
    x.Production.GeneratedCodeMode = TypeLoadMode.Static;
    x.Production.AssertAllPreGeneratedTypesExist = true;
    x.Development.GeneratedCodeMode = TypeLoadMode.Dynamic;
});

var app = builder.Build();
app.MapOrders();
return await app.RunJasperFxCommands(args);
```

Namespaces: `JasperFx`, `JasperFx.CodeGeneration`, `JasperFx.Core`, `Wolverine`, `Wolverine.EntityFrameworkCore`, `Wolverine.ErrorHandling`, `Wolverine.Postgresql`, `Wolverine.RabbitMQ`. Packages: `WolverineFx`, `WolverineFx.EntityFrameworkCore`, `WolverineFx.Postgresql` (or `WolverineFx.SqlServer`), `WolverineFx.RabbitMQ`, `WolverineFx.RuntimeCompilation`.

The configuration values are read when the builder runs. `WebApplicationFactory` settings from `UseSetting` are visible at that time.

## Message store and transactions

- `PersistMessagesWithPostgresql(connectionString, schema)` keeps the outbox, the inbox, and scheduled messages in the service database. Wolverine creates its tables at startup.
- `UseEntityFrameworkCoreTransactions()` and `AutoApplyTransactions()` make each handler that uses a `DbContext` call `SaveChangesAsync` and flush the outgoing messages in one transaction. Do not call `SaveChangesAsync` in such a handler.
- `UseDurableOutboxOnAllSendingEndpoints()`: an outgoing message is a row first. The row goes away after the send. A restart while the broker is down keeps the message.
- `UseDurableInboxOnAllListeners()`: an incoming message is a row before the handler runs. Wolverine acks the broker after the row exists.

## RabbitMQ transport

| Setting | Default | Set |
|---------|---------|-----|
| Queue type | classic | `.UseQuorumQueues()` for new queues (MSG-07). An existing classic queue needs a migration: a declaration with another type fails with `PRECONDITION_FAILED` |
| `x-delivery-limit` on a quorum queue of a durable inbox | none, so the broker default of 20 applies. Wolverine logs a startup warning | `.DeliveryLimitForDurableQuorumQueues(-1)`, or `.DeliveryLimit(-1)` on one listener (6.51.3 or later) |
| Publisher confirms | off | `.ConfigureChannelCreation(o => { o.PublisherConfirmationsEnabled = true; o.PublisherConfirmationTrackingEnabled = true; })` |
| Topology | not declared | `.AutoProvision()`, or declared by operations |
| Dead-letter queue | one shared `wolverine-dead-letter-queue` | `.CustomizeDeadLetterQueueing(new DeadLetterQueue("{service}.dlq"))` |
| Exchange type of `ToRabbitExchange` | fanout | `ToRabbitExchange("orders.events", e => e.ExchangeType = ExchangeType.Topic)` when consumers bind with routing keys |

- `UseRabbitMqUsingNamedConnection("rabbitmq")` reads the connection from configuration (Aspire style).
- Wolverine publishes with `mandatory: false`. Without the topology, the broker drops the message and Wolverine sees a success.
- `.ExternallyOwned()` on `ListenToRabbitQueue(...)`, `ToRabbitQueue(...)`, or `ToRabbitExchange(...)`: Wolverine does not declare, purge, or delete it, also with `AutoProvision()`. Use it for a queue that another team declares. Without it, Wolverine declares the queue with its own arguments, for example its `x-dead-letter-exchange`. The broker refuses with `PRECONDITION_FAILED` (or `ACCESS_REFUSED` without configure permission). Wolverine then retries the broker start.
- A queue per listener for dead letters: `ListenToRabbitQueue("x").DeadLetterQueueing(new DeadLetterQueue("x.dlq"))`. Use it only when another team owns the queue (MSG-06).

## Listener modes

```csharp
opts.ListenToRabbitQueue("orders-api.ship-order").UseDurableInbox();                // business messages
opts.ListenToRabbitQueue("orders-api.refresh-cache").ProcessInParallelWithNativeAcks(); // no database
opts.ListenToRabbitQueue("orders-api.audit").ListenerCount(4).PreFetchCount(20);   // parallel inline
```

| Mode | Ack | Crash | Use |
|------|-----|-------|-----|
| `Inline` (RabbitMQ default, prefetch 100) | After the handler | The broker sends the message again | Simple consumers, order with `ListenerCount(1)` |
| Durable inbox | After the inbox row | Wolverine runs the row again | Business messages |
| `BufferedInMemory` | At receipt | Buffered messages are lost | Only for messages that may get lost |
| `ProcessInParallelWithNativeAcks()` | After the handler, parallel | The broker sends the message again | Parallel work without a database |

## Durability settings

```csharp
opts.Durability.KeepAfterMessageHandling = 10.Minutes(); // window for duplicate detection by envelope ID (default 5 minutes)
```

`DeliveryOptions.DeduplicationId` sets a business key for duplicate detection on the receiver:

```csharp
await bus.PublishAsync(evt, new DeliveryOptions { DeduplicationId = $"order-placed:{orderId}" });
```

Do not set `InboxStaleTime`. The Wolverine documentation says that it is not necessary: a heartbeat restarts its clock while a handler runs. Only `DurabilityMode.ServerlessWithOutbox` needs it longer than the longest handler (5 minutes by default there).

## Code generation

- Wolverine generates the code that calls each handler. `Dynamic` compiles it at run time with Roslyn and needs `WolverineFx.RuntimeCompilation`. `Static` loads types that `codegen write` wrote before.
- `dotnet run -- codegen write` writes `Internal/Generated/`. Commit the folder. CI runs the command again and fails on a diff.
- `codegen write` starts the host. Keep connections to the database and the broker out of the top of `Program.cs`, before `RunJasperFxCommands(args)`.
- `opts.CodeGeneration.AlwaysUseServiceLocationFor<T>()` allows service location for one type that the generator cannot see through. Add a comment with the reason.

### Registrations that the generator cannot see through

Wolverine 6 uses `ServiceLocationPolicy.NotAllowed` by default. The generated code builds each handler dependency with its constructor. A registration through a factory hides the constructor, so the generator needs service location and throws `InvalidServiceLocationException`. In `Dynamic` mode the host starts, and the error comes on the first message of that handler.

| Registration | Handler can inject it | Fix |
|--------------|-----------------------|-----|
| `AddScoped<IFoo, Foo>()` | Yes | None |
| `AddScoped<IFoo>(sp => new Foo(...))` | No | `AddScoped<IFoo, Foo>()`, or `AlwaysUseServiceLocationFor<IFoo>()` |
| `AddHttpClient<IFoo, Foo>()` or `AddHttpClient<IFoo, Foo>((sp, http) => ...)` (typed client) | No | `AlwaysUseServiceLocationFor<IFoo>()` with a reason |
| `IHttpClientFactory` (singleton from `AddHttpClient`) | Yes | None. Call `factory.CreateClient("name")` in the handler |
| `AddDbContext<T>(...)` | No | `AddDbContextWithWolverineIntegration<T>`, or `optionsLifetime: ServiceLifetime.Singleton` |

```csharp
// Typed HttpClient: AddHttpClient registers ICarrierClient through a factory.
opts.CodeGeneration.AlwaysUseServiceLocationFor<ICarrierClient>();
```

An endpoint that injects the same client works, because ASP.NET Core resolves it from the container. A test factory that replaces the client with `AddSingleton<ICarrierClient>(fake)` also hides the error. Start the host once with the real registration and send one message to each handler.

Do not use `RestoreV5Defaults()` or `ServiceLocationPolicy.AllowedButWarn` as the fix. They turn the check off for each type.

## Upgrades in 6.x

Take each 6.x release. The releases after 6.65.1 change these items:

| Version | Change | Action |
|---------|--------|--------|
| 6.66.0 | An `Inline` RabbitMQ listener no longer runs a retried message two times. | Remove a workaround for issue 5979. |
| 6.66.1 | A RabbitMQ listener registers a new consumer after a `basic.cancel` from the broker (a consumer timeout on a quorum queue, or a deleted queue). Outbox recovery no longer sends a message again and again. | None. |
| 6.66.1 | SQL Server: the inbox index `idx_wolverine_incoming_envelopes_owner` is created again on the next migration. | On a large inbox, plan the one-time cost. |
| 6.67.0 | A named broker that is registered first no longer takes the unnamed calls (`UseRabbitMq()`, `ListenToRabbitQueue`). They now make a separate default broker. | Pass the broker name in each call. |
| 6.67.1 | Message store migrations only add columns and indexes. They do not drop them. | Run 6.67.1 or later on each 6.x node before a 7.0 node shares the store. |
| 6.68.0 | `KeepOriginalMessage` keeps the dead-letter copy exactly as received. Fixes for EF Core sagas and the SQL Server eager idempotency check. | None. |
| 6.68.2 | CVE-2026-128145 (System.Text.Json, denial of service): `WolverineFx.AI` on `net9.0` gets System.Text.Json 10.0.16. On `net10.0` and `net11.0`, the shared framework supplies System.Text.Json. | Run the app on runtime 10.0.16 or 11.0.1 or later. |

## Tracing

Add `tracing.AddSource("Wolverine")` and `metrics.AddMeter("Wolverine*")` to OpenTelemetry (`dev-stack:dotnet-observability`). Wolverine sets a correlation ID on each envelope and carries the trace context through the transport.
