# Changelog

This file records all notable changes to the dev-stack plugin in the maikelsoft-skills marketplace.

The format follows [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/). The plugin uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [2.2.3] - 2026-12-27

### Fixed

- The description of aspire is in double quotes. It has `: ` in it, and a strict YAML parser refuses that in a value without quotes. The text does not change.

## [2.2.2] - 2026-12-21

### Changed

- The copy of `references/language.md` in each skill follows `shared/language.md` of dev-docs 2.2.0. Dutch text for end users uses the words of the product UI. New rules for Dutch spelling (woordenlijst.org, compounds), the decimal comma, dates, and one form of "je" or "u" in a document.

## [2.2.1] - 2026-12-16

### Changed

- `aspnetcore` and `wolverine`: `SKILL.md` is shorter, under 20,000 bytes. After a compaction, Claude Code keeps only the first 5,000 tokens of a skill. The defaults table moved to `references/decisions.md`, section "Defaults". `aspnetcore` also moved the version limits of `net8.0` and `net9.0` to `references/net10.md`. It moved the package details to `references/hosting-di-options.md`, section "Package versions". Each rule is still in the skill.

## [2.2.0] - 2026-12-11

### Changed

- The minimum Python version is now 3.12. Python 3.9 and 3.10 get no security updates. CI tests the scripts on Python 3.12 and 3.15.
- `secure-coding`: the rule `SC-ACTION-NOT-PINNED` accepts a full SHA-256 commit SHA (64 hex characters) too. Git 3.0 makes SHA-256 the default object format of new repositories. Before, the rule reported a correct SHA-256 pin. `references/supply-chain.md` tells this too.
- `.NET 11` now leads in each .NET skill: new code targets `net11.0` (runtime 11.0.1, SDK 11.0.101). Each skill keeps the rules for .NET 10 (runtime 10.0.16, SDK 10.0.405, LTS) in a reference file. For a .NET 10 project, the skill advises the move to .NET 11.
- Versions 8 and 9 of .NET have no support since 2026-11-10. The skills tell the human and advise the move.
- `csharp` and `aspnetcore`: SKILL.md gives the rules for .NET 11 and C# 15. The new `references/net10.md` replaces `references/net11.md`. `aspnetcore` has rules 44 to 47 for the .NET 11 behaviour and the rule `ASP-CONCURRENCY-LIMITER`.
- `dotnet-11` is now the skill for the move of an existing project to .NET 11, also from .NET 8 or 9 in one step. NET-01 recommends the move. The new rule `N11-OLD-SDK` finds SDK 11.0.100 in `global.json`.
- `efcore`: EF Core 11.0.1 and EFCore.PG 11.0.0 lead. EF Core 10 is in `references/ef10.md`. Rule 18 tells that EFCore.PG 11 reports a deadlock as `DbUpdateConcurrencyException`.
- `postgresql`: PostgreSQL 19.0, Npgsql 11.0.0, and Dapper 2.1.100 lead. PostgreSQL 18 and the move to 19 are in `references/pg18.md`. The new rule `PG-NPGSQL-MULTIPLEXING` finds `Multiplexing` in a connection string.
- `sqlserver`: Microsoft.Data.SqlClient 8.0.0 leads. SqlClient 7.1 and 6.1 are in `references/sqlclient-7.md`. SQL Server 2025 CU11. The new rule `SQL-TYPE-SYSTEM-2005`.
- `mailkit`: MailKit and MimeKit 5.1.0 lead. MailKit 4 and the port steps are in `references/mailkit4.md`. Only 5.x gets security fixes. The new rule `MAIL-PKG-V4`. Mailpit v1.35.0.
- `puppeteersharp`: PuppeteerSharp 26.1.0 with chrome-headless-shell 159, on the images `aspnet:11.0` and `aspnet:10.0`.
- `aspnetcore-openapi`: Microsoft.OpenApi 3.x on .NET 11 leads, with Scalar.AspNetCore 3.5.0 and Swashbuckle.AspNetCore 11.0.1. Asp.Versioning has no release for .NET 11 yet: the skill asks the human to choose.
- `api-design`: Idempotency-Key draft -09 and RateLimit draft -12 (the parameters `a` and `w`). The new rule `APD-RATELIMIT-DRAFT11`.
- `redis`: StackExchange.Redis 3.5.0, HybridCache 11.1.0, Valkey 9.2.2, and Redis 8.12.2.
- `rabbitmq`: RabbitMQ.Client 7.3.0. Version 7.2.x is end of life, and EasyNetQ and Wolverine pull it, so pin 7.3.0. The new rule `RMQ-PKG-CLIENT-EOL`. A queue with `x-queue-mode` is not refused: the argument has no effect.
- `wolverine`: WolverineFx 6.68.2 on .NET 11 and 10. The skill no longer names .NET 9.
- `elasticsearch`: Elasticsearch 9.6.0 and client 9.6.1, with the changes from client 9.5.
- `fluentvalidation`, `dotnet-observability`, `blazor`, `aspire` (17.0.1), `orleans`, `dotnet-mcp` (2.4.1), `dotnet-analyzers` (SDK 11, six new CA warnings): .NET 11 leads, and the versions are checked again.
- The shared stack rules tell the agent to advise the move when a newer major version or a newer supported .NET exists.

### Fixed

- `dotnet-analyzers`: keep the CA1873 line in `.editorconfig` on SDK 11 too. SDK 11 still reports log calls with arguments.
- `aspnetcore`, `references/net10.md`: the ASP0029 rule for `[ValidatableType]` is different in a project with `.razor` files.

### Security

- `secure-coding`: the .NET security release of 2026-12-08 (26 CVEs) sets the minimum: runtime 11.0.1 or 10.0.16, SDK 11.0.101 or 10.0.405. The skill names the CVEs that affect server code.
- `secure-coding`: Package Source Mapping can fail before SDK 10.0.405 and 10.0.116 (CVE-2026-136567). After the update, clear the NuGet caches.
- `secure-coding`: the CWE ids follow the usage notes of CWE List 5.0. The checklist uses CWE-1284, CWE-204, CWE-201, CWE-862, CWE-863, CWE-338, and CWE-347 instead of discouraged ids.
- `aspnetcore`, `sqlserver`, `dotnet-mcp`: pin `Microsoft.Bcl.Cryptography` when JwtBearer or SqlClient 8 pulls a vulnerable version (CVE-2026-128145). `dotnet-observability`: on .NET 10, pin System.Text.Json 11.0.1 with Serilog.AspNetCore 11.

## [2.1.1] - 2026-11-23

### Fixed

- `wolverine`: tests of an error policy. `InvokeMessageAndWaitAsync` applies `Retry` and `RetryWithCooldown`, so such a test does not pass with any policy. It does not show scheduled retries, requeue, or the error queue. Use `SendMessageAndWaitAsync` for these.
- `wolverine`: the skill no longer tells you to set `InboxStaleTime`. The Wolverine documentation says that it is not necessary, except in `ServerlessWithOutbox` mode.
- `wolverine`: quorum queues are a decision of this stack, not a Wolverine requirement. For existing classic queues, the skill now asks for a migration plan instead of a direct `UseQuorumQueues()`. The broker refuses a declaration with another queue type.
- `wolverine`: the facts are checked against WolverineFx 6.65.1.

## [2.1.0] - 2026-11-19

Six new skills for the .NET back end. They give the current form of each technique, because the training data of a model holds older forms.

### Added

- `dotnet-11`: the move to .NET 11 (GA since 2026-11-10). The version gate, `global.json`, the target framework and the packages in one step, the breaking changes, runtime async, and the upgrade checklist.
- `orleans`: Orleans 10.4 grains, state, timers, reminders, streams, serialization, the test cluster, and the Dashboard. A section for code on Orleans 3.x to 9.
- `aspire`: Aspire 17 AppHosts on `Microsoft.NET.Sdk` with `AddDotnetProject`, ServiceDefaults, integrations, `WaitFor`, tests with `Aspire.Hosting.Testing`, and the upgrade from 13.x.
- `blazor`: a decision table for the render modes, prerendering with `[PersistentState]`, and forms with nested validation. Also navigation, the circuit, auth state, QuickGrid, and the .NET 11 changes.
- `dotnet-mcp`: MCP servers with the C# SDK 2.4: stdio and stateless HTTP, tools with annotations, authorization, packaging for `dnx`, and tests.
- `api-design`: the HTTP contract, independent of the framework. Covers RFC 9457 errors, conditional requests, idempotency keys, cursor paging, merge patch, long-running work, and the version and deprecation policy.

### Changed

- `aspnetcore`: the minimum runtime is 10.0.15, a security release of 2026-11-10. The team decisions API-04, API-12, API-13, and API-17 moved to `api-design` (APD-02, APD-03, APD-04, APD-01). A project keeps its recorded answers.
- `csharp`, `aspnetcore`, `aspnetcore-openapi`, and `efcore` have a .NET 11 section. `csharp/references/net11.md` is now for the GA release, and the SDK pin is 10.0.404.

## [2.0.0] - 2026-11-18

The stack splits into three plugins: dev-stack for the .NET back end, frontend-stack, and test-stack.

### Changed

- `secure-coding` covers server code only. The browser rules (the Angular sanitizer, DOM writes, CSP, Trusted Types, token storage, AngularJS) and the tool rules `SC-TS-*` and `SC-NG1-TRUST-HTML` moved to `frontend-stack:web-security`. The front-end rows of the review checklist stay, and point to that skill.
- The shared files `stackcheck.py` and `stack-rules.md` now come from `shared/` in the repository, so that each stack plugin gets the same copies.

### Deprecated

- `dev-stack:angular`, `dev-stack:dotnet-testing`, and `dev-stack:migrate-fluentassertions` are old names. Each one sends the request to the new skill and gives the install command when the new plugin is missing. Version 3.0.0 removes them.

### Removed

- The skill `angular` moved to `frontend-stack:angular`. Install frontend-stack.
- The skills `dotnet-testing` and `migrate-fluentassertions` moved to test-stack. Install test-stack.

## [1.3.0] - 2026-11-04

### Added

- The skill `angular` for Angular 22 and 21 in an existing app with an ASP.NET Core API. It works next to the official skill `angular-developer` of the Angular team, and it covers what that skill does not:
  - A version gate. Angular 20 and older go to the human.
  - Rules for zone.js apps, NgModule apps, and existing code style.
  - Server errors (ValidationProblemDetails) on the matching form fields, also with PascalCase keys.
  - ETag and `If-Match`, a 412 conflict that keeps the typed values, and one request for a double click.
  - A fresh list after a save or a delete, when a service keeps the list in memory.
  - The focus after a dialog, a cancel, a save, and a delete. A status region that exists before its text.
  - Transloco texts in each language, and dates without a time (no `toISOString()` for a date).
  - Tests with Vitest or Karma, and a browser check at 390 and 1440 px with axe-core and a Tab walk.
  - A review checklist and a table of corrections to the official skill.
- 10 tool rules for `stackcheck.py` (`ANG-*`). Examples: `[disabled]` on a submit while the form is invalid, `toISOString()` for a date, and a live region inside an `@if`.
- The report of the `angular` skill names the Angular version, each new UI text, and the focus target of each action.

## [1.2.2] - 2026-10-29

### Added

- `sqlserver`: after a fix, the skill searches the repository for the same defect on a table that the change uses. It fixes each other site that needs no migration and changes no result. It reports the other sites as open points. A new judge item checks this.
- `sqlserver`: the section "When a seek is not the answer" in `references/indexes.md`. It covers covering indexes, statistics, a filtered `IS NULL` index, and columnstore indexes for large reports. Each fact has a Microsoft Learn source.

## [1.2.1] - 2026-10-27

### Added

- `wolverine`: with the RabbitMQ transport and a durable inbox, use WolverineFx 6.51.3 or later. Version 6.51.0 can lose messages after a broker outage (issue 5123). A quorum queue that a durable inbox reads gets `DeliveryLimitForDurableQuorumQueues(-1)`.
- `rabbitmq`: MSG-08 keeps a delivery limit of 20, except on a queue that a Wolverine durable inbox reads.
- `redis`: use Valkey 9.1.3, 9.0.7, or 8.1.11, or Redis 8.10.3 or later. These security releases of 2026-10-26 fix a heap overflow in cluster pub/sub.
- `secure-coding` and `aspnetcore`: NuGetAudit does not check the shared framework, so the runtime and the base image must be 10.0.14 or later. Also MailKit CVE-2026-41319 (below 4.16.0).
- `aspnetcore-openapi`: a deprecated API version also gets `Policies.Deprecate(...)`, which sends the RFC 9745 `Deprecation` header. `Effective(y, m, d)` uses the local time zone of the server.
- `sqlserver` and `efcore`: SqlClient 6.1.6 and later pull the Entra ID broker. An app without Entra ID can reference SqlClient 7.1.x directly and keep the Pkcs pin.
- `mailkit`: Microsoft 365 turns off SMTP AUTH basic auth by default at the end of December 2026.
- `dotnet-observability`: the OTLP exporter before 1.15.3 has 3 advisories.
- `migrate-fluentassertions`: on .NET 6 or 7, pin AwesomeAssertions `[9.6.0,10.0.0)`.

### Changed

- Each skill has `verified: 2026-10-27`. New versions:
  - .NET 10.0.14 and SDK 10.0.403 (a security release of 2026-10-25), and .NET 11 and EF Core 11 RC 3. EFCore.PG 11 RC 2.
  - MSTest 4.5.2, Microsoft.Testing.Platform 2.5.2, and the SQL Server test image `2025-CU10-ubuntu-24.04`.
  - Meziantou.Analyzer 3.0.317, StyleCop.Analyzers 1.3.151-beta, `actions/checkout@v7`, and `actions/setup-dotnet@v6`.
  - Trivy 0.76.1, WolverineFx 6.56.0, OpenSearch 2.19.7, and Scriban 7.5.3.
- `aspnetcore-openapi`: .NET 11 notes for the binary schema of file results and for `OpenApiGenerationEnvironment`.

### Fixed

- `rabbitmq`: RabbitMQ 4.3.0 rejects only `x-queue-mode` and `x-queue-version` 1. Version 2 is valid, and `RMQ-REMOVED-ARGS` no longer flags it. A `delivery-limit` policy reaches existing queues from 4.3.0, not from 4.4. On 4.3, a passive declare needs the `configure` permission.
- `fluentvalidation`: auto-validation in FluentValidation.AspNetCore cannot run async rules. It throws at runtime.
- `dotnet-testing`: only MSTest.Sdk projects (MTP v2) fail on the VSTest path. The meaning of MSTEST0074 to MSTEST0077. Respawn 7 finds the adapter from the connection.
- `dotnet-analyzers`: MSTEST0003 checks the test method layout. The skipped test rule is MSTEST0015.
- `migrate-fluentassertions`: AwesomeAssertions 9 targets .NET 6 too, so .NET 6 and 7 projects can move.
- `aspnetcore`: a `Startup` class still works. `WebHostBuilder` gives ASPDEPR004, and `WebHost` gives ASPDEPR008.
- `postgresql`: the Squawk rule is `prefer-timestamptz`.
- `redis`: the old cache packages are not marked deprecated on NuGet. The backplane issue is dotnet/extensions 5517.
- `elasticsearch`: find the bulk size with a benchmark. Stay below a few tens of MB.
- `puppeteersharp`: PuppeteerSharp uses the `ChromeHeadlessShell` folder only with `HeadlessMode.Shell`.

## [1.2.0] - 2026-10-25

### Added

- Stack rule 3: the style of existing code wins, its defects do not. The agent checks the existing code that the change calls, copies, or edits. It fixes a defect that the change depends on and reports the others as open points.
- The report names each advisory that the project hides (`NuGetAuditSuppress`, `NoWarn` NU190x, `NuGetAuditLevel`) and says if its reason still holds.
- Skill rules for defects in existing code:
  - `sqlserver`: UTC days in a report, `nvarchar(4000)` on a `varchar` column, unordered GUID keys, and `MERGE` without `HOLDLOCK`.
  - `postgresql`: a table of defects.
  - `redis`: cache defects.
  - `rabbitmq`: consumer base classes.
- New tool rules: `PG-LOCAL-DATE-NO-ZONE`, `MAIL-AUDIT-HIDDEN`, `FV-CLASS-CASCADE-STOP`, `PPTR-PDF-FORMAT`, `PPTR-PDF-BACKGROUND`, `WOLV-TYPED-HTTPCLIENT`, and `RDS-PKG-SER2`.
- `wolverine`: a Review section (follow each handler parameter to its registration, missing forwarders, generated code in `Static` mode).
- `fluentvalidation`: the report gives a table of the error codes of the endpoint.
- Eval set: 22 hard cases (a write case and a review case for each batch 2 skill), with probes, planted mistakes, decoys, and a self-test. Results in `docs/work/dev-stack/hard-cases/results.md`.

### Changed

- Each skill has `verified: 2026-10-25`. New versions:
  - SQL Server 2025 CU10, and RabbitMQ 4.4 for a new broker.
  - PuppeteerSharp 25.15.0, WolverineFx 6.53.0, StackExchange.Redis 3.4.20, and MailKit and MimeKit 4.18.2.
  - Mailpit v1.32.0, OpenTelemetry .NET 1.20.1, Scalar.AspNetCore 2.18.3, and Swashbuckle.AspNetCore 10.3.1.
- Facts that prevent a silent wrong result moved from `references/` into a short rule in `SKILL.md`.
- `mailkit`: MimeKit 4.18.2 depends on Pkcs 10.0.13, so the Pkcs pin is only for MimeKit 4.18.1 and older.
- `elasticsearch`: an 8.x client works with a 9.x server. The 8-to-9 table now covers 8.18 and older.
- `rabbitmq`: the report names the owner of each dead-letter queue.
- `sqlserver`: the report says how a database setting change is deployed.
- `redis`: the report says why each cached type is a DTO, and how a write decision gets its data.

### Fixed

- `mailkit`: MailKit below 4.16.0 has CVE-2026-41319. The version rule and `MAIL-PKG-MIMEKIT-CVE` now check it.
- `dotnet-observability`: `SamplingRatio = 1.0F` alone keeps about 5 traces per second with the Azure Monitor distro 1.5.0 and later, because `TracesPerSecond` wins. Log scopes are off by default with both distros.
- `elasticsearch`: one alias descriptor holds one action, so `RemoveIndex` and `Add` on one descriptor send only the add.
- `puppeteersharp`: `PdfOptions` without `Format` prints Letter, and `PrintBackground` is false by default.
- `fluentvalidation`: `ClassLevelCascadeMode.Stop` stops the whole validator. `SetValidator` skips a null item.
- `aspnetcore-openapi`: a file response needs `Produces<Stream>(200, "application/pdf")`. The `WithOpenApi` delegate does not reach the document in .NET 10.
- `wolverine`: a handler that injects a typed `HttpClient` throws `InvalidServiceLocationException`.
- `rabbitmq`: `basic.nack` with requeue does not count toward the 4.3 delivery limit. Global QoS did not fail on 4.3.6. A consumer timeout cancels the consumer.
- `fluentvalidation` tool rule `FV-CASCADE-DEPENDENT`: `NotEmpty()` then `Matches(` without a cascade.

## [1.1.0] - 2026-10-20

### Added

- 11 new skills. Each has version-specific rules, a review checklist, a check step with `stackcheck.py` and `rules.json`, and the shared report format:
  - `aspnetcore-openapi`: the built-in OpenAPI generator, response metadata for client generators, Scalar, the build-time document, Asp.Versioning, and breaking-change checks with oasdiff.
  - `fluentvalidation`: FluentValidation 12 validators, the call from an endpoint filter, a controller, or a worker, and stable error codes.
  - `sqlserver`: T-SQL, isolation levels and RCSI, lock hints, deadlocks and retries, upserts, queue tables, and SqlClient with Dapper.
  - `postgresql`: SQL for PostgreSQL, row locks, a queue table with `SKIP LOCKED`, upserts, DDL on a live table, `NpgsqlDataSource`, and a report per local day.
  - `dotnet-observability`: `ILogger` and `LoggerMessage`, personal data in logs and redaction, OpenTelemetry traces and metrics, and Azure Monitor with sampling.
  - `redis`: HybridCache, keys and TTLs, invalidation over more than one node, and StackExchange.Redis 3 on Redis or Valkey.
  - `elasticsearch`: Elasticsearch 9 with the .NET client 9, mappings and aliases, bulk indexing item by item, the sync from the database, and point-in-time exports.
  - `rabbitmq`: RabbitMQ 4.3 with RabbitMQ.Client 7, quorum queues, publisher confirms, consumers, and dead letters.
  - `wolverine`: Wolverine 6 handlers, the durable outbox on EF Core, error policies, and RabbitMQ transport with quorum queues.
  - `mailkit`: MailKit 4 and MimeKit 4, the TLS setting, the SMTP password, a mail outbox with retries, and OAuth2 SMTP.
  - `puppeteersharp`: HTML to PDF with PuppeteerSharp and headless Chrome, the Chrome sandbox in a container, SSRF, and user text in the HTML.
- Shared messaging principles (`shared/messaging-principles.md`) in `rabbitmq` and `wolverine`: at-least-once delivery, idempotent consumers, the outbox, contracts, names, and dead letters. `scripts/sync_shared.py` keeps the copies equal.
- Stack rules: one package pin has standing approval. SqlClient 6.1 and 7.1 and MimeKit 4.18 pull a vulnerable `System.Security.Cryptography.Pkcs`, so the agent pins Pkcs 10.0.x and names the pin in the report.
- Eval set: 22 new cases, a trap case and a review case for each new skill. Probe tests, planted review mistakes, `run.py` for headless runs, `grade.py` for blind graders, `compare.py`, and `selftest.py`. The selftest checks that each probe passes a good solution and fails a naive one.

### Changed

- `dotnet-testing`: the examples pin `postgres:18.6-alpine`.

### Fixed

- `stackcheck.py`: a `PackageReference` without a version under Central Package Management no longer matches a version rule. The `PackageVersion` in `Directory.Packages.props` carries the version, and the check reads it there.

## [1.0.0] - 2026-10-18

### Added

- First release of the dev-stack plugin for Claude Code, with seven skills: `csharp`, `aspnetcore`, `efcore`, `dotnet-testing`, `dotnet-analyzers`, `secure-coding`, and `migrate-fluentassertions`.
- Shared stack rules in each skill (`references/stack-rules.md`): package approval, no MediatR and no AutoMapper, branch and commit without push, team decisions, and one report format.
- A check step in each skill with `stackcheck.py` and the tool rules in `rules.json`. `dotnet-analyzers` also has `sarif.py`.
- The report rules: run the checks again after the last change, and show only the results of that last run. A "Cause:" line for a fix of a problem that is not obvious. Each recommendation says what to change, how, and why.
- `secure-coding` reviews use the common review template, with the verdicts PASS, PASS_WITH_FINDINGS, and BLOCKED.
- `secure-coding` rule 10: antiforgery only for an endpoint with cookie sign-in. An API with bearer or API-key sign-in uses `.DisableAntiforgery()` with a reason. Rule 10a: when the sign-in decision is open, keep the current sign-in setup and put the missing sign-in as a blocking open point.
- `dotnet-analyzers` rule 18a: the report explains each rule that the agent raises, lowers, or turns off. It says what the rule prevents and why the change fits the project.
- `efcore` rule 32a: with one idempotent migration script on PostgreSQL, build a non-blocking index from a pre-deploy SQL file, and use `CREATE INDEX IF NOT EXISTS` in the migration.
- `csharp` rule 36a: bind a map or an enum from configuration as `Dictionary<string, string>` and convert each entry. The configuration binder skips entries that it cannot convert, without an error.
- An eval set in `evals/dev-stack/`: 18 cases, fixtures, probe tests, `score.py`, `prepare.py`, `consistency.py`, and the grader prompt. The efcore concurrency probe changes the order through the change tracker, so it does not depend on a domain method that an agent can rename.
