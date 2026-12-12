# Sources

Checked on 2026-10-19 and 2026-10-25, and again on 2026-12-11. The facts of this skill come from these primary sources. Look them up again when `metadata.verified` in `SKILL.md` is older than 6 months.

## Contents

- Versions
- Documentation
- Checked by compile and test
- Checked on 2026-12-11
- Credits

## Versions

| Item | Version on 2026-12-11 | Source |
|------|-----------------------|--------|
| StackExchange.Redis | 3.5.0 (2026-12-02): new interface members, `ConnectionFailureType.Reauthentication`, Redis 8.12 APIs behind SER011. 4.0 alpha. Depends on `RESPite` 3.5.0. Targets `net10.0`, `net8.0`, .NET Standard 2.0, .NET Framework. | [nuget.org](https://www.nuget.org/packages/StackExchange.Redis), [release 3.5.0](https://github.com/StackExchange/StackExchange.Redis/releases/tag/3.5.0) |
| Microsoft.Extensions.Caching.StackExchangeRedis | 11.0.1 and 10.0.16 (2026-12-08). Both declare `StackExchange.Redis >= 2.7.27` (nuspec checked 2026-12-11) | [nuget.org](https://www.nuget.org/packages/Microsoft.Extensions.Caching.StackExchangeRedis) |
| Microsoft.Extensions.Caching.Hybrid | 11.1.0 (2026-12-08) and 10.11.1 (2026-11-20), no backplane. 11.0 added the `HybridCacheEntryContext` overload and `LocalSize`, and made `DisableCompression` obsolete. | [nuget.org](https://www.nuget.org/packages/Microsoft.Extensions.Caching.Hybrid), [dotnet/extensions release 11.0.0](https://github.com/dotnet/extensions/releases/tag/v11.0.0), [pull request 7568](https://github.com/dotnet/extensions/pull/7568), [dotnet/extensions issue 5517](https://github.com/dotnet/extensions/issues/5517) |
| Testcontainers.Redis | 4.17.0 | [nuget.org](https://www.nuget.org/packages/Testcontainers.Redis) |
| DistributedLock.Redis | 1.1.1 | [nuget.org](https://www.nuget.org/packages/DistributedLock.Redis) |
| ZiggyCreatures.FusionCache | 2.9.0 | [nuget.org](https://www.nuget.org/packages/ZiggyCreatures.FusionCache) |
| Valkey server | 9.2.2, 9.1.5, 9.0.9, 8.1.13 (2026-12-09, security releases, CVE-2026-125939 to CVE-2026-125947). 9.2.0 came out on 2026-11-18. | [Valkey releases](https://github.com/valkey-io/valkey/releases), [Docker Hub valkey/valkey](https://hub.docker.com/r/valkey/valkey/tags) |
| Redis Open Source | 8.12.2 and 8.10.5 (2026-12-08, security releases: script debugger, Sentinel configuration injection, ACL). 8.12.0 came out on 2026-11-22. | [Redis releases](https://github.com/redis/redis/releases), [Docker Hub redis](https://hub.docker.com/_/redis/tags) |

## Documentation

- [HybridCache library in ASP.NET Core](https://learn.microsoft.com/aspnet/core/performance/caching/hybrid): keys, limits, tags, the note on L1 and other nodes.
- [Distributed caching in ASP.NET Core](https://learn.microsoft.com/aspnet/core/performance/caching/distributed): `AddStackExchangeRedisCache`, `InstanceName`.
- [StackExchange.Redis Basics](https://stackexchange.github.io/StackExchange.Redis/Basics): one multiplexer for the process.
- [StackExchange.Redis Configuration](https://stackexchange.github.io/StackExchange.Redis/Configuration): `abortConnect`, `ClientName`, TLS.
- [StackExchange.Redis Timeouts](https://stackexchange.github.io/StackExchange.Redis/Timeouts): the fields of a timeout message.
- [Sync over async in StackExchange.Redis](https://seredis.dev/SyncOverAsync): SER307.
- [Valkey documentation: eviction](https://valkey.io/topics/lru-cache/): `maxmemory`, `allkeys-lru`.
- [Valkey documentation: distributed locks](https://valkey.io/topics/distlock/): the limits of RedLock.
- [FusionCache backplane](https://github.com/ZiggyCreatures/FusionCache/blob/main/docs/Backplane.md): the option for CACHE-07.
- [DistributedLock](https://github.com/madelson/DistributedLock): `HandleLostToken`.

## Checked by compile and test

On 2026-10-19 with the .NET SDK 10.0.402:

- Two HybridCache nodes on one L2: a fake `IDistributedCache` in the lab, and a real Valkey 9.1 container in the eval probe. After `RemoveAsync` and after `RemoveByTagAsync` on node A, node B returned its L1 copy. With `DisableLocalCache`, node B returned the new value.
- 20 parallel callers on one node gave 1 factory call.
- The fixture entity `Order` came back from the cache with `Id = Guid.Empty` and no lines.
- The keyed `JsonSerializerOptions` (key `typeof(IHybridCacheSerializer<>)`) changed the stored JSON. The non-generic `AddKeyedSingleton(Type, object)` call is ambiguous (CS0121).
- A value over `MaximumPayloadBytes` was not stored in L2. Defaults: 1048576 bytes, key length 1024.
- `Microsoft.Extensions.Caching.StackExchangeRedis` 10.0.13 alone resolved `StackExchange.Redis` 2.7.27. A `PackageVersion` 3.4.5 with transitive pinning resolved 3.4.5.
- `.Result` on `StringGetAsync` gave warning SER307. A string channel gave CS0618.
- `UseSetting` in a `WebApplicationFactory` was visible in `Program.cs` before `Build()`.
- All C# examples in this skill compiled with warnings as errors.

## Checked on 2026-10-25

With the .NET SDK 10.0.402 (.NET 10.0.13, the newest on 2026-10-25):

| Fact | Version | Source |
|------|---------|--------|
| The cache package alone resolves `StackExchange.Redis` 2.7.27. | Caching.StackExchangeRedis 10.0.13 | Lab: `dotnet package list --include-transitive` |
| A direct reference resolves 3.4.20 and brings `RESPite` 3.4.20. | StackExchange.Redis 3.4.20 | Lab |
| `.Result` on `StringGetAsync` gives SER307. `db.Wait(task)` gives SER308. A string channel gives CS0618. | 3.4.20 | Lab build |
| SER305 (await a batch or transaction command before `Execute`) and SER306 (read a fire-and-forget result) ship in the analyzer `StackExchange.Redis.Build.dll`. | 3.4.20 | Diagnostic texts in the analyzer assembly. Not reproduced in the lab |
| `AbortOnConnectFail` is `true` for a plain endpoint. Only Azure endpoints default to `false`. | 3.4.20 | Lab (`ConfigurationOptions.Parse`), [Configuration](https://stackexchange.github.io/StackExchange.Redis/Configuration) |
| Without `LocalCacheExpiration`, L1 uses the `Expiration` of the same options object. With neither, both are 5 minutes. | Caching.Hybrid 10.11.0 | [DefaultHybridCache.cs](https://github.com/dotnet/extensions/blob/main/src/Libraries/Microsoft.Extensions.Caching.Hybrid/Internal/DefaultHybridCache.cs), `GetEffectiveLocalCacheExpiration` |
| HybridCache has no backplane. The proposal is still an open issue (on 2026-03-16 the .NET team closed dotnet/runtime issue 125602 as a duplicate of dotnet/extensions issue 5517, checked 2026-10-27). | Caching.Hybrid 10.11.0 | [dotnet/extensions issue 5517](https://github.com/dotnet/extensions/issues/5517) |
| `MaximumPayloadBytes` default 1 MB, `MaximumKeyLength` 1024. | Caching.Hybrid 10.11.0 | [HybridCache library](https://learn.microsoft.com/aspnet/core/performance/caching/hybrid#limits) |
| Newest versions: Caching.Hybrid 10.11.0, Testcontainers.Redis 4.16.0, DistributedLock.Redis 1.1.1, FusionCache 2.9.0, Valkey 9.1.2, Redis Open Source 8.10.2 on 2026-10-25. On 2026-10-27: Valkey 9.1.3 and Redis Open Source 8.10.3. | - | nuget.org flat container, Docker Hub tags |

## Checked on 2026-12-11

With SDK 11.0.101 (runtime 11.0.1) and SDK 10.0.405 (runtime 10.0.16), `AnalysisLevel` `latest-recommended`, warnings as errors:

| Fact | Version | Source |
|------|---------|--------|
| The cache package alone resolves `StackExchange.Redis` 2.7.27 on both targets. A direct reference resolves 3.5.0 and `RESPite` 3.5.0. | Caching.StackExchangeRedis 11.0.1 and 10.0.16 | Lab: `dotnet package list --include-transitive` |
| `.Result` gives SER307, `db.Wait(task)` gives SER308, a string channel gives CS0618, on both targets. | 3.5.0 | Lab build |
| `AbortOnConnectFail` is `true` after `ConfigurationOptions.Parse("localhost:6379")`. | 3.5.0 | Lab |
| Two HybridCache nodes on one real L2: after `RemoveAsync` and `RemoveByTagAsync` on node A, node B returned its L1 copy. With `DisableLocalCache`, node B returned the new value. `LockTakeAsync` and `LockReleaseAsync` with a token worked. | Hybrid 11.1.0 and 10.11.1, Valkey 9.2.2 and Redis Open Source 8.12.2 containers | Lab run |
| The non-generic `AddKeyedSingleton(typeof(IHybridCacheSerializer<>), options)` is still ambiguous (CS0121). | Hybrid 11.1.0 | Lab build |
| The `HybridCacheEntryContext` overload compiles and runs. `DisableCompression` gives EXTOBS0003. | Hybrid 11.1.0 | Lab build and run |
| Hybrid 11 writes payload version 2 only for an entry with `LocalSize`. Older readers treat it as a miss. | 11.0.0 | [pull request 7568](https://github.com/dotnet/extensions/pull/7568) |
| dotnet/extensions issue 5517 (backplane) is still open. | 2026-12-11 | [issue 5517](https://github.com/dotnet/extensions/issues/5517) |

Lab note: a `RemoveAsync` directly after the first `GetOrCreateAsync` on the same key sometimes did not remove the value. The L2 write of the first call was still in progress. A test must not remove a key in the same moment that it first writes it.

## Credits

- StackExchange.Redis documentation (MIT): paraphrased in `stackexchange-redis.md`.
- The owner's skill `valkey-caching`: the L1 section and the "when not to cache" list.
