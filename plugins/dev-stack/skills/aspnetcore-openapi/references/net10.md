# ASP.NET Core 10 (Microsoft.OpenApi 2.x)

Read this file when the project targets `net10.0`. Microsoft supports .NET 10 (LTS) until November 2028. Each rule of `SKILL.md` applies, except the rows of this file. Tested on 2026-12-11 with SDK 10.0.405, Microsoft.AspNetCore.OpenApi 10.0.16, Microsoft.Extensions.ApiDescription.Server 10.0.16, Scalar.AspNetCore 3.5.0, and Asp.Versioning 10.2.3.

## Contents

- Packages
- Rules that are different on .NET 10
- Move to .NET 11

## Packages

| Package | Version for `net10.0` |
|---------|------------------------|
| `Microsoft.AspNetCore.OpenApi` | 10.0.16. It depends on `Microsoft.OpenApi` `[2.13.0, 3.0.0)` |
| `Microsoft.Extensions.ApiDescription.Server` | 10.0.16 |
| `Scalar.AspNetCore` | 3.5.0 (also for .NET 10) |
| `Asp.Versioning.Http` and `Asp.Versioning.OpenApi` | 10.2.3. `Asp.Versioning.OpenApi` depends on `Microsoft.OpenApi` `[2.7.5, 3.0.0)` |
| `Swashbuckle.AspNetCore` | 10.3.1 when the app also uses `Microsoft.AspNetCore.OpenApi` 10 or `Asp.Versioning.OpenApi`. Swashbuckle 11 needs Microsoft.OpenApi 3.x, and restore then fails with NU1107 (tested) |

## Rules that are different on .NET 10

| Rule | On `net10.0` |
|------|---------------|
| 1 | The document is OpenAPI 3.1 (`"openapi": "3.1.1"`). `OpenApiSpecVersion.OpenApi3_2` does not exist in Microsoft.OpenApi 2.x. |
| 3 | The API explorer keeps one response type for each status code: only the last `Produces` call for a status code stays. |
| 4 | Use `.Produces<Stream>(200, "application/pdf")`. `.Produces(200, contentType: "application/pdf")` without a type, `TypedResults.File`, and `FileContentHttpResult` in a union give no file content (tested). `typeof(FileContentHttpResult)` gives the schema of the result class. |
| 9 | Transformers use the Microsoft.OpenApi 2.x types. `Content` is a dictionary of `OpenApiMediaType`, and `OpenApiXml` has `Attribute` and `Wrapped`. The transformers of `document.md` compile on 2.x and 3.x without a change (tested). |
| 10 | `[Obsolete]` does not set `deprecated`. Use `.AddOpenApiOperationTransformer(...)` to set `operation.Deprecated = true`. |
| 12 | The build-time run is always `Production`. `OpenApiGenerationEnvironment` does not exist. |
| 14 | Use `Asp.Versioning.OpenApi` with `WithDocumentPerVersion()` (the setup in `versioning.md`). It marks the operations of a deprecated version `deprecated: true`. |

## Move to .NET 11

1. Read `dev-stack:dotnet-11` for the target framework, the SDK, and the other packages.
2. Set `Microsoft.AspNetCore.OpenApi` and `Microsoft.Extensions.ApiDescription.Server` to 11.0.1.
3. Set `Swashbuckle.AspNetCore` to 11.0.1 when the project uses it. Swashbuckle 11 writes OpenAPI 3.0 by default: set `OpenApiVersion` in `UseSwagger` for 3.1 or 3.2.
4. Build. Fix each transformer error with the 3.x table of `document.md`.
5. Decide the document version for each consumer. The default is 3.2. For 3.1, use the option and the build-time flag of rule 1.
6. To compare the new build-time document with the old one, run `oasdiff breaking`. In a test, oasdiff 1.43.0 found no breaking change between the 3.1 and 3.2 document of one API. A client generator can still fail on 3.2.

Done when `dotnet build -warnaserror` succeeds, the build-time document has the agreed version, and oasdiff shows no `ERR` finding.

Stop when the project uses `Asp.Versioning.OpenApi`: rule 14 of `SKILL.md` needs a decision of the human first.
