# Sources

Checked on 2026-12-11 (versions and the facts in "Checked on 2026-12-11"), 2026-10-25, 2026-10-19, and 2026-10-16 (broker behavior). The facts of this skill come from these primary sources. Look them up again when `metadata.verified` in `SKILL.md` is older than 6 months.

## Contents

- Versions
- RabbitMQ documentation
- Client documentation
- Checked by compile and run
- Checked on 2026-10-25
- Checked on 2026-12-11
- Credits

## Versions

| Item | Version on 2026-12-11 | Source |
|------|-----------------------|--------|
| RabbitMQ server | 4.4.1 and 4.3.8 (2026-11-16). 4.4 community support to 2027-07-31, 4.3 to 2027-01-31. 4.4 needs Erlang 27.0 or later | [Release information](https://www.rabbitmq.com/release-information), [4.4.1 release](https://github.com/rabbitmq/rabbitmq-server/releases/tag/v4.4.1), [4.3.0 release notes](https://github.com/rabbitmq/rabbitmq-server/blob/main/release-notes/4.3.0.md) |
| Docker image | `rabbitmq:4.4.1-management-alpine`, `rabbitmq:4.3.8-management-alpine`, `rabbitmq:4.4-management-alpine` | [Docker Hub rabbitmq](https://hub.docker.com/_/rabbitmq) |
| RabbitMQ.Client | 7.3.0 (2026-11-23), Apache-2.0 OR MPL-2.0. 7.2.x and 6.x are end of life. Targets `net8.0` and .NET Standard 2.0 | [nuget.org RabbitMQ.Client](https://www.nuget.org/packages/RabbitMQ.Client), [release 7.3.0](https://github.com/rabbitmq/rabbitmq-dotnet-client/releases/tag/v7.3.0) |
| RabbitMQ.Client.OpenTelemetry | 1.0.0-rc.3 (prerelease) | [nuget.org](https://www.nuget.org/packages/RabbitMQ.Client.OpenTelemetry) |
| EasyNetQ | 8.1.11 (2026-10-14), MIT, declares RabbitMQ.Client 7.2.2. 9.0.0-beta.2 (2026-11-28) | [nuget.org EasyNetQ](https://www.nuget.org/packages/EasyNetQ), [release 9.0.0-beta.2](https://github.com/EasyNetQ/EasyNetQ/releases/tag/9.0.0-beta.2) |
| Testcontainers.RabbitMq | 4.17.0, default image `rabbitmq:3.11` (obsolete constructor) | [nuget.org](https://www.nuget.org/packages/Testcontainers.RabbitMq), [RabbitMqBuilder.cs at 4.17.0](https://github.com/testcontainers/testcontainers-dotnet/blob/4.17.0/src/Testcontainers.RabbitMq/RabbitMqBuilder.cs) |
| .NET | 11.0.1 (SDK 11.0.101) and 10.0.16 (SDK 10.0.405), security releases of 2026-12-08 | [releases.json](https://builds.dotnet.microsoft.com/dotnet/release-metadata/11.0/releases.json) |
| MassTransit | 9.2.4, commercial license (context only) | [nuget.org MassTransit](https://www.nuget.org/packages/MassTransit) |

## RabbitMQ documentation

- [Quorum queues](https://www.rabbitmq.com/docs/quorum-queues): replication, `delivery-limit`, dead-letter strategy, global QoS.
- [Dead letter exchanges](https://www.rabbitmq.com/docs/dlx)
- [Policies](https://www.rabbitmq.com/docs/policies)
- [Consumer acknowledgements and publisher confirms](https://www.rabbitmq.com/docs/confirms)
- [Consumer prefetch](https://www.rabbitmq.com/docs/consumer-prefetch)
- [Consumers](https://www.rabbitmq.com/docs/consumers): consumer timeout, single active consumer.
- [Virtual hosts](https://www.rabbitmq.com/docs/vhosts): default queue type.
- [RabbitMQ 4.0 and 4.3 release notes](https://github.com/rabbitmq/rabbitmq-server/releases): removed features (mirrored queues, lazy mode, transient queues), deprecated global QoS.
- [Management HTTP API](https://www.rabbitmq.com/docs/http-api-reference): health checks, queue get.

## Client documentation

- [.NET client API guide](https://www.rabbitmq.com/client-libraries/dotnet-api-guide)
- [RabbitMQ.Client v7 migration guide](https://github.com/rabbitmq/rabbitmq-dotnet-client/blob/main/v7-MIGRATION.md): async API, `ea.Body` lifetime, confirms.
- [RabbitMQ tutorial 7, publisher confirms (.NET)](https://github.com/rabbitmq/rabbitmq-tutorials/tree/main/dotnet): the confirm pattern (paraphrased).
- [EasyNetQ wiki](https://github.com/EasyNetQ/EasyNetQ/wiki): connection string, subscriptions, error queue, scheduler.
- [Testcontainers for .NET, RabbitMQ module](https://dotnet.testcontainers.org/modules/rabbitmq/)

## Checked by compile and run

On 2026-10-19 with SDK 10.0.402 and the image `rabbitmq:4.3-management-alpine`:

- Compiled: each C# block in `SKILL.md`, `client.md`, `outbox.md`, `easynetq.md`, and `testing.md` (RabbitMQ.Client 7.2.2, EasyNetQ 8.1.11, Testcontainers.RabbitMq 4.16.0), with `-warnaserror` and `AnalysisLevel` latest-recommended.
- Run: the own outbox of `outbox.md` against a real broker. The broker was stopped, an order was accepted, the service restarted, the broker started, and the event reached the quorum queue with its AMQP properties.
- Run: `new RabbitMqBuilder()` gives CS0618. `ConsumerDispatchConcurrency` defaults to 1.

## Checked on 2026-10-25

| Fact | Version | Source |
|------|---------|--------|
| `basic.nack` increments only `acquired-count`. `basic.reject` and a lost connection increment `delivery-count`, which the `delivery-limit` counts. A consumer timeout does not count. | 4.3, 4.4 | [Quorum queues, poison message handling](https://www.rabbitmq.com/docs/quorum-queues) |
| Delayed retry: `x-delayed-retry-type` (`disabled`, `all`, `failed`, `returned`), `-min`, `-max` in ms, policy keys `delayed-retry-*`. Not run. | 4.3, 4.4 | [Quorum queues](https://www.rabbitmq.com/docs/quorum-queues) |
| Quorum queues hold a message with `x-opt-delivery-time` until that time. Not run. | 4.4.0 | 4.4.0 release notes |
| A change of `delivery-limit` in a policy applies to existing quorum queues. Before 4.3 it did not (corrected on 2026-10-27: the change is in 4.3.0, issue #16035, and 4.4.0 repeats it). | 4.3.0, 4.4.0 | [4.3.0 release notes](https://github.com/rabbitmq/rabbitmq-server/blob/main/release-notes/4.3.0.md), 4.4.0 release notes |
| 4.3.0 removes classic queues v1: a declaration with `x-queue-mode` (any value) or `x-queue-version: 1` fails. `queue_master_locator`, `transient_nonexcl_queues`, and `global_qos` are denied by default. Classic queues and streams have no consumer timeout. A passive declaration needs `configure` (#16085). 4.4.0 accepts any one of `configure`, `write`, or `read`. | 4.3.0, 4.4.0 | [4.3.0 release notes](https://github.com/rabbitmq/rabbitmq-server/blob/main/release-notes/4.3.0.md), 4.4.0 release notes (checked 2026-10-27) |
| Wolverine advises `delivery-limit` -1 for a quorum queue that a durable inbox reads (`DeliveryLimitForDurableQuorumQueues(-1)`). | WolverineFx 6.51.3+ | [Wolverine RabbitMQ object management](https://wolverinefx.net/guide/messaging/transports/rabbitmq/object-management.html), issue JasperFx/wolverine#5123 (checked 2026-10-27) |
| On a consumer timeout, the broker sends `basic.cancel` to a client with `consumer_cancel_notify`. `consumer_timeout_response` setting. | 4.3, 4.3.7 | [Quorum queues](https://www.rabbitmq.com/docs/quorum-queues), 4.3.7 release notes |
| The docs say that global QoS on a quorum queue gives a channel error. The run of 2026-10-24 on 4.3.6 got no error. The skill keeps "do not depend on an error". | 4.3.6 | [Quorum queues](https://www.rabbitmq.com/docs/quorum-queues) |
| The client advertises `consumer_cancel_notify` (string in `RabbitMQ.Client.dll`), and does not consume again after `basic.cancel`: it calls `HandleBasicCancelAsync`, then `UnregisteredAsync`. | 7.2.2 | DeepWiki rabbitmq/rabbitmq-dotnet-client, the nuget package |
| The dispatcher awaits `HandleBasicDeliverAsync` in one loop for each channel. With concurrency 1, a `Task.Delay` in the handler stops other deliveries. | 7.2.2 | [AsyncConsumerDispatcher.cs](https://github.com/rabbitmq/rabbitmq-dotnet-client/blob/v7.2.2/projects/RabbitMQ.Client/ConsumerDispatching/AsyncConsumerDispatcher.cs) |
| Without `basic.qos`, the prefetch is 0 (no limit). | AMQP 0-9-1 | [Consumer prefetch](https://www.rabbitmq.com/docs/consumer-prefetch), DeepWiki |
| PostgreSQL treats NULL values as distinct in a unique index, unless `NULLS NOT DISTINCT` (PostgreSQL 15 and later). | PostgreSQL 15 to 18 | [Unique indexes](https://www.postgresql.org/docs/17/indexes-unique.html) |
| SQL Server allows one NULL in a unique index. EF Core adds the filter `IS NOT NULL` for a nullable column of a unique index. | SQL Server 2025, EF Core 10 | [Index design guide](https://learn.microsoft.com/sql/relational-databases/sql-server-index-design-guide), [EF Core indexes](https://learn.microsoft.com/ef/core/modeling/indexes#index-filter) |

## Checked on 2026-12-11

With SDK 11.0.101 (runtime 11.0.1) and SDK 10.0.405 (runtime 10.0.16), `AnalysisLevel` latest-recommended, warnings as errors (CA1848 off):

- Compiled: each C# block of `client.md` and `outbox.md` with RabbitMQ.Client 7.3.0 (EF Core 11.0.1 and 10.0.16 for the outbox). The EasyNetQ registration and subscription of `easynetq.md` with EasyNetQ 8.1.11 and RabbitMQ.Client 7.3.0 pinned.
- Run against `rabbitmq:4.4.1-management-alpine` and `rabbitmq:4.3.8-management-alpine`: the topology of `client.md`, a publish with confirms, and a consume with ack. An unroutable `mandatory: true` publish threw `PublishReturnException`.
- `x-queue-version: 1` failed with `406 PRECONDITION_FAILED` on both versions. `x-queue-mode: lazy` was accepted on both versions, although the 4.3.0 release notes say that it fails. The skill now says "no effect" (corrected on 2026-12-11).
- `BasicQosAsync(0, 10, global: true)` and a consume on a quorum queue gave no error on both versions.
- Consumer timeout of 5 seconds (`consumer_timeout` 5000) on 4.4.1 with RabbitMQ.Client 7.3.0: after 5 seconds `UnregisteredAsync` fired. The channel stayed open, the consumer did not consume again, and the message was back in the queue.
- EasyNetQ 8.1.11 with RabbitMQ.Client 7.3.0 pinned: a publish and a subscription on a quorum queue worked. The run used .NET 11 and .NET 10. Without the pin, the project resolved RabbitMQ.Client 7.2.2. Then `dotnet package list --vulnerable --include-transitive` reported no vulnerable package.
- From the RabbitMQ.Client 7.3.0 release notes: 7.2.x and 6.x are end of life, five security advisories, and the new `IChannel` members. Also the tag rename to `messaging.rabbitmq.message.delivery_tag`, the `RabbitMQ.Client.Connection` activity source, and `basic.cancel-ok`. Also `OperationCanceledException` on an RPC timeout and `Headers.XQueueMode` obsolete.

## Credits

- RabbitMQ documentation and the rabbitmq-tutorials repository (Apache-2.0): the confirm pattern is paraphrased. A line for `plugins/dev-stack/CREDITS.md` is needed.
- No text was copied from community skills. Ideas only: the "outbox first" framing (codewithmukesh/dotnet-claude-kit, license not stated).
