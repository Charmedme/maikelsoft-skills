# HybridCache and Redis on .NET 10

Read this file when the project targets `net10.0`. Read it also for `net9.0` and `net8.0`, with the limits in the last section. The rules of `SKILL.md` apply, except the rules in this file.

## Contents

- Status and advice
- Packages on net10.0
- Rules that are different
- A fleet with .NET 10 and .NET 11 nodes
- net8.0 and net9.0

## Status and advice

- .NET 10 is an LTS release. The current version is runtime 10.0.16 with SDK 10.0.405, a security release of 2026-12-08. The app must run on 10.0.16 or later.
- Support for .NET 10 ends on 2028-11-14, the same day as .NET 11.
- Tell the human in the report that .NET 11 is the current version, and advise the move (`dev-stack:dotnet-11`). Do the move only when the task asks for it (stack rule 1).

## Packages on net10.0

| Package | net10.0 | net11.0 |
|---------|---------|---------|
| `Microsoft.Extensions.Caching.Hybrid` | 10.11.1 | 11.1.0 |
| `Microsoft.Extensions.Caching.StackExchangeRedis` | 10.0.16 | 11.0.1 |
| `StackExchange.Redis` (direct reference, rule 2) | 3.5.0 | 3.5.0 |

- Both cache packages declare `StackExchange.Redis >= 2.7.27`. Rule 2 applies on `net10.0` too: without a direct reference, the app runs on 2.7.27.
- `Microsoft.Extensions.Caching.Hybrid` 11.1.0 also has a `net10.0` target, but it brings the `Microsoft.Extensions.*` 11.0.1 packages into the app. Keep the 10.x line (10.11.1) on `net10.0`, unless the team accepts the 11.0 packages on .NET 10.

## Rules that are different

| Item of `SKILL.md` or `hybridcache.md` | On `net10.0` with Hybrid 10.11.1 |
|------------------------------------|-------------------------------------|
| The factory overload with `HybridCacheEntryContext` | Not in 10.11.1. Set the TTL in the options before the call. For a TTL that depends on the value, use two option objects and a second call, or accept the shorter TTL for all values. |
| `HybridCacheEntryOptions.LocalSize` | Not in 10.11.1. |
| `HybridCacheOptions.DisableCompression` | Not obsolete in 10.11.1, but it does nothing. Do not set it. |

The other rules are the same. The two-node lab gave the same results on 10.11.1 and 11.1.0: after `RemoveAsync` and `RemoveByTagAsync` on node A, node B returned its L1 copy. With `DisableLocalCache`, node B returned the new value.

## A fleet with .NET 10 and .NET 11 nodes

During a move, nodes with Hybrid 10.11.1 and nodes with Hybrid 11.1.0 can share one L2. Hybrid 11 writes a new payload format (version 2) only for an entry with a `LocalSize`. A 10.11.1 node reads such an entry as a miss and calls the factory. It does not read wrong data. Do not set `LocalSize` until each node runs Hybrid 11.

## net8.0 and net9.0

- These targets are out of support. Advise the move to .NET 11.
- Hybrid 11.1.0 on `net8.0` and `net9.0` keeps the 10.0 dependencies and has no `HybridCacheEntryContext` overload and no `LocalSize`.
- StackExchange.Redis 3.5.0 on C# 12 or earlier (the default of `net8.0`): `HashSlot("key")` can be ambiguous (CS0121). Cast the argument: `HashSlot((RedisKey)"key")`.
