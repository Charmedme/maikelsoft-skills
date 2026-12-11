# SqlClient 7.1 and 6.1

Read this file when the project uses Microsoft.Data.SqlClient 7.1 or 6.1. Also read it before a move to the current major. The rules of `SKILL.md` and `sqlclient-dapper.md` are for SqlClient 8. This file lists what is different on the old majors. It also gives the steps of the move.

Status on 2026-12-11: SqlClient 8.0.0 came out on 2026-11-26. EF Core 11.0.1 brings 7.1.2, and EF Core 10.0.16 brings 6.1.8. Advise the move to the human. Do the move only when the task asks for it (stack rule 1).

## Contents

- What is different on SqlClient 7.1 and 6.1
- Move to SqlClient 8

## What is different on SqlClient 7.1 and 6.1

| Topic | SqlClient 7.1 and 6.1 | SqlClient 8 |
|-------|-----------------------|-------------|
| Target frameworks | Also .NET 8 and 9, which are out of support since 2026-11-10 | .NET 10 or later, and .NET Framework 4.6.2 |
| Entra ID sign-in | 6.1 has it built in, and pulls `Microsoft.Identity.Client.Broker` (a much larger published app). 7.1 needs `Microsoft.Data.SqlClient.Extensions.Azure` 7.1.x. | `Microsoft.Data.SqlClient.Extensions.Azure` 8.0.0 |
| `MultiSubnetFailover` without the keyword | `false` | `true` for TCP |
| Wait for a pooled connection | Login gets a new full `Connect Timeout` after the wait | The wait counts against `Connect Timeout` |
| Isolation level on a pooled connection | Stays after the dispose, no reset | Stays, unless the switch `EnableTransactionIsolationLevelReset` is on |
| `SqlParameterCollection.RemoveAt` with a bad index | `IndexOutOfRangeException` | `ArgumentOutOfRangeException` |
| Vulnerable dependency | None with 7.1.2 and 6.1.8 (checked 2026-12-11). 7.1.1 and 6.1.7 pulled a vulnerable `System.Security.Cryptography.Pkcs`: pin Pkcs 10.0.13 or later. | `Microsoft.Bcl.Cryptography` 10.0.15: pin 10.0.16 |

SqlClient 6.1 pulls the broker. So without Entra ID, Microsoft advises a direct reference to SqlClient 7.1.x on EF Core 10 (EF Core 10 breaking changes).

## Move to SqlClient 8

Do the move only when the task asks for it (stack rule 1). Ask the human before you change a package (stack rule 5).

1. Make sure that the project targets `net10.0` or later, or .NET Framework 4.6.2.
2. Change `Microsoft.Data.SqlClient` and each package of its family to 8.0.0: `Microsoft.Data.SqlClient.Extensions.Azure` and `Microsoft.Data.SqlClient.AlwaysEncrypted.AzureKeyVaultProvider`. The build gives SQLCLIENT001 when their versions differ.
3. Add `Microsoft.Bcl.Cryptography` 10.0.16.
4. Remove a direct reference to `Azure.Identity`, or change it to 1.21.0 or later. `Azure.Identity.Broker` needs 1.6.0 or later.
5. Remove `Type System Version=SQL Server 2005` from each connection string.
6. For a server that needs Named Pipes or a failover partner, add `np:` or `MultiSubnetFailover=false` to the connection string.
7. Find code that catches `IndexOutOfRangeException` from `SqlParameterCollection.RemoveAt`.
8. Build with `-warnaserror`, and run the integration tests against the real engine. Also run a load test when the pool is often full: `OpenAsync` can time out sooner.

With EF Core, the provider brings SqlClient 7.1.2 (EF Core 11.0.1) or 6.1.8 (EF Core 10.0.16). A direct reference to 8.0.0 worked with both EF versions (build and run on 2026-12-11). No EF Core package depends on SqlClient 8 yet, so the human decides.

Done when the build and the tests pass.
