# dev-stack

dev-stack is a Claude Code plugin for a .NET 11 or .NET 10 team. It has 22 stack skills for the back end. Each skill tells the agent what is true for this version of the stack and what the agent usually gets wrong. Each skill also has a check step with a tool and one report format.

English output follows ASD-STE100 Simplified Technical English. Dutch output follows Begrijpelijk Nederlands (taalniveau B1).

## Install

You need Claude Code, the .NET 11 SDK or the .NET 10 SDK, and Python 3.12 or later.

```sh
claude plugin marketplace add Charmedme/maikelsoft-skills
claude plugin install dev-stack@maikelsoft-skills
```

## Quick start

1. Open Claude Code in a .NET repository.
2. Ask for a change or a review in your own words:

   ```
   Add an endpoint that cancels an order. Answer 409 when the order is shipped.
   ```

   ```
   Review the changes on this branch before we merge.
   ```

3. Claude Code loads the skills that match the work. One request can load more than one skill, for example `aspnetcore` and `efcore`.
4. The agent builds, runs the checks again after its last change, and writes a report. The report has a verdict, the checks with their results, the decisions, the assumptions, and the open points.

## Commands

Claude Code starts a skill by itself when your request matches its trigger. You can also start a skill with its command. Text after the command goes to the skill, for example `/dev-stack:efcore Review this migration`.

| Command | What it does | Starts by itself when you ask for |
|---------|--------------|-----------------------------------|
| `/dev-stack:csharp` | C# 15 and .NET 11 code and project files, with .NET 10 as a reference. | C# code written, reviewed, or refactored, or a `.csproj` or props file |
| `/dev-stack:aspnetcore` | The host, DI, middleware, endpoints, ProblemDetails, HTTP clients, and health checks. | `Program.cs`, endpoints, controllers, middleware, options, or a `BackgroundService` |
| `/dev-stack:aspnetcore-openapi` | OpenAPI documents and API versions. | `AddOpenApi`, Scalar, Swashbuckle, `Produces`, or API versioning |
| `/dev-stack:fluentvalidation` | Validators with FluentValidation 12. | `AbstractValidator`, `RuleFor`, or validator tests |
| `/dev-stack:efcore` | EF Core 10 queries, saves, concurrency, and migrations. | `DbContext`, LINQ queries, `SaveChanges`, or migrations |
| `/dev-stack:sqlserver` | T-SQL, indexes, isolation, and locks on SQL Server. | T-SQL, a stored procedure, lock hints, deadlocks, or an upsert |
| `/dev-stack:postgresql` | SQL, indexes, and row locks on PostgreSQL. | SQL for PostgreSQL, `SKIP LOCKED`, Npgsql, or `COPY` |
| `/dev-stack:dotnet-observability` | Logs, traces, and metrics. | `ILogger`, OpenTelemetry, Application Insights, or personal data in logs |
| `/dev-stack:redis` | Caching with HybridCache and Redis or Valkey. | A cache, cache keys, invalidation, or a distributed lock |
| `/dev-stack:elasticsearch` | Search with Elasticsearch 9. | Mappings, aliases, a reindex, bulk indexing, or search queries |
| `/dev-stack:rabbitmq` | Messaging with RabbitMQ.Client 7. | Exchanges, queues, publishers, consumers, or dead letters |
| `/dev-stack:wolverine` | Messaging with Wolverine 6. | Handlers, the durable outbox, error policies, or the RabbitMQ transport |
| `/dev-stack:mailkit` | Outgoing mail with MailKit 5. | SMTP, `MimeMessage`, a mail outbox, or OAuth2 SMTP |
| `/dev-stack:puppeteersharp` | HTML to PDF with headless Chrome. | An invoice or report as PDF, or Chrome in a container |
| `/dev-stack:dotnet-analyzers` | Analyzers, warnings as errors, and the code-quality gate. | Analyzer warnings, `.editorconfig`, `NoWarn`, or a cleanup before a commit |
| `/dev-stack:dotnet-11` | The move to .NET 11: versions, breaking changes, and the upgrade checklist. | A move to `net11.0`, or an SDK 11 `global.json` |
| `/dev-stack:orleans` | Orleans 10 grains, state, timers, streams, and the test cluster. | Grains, a silo, `IPersistentState`, or an Orleans test |
| `/dev-stack:aspire` | Aspire 17 AppHosts, ServiceDefaults, integrations, and tests. | An AppHost, `Aspire.Hosting.*`, or `aspire` CLI commands |
| `/dev-stack:blazor` | Blazor render modes, prerendering, forms, and validation. | `*.razor` components, render modes, or Blazor forms |
| `/dev-stack:dotnet-mcp` | MCP servers in .NET with the C# SDK. | An MCP server, MCP tools, or `.mcp/server.json` |
| `/dev-stack:api-design` | The HTTP contract of an API, independent of the framework. | URLs, status codes, errors, paging, idempotency, or an OpenAPI design |
| `/dev-stack:secure-coding` | Security rules for code and its supply chain. | A new endpoint, sign-in, a secret, a package, or a security review |

## Skills

| Skill | Use it for |
|-------|------------|
| `csharp` | C# 14 code and project files: nullability, records, async and cancellation, disposal, exceptions, `TimeProvider`, collections, `Directory.Build.props`, and Central Package Management. |
| `aspnetcore` | The host: DI lifetimes, options, middleware order, minimal API endpoints, ProblemDetails, typed HTTP clients, health checks, and OpenTelemetry. |
| `aspnetcore-openapi` | The built-in OpenAPI document, response metadata for client generators, Scalar, the build-time document, Asp.Versioning, and breaking-change checks with oasdiff. |
| `fluentvalidation` | FluentValidation 12: rules, cascade mode, error codes, async rules, the call from an endpoint filter, a controller, or a worker, and validator tests. |
| `efcore` | EF Core 10 on SQL Server or PostgreSQL: queries, `SaveChanges`, concurrency tokens, value objects, migrations, and the deploy of migrations. |
| `sqlserver` | SQL Server and Azure SQL: T-SQL, column types, indexes, isolation levels and RCSI, lock hints, deadlocks, upserts, queue tables, and SqlClient with Dapper. |
| `postgresql` | PostgreSQL: SQL text, column types, indexes, row locks, and a queue table with `SKIP LOCKED`. Also upserts, DDL on a live table, `NpgsqlDataSource`, and a report per local day. |
| `dotnet-observability` | Logs, traces, and metrics: `ILogger`, `LoggerMessage`, personal data and redaction, OpenTelemetry, and Azure Monitor with sampling. |
| `redis` | Caching with HybridCache, cache keys and TTLs, invalidation over more than one node, and StackExchange.Redis 3 on Redis or Valkey. |
| `elasticsearch` | Elasticsearch 9 with the .NET client 9: mappings, aliases, reindex, bulk indexing, the sync from the database, search, and exports with point in time. |
| `rabbitmq` | RabbitMQ 4.3 with RabbitMQ.Client 7: exchanges, quorum queues, publisher confirms, consumers, dead letters, and the shared messaging principles. |
| `wolverine` | Wolverine 6: handlers, the durable outbox and inbox on EF Core, error policies, local queues, and the RabbitMQ transport. |
| `mailkit` | Outgoing mail with MailKit 5 and MimeKit 5: TLS, the SMTP password, a mail outbox with retries, templates, and OAuth2 SMTP. |
| `puppeteersharp` | HTML to PDF and screenshots with PuppeteerSharp and headless Chrome: the Chrome sandbox, Chrome in a container, SSRF, and user text in the HTML. |
| `dotnet-analyzers` | SDK analyzers, warnings as errors, Roslynator, Meziantou, `BannedSymbols.txt`, and the CI gate. |
| `dotnet-11` | The move to .NET 11: the version gate, `global.json`, packages, breaking changes, and runtime async. |
| `orleans` | Orleans 10.4: grains, persistent state, grain timers and reminders, streams, serialization, the test cluster, and the Dashboard. |
| `aspire` | Aspire 17: the AppHost, `AddDotnetProject`, `WaitFor`, ServiceDefaults, integrations, `Aspire.Hosting.Testing`, and the upgrade from 13.x. |
| `blazor` | Blazor on .NET 11 and 10: render modes, `[PersistentState]`, forms with nested validation, navigation, the circuit, and QuickGrid. |
| `dotnet-mcp` | MCP servers with the C# SDK 2.4: transports, tools and hints, authorization, packaging, and tests. |
| `api-design` | The HTTP contract: RFC 9457 errors, ETags, idempotency keys, cursor paging, merge patch, long-running work, and versions. |
| `secure-coding` | Security rules for writing and reviewing server code: sign-in, access control, input, secrets, supply chain, and containers. Browser code is in `frontend-stack:web-security`. |

## Moved skills (2.0.0)

Version 2.0.0 splits the stack into three plugins. Install the plugin of each skill that you use:

| Skill | New place | Install |
|-------|-----------|---------|
| `angular` | `frontend-stack:angular` | `claude plugin install frontend-stack@maikelsoft-skills` |
| `dotnet-testing` | `test-stack:dotnet-testing` | `claude plugin install test-stack@maikelsoft-skills` |
| `migrate-fluentassertions` | `test-stack:migrate-fluentassertions` | `claude plugin install test-stack@maikelsoft-skills` |
| The browser part of `secure-coding` | `frontend-stack:web-security` | `claude plugin install frontend-stack@maikelsoft-skills` |

The old names stay in dev-stack 2.x. Each old name only sends the request to the new skill. Version 3.0.0 removes them.

## Team rules in each skill

- Each new package needs the approval of the human. The agent writes a proposal for other packages.
- MediatR and AutoMapper are not allowed.
- The agent can make a branch and commit on it. It does not push and does not open a pull request.
- `docs/dev-team/decisions.md` holds the accepted team decisions. When a decision is missing, the agent asks. In a run without a human, it marks the answer as an assumption.

## Checkers

| Script | What it checks |
|--------|----------------|
| `stackcheck.py` | The code against the tool rules of the skill (`rules.json`): banned APIs, old patterns, and package policy. |
| `sarif.py` | The SARIF output of the analyzers (`dotnet-analyzers` only). |
| `doccheck.py` | The report text, against ASD-STE100 or Begrijpelijk Nederlands. |

## Test results

Method, cases, and results are in `evals/dev-stack/`.

### Version 1.3.0: the angular skill (now in frontend-stack)

Both variants had the official `angular-developer` skill. The skill variant also had `frontend-stack:angular`. Three cases (a delete, a hard edit form, and a hard review) ran 3 times for each variant on Sonnet. Scripts ran the build, the tests, and hidden browser probes with axe-core. Blind graders scored the reports.

| Measure | Official skill only | Official skill and `angular` |
|---------|---------------------|------------------------------|
| Script checks passed, delete and edit | 53 of 75 | 74 of 75 |
| Grader items passed, delete and edit | 9 of 24 | 23 of 24 |
| Planted mistakes found per review (12 planted) | 7.7 | 11 |
| Grader items passed, review | 15 of 21 | 21 of 21 |

Without the skill, the agent lost the focus after a cancel or a delete. It made a live region together with its text. It did not set `aria-invalid` after a server error, and it disabled Save while the form was invalid. The details are in `docs/work/dev-stack/angular/results.md`.

### Version 1.2.0: hard cases on Sonnet

The batch 2 cases were too easy: without the skill, Opus passed most of them. Version 1.2.0 adds 22 hard cases. Each one has 6 traps or more, defects in the existing code, quiet defaults, and decoys in the review cases. Each case ran 3 times without the skill and 3 times with dev-stack 1.1, on Sonnet: 132 runs.

| Measure | No skill | dev-stack 1.1 |
|---------|----------|---------------|
| Checks and grader items passed, 22 hard cases | 65% | 90% |
| Cases where the skill scores higher | | 20 of 22 |

The skills of 1.2.0 then got a check of each version and fact against the primary source. The 9 cases with an item that both variants failed ran again with the skill. 14 of the 16 gap items now pass in each valid run. The details and the limits are in `docs/work/dev-stack/hard-cases/results.md`.

### Version 1.1.0: the 11 new skills

Each new skill has two cases. A trap case builds a change with a hidden trap. A review case reviews a change with planted mistakes. Each case ran 3 times without the skill and 3 times with it: 132 runs on Opus. Blind graders scored the reports. Scripts ran the build, the tests, and hidden probe tests.

| Measure | No skill | dev-stack 1.1.0 |
|---------|----------|-----------------|
| Checks and grader items passed, 11 trap cases | 85% | 98% |
| Failed checks, 33 trap runs | 29 | 1 |
| Planted mistakes found per review (8 or 9 planted) | 7.5 | 8.1 |
| False findings per review | 0.15 | 0 |
| Cost per run | 100% | about 110% |

Per case, the skill variant wins 13 cases, ties 8, and loses 1 (sign test p = 0.002). The largest gains: `mailkit` (the outbox while the relay is down, TLS, encoding), `wolverine` (quorum queues), `puppeteersharp` (no `--no-sandbox`), and `dotnet-observability` (sampling). `postgresql` ties: the agent already solves its trap without the skill.

### Version 1.0.0: the first seven skills

Each version ran 18 cases: 12 normal cases and 6 cases with a hidden trap. The capability cases had 5 runs for each version, the other cases 3 runs. Blind graders scored the reports. Scripts ran the build, the tests, the format check, and probe tests.

| Measure | No skill | dev-stack 1.0.0 |
|---------|----------|-----------------|
| Checks and grader items passed, 18 cases | 90.1% | 99.0% |
| Runs without a failure, 8 capability cases | 29% | 92% |
| Each changed analyzer rule says what it prevents | 6 of 10 runs | 10 of 10 runs |
| Same report headings over runs (overlap) | 0.23 | 0.98 |

The last two fixes had a test of their own: `efcore` rule 32a and `csharp` rule 36a. Then efcore-trap and csharp-trap were clean in 5 of 5 runs each. Before the fixes, efcore-trap was clean in 1 of 3 runs and csharp-trap in 2 of 5 runs.

## Limits

- On cases that the agent already does well, the skills add little. The gain is on version traps and quiet defaults. Examples: MSTest 4 with FluentAssertions 7, analyzer gates, classic queues, the Chrome sandbox, and trace sampling.
- The review cases are near the ceiling: without the skill, the agent already finds most planted mistakes.
- Batch 2 ran on Opus and the hard cases on Sonnet. The gain can be different on other models.
- `sqlserver-hard` is not stable on a machine with 2 CPUs and 7 GB: SQL Server sometimes does not start in the test container.
- `migrate-fluentassertions` has no eval case yet.
- The report limit of 700 words is not met. The mean is about 935 words.
- We tested the `angular` skill on one fixture app (Angular 22.2 with zone.js, Transloco, and a `BehaviorSubject` service), on Sonnet only. It has no test on Angular 21, NgRx, or Angular Material.
- The skills do not replace the build and the tests. The agent must run them, and the report shows only the results of the last run.
