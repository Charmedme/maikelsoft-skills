# .NET 11 decisions

The team decisions that a move to .NET 11 needs. `dev-stack:csharp` uses NET-02 for new code on `net11.0` too. The order is the order in which a project meets them. The recommendation is the catalog default. Ask the human before you apply it (stack rule 4).

## Contents

- NET-01. Move to .NET 11
- NET-02. Runtime async in own assemblies
- NET-03. Target frameworks of a library package

## NET-01. Move to .NET 11

- Question: Do we move this project from `net10.0` (LTS), `net9.0`, or `net8.0` to `net11.0` (STS) now?
- Ask when: an agent works in a project on an older target and the task is not the move. The agent advises the move in the report and asks this question. It does not move the project on its own.
- Answered when: the human asks for the move to .NET 11. The answer is "move". Do not ask it again.
- Options: Move to `net11.0`, the current version. It has C# 15 (`union`, `closed`), runtime async, EF Core 11, and ASP.NET Core 11, and the dev-stack skills write new code for it. Stay on `net10.0`: LTS, no move work now, support until 2028-11-14. Stay on `net8.0` or `net9.0`: out of support since 2026-11-10, no security fixes.
- Recommended: Move to `net11.0`. New code in the dev-stack skills is .NET 11 code, and a later move costs more. Support ends on the same day (2028-11-14), so the reason is the current version and its features, not the support time. A project on `net8.0` or `net9.0` must move: it gets no security fixes.
- Choose another option when: a blocker of the table in "First" applies (stay on `net10.0`), for example a versioned API with `Asp.Versioning.OpenApi` 10.2.3. Also when a release date leaves no time for the move and its tests (stay on `net10.0` and plan the move).
- Depends on: none.
- Revisit when: `Asp.Versioning.OpenApi` supports `Microsoft.OpenApi` 3.x, or .NET 12 ships.
- Check: judge.
- Detect: N11-DET-NET-01.

## NET-02. Runtime async in own assemblies

- Question: Do we turn on runtime async for the assemblies of the project?
- Ask when: the project targets `net11.0`, and a task asks for faster async code or shorter stack traces.
- Options: Off (the default): the .NET libraries and ASP.NET Core use runtime async, the own code uses the compiler state machine. On: `<Features>runtime-async=on</Features>` in the project or in `Directory.Build.props`.
- Recommended: Off. Turn it on in one project when a measurement shows a gain, and the tests pass. The C# rules of async code do not change. Builds on SDK 11.0.100 and 11.0.101 showed that the feature works without `EnablePreviewFeatures`.
- Choose another option when: a profile shows async overhead in a hot path, or the team needs shorter stack traces in the logs.
- Depends on: NET-01.
- Revisit when: a later SDK turns it on by default.
- Check: judge.
- Detect: N11-DET-NET-02.

## NET-03. Target frameworks of a library package

- Question: Does a library package that other apps use target `net11.0` only, or `net10.0;net11.0`?
- Ask when: a NuGet package of the team moves to .NET 11.
- Options: `net11.0` only: C# 15 in the code, but apps on .NET 10 cannot use the package. `net10.0;net11.0`: apps on both versions can use it, but the code stays on C# 14 features.
- Recommended: `net10.0;net11.0` while one app that uses the package stays on .NET 10. Keep the `Microsoft.Extensions.*` references, because two targets give no NU1510.
- Choose another option when: each app that uses the package targets `net11.0`.
- Depends on: NET-01.
- Revisit when: the last app on .NET 10 moves.
- Check: judge.
- Detect: N11-DET-NET-03.
