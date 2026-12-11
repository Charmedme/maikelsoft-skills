# Sources: aspnetcore-openapi

The author checked all facts on 2026-10-19, unless a line says otherwise. The author checked the versions again on 2026-10-25, 2026-10-27, 2026-11-19, and 2026-12-11 on nuget.org and in the .NET release metadata. Look them up again when `metadata.verified` in `SKILL.md` is older than 6 months.

## Contents

- Versions
- Documentation
- Tools
- Checked by compile and run
- Credits

## Versions

| Item | Version on 2026-12-11 | Source |
|------|-----------------------|--------|
| .NET | 11.0.1 (SDK 11.0.101) and 10.0.16 (SDK 10.0.405), security release of 2026-12-08. Both end support on 2028-11-14 | https://dotnet.microsoft.com/en-us/platform/support/policy/dotnet-core |
| Microsoft.AspNetCore.OpenApi | 11.0.1 (`net11.0`), depends on Microsoft.OpenApi `[3.11.0, 4.0.0)`. 10.0.16 (`net10.0`), depends on Microsoft.OpenApi `[2.13.0, 3.0.0)` | https://www.nuget.org/packages/Microsoft.AspNetCore.OpenApi |
| Microsoft.OpenApi | 3.11.1 is the newest. CVE-2026-49451 (GHSA-v5pm-xwqc-g5wc) affects 2.0.0 to 2.7.4 and 3.0.0 to 3.5.3, so both dependency ranges are clean | https://www.nuget.org/packages/Microsoft.OpenApi, https://github.com/advisories/GHSA-v5pm-xwqc-g5wc |
| Microsoft.Extensions.ApiDescription.Server | 11.0.1 and 10.0.16 | https://www.nuget.org/packages/Microsoft.Extensions.ApiDescription.Server |
| Asp.Versioning.Http and Asp.Versioning.OpenApi | 10.2.3, still the newest. `.OpenApi` has only a `net10.0` asset and depends on Microsoft.OpenApi `[2.7.5, 3.0.0)`. Issue 1239 (open): the maintainer wrote on 2026-11-19 that the .NET 11 release is "a few weeks out" | https://www.nuget.org/packages/Asp.Versioning.OpenApi, https://github.com/dotnet/aspnet-api-versioning/issues/1239 |
| Asp.Versioning.Mvc.ApiExplorer | 10.2.1 | https://www.nuget.org/packages/Asp.Versioning.Mvc.ApiExplorer |
| Scalar.AspNetCore | 3.5.0 (`net10.0`, `net11.0`). The only breaking change of 3.0.0: no .NET 8 and .NET 9 | https://www.nuget.org/packages/Scalar.AspNetCore, https://github.com/scalar/scalar/blob/main/integrations/dotnet/aspnetcore/CHANGELOG.md |
| Swashbuckle.AspNetCore | 11.0.1 (`net10.0`, `net11.0`), depends on Microsoft.OpenApi 3.11.0. OpenAPI 3.1 and 3.2 are opt-in (`OpenApiVersion` in `UseSwagger`). 10.3.1 is the last release with Microsoft.OpenApi 2.x and for .NET 8 and 9 | https://github.com/domaindrivendev/Swashbuckle.AspNetCore/releases/tag/v11.0.0, https://github.com/domaindrivendev/Swashbuckle.AspNetCore/blob/HEAD/docs/migrating-to-v11.md |
| NSwag.AspNetCore | 14.8.0 | https://www.nuget.org/packages/NSwag.AspNetCore |
| oasdiff | 1.43.0 (2026-12-10) | https://github.com/oasdiff/oasdiff/releases |
| Spectral | 6.17.1. 6.17.0 added OpenAPI 3.2 support | https://github.com/stoplightio/spectral/releases |

Versions on 2026-10-27:

| Item | Version on 2026-10-27 | Source |
|------|-----------------------|--------|
| Microsoft.AspNetCore.OpenApi | 10.0.14 (11.0.0-rc.3 is a preview). Depends on Microsoft.OpenApi `[2.12.2, 3.0.0)` | https://www.nuget.org/packages/Microsoft.AspNetCore.OpenApi |
| Microsoft.OpenApi | 2.12.2 is the minimum of .NET 10 (`[2.12.2, 3.0.0)`), 2.13.0 is the newest 2.x. 3.11.0 is the newest. Versions 2.0.0 to 2.7.4 and 3.0.0 to 3.5.3 have a high advisory (CVE-2026-49451, GHSA-v5pm-xwqc-g5wc). A direct pin is 2.7.5 or later | https://www.nuget.org/packages/Microsoft.OpenApi |
| Microsoft.Extensions.ApiDescription.Server | 10.0.14 | https://www.nuget.org/packages/Microsoft.Extensions.ApiDescription.Server |
| Asp.Versioning.Http and Asp.Versioning.OpenApi | 10.2.3. `.OpenApi` depends on Microsoft.OpenApi `[2.7.5, 3.0.0)` | https://www.nuget.org/packages/Asp.Versioning.OpenApi |
| Asp.Versioning.Mvc and Asp.Versioning.Mvc.ApiExplorer | 10.2.1 | https://www.nuget.org/packages/Asp.Versioning.Mvc.ApiExplorer |
| Scalar.AspNetCore | 2.18.3 | https://www.nuget.org/packages/Scalar.AspNetCore |
| Swashbuckle.AspNetCore | 10.3.1, depends on Microsoft.OpenApi 2.7.5 or later | https://www.nuget.org/packages/Swashbuckle.AspNetCore |
| NSwag.AspNetCore | 14.7.1 | https://www.nuget.org/packages/NSwag.AspNetCore |
| .NET | 10.0.14 (SDK 10.0.403, a security release of 2026-10-25, LTS to 2028-11-14), 11.0.0-rc.3 | https://dotnet.microsoft.com/en-us/platform/support/policy/dotnet-core |

Checked again on 2026-11-19 on nuget.org and in the .NET release metadata:

- .NET 10.0.15 and SDK 10.0.404 (2026-11-10, security release). .NET 11.0.0 and SDK 11.0.100 are GA since 2026-11-10. Both end support on 2028-11-14.
- Microsoft.AspNetCore.OpenApi 10.0.15 depends on Microsoft.OpenApi `[2.13.0, 3.0.0)`. Microsoft.AspNetCore.OpenApi 11.0.0 depends on Microsoft.OpenApi `[3.11.0, 4.0.0)`. Microsoft.OpenApi 3.11.1 is the newest.
- Microsoft.Extensions.ApiDescription.Server 10.0.15 and 11.0.0.
- Asp.Versioning.OpenApi 10.2.3 is still the newest, with only a `net10.0` asset and Microsoft.OpenApi `[2.7.5, 3.0.0)`.
- Scalar.AspNetCore 3.0.2, Swashbuckle.AspNetCore 11.0.1, and NSwag.AspNetCore 14.8.0 were out. The check of 2026-12-11 covers Scalar and Swashbuckle.

## Documentation

- OpenAPI in ASP.NET Core: https://learn.microsoft.com/aspnet/core/fundamentals/openapi/overview
- Generate OpenAPI documents (build-time document, `OpenApiDocumentsDirectory`): https://learn.microsoft.com/aspnet/core/fundamentals/openapi/aspnetcore-openapi
- Include OpenAPI metadata (`WithName`, `Produces`, `ProducesProblem`, XML comments): https://learn.microsoft.com/aspnet/core/fundamentals/openapi/include-metadata
- Customize documents with transformers: https://learn.microsoft.com/aspnet/core/fundamentals/openapi/customize-openapi
- Microsoft.OpenApi 2.0 upgrade guide: https://github.com/microsoft/OpenAPI.NET/blob/main/docs/upgrade-guide-2.md
- ASPDEPR002 (`WithOpenApi` deprecated, use `AddOpenApiOperationTransformer`): https://learn.microsoft.com/aspnet/core/breaking-changes/10/withopenapi-deprecated and https://learn.microsoft.com/aspnet/core/diagnostics/aspdepr002
- Build-time generation starts the entry point with a mock server, and the docs show the entry assembly check: https://learn.microsoft.com/aspnet/core/fundamentals/openapi/aspnetcore-openapi#generate-openapi-documents-at-build-time
- ASP.NET Core 11 moves to Microsoft.OpenApi 3.x, and the default document version becomes OpenAPI 3.2: https://learn.microsoft.com/aspnet/core/breaking-changes/11/microsoft-openapi-3x
- Asp.Versioning wiki and examples (`MinimalOpenApiExample`, `OpenApiExample`): https://github.com/dotnet/aspnet-api-versioning
- Asp.Versioning diagnostics AV0029 and AV0030: https://dotnet.github.io/aspnet-api-versioning/diagnostic/av0029.html, https://dotnet.github.io/aspnet-api-versioning/diagnostic/av0030.html
- Microsoft REST API guidelines (breaking changes): https://github.com/microsoft/api-guidelines
- Scalar for ASP.NET Core: https://github.com/scalar/scalar/tree/main/integrations/aspnetcore

- Asp.Versioning deprecation policy (`Policies.Deprecate`, RFC 9745 `Deprecation` header): https://github.com/dotnet/aspnet-api-versioning/blob/main/wiki/src/shared/version-policies.md
- ASP.NET Core 11 release notes, with OpenAPI 3.2 by default, binary file results, two `Produces` for one status code, and `OpenApiGenerationEnvironment`: https://learn.microsoft.com/aspnet/core/release-notes/aspnetcore-11
- OpenApiVersion defaults to OpenApi3_2: https://learn.microsoft.com/aspnet/core/breaking-changes/11/openapi-version-default-3-2
- Microsoft.OpenApi 3.0 upgrade guide: https://github.com/microsoft/OpenAPI.NET/blob/main/docs/upgrade-guide-3.md

## Tools

- oasdiff (Apache-2.0): https://github.com/oasdiff/oasdiff. The command form `oasdiff breaking --fail-on ERR <base> <revision>` is from a public CI workflow, checked on 2026-10-19: https://git.kvant.cloud/phoenix-oss/llama-stack-mirror/src/commit/3fa4e3ff20a01b5de1f7980848786adcf3c802aa/.github/workflows/conformance.yml
- Spectral (Apache-2.0): https://github.com/stoplightio/spectral

## Checked by compile and run

The author compiled and ran these on 2026-10-19 with SDK 10.0.402, in the `orders-api` eval fixture and in small lab projects:

- A `TypedResults.Problem(statusCode: 404)` in a `Results<Ok<T>, ProblemHttpResult>` union is not in the document. With `.ProducesProblem(404)` the document has a 404 with `application/problem+json`.
- An endpoint without `WithName` has no `operationId`.
- The XML comment generator reads comments on `internal` and `public` handler methods. It skips a `private` method (same code, only the access modifier changed) and a lambda.
- With the web defaults, `int` is `["integer","string"]`. With `NumberHandling = Strict` and `JsonStringEnumConverter` it is `integer`, and the enum has names. `decimal` is `number` with `format: double`.
- `MapHealthChecks` endpoints are not in the document.
- `schema.Example` gives CS0618 ("Use Examples instead") with Microsoft.OpenApi 2.12.2. `using Microsoft.OpenApi.Models;` gives CS0234.
- Without `OpenApiDocumentsDirectory`, the build writes the document to `obj/`. With it, to the folder. With `WithDocumentPerVersion`, the files are `<Project>.json` and `<Project>_v2.json`.
- At build time, the document tool runs the app in `Production`: code after `builder.Build()` and `StartAsync` of a hosted service ran. The entry assembly name is `GetDocument.Insider`, with the argument `--applicationName=<Project>`.
- Two hand-written `AddOpenApi("v1")` and `AddOpenApi("v2")` with Asp.Versioning give AV0029 (also in a generated file) and AV0030 as warnings. The setup with `.AddOpenApi()` on the versioning builder and `WithDocumentPerVersion()` gives no warning.
- URL segment without `SubstituteApiVersionInUrl`: the document path is `/api/v{version}/orders/{id}`. With `AssumeDefaultVersionWhenUnspecified = true`, `/api/orders/{id}` gives 404.
- From the concept lab of 2026-10-19: in Production, `MapOpenApi` and Scalar return 404 when they are inside the environment check. A deprecated version with a sunset policy sends `api-deprecated-versions`, `Sunset`, and `Link` headers.

### Checked on 2026-10-25

SDK 10.0.402, Microsoft.AspNetCore.OpenApi 10.0.13, a small lab project, `/openapi/v1.json` read at run time:

- `.WithOpenApi(op => { op.Summary = ...; op.Description = ...; return op; })` compiles (with ASPDEPR002) and runs, but the summary and the description are not in the document. `WithSummary` and `AddOpenApiOperationTransformer` on the same kind of endpoint are in the document. Microsoft Learn says only that the call "still compiles and executes": https://learn.microsoft.com/aspnet/core/breaking-changes/10/withopenapi-deprecated
- An `IResult` handler with `.Produces(200, contentType: "application/pdf")` gives a 200 with no content. A handler that returns `TypedResults.File(...)` gives the same. `Results<FileContentHttpResult, NotFound>` gives only the 404.
- `.Produces<Stream>(200, "application/pdf")` and `.Produces<IFormFile>(...)` give `type: string, format: binary`. `.Produces<byte[]>(...)` gives `format: byte`. `.Produces(200, typeof(FileContentHttpResult), ...)` gives an object schema with the properties of the result class.

### Checked on 2026-10-27

SDK 10.0.113 with Microsoft.AspNetCore.OpenApi 10.0.14, Asp.Versioning.Http and Asp.Versioning.OpenApi 10.2.3, warnings as errors, a small lab project:

- `options.Policies.Deprecate(1.0).Effective(2026, 12, 31).Link(...)` next to `Policies.Sunset(1.0)` compiles. A v1 response carries `api-deprecated-versions: 1.0`, `Deprecation: @<unix time>`, `Sunset`, and two `Link` headers (`rel="deprecation"` and `rel="sunset"`). A v2 response carries neither `Deprecation` nor `Sunset`.
- `Effective(2027, 6, 30)` on a server in UTC+2 sent `Sunset: Tue, 29 Jun 2027 22:00:00 GMT`: the date is local time.

### Checked on 2026-12-11

SDK 11.0.101 (`net11.0`, Microsoft.AspNetCore.OpenApi 11.0.1, Microsoft.Extensions.ApiDescription.Server 11.0.1) and SDK 10.0.405 (`net10.0`, 10.0.16), Scalar.AspNetCore 3.5.0, `-warnaserror`, `AnalysisLevel` `latest-recommended`, small lab projects. Build-time files and `/openapi/*.json` read at run time:

- The setup, the transformers of `document.md` (Bearer scheme, `Examples`), `WithName`, `ProducesProblem`, `ProducesValidationProblem`, `AddOpenApiOperationTransformer`, and XML comments build on both SDKs with 0 warnings. The transformers need no change between Microsoft.OpenApi 2.x and 3.x. The two documents have the same responses, `operationId`, schema, examples, and security scheme.
- `.NET 11`: the run-time document is `"openapi": "3.2.0"`. With `OpenApiVersion = OpenApi3_1`, it is `3.1.2`. The build-time file stays `3.2.0` with that option. With `<OpenApiGenerateDocumentsOptions>--openapi-version OpenApi3_1</OpenApiGenerateDocumentsOptions>`, each build-time file is `3.1.2`.
- .NET 10: the document is `3.1.1`.
- .NET 11: `.Produces<FileContentHttpResult>(contentType: "application/pdf")` and `.Produces<Stream>(200, "application/pdf")` both give a schema `type: string, format: binary`. On .NET 10, `.Produces(200, contentType: "application/pdf")` gives a 200 with no content.
- `.WithOpenApi(...)` on .NET 11 still gives ASPDEPR002.
- A handler with an XML comment and `.WithSummary(...)`: the document has the comment.
- `Asp.Versioning.OpenApi` 10.2.3 in a `net11.0` project: NU1608 ("requires Microsoft.OpenApi (>= 2.7.5 && < 3.0.0) but version Microsoft.OpenApi 3.11.0 was resolved").
- The interim form of `versioning.md` on `net11.0` uses `Asp.Versioning.Http` 10.2.3, `Asp.Versioning.Mvc.ApiExplorer` 10.2.1, and one `AddOpenApi` per version. It gives AV0029 (also in the generated XML comment file) and AV0030 as errors with `-warnaserror`. With both in `NoWarn`: two build-time files with substituted paths. Without the operation transformer, v1 has no `deprecated: true`. With it, v1 has it. The v1 response headers and the 404 for `/api/v3/...` and for a path without a version are the same as with `Asp.Versioning.OpenApi` on `net10.0`.
- The .NET 10 setup of `versioning.md` with `Asp.Versioning.OpenApi` 10.2.3 gives two files and v1 `deprecated: true`. A v1 response has the headers `api-deprecated-versions`, `Deprecation: @1798675200`, `Sunset: Wed, 30 Jun 2027 00:00:00 GMT` (a `DateTimeOffset` with offset zero), and two `Link` headers.
- Swashbuckle.AspNetCore 11.0.1 with an `ISchemaFilter` on `IOpenApiSchema` builds on `net11.0` and `net10.0`. Next to `Microsoft.AspNetCore.OpenApi` 10.0.16 on `net10.0`: NU1107 (Microsoft.OpenApi 2.x and 3.x).
- oasdiff 1.43.0 reads the 3.2 document. It reports no breaking change between the 3.1.1 document of .NET 10 and the 3.2.0 document of .NET 11 of the same API. A removed required property gives `response-required-property-removed` as `error` and exit code 1 with `--fail-on ERR`.
- Not tested again: the schema of numbers with the web defaults of the JSON options on .NET 11, and `OpenApiGenerationEnvironment`.

## Credits

- github.com/dotnet/skills, skill `dotnet-webapi` (MIT, .NET team): built-in OpenAPI for new projects, `TypedResults` for metadata, enums as strings. Paraphrased. https://github.com/dotnet/skills
- github.com/dotnet/aspnet-api-versioning examples `MinimalOpenApiExample` and `OpenApiExample` (MIT): the setup chain with `AddApiExplorer().AddOpenApi()` and `WithDocumentPerVersion()`. Paraphrased.
- Microsoft REST API guidelines (code MIT, text CC BY 4.0): the list of breaking changes, ideas only.
