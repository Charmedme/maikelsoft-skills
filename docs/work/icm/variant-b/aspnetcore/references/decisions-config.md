# Team decisions: aspnetcore, configuration and wiring

The decisions of this skill for configuration, secrets, authentication, authorization, health endpoints, outbound HTTP, CORS, rate limits, background jobs, feature flags, and messages. Ask each decision when the work first needs it (stack rule 4). Existing code keeps its own style.

## Contents

- CFG-01. Options pattern and validation
- CFG-02. Secrets
- CFG-08. Authentication model
- CFG-09. Authorization model
- API-12. Pagination style (moved: APD-03 in `dev-stack:api-design`)
- API-16. Health endpoint paths
- CFG-06. HTTP resilience defaults
- CFG-05. Outbound HTTP clients
- API-15. CORS policy
- API-14. Rate limiting
- API-13. Idempotency for POST (moved: APD-04 in `dev-stack:api-design`)
- CFG-07. Background jobs
- CFG-03. Feature flags
- CFG-10. Localization of backend messages

## CFG-01. Options pattern and validation

- Question: Do all settings bind to typed options classes that validate at startup?
- Ask when: the first setting read from configuration.
- Options: `AddOptions<T>().BindConfiguration(section).ValidateDataAnnotations().ValidateOnStart()`. The same with a source-generated `[OptionsValidator]`. FluentValidation for options. Raw `IConfiguration["key"]` reads.
- Recommended: Typed options with DataAnnotations and `ValidateOnStart`. Bad configuration then stops the start, not the first request.
- Choose another option when: native AOT or trimming (`[OptionsValidator]`). Complex cross-field option rules and FluentValidation already in the project.
- Depends on: none.
- Revisit when: a check needs I/O at the start (use `IAsyncValidateOptions<T>` on `net11.0`, `references/options-packages-hosted.md`).
- Check: tool (ASP-OPTIONS-NO-VALIDATE, ASP-OPTIONS-CONFIGURE-SECTION).
- Detect: ASP-DET-CFG-01

## CFG-02. Secrets

- Question: Where do secrets live in development and in production?
- Ask when: the first connection string, key, or password.
- Options: User-secrets in development, environment variables or orchestrator secrets in production. A vault configuration provider (Azure Key Vault, HashiCorp Vault) in production. `appsettings.{Environment}.json` (rejected).
- Recommended: User-secrets plus environment variables or orchestrator secrets. Add a vault provider when the platform already has one, and use a managed identity for it.
- Choose another option when: compliance asks for rotation and audit (vault).
- Depends on: CFG-01.
- Revisit when: the first secret rotation requirement.
- Check: judge (secret scanning is in `dev-stack:secure-coding`).
- Detect: none

## CFG-08. Authentication model

- Question: Which identity provider signs users in, and does a browser front-end use a cookie through a backend-for-frontend (BFF) or bearer tokens?
- Ask when: the first endpoint that needs a user.
- Options: API with JWT bearer from an external IdP (Keycloak, Entra ID), browser through a BFF with an HttpOnly cookie. API with JWT bearer, the SPA keeps the tokens in memory. Cookie auth with ASP.NET Core Identity in the same app. Own token issuing (rejected).
- Recommended: The API accepts JWT bearer from the IdP of the organization (Entra ID with Microsoft.Identity.Web, or Keycloak with `AddJwtBearer`). A browser SPA goes through a BFF with a cookie, because the browser does not expose an HttpOnly cookie to JavaScript.
- Choose another option when: one app with local users and no other clients (Identity with cookies). Machine-to-machine only (JWT bearer, client credentials).
- Depends on: none.
- Revisit when: a second client type (mobile, partner).
- License note: Duende.BFF needs a paid license in production. YARP is MIT.
- Check: judge (token validation rules are in `dev-stack:secure-coding`).
- Detect: ASP-DET-CFG-08

## CFG-09. Authorization model

- Question: Do we require an authenticated user by default (fallback policy) and express rules as named policies?
- Ask when: the first protected endpoint.
- Options: Fallback policy `RequireAuthenticatedUser`, named policies per permission, `AllowAnonymous` as the explicit exception. `RequireAuthorization()` on each group, roles in attributes. Checks inside handlers only.
- Recommended: Fallback policy "authenticated user", named policies mapped to scopes or roles from the IdP, resource checks in the handler through `IAuthorizationService`. A forgotten attribute then fails closed.
- Choose another option when: an API that is mostly anonymous (no fallback, protect the groups).
- Depends on: CFG-08.
- Revisit when: multi-tenant data (add a tenant requirement).
- Check: judge.
- Detect: ASP-DET-CFG-09

## API-12. Pagination style

Moved to `dev-stack:api-design` as APD-03. A project that accepted API-12 keeps its answer. The wiring stays in this skill.

## API-16. Health endpoint paths

- Question: Which paths do we use for liveness and readiness, and are they reachable in production?
- Ask when: the first deployment target (container or orchestrator).
- Options: `/healthz/live` (no checks) and `/healthz/ready` (tagged checks), mapped in all environments. Aspire defaults `/alive` and `/health` (mapped in Development only). One `/health` endpoint.
- Recommended: `/healthz/live` and `/healthz/ready`, mapped in all environments, short-circuited, and not routed through the public ingress. Liveness without dependency checks stops restart loops when a database is slow.
- Choose another option when: the platform prescribes the paths (for example App Service `/healthz`).
- Depends on: none.
- Revisit when: a new orchestrator.
- Check: judge.
- Detect: ASP-DET-API-16

## CFG-06. HTTP resilience defaults

- Question: Do all HTTP clients get the standard resilience handler by default, with retries off for unsafe methods?
- Ask when: the first outbound HTTP call.
- Options: `ConfigureHttpClientDefaults(b => b.AddStandardResilienceHandler())` with `DisableForUnsafeHttpMethods` where needed. The standard handler per client only. Polly 7 policies through Microsoft.Extensions.Http.Polly. None.
- Recommended: The standard handler on all clients through `ConfigureHttpClientDefaults`, and no retry for POST or PATCH unless the call is idempotent (APD-04). One handler gives retries with jitter, a circuit breaker, and timeouts.
- Choose another option when: a client needs other timeouts (replace it per client with `RemoveAllResilienceHandlers`, which is experimental in 11.1.0 and 10.11.1).
- Depends on: none.
- Revisit when: never.
- Check: tool (ASP-PKG-HTTP-POLLY, ASP-POLLY-POLICY) and judge.
- Detect: ASP-DET-CFG-06

## CFG-05. Outbound HTTP clients

- Question: For calls to other HTTP APIs, do we write typed clients, use Refit, or generate a client from OpenAPI?
- Ask when: the first outbound HTTP call.
- Options: A typed client with `AddHttpClient<TClient>()`. A Refit interface with `AddRefitClient<T>()`. A generated client (Kiota or NSwag) from the OpenAPI document of the provider. A named client with `IHttpClientFactory.CreateClient`.
- Recommended: A typed client. It needs no package and gets the factory configuration and the resilience handler.
- Choose another option when: one external API with many endpoints and no good OpenAPI document (Refit). A provider with a reliable OpenAPI document (Kiota or NSwag, with the generated code committed). A singleton consumer (named client).
- Depends on: CFG-06.
- Revisit when: a typed client passes about 10 methods.
- Check: tool (ASP-NEW-HTTPCLIENT) and judge.
- Detect: ASP-DET-CFG-05

## API-15. CORS policy

- Question: Does the browser front-end come from the same origin as the API, or do we need CORS?
- Ask when: the first browser client.
- Options: No CORS: same origin through a BFF or reverse proxy. A named policy with exact origins from configuration. Any origin.
- Recommended: Same origin (no CORS) when CFG-08 selects a BFF. Else one named policy with exact origins from configuration.
- Choose another option when: a public read-only API without credentials (any origin).
- Depends on: CFG-08.
- Revisit when: a new front-end origin.
- Check: judge (CORS rules are in `dev-stack:secure-coding`).
- Detect: ASP-DET-API-15

## API-14. Rate limiting

- Question: Where do we rate limit: in the app, at the gateway, or both?
- Ask when: the first public or anonymous endpoint, or the first expensive endpoint (login, export, report, LLM call).
- Options: Built-in `AddRateLimiter` with named policies on sensitive endpoints, partitioned by user or IP. A global limiter on all endpoints. Gateway or ingress only.
- Recommended: The built-in limiter with `RejectionStatusCode = 429` and named policies on sensitive and anonymous endpoints only. The default 503 makes clients retry as for an outage.
- Choose another option when: a gateway with rate limits already fronts all traffic (global caps at the gateway, app policies for expensive endpoints).
- Depends on: CFG-08.
- Revisit when: scale-out to many replicas (the in-app limiter counts per instance).
- Check: judge.
- Detect: ASP-DET-API-14

## API-13. Idempotency for POST

Moved to `dev-stack:api-design` as APD-04. A project that accepted API-13 keeps its answer. The wiring stays in this skill.

## CFG-07. Background jobs

- Question: For background work, do we use a plain `BackgroundService`, or a job library with persistence?
- Ask when: the first recurring or deferred task.
- Options: `BackgroundService` with `PeriodicTimer` (in memory, no persistence). Hangfire (persistent jobs, retries, dashboard, LGPL-3.0, paid Pro version). Quartz.NET (cron, calendars, clustering, Apache-2.0). TickerQ (newer, EF Core store). Wolverine scheduled messages or an orchestrator CronJob.
- Recommended: `BackgroundService` for in-process periodic work that a restart can lose. Hangfire when a job must survive a restart or needs retries and a dashboard. Jobs must be idempotent, because they can run twice.
- Choose another option when: cron calendars or clustered schedulers, or the organization bans LGPL (Quartz.NET). The service already uses Wolverine (scheduled messages). A job with no app state (Kubernetes CronJob).
- Depends on: none.
- Revisit when: the second persistent job type.
- License note: Hangfire is LGPL-3.0 for the open source part. Hangfire Pro needs a paid license.
- Check: judge.
- Detect: ASP-DET-CFG-07

## CFG-03. Feature flags

- Question: Do we use plain options, Microsoft.FeatureManagement, or the OpenFeature SDK for feature flags?
- Ask when: the first feature that must ship dark or roll out gradually.
- Options: Plain boolean options (`IOptionsMonitor<Features>`). Microsoft.FeatureManagement (MIT), flags in configuration. OpenFeature SDK (Apache-2.0) with a provider.
- Recommended: Plain options for a few static switches. Microsoft.FeatureManagement when targeting, percentage rollout, or runtime refresh is necessary.
- Choose another option when: the organization runs a flag service or has services in several languages (OpenFeature).
- Depends on: CFG-01.
- Revisit when: more than about 5 live flags, or the first targeted rollout.
- Check: judge.
- Detect: ASP-DET-CFG-03

## CFG-10. Localization of backend messages

- Question: Does the API return localized text, or stable error codes that the client translates?
- Ask when: the first user-facing message in a response.
- Options: A stable `code` plus an English `detail`, the client translates by code. Server localization with `IStringLocalizer` and `Accept-Language`. English only.
- Recommended: A stable `code` in ProblemDetails (APD-02) plus an English `detail`. Localize on the server only text that the server renders (mail, PDF), or when no own UI exists.
- Choose another option when: third-party clients show the API text to end users directly (server localization with a supported culture list).
- Depends on: APD-02.
- Revisit when: third-party clients show API text to end users. Since ASP.NET Core 11, `AddValidation` can localize its messages.
- Check: judge.
- Detect: none
