# Blazor on ASP.NET Core 10

Read this file when the project targets `net10.0`. Read it also for `net9.0` and `net8.0`, with the limits of the version gate in `SKILL.md`. The rules of `SKILL.md` apply, except the rules in this file.

## Contents

- Status and advice
- Rules that are different
- Nested validation on net10.0
- What the move to .NET 11 changes

## Status and advice

- .NET 10 is an LTS release. The current version is runtime 10.0.16 with SDK 10.0.405, a security release of 2026-12-08. The app must run on 10.0.16 or later. It fixes CVE-2026-133297: a race condition in the render buffer of Blazor Server can show the data of one circuit to another user.
- `Microsoft.AspNetCore.Components.QuickGrid` follows the runtime: 10.0.16 on `net10.0`.
- Support for .NET 10 ends on 2028-11-14, the same day as .NET 11.
- .NET 8 and .NET 9 are out of support since 2026-11-10. They get no security fixes.
- Tell the human in the report that .NET 11 is the current version, and advise the move. The steps are in `dev-stack:dotnet-11`. Do the move only when the task asks for it (stack rule 1).

## Rules that are different

| Area | On `net10.0` | On `net11.0` (`SKILL.md`) |
|------|---------------|---------------------------|
| Antiforgery in the template | `app.UseAntiforgery()` after `UseHttpsRedirection()`. `EditForm` writes a token field. Keep the line. | No `UseAntiforgery()`. The CSRF middleware rejects a cross-site POST (400). |
| Static SSR validation (rule 12) | Server only. | `DataAnnotationsValidator` sends the rules to the browser. |
| Async validation | Own code in the submit handler. | `EditContext.RegisterAsyncFieldValidator`, `IsValidationPending`, `IsValidationFaulted` |
| `[ValidatableType]` (rule 10) | Section "Nested validation on net10.0". | Stable, with `using Microsoft.Extensions.Validation;` |
| QuickGrid sort and paging (rule 18) | Buttons. They work only in an interactive render mode. | Links with the query string, also in static SSR. `OnRowClick`. |
| `Virtualize` (rule 18) | One item height (`ItemSize`), `OverscanCount` 3. | Different heights, `OverscanCount` 15, `ScrollToItemAsync` |
| Circuit pause | `Blazor.pauseCircuit()` in JavaScript. | Also `Circuit.RequestCircuitPauseAsync` and the AutoPause package. |
| Static SSR state | Cookies or the query string. | Also `[SupplyParameterFromTempData]` and `[SupplyParameterFromSession]`. |
| JS interop without `try`/`catch` (rule 17) | No BL0016. Add the `try`/`catch` for `JSDisconnectedException` yourself. | BL0016 |

The pipeline of rule 19 on `net10.0` has `app.UseAntiforgery();` after `app.UseHttpsRedirection();`. The rest is the same.

## Nested validation on net10.0

In a Web SDK project on `net10.0`, the SDK adds `global using Microsoft.Extensions.Validation.Embedded;` and an embedded `ValidatableTypeAttribute`. Write `[ValidatableType]` without `using Microsoft.Extensions.Validation;`. With that using, the build fails with CS0104 (ambiguous reference). Without it, the model builds with 0 warnings and needs no ASP0029 suppression (build on SDK 10.0.405).

```csharp
using System.ComponentModel.DataAnnotations;

[ValidatableType] // the embedded attribute of the SDK on net10.0
public sealed class OrderForm
{
    [Required, StringLength(100)] public string Customer { get; set; } = "";
    [Required] public AddressForm ShippingAddress { get; set; } = new();
    [Required, MinLength(1)] public List<OrderLineForm> Lines { get; set; } = [];
}
```

## What the move to .NET 11 changes

- Keep `app.UseAntiforgery()` in the upgrade commit (BLZ-05). The removal is a separate change.
- Add `using Microsoft.Extensions.Validation;` where a file uses `[ValidatableType]`, and remove each ASP0029 suppression.
- QuickGrid links put the page and the sort into the query string. Check a page that also uses the query string for its own values.
- Give `Virtualize` items whole-pixel heights (aspnetcore#70553).
- The removed APIs: `Router.PreferExactMatches`, `AddDataAnnotationsValidation(EditContext)`, `SignOutSessionStateManager`, and others ([Removed Blazor APIs in .NET 11](https://learn.microsoft.com/aspnet/core/breaking-changes/11/blazor-obsolete-apis-removed)).
