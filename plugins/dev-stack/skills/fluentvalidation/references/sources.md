# Sources: fluentvalidation

The author checked all facts on 2026-10-19, unless a line says otherwise. The author checked the versions and the cascade facts again on 2026-10-25, and the versions and the async fact of `FluentValidation.AspNetCore` on 2026-10-27. The author checked the versions, the .NET 11 build, and the call-site facts again on 2026-12-11. Look them up again when `metadata.verified` in `SKILL.md` is older than 6 months.

## Contents

- Versions
- Documentation
- Checked by compile and run
- Checked on 2026-12-11
- Credits

## Versions

| Item | Version on 2026-12-11 | Source |
|------|-----------------------|--------|
| FluentValidation | 12.2.0 (2026-10-10, still the newest on 2026-12-11), one `net8.0` build, Apache-2.0. No `net11.0` build: a `net11.0` app uses the `net8.0` build | https://www.nuget.org/packages/FluentValidation |
| FluentValidation.DependencyInjectionExtensions | 12.2.0 | https://www.nuget.org/packages/FluentValidation.DependencyInjectionExtensions |
| FluentValidation.AspNetCore | 11.3.1, deprecated on NuGet (reason "Legacy") | https://www.nuget.org/packages/FluentValidation.AspNetCore |
| SharpGrip.FluentValidation.AutoValidation.Endpoints | 2.0.0, MIT (not used, decision API-08) | https://www.nuget.org/packages/SharpGrip.FluentValidation.AutoValidation.Endpoints |
| Microsoft.Extensions.Validation (built-in `AddValidation`) | 11.0.1 (newest), part of ASP.NET Core 11. 10.0.16 for .NET 10 | https://www.nuget.org/packages/Microsoft.Extensions.Validation |
| .NET | 11.0.1 (SDK 11.0.101) and 10.0.16 (SDK 10.0.405), security releases of 2026-12-08 | https://builds.dotnet.microsoft.com/dotnet/release-metadata/11.0/releases.json |

## Documentation

- 12.0 upgrade guide: https://docs.fluentvalidation.net/en/latest/upgrading-to-12.html
- Cascade mode: https://docs.fluentvalidation.net/en/latest/cascade.html
- Dependency injection (scan, lifetime, `includeInternalTypes`): https://docs.fluentvalidation.net/en/latest/di.html
- ASP.NET Core (the deprecated auto-validation and the manual call). The page says that auto-validation cannot run an async rule and throws at run time: https://docs.fluentvalidation.net/en/latest/aspnet.html
- Async validation: https://docs.fluentvalidation.net/en/latest/async.html
- Test extensions: https://docs.fluentvalidation.net/en/latest/testing.html
- Source repository: https://github.com/FluentValidation/FluentValidation
- Minimal API filters and `ThrowOnBadRequest`: https://learn.microsoft.com/aspnet/core/fundamentals/minimal-apis/min-api-filters

## Checked by compile and run

The author compiled and ran these on 2026-10-19 with SDK 10.0.402 and FluentValidation 12.2.0, in lab projects and in the `orders-api` eval fixture:

- `using FluentValidation.DependencyInjectionExtensions;` gives CS0234. `AddValidatorsFromAssemblyContaining<T>()` is in the namespace `FluentValidation`.
- The scan does not register an `internal` validator.
- `Validate` on a validator with `MustAsync` throws `AsyncValidatorInvokedSynchronouslyException`. `ValidateAsync(null)` throws `InvalidOperationException` ("Cannot pass a null model").
- `ToDictionary()` holds the messages only. The default codes are `NotEmptyValidator` and so on.
- `WithErrorCode` sets the code of the validator just before it: `.NotEmpty().MaximumLength(5).WithErrorCode("x")` with an empty value gives `NotEmptyValidator`.
- With `RuleLevelCascadeMode = CascadeMode.Stop`, an empty SKU gives one error (`.Only()` passed).
- `SetValidator` on a null child and `RuleForEach` on a null collection give no error.
- `CascadeMode = CascadeMode.StopOnFirstFailure` (CS0118, CS0117), `InjectValidator` (CS1061), `Transform` (CS0103), and `ShouldHaveAnyValidationError` (CS1061) do not compile with 12.2.0.
- With `AddValidation()` and DataAnnotations on the request, the built-in filter answered the 400 before the FluentValidation filter: no codes in the response.
- A minimal API with an endpoint filter and a JSON `null` body: in Production the filter ran with a null argument. In Development `BadHttpRequestException` came first (message "Implicit body inferred ..."). Then `UseExceptionHandler` returned 500. A nullable body parameter reached the filter as null in both environments.
- `ClassLevelCascadeMode = CascadeMode.Stop`: an invalid email and an empty name gave only the email error (2026-10-25). Source: `AbstractValidator.cs` breaks the rule loop when a rule adds a failure, https://github.com/FluentValidation/FluentValidation/blob/main/src/FluentValidation/AbstractValidator.cs
- `RuleForEach(...).SetValidator(...)` with a null item gave no error. `.NotNull()` before it gave `Lines[0]` `NotNullValidator` (2026-10-25).
- `RuleForEach` with `RuleLevelCascadeMode = CascadeMode.Stop` stopped at the first bad item: `[null, {Sku: ""}]` gave only the `Lines[0]` error. Without `Stop`, both items had an error (2026-10-25). Source: `CollectionPropertyRule.cs` jumps out of the item loop, https://github.com/FluentValidation/FluentValidation/blob/main/src/FluentValidation/Internal/CollectionPropertyRule.cs
- `FluentValidation.AspNetCore` 11.3.1 restores and runs next to FluentValidation 12.2.0, and gives no build warning. Only `dotnet list package --deprecated` shows it.

## Checked on 2026-12-11

With SDK 11.0.101 (runtime 11.0.1) and SDK 10.0.405 (runtime 10.0.16), FluentValidation 12.2.0, `AnalysisLevel` latest-recommended, warnings as errors:

- Compiled: each C# block of `call-sites.md` and `validators.md`. The tests of `testing.md` passed with MSTest 4.5.3 on both targets.
- Run, Production, both targets: a JSON `null` body reached the filter, and the null check gave 400 `request.body_missing`. An unknown SKU (async rule) gave 400 with `errorCodes`.
- Run, Development: the same `null` body gave `BadHttpRequestException` before the filter. .NET 10: a 500 from `UseExceptionHandler`. .NET 11: a 400 ProblemDetails "Bad Request" without `code`.
- Run, both targets: a type with DataAnnotations, a validator, and `AddValidation()` got the 400 of the built-in filter. The validator did not run.
- Run, both targets: a controller with `[ApiController]` and a `null` body answered 400 from model validation before the action.
- nuget.org: FluentValidation 12.2.0 is still the newest. ASP.NET Core 11 has async rules and localized messages in `AddValidation` (`dev-stack:aspnetcore`), so decision API-08 was reviewed.

## Credits

- FluentValidation documentation (Apache-2.0): the upgrade guide, cascade mode, async rules, and the test extensions. Paraphrased.
- github.com/dotnet/skills, skill `dotnet-webapi` (MIT, .NET team): ProblemDetails and `TypedResults.ValidationProblem` in minimal APIs. Paraphrased.
