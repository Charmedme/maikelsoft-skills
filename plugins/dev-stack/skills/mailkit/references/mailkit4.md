# MailKit 4 reference

Read this file when a project stays on MailKit 4.x for now. Also read it when you port a project to MailKit 5. New code uses MailKit 5.1.0 or later (`SKILL.md`, rule 2).

## Contents

- Support status
- Minimum versions
- The Pkcs pin for MimeKit 4.18.1 and lower
- Code shapes that are different in 4.x
- Port a sender from 4.x to 5.x

## Support status

The MailKit and MimeKit security policies list only 5.x as supported. Fixes are not backported to 4.x. The last 4.x release is 4.18.2 (MailKit and MimeKit). Tell the human that a 4.x project gets no more security fixes, and advise the move to 5.1.0. For a sender that uses only SMTP, the port is small (section "Port a sender from 4.x to 5.x").

## Minimum versions

| Package | Minimum | Reason |
|---------|---------|--------|
| MailKit | 4.16.0 | CVE-2026-41319 (GHSA-9j88-vvj5-vhgr), STARTTLS response injection |
| MimeKit | 4.15.1 | CVE-2026-30227 (GHSA-g7hc-96xr-gvvx), SMTP command injection through CR LF in a quoted local part |

Use 4.18.2 when the project cannot move to 5.x yet.

## The Pkcs pin for MimeKit 4.18.1 and lower

MimeKit 4.18.2 depends on `System.Security.Cryptography.Pkcs` 10.0.13, so it needs no pin. MimeKit 4.15.0 to 4.18.1 depend on Pkcs 10.0.0 for `net10.0` and 8.0.1 for `net8.0`. Both versions have the advisories GHSA-2fmv-rv2c-59x7 (moderate) and GHSA-846f-f764-76mx (high). Then `dotnet build -warnaserror` fails with NU1902 and NU1903.

When you cannot upgrade to 4.18.2, add a direct `PackageVersion` for Pkcs 10.0.13 or later with `CentralPackageTransitivePinningEnabled`. This pin has standing approval (stack rule 5). Name it in the report.

```xml
<!-- Only for MimeKit 4.18.1 and lower, which pull a vulnerable Pkcs (GHSA-2fmv-rv2c-59x7, GHSA-846f-f764-76mx). -->
<PackageVersion Include="System.Security.Cryptography.Pkcs" Version="10.0.16" />
```

## Code shapes that are different in 4.x

| Item | MailKit 4.x | MailKit 5.x |
|------|-------------|-------------|
| Dispose the client | `using var client = new SmtpClient();`. The client is not `IAsyncDisposable` | `await using var client = new SmtpClient();` |
| Result of `SendAsync` | `string` (the final response text of the relay) | `SendResult`. Cast to `SmtpSendResult` for `StatusCode` |
| Packages | `MailKit` depends on `MimeKit` (with BouncyCastle and Pkcs) | `MailKit` depends on `MimeKit.Core`. Add `MimeKit.Cryptography` only for S/MIME, PGP, DKIM, or ARC |
| `MailKitLite` | A package without BouncyCastle | Retired. Use `MailKit` |
| Per-recipient hooks and DSN | Subclass `SmtpClient` and override `OnRecipientNotAccepted`, `GetEnvelopeId`, `GetDeliveryStatusNotifications`. `client.DeliveryStatusNotificationType` | A subclass of `SmtpSendRequest`, or its `EnvelopeId` and `DeliveryStatusNotifications` properties |
| Capabilities | `client.Capabilities.HasFlag(SmtpCapabilities.Size)` | `client.Capabilities.Contains(SmtpCapability.Size)` |
| `SmtpResponse` text | `Response` | `ResponseText`. MailKit joins multi-line text with `\r\n` |
| `MaxSize` | `uint` | `long` |
| Address without a domain | `MailboxAddress.TryParse("ann", out _)` returns `true` | Returns `false` from MimeKit 5.1 |

The send loop of `SKILL.md` (rules 9 and 10) also works on 4.x. Change `await using` to `using`, and read the return value of `SendAsync` as a `string`.

## Port a sender from 4.x to 5.x

1. In `Directory.Packages.props` or the `.csproj`, set `MailKit` to 5.1.0. Replace `MailKitLite` with `MailKit`.
2. Remove the direct `MimeKit` reference when the code uses no S/MIME, PGP, DKIM, or ARC. Else set `MimeKit` to 5.1.0 and call `CryptographyModule.Initialize()` at startup.
3. Remove the Pkcs pin when no other package needs it. Run `dotnet package list --include-transitive` to see which package pulls Pkcs.
4. Add `using MailKit;` to each file that calls `Send` or `SendAsync`. These overloads are extension methods in 5.x.
5. Change `string response = await client.SendAsync(...)` to `var result = await client.SendAsync(...)` and read `result.ResponseText`.
6. Move the logic of an `SmtpClient` subclass to an `SmtpSendRequest` subclass. Delete the `SmtpClient` subclass when it only had these hooks.
7. Search for `Split('\n')` on a response text, and for checks of the exact type `ServiceNotAuthenticatedException`. MailKit 5 joins lines with `\r\n` and throws the subclass `SmtpServiceNotAuthenticatedException` for 530.
8. Tell the human when a dashboard or an alert matches the MailKit metric value `error.type` `protocol_error` or `command_error`. MailKit 5 reports more specific values.

Done when `dotnet build -warnaserror` succeeds with 0 warnings, `dotnet package list --vulnerable --include-transitive` shows no vulnerable package, and the Mailpit test of `testing.md` is green.

The full list of breaking changes is in the MailKit `PortingGuide.md` and the MimeKit `PortingGuide.md` (links in `sources.md`).
