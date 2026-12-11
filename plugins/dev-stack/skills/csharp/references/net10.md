# .NET 10 and C# 14

Read this file when the project targets `net10.0`. Read it also for `net9.0` and `net8.0`, together with the version table in `SKILL.md`. The rules of `SKILL.md` apply, except the rules in this file.

## Contents

- Status and advice
- Rules that are different
- Result types on net10.0
- Project files on net10.0

## Status and advice

- .NET 10 is an LTS release. The current version is runtime 10.0.16 with SDK 10.0.405 (and SDK 10.0.116 for the 1xx feature band), a security release of 2026-12-08. The runtime in CI and in the container image must be 10.0.16 or later. SDK 10.0.405 and 10.0.116 also fix CVE-2026-136567, a bypass of NuGet package source mapping: update the SDK on each build agent too.
- Support for .NET 10 ends on 2028-11-14. Support for .NET 11 ends on the same day.
- .NET 8 and .NET 9 are out of support since 2026-11-10. They get no security fixes.
- Tell the human in the report that .NET 11 is the current version, and advise the move. The steps are in `dev-stack:dotnet-11`. Do the move only when the task asks for it (stack rule 1).
- A library that targets `net10.0;net11.0` is `net10.0` code: write for C# 14.

## Rules that are different

| Rule of `SKILL.md` | On `net10.0` |
|------------------|--------------|
| 10 | C# 14 has no `union` and no `closed`. Use an abstract record with a private constructor and nested sealed case records. Add a discard arm that throws (section "Result types on net10.0"). |
| 13 | No extension indexers. Use an extension method. |
| 14 | No `with(...)` in a collection expression. Use the constructor: `new HashSet<string>(codes, StringComparer.OrdinalIgnoreCase)`. |
| 15 | `union` and `closed` are not keywords. Do not give new identifiers these names: the code then moves to C# 15 without a rename. |
| 35 | No `FullJoin` and no `EqualityComparer<T>.Create(keySelector)`. |
| 37 | No runtime async. `<Features>runtime-async=on</Features>` needs .NET 11. |
| SOL-03 | `TargetFramework` is `net10.0`. |
| SOL-05 | `global.json` pins `10.0.405` with `rollForward: latestFeature`. |
| Labeled `break` | Not in C# 14. Move the nested loop into a method and `return`. |

The other rules of `SKILL.md` are the same on `net10.0`. The C# 14 features (`field`, `extension` blocks, null-conditional assignment) compile on `net10.0`.

## Result types on net10.0

For a closed set of outcomes, use an abstract record with a private constructor and nested sealed case records. Only the nested types can derive from it.

```csharp
public abstract record SaveResult
{
    private SaveResult()
    {
    }

    public sealed record Saved(Guid Id) : SaveResult;

    public sealed record Conflict(string Reason) : SaveResult;

    public sealed record NotFound : SaveResult;
}

public static class SaveResultText
{
    public static string Describe(SaveResult result) => result switch
    {
        SaveResult.Saved(var id) => $"saved {id}",
        SaveResult.Conflict(var reason) => $"conflict: {reason}",
        SaveResult.NotFound => "not found",
        _ => throw new ArgumentOutOfRangeException(nameof(result)),
    };
}
```

- The compiler does not know that the set is closed. Add a discard arm that throws, so that a new case fails loudly.
- After the move to `net11.0`, this code still compiles. Change it to a `union` only when a task touches it.

## Project files on net10.0

```json
{
  "sdk": {
    "version": "10.0.405",
    "rollForward": "latestFeature",
    "allowPrerelease": false
  },
  "test": {
    "runner": "Microsoft.Testing.Platform"
  }
}
```

- `Directory.Build.props` is the same as in `project-conventions.md`, with `<TargetFramework>net10.0</TargetFramework>`.
- `Microsoft.Extensions.TimeProvider.Testing` 11.1.0 has a `net10.0` asset. The 10.x line (10.11.1) also works.
- The 9 `Microsoft.Extensions.*` libraries that .NET 11 put in the shared framework are packages on `net10.0`. Keep their `PackageReference` here.
