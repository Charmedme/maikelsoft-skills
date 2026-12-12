# Orders API

A small order service. Customers place orders with order lines. An order can be cancelled within a time window.

## Build and test

```bash
dotnet tool restore
dotnet build -warnaserror
dotnet test
```

The integration tests start PostgreSQL 18.7 in Docker with Testcontainers. Docker must run.

## Migrations

```bash
dotnet ef migrations add <Name> --project src/Orders.Api --output-dir Data/Migrations
```

## Package feeds

The packages come from nuget.org and from the contoso feed of the platform team (Azure Artifacts). The file `nuget.config` maps each package to one feed. Packages with a name that starts with `Contoso.` come from the contoso feed. All other packages come from nuget.org.

To restore on your computer, add a personal access token with the scope "Packaging (read)":

```bash
dotnet nuget update source contoso --username me --password <token> --store-password-in-clear-text --configfile ~/.nuget/NuGet/NuGet.Config
```

The SDK version in `global.json` is the same as in CI. Install this version.

Team decisions are in `docs/dev-team/decisions.md`.
