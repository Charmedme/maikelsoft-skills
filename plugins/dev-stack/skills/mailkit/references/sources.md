# Sources

Checked on 2026-10-19 and 2026-10-25, and again on 2026-12-11 (MailKit 5, versions, advisories, NuGet audit). The facts of this skill come from these primary sources. Look them up again when `metadata.verified` in `SKILL.md` is older than 6 months.

## Contents

- Versions
- MailKit and MimeKit
- Microsoft
- Mailpit
- Checked by compile and run
- Credits

## Versions

| Item | Version on 2026-12-11 | Source |
|------|-----------------------|--------|
| MailKit | 5.1.0 (2026-12-09), MIT. Builds for `net8.0`, `net10.0`, `netstandard2.0`, `netstandard2.1`, `net462`, `net47`, `net48`. Depends on `MimeKit.Core` 5.1.0 and `System.Formats.Asn1` 10.0.0, not on BouncyCastle or Pkcs | [nuget.org MailKit](https://www.nuget.org/packages/MailKit), [MailKit ReleaseNotes.md](https://github.com/jstedfast/MailKit/blob/master/ReleaseNotes.md) |
| MailKit 5.0.0 | 2026-11-10. Breaking changes: `SendAsync` returns `SendResult`, `IAsyncDisposable` clients, `SmtpSendRequest` instead of the `SmtpClient` hooks, capability sets, `MailKitLite` retired | [MailKit PortingGuide.md](https://github.com/jstedfast/MailKit/blob/master/PortingGuide.md) |
| MailKit 5.1.0 changes | After STARTTLS, SMTP needs a good `EHLO` before the connect completes. MimeKit 5.1 rejects a bare address without a domain | [MailKit ReleaseNotes.md](https://github.com/jstedfast/MailKit/blob/master/ReleaseNotes.md) |
| MimeKit | 5.1.0 (2026-12-08), MIT. A meta-package: `MimeKit.Core` (no Pkcs, no BouncyCastle for `net8.0` and `net10.0`) and `MimeKit.Cryptography` (Pkcs 10.0.13, BouncyCastle 2.7.0) | [nuget.org MimeKit](https://www.nuget.org/packages/MimeKit), [MimeKit ReleaseNotes.md](https://github.com/jstedfast/MimeKit/blob/master/ReleaseNotes.md), [MimeKit PortingGuide.md](https://github.com/jstedfast/MimeKit/blob/master/PortingGuide.md) |
| Supported versions | MailKit and MimeKit: only 5.x. No backport to 4.x | [MailKit SECURITY.md](https://github.com/jstedfast/MailKit/blob/master/SECURITY.md), [MimeKit SECURITY.md](https://github.com/jstedfast/MimeKit/blob/master/SECURITY.md) |
| MailKit and MimeKit 4.x | 4.18.2 is the last 4.x release. MimeKit 4.18.2 depends on Pkcs 10.0.13. Versions 4.15.0 to 4.18.1 depend on Pkcs 10.0.0 for `net10.0` and 8.0.1 for `net8.0`. Both have the two Pkcs advisories | [nuget.org MimeKit versions](https://www.nuget.org/packages/MimeKit#versions-body-tab) |
| System.Security.Cryptography.Pkcs | 10.0.16 (2026-12-08) and 11.0.1 are the newest stable. A pin for MimeKit 4.18.1 and lower is 10.0.13 or later | [nuget.org](https://www.nuget.org/packages/System.Security.Cryptography.Pkcs) |
| Pkcs advisories | GHSA-2fmv-rv2c-59x7 (moderate), GHSA-846f-f764-76mx (high): Pkcs 10.0.0 to 10.0.12, 9.0.0 to 9.0.20, 8.0.0 and 8.0.1. Fixed in 10.0.13, 9.0.21, 8.0.2 and 11.0.0-rc.2. No newer advisory on 2026-12-11 | [GHSA-2fmv-rv2c-59x7](https://github.com/advisories/GHSA-2fmv-rv2c-59x7), [GHSA-846f-f764-76mx](https://github.com/advisories/GHSA-846f-f764-76mx) |
| CVE-2026-41319 | MailKit below 4.16.0, moderate (NU1902), published 2026-04-17. STARTTLS response injection: a man in the middle can force a weaker SASL mechanism. Applies to `StartTls` and `StartTlsWhenAvailable`. Fixed in 4.16.0 (2026-04-15, "reset internal buffers after upgrading to SSL/TLS"). No advisory on MailKit 5.x or `MimeKit.Core` on 2026-12-11 | [GHSA-9j88-vvj5-vhgr](https://github.com/advisories/GHSA-9j88-vvj5-vhgr) |
| CVE-2026-30227 | MimeKit 4.15.0 and older, moderate (NU1902). CR LF in a quoted local-part injects SMTP commands. Fixed in 4.15.1 (MailKit 4.15.1 depends on it) | [GHSA-g7hc-96xr-gvvx](https://github.com/advisories/GHSA-g7hc-96xr-gvvx) |
| Mailpit | v1.35.0 (2026-12-11), MIT. v1.34.0 fixed an SMTP crash (GHSA-v887-64wg-qqc9) and removed deprecated flags. v1.34.1 changed the API description to OpenAPI 3.1, not the API v1 paths | [Mailpit CHANGELOG](https://github.com/axllent/mailpit/blob/develop/CHANGELOG.md), [Docker Hub axllent/mailpit](https://hub.docker.com/r/axllent/mailpit) |
| Testcontainers.Mailpit | 4.17.0 (2026-11-16), builds for `net8.0`, `net9.0`, `net10.0`, `netstandard2.0`, `netstandard2.1` | [nuget.org](https://www.nuget.org/packages/Testcontainers.Mailpit), [release 4.17.0](https://github.com/testcontainers/testcontainers-dotnet/releases/tag/4.17.0) |
| Microsoft.Identity.Client | 4.93.0 (compiled against on 2026-12-11) | [nuget.org](https://www.nuget.org/packages/Microsoft.Identity.Client) |
| Template engines | Scriban 7.5.3 (BSD-2-Clause), Fluid.Core (MIT), Razor.Templating.Core 3.1.0 (MIT), smtp4dev (BSD-3-Clause) | nuget.org package metadata |

## MailKit and MimeKit

- [MailKit FAQ](https://github.com/jstedfast/MailKit/blob/master/FAQ.md): ports and `SecureSocketOptions`, the certificate warning, `SslHandshakeException`, connection reuse.
- [MailKit documentation: SmtpClient](https://mimekit.net/docs/html/T_MailKit_Net_Smtp_SmtpClient.htm): `Timeout`, `ConnectAsync`, `DisconnectAsync`, thread safety.
- [MailKit SecureSocketOptions](https://mimekit.net/docs/html/T_MailKit_Security_SecureSocketOptions.htm): `Auto` and `StartTlsWhenAvailable` fall back to plain text.
- [ExchangeOAuth2.md](https://github.com/jstedfast/MailKit/blob/master/ExchangeOAuth2.md) and [GMailOAuth2.md](https://github.com/jstedfast/MailKit/blob/master/GMailOAuth2.md): the OAuth2 flows with `SaslMechanismOAuth2`.

## Microsoft

- [SmtpClient (System.Net.Mail)](https://learn.microsoft.com/dotnet/api/system.net.mail.smtpclient) and [DE0005](https://github.com/dotnet/platform-compat/blob/master/docs/DE0005.md): not recommended for new code.
- [Authenticate an IMAP, POP or SMTP connection using OAuth](https://learn.microsoft.com/exchange/client-developer/legacy-protocols/how-to-authenticate-an-imap-pop-smtp-application-by-using-oauth): `SMTP.SendAsApp`, `New-ServicePrincipal`, `Add-MailboxPermission`, the scope `https://outlook.office365.com/.default`.
- [SMTP onboarding to App RBAC](https://learn.microsoft.com/exchange/client-developer/legacy-protocols/smtp-app-rbac-onboarding): the management role instead of mailbox permissions.
- [Enable or disable SMTP AUTH in Exchange Online](https://learn.microsoft.com/exchange/clients-and-mobile-in-exchange-online/authenticated-client-smtp-submission)
- [Deprecation of basic authentication in Exchange Online](https://learn.microsoft.com/exchange/clients-and-mobile-in-exchange-online/deprecation-of-basic-authentication-exchange-online): Microsoft retires SMTP AUTH basic authentication. The page links to the updated timeline.
- [Updated Exchange Online SMTP AUTH basic authentication deprecation timeline](https://techcommunity.microsoft.com/blog/exchange/updated-exchange-online-smtp-auth-basic-authentication-deprecation-timeline/4489835) and Message Center MC786329, updated 2026-01-27. At the end of December 2026, basic authentication is off by default in existing tenants. In the second half of 2027, Microsoft announces the final removal date. The author checked this on 2026-10-27 (check it again before the end of December 2026). A mirror of MC786329: https://mc.merill.net/message/MC786329
- [Render Razor components outside of ASP.NET Core](https://learn.microsoft.com/aspnet/core/blazor/components/render-components-outside-of-aspnetcore): `HtmlRenderer`.
- [NuGet audit](https://learn.microsoft.com/nuget/concepts/auditing-packages) (2026-10-25): `NuGetAuditLevel` default `low`, `NuGetAuditMode` default `all` for `net10.0`, NU1902 is moderate and NU1903 high, `NuGetAuditSuppress` is "a last resort". And [Central package management, transitive pinning](https://learn.microsoft.com/nuget/consume-packages/central-package-management#transitive-pinning).

## Mailpit

- [Mailpit API v1](https://mailpit.axllent.org/docs/api-v1/): `/api/v1/search`, `/api/v1/message/{ID}`.
- [Testcontainers for .NET, Mailpit module](https://dotnet.testcontainers.org/modules/mailpit/): `MailpitBuilder(string image)`, `SmtpPort`, `GetWebAddress()`, `WithSmtpAuthCredentials`.

## Checked by compile and run

On 2026-12-11, with SDK 11.0.101 (`net11.0`) and SDK 10.0.405 (`net10.0`), MailKit 5.1.0, Testcontainers.Mailpit 4.17.0, Mailpit v1.35.0, MSTest.Sdk 4.5.3 and Microsoft.Identity.Client 4.93.0:

- `dotnet build -warnaserror` gives 0 warnings. `dotnet package list --vulnerable --include-transitive` shows no vulnerable package. The graph has `MimeKit.Core` 5.1.0 and no Pkcs. With the `MimeKit` 5.1.0 meta-package too, Pkcs resolves to 10.0.13 and the build has 0 warnings.
- The batch send of rules 9 and 10 with `await using` and the `SendResult` cast to `SmtpSendResult` (`StatusCode` `Ok`, one accepted recipient) against Mailpit with `WithSmtpAuthCredentials`. The Mailpit API v1 search and message calls of `testing.md` return the mail with the encoded HTML.
- `StartTls` against Mailpit without TLS throws `NotSupportedException`. A wrong password throws `AuthenticationException`.
- `MailboxAddress.TryParse` returns `false` for an address list and for `ann` (no domain).
- The `SmtpOptions` validation of rule 5 refuses `None` for a remote host.
- The OAuth2 code of `microsoft365.md` with `await using`: compiled, not run against a tenant.
- Not run again on MailKit 5: the full outbox sender with EF Core and the Razor template. Their MailKit calls are the same as in the sample.

These facts were compiled or run with .NET SDK 10.0.402 on 2026-10-19 (MailKit 4):

- MailKit 4.18.2 without a Pkcs pin (2026-10-24, again 2026-10-25): `dotnet build -warnaserror` gives 0 warnings. Pkcs resolves to 10.0.13.

- NuGet audit with MailKit and MimeKit 4.15.0 (2026-10-25): `NuGetAuditSuppress` for GHSA-9j88-vvj5-vhgr and GHSA-g7hc-96xr-gvvx removes both from `dotnet build -warnaserror`. `NuGetAuditLevel` `high` and `NoWarn` NU1902 also hide both. `dotnet package list --vulnerable --include-transitive` shows both in each case. After the upgrade to 4.18.2, a remaining `NuGetAuditSuppress` gives no warning.
- MailKit 4.18.1 without a Pkcs pin: `dotnet build -warnaserror` fails with NU1902 and NU1903. With Pkcs 10.0.13 in `Directory.Packages.props` and transitive pinning: 0 warnings.
- `SecureSocketOptions.Auto` against a relay without STARTTLS: `AUTH` and `MAIL FROM` in plain text. `StartTls`: no `AUTH`, the connect throws.
- One rejected recipient (`550`): `SmtpCommandException` with `RecipientNotAccepted`, and no `DATA`.
- `SmtpClient.Timeout` default 120000 ms. `CheckCertificateRevocation` default `true`.
- `MimeMessage.Subject` removes CR and LF. `MailboxAddress.TryParse` returns `false` for an address list and for an address with CR LF.
- `EmailAddressAttribute` on .NET 10 returns `false` for an address with CR or LF.
- The outbox sender, the Razor template, and the Mailpit test of `outbox-sender.md`, `templates.md` and `testing.md`: build with `-warnaserror` and tests green against Mailpit v1.31.6. The relay outage, the TLS refusal, the HTML encoding and the CR LF refusal pass the eval probe `mailkit-outbox`.
- The OAuth2 code in `microsoft365.md`: compiled, not run against a tenant.

## Credits

- MailKit `FAQ.md`, `ExchangeOAuth2.md`, `GMailOAuth2.md` (jstedfast/MailKit, MIT): the port and mode table, the certificate warning, and the OAuth2 flow, paraphrased.
- Aaronontheweb/dotnet-skills `aspire-mailpit-integration` (MIT): the idea of a Mailpit API client in tests, paraphrased.
- dotnet/platform-compat DE0005 (MIT): the reason for rule 1.
