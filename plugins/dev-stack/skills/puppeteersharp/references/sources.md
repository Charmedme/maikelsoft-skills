# Sources

Checked on 2026-10-19 and 2026-10-25, and again on 2026-12-11 (PuppeteerSharp 26, .NET 11 images). The facts of this skill come from these primary sources. Look them up again when `metadata.verified` in `SKILL.md` is older than 6 months.

## Contents

- Versions
- Documentation
- Checked by compile and run
- Checked on 2026-10-25
- Checked on 2026-12-11
- Credits

## Versions

| Item | Version on 2026-12-11 | Source |
|------|-----------------------|--------|
| PuppeteerSharp | 26.1.0 (2026-12-10, MIT, `net8.0`, `net10.0`, `netstandard2.0`). 26.0.0 was 2026-12-03, 25.19.0 is the last 25.x | [nuget.org PuppeteerSharp](https://www.nuget.org/packages/PuppeteerSharp), [GitHub releases](https://github.com/hardkoded/puppeteer-sharp/releases) |
| Breaking changes of 26.0.0 | Click scrolls and checks covered elements, tab and prerender targets are exposed, single-character keys are upper case while Shift is held, `InstallExtensionAsync` returns an `Extension`. None of them touches `SetContentAsync` or `PdfDataAsync` | [release v26.0.0](https://github.com/hardkoded/puppeteer-sharp/releases/tag/v26.0.0) |
| Chrome build of PuppeteerSharp | 159.0.8154.59 for 26.1.0, 158.0.8127.91 for 26.0.0, 158.0.8127.88 for 25.19.0, 155.0.8059.84 for 25.15.0 (`Chrome.DefaultBuildId`) | [BrowserData/Chrome.cs at v26.1.0](https://github.com/hardkoded/puppeteer-sharp/blob/v26.1.0/lib/PuppeteerSharp/BrowserData/Chrome.cs) |
| chrome-headless-shell linux64 | 159.0.8154.59. Chrome for Testing Stable is 159.0.8154.59 on 2026-12-11 | [Chrome for Testing](https://googlechromelabs.github.io/chrome-for-testing/), [last-known-good-versions.json](https://googlechromelabs.github.io/chrome-for-testing/last-known-good-versions.json) |
| `SetContentOptions.CancellationToken` | The property exists in 25.15.0. PuppeteerSharp honors it from 25.17.1 ("Honor the cancellation token in SetContentAsync"). `PdfOptions` has no token | [release v25.17.1](https://github.com/hardkoded/puppeteer-sharp/releases/tag/v25.17.1), [SetContentOptions.cs at v26.1.0](https://github.com/hardkoded/puppeteer-sharp/blob/v26.1.0/lib/PuppeteerSharp/SetContentOptions.cs) |
| Microsoft.Playwright (alternative) | 1.65.2 (MIT) | [nuget.org](https://www.nuget.org/packages/Microsoft.Playwright) |
| .NET runtime images | `mcr.microsoft.com/dotnet/aspnet:11.0` (Ubuntu 26.04.1, runtime 11.0.1) and `aspnet:10.0` (Ubuntu 24.04.5, runtime 10.0.16), user `app` 1654. Chiseled: `11.0-resolute-chiseled`, `10.0-noble-chiseled` | [.NET container images](https://learn.microsoft.com/dotnet/core/docker/container-images), [MCR tag list](https://mcr.microsoft.com/v2/dotnet/aspnet/tags/list) |
| .NET 11 and .NET 10 | Runtime 11.0.1 (SDK 11.0.101) and 10.0.16 (SDK 10.0.405), security release of 2026-12-08 | [.NET 11 release metadata](https://builds.dotnet.microsoft.com/dotnet/release-metadata/11.0/releases.json), [.NET 10 release metadata](https://builds.dotnet.microsoft.com/dotnet/release-metadata/10.0/releases.json) |

## Documentation

- [PuppeteerSharp documentation](https://www.puppeteersharp.com/): launch options, `HeadlessMode`, PDF options.
- [Puppeteer troubleshooting](https://pptr.dev/troubleshooting): running in Docker, the sandbox, fonts, an init process.
- [Chromium Linux sandboxing](https://chromium.googlesource.com/chromium/src/+/main/docs/linux/sandboxing.md) and [AppArmor user namespace restrictions](https://chromium.googlesource.com/chromium/src/+/main/docs/security/apparmor-userns-restrictions.md).
- [Docker seccomp security profiles](https://docs.docker.com/engine/security/seccomp/): the default profile, `clone` and `unshare` with `CAP_SYS_ADMIN`.
- [Kubernetes seccomp](https://kubernetes.io/docs/tutorials/security/seccomp/): `Localhost` profiles.
- [Playwright Docker](https://playwright.dev/docs/docker): `--init`, not for untrusted sites without a sandbox.
- [OWASP SSRF Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html).
- [URLPattern](https://urlpattern.spec.whatwg.org/): the pattern syntax of `Allowlist` and `BlockList`.

## Checked by compile and run

With SDK 10.0.402, PuppeteerSharp 25.14.0, and chrome-headless-shell 155.0.8059.79 on 2026-10-19:

- The renderer in `SKILL.md` and the code in `untrusted-content.md` and `testing.md` compile with `TreatWarningsAsErrors`.
- PuppeteerSharp reads `PUPPETEER_EXECUTABLE_PATH` when `ExecutablePath` is null. Without both, it looks in `<app folder>/ChromeHeadlessShell/Linux-155.0.8059.79/` (ran).
- As root without `--no-sandbox`: "Running as root without --no-sandbox is not supported" (ran).
- `Allowlist = ["data:*", "about:blank"]` blocked all five tags (`img`, `link`, `script`, `iframe`, `object`) of an unencoded note. Without the block and the encoding, each tag made a request (ran, with a local listener).
- An encoded note of ten page-break elements stays on one page. Unencoded, the PDF has more pages (ran).
- `SetContentAsync(string, NavigationOptions)` is obsolete: CS0618, "The networkidle0 and networkidle2 wait conditions never worked reliably with SetContent" (compiled).
- `WaitForTimeoutAsync` does not exist (CS1061). `BrowserFetcher.DefaultChromiumRevision` does not exist (CS0117). `WaitForXPathAsync` is obsolete (CS0618). From the concept lab of 2026-10-19.
- The page methods have no `CancellationToken` parameter (XML documentation of 25.14.0). Replaced on 2026-12-11: `SetContentOptions` and `NavigationOptions` have a `CancellationToken` property. PuppeteerSharp honors the one of `SetContentOptions` from 25.17.1.
- A `WaitForSelectorAsync` timeout throws `WaitTaskTimeoutException`, a `PuppeteerException` and not a `TimeoutException` (ran).
- `HtmlEncoder.Default.Encode("<b>x</b>")` gives `&lt;b&gt;x&lt;/b&gt;` (ran).
- The PuppeteerSharp assembly reads `PUPPETEER_DANGEROUS_NO_SANDBOX`.
- Docker image: the runtime stage of `container.md`, with Chrome copied from a local zip. The build container had no access to the download host. As user `app` with the default seccomp profile, "No usable sandbox!". With the default profile plus `clone`, `clone3`, `unshare`, a PDF. With `clone`, `clone3` only, "No usable sandbox!" (ran).

Not checked: the full `docker build` with the `curl` download stage, because the build container could not verify TLS through the proxy of the lab. Also not checked: the Kubernetes `RuntimeDefault` profile, and AppArmor hosts.

## Checked on 2026-10-25

With SDK 10.0.402, PuppeteerSharp 25.15.0, and chrome-headless-shell 155.0.8059.84:

| Fact | Source |
|------|--------|
| 25.15.0 has no breaking change against 25.14.0. It adds `Browser.RestrictNetworkAsync`, `Page.TabInfoAsync`, and `WsOptions.HandshakeTimeout`, and rolls Chrome to 155.0.8059.84. | [git log v25.14.0..v25.15.0](https://github.com/hardkoded/puppeteer-sharp/compare/v25.14.0...v25.15.0) |
| `PdfOptions.Format` has no default value. Without `Format`, `Width`, and `Height`, `CdpPage` uses `PaperFormat.Letter`. A PDF from `new PdfOptions()` has `/MediaBox [0 0 612 792]` (ran). | [CdpPage.cs at v25.15.0](https://github.com/hardkoded/puppeteer-sharp/blob/v25.15.0/lib/PuppeteerSharp/Cdp/CdpPage.cs), [PdfOptions.cs](https://github.com/hardkoded/puppeteer-sharp/blob/v25.15.0/lib/PuppeteerSharp/PdfOptions.cs) |
| `Format = PaperFormat.A4` gives `/MediaBox [0 0 595.91998 841.91998]` (ran). | Ran |
| A CSS `@page { size: A4 }` without `PreferCSSPageSize = true` gives Letter. With `PreferCSSPageSize = true`, it gives `[0 0 594.95996 841.91998]` (ran). | Ran |
| `PdfOptions.PrintBackground` is `false` by default. The fill color of a `div` with a CSS background is in the inflated page content only with `PrintBackground = true` (ran). | [PdfOptions.cs](https://github.com/hardkoded/puppeteer-sharp/blob/v25.15.0/lib/PuppeteerSharp/PdfOptions.cs), ran |
| `chrome-headless-shell-linux64.zip` of 155.0.8059.84 is on Chrome for Testing. | [known-good-versions.json](https://googlechromelabs.github.io/chrome-for-testing/known-good-versions.json) |
| The `ChromeHeadlessShell` cache folder is used only with `HeadlessMode.Shell` and the Chrome browser. The default `HeadlessMode` is `True`, and then the `Chrome` folder is used (checked 2026-10-27). | [Launcher.cs at v25.15.0](https://github.com/hardkoded/puppeteer-sharp/blob/v25.15.0/lib/PuppeteerSharp/Launcher.cs), [LaunchOptions.cs](https://github.com/hardkoded/puppeteer-sharp/blob/v25.15.0/lib/PuppeteerSharp/LaunchOptions.cs) |

## Checked on 2026-12-11

With SDK 11.0.101 (`net11.0`) and SDK 10.0.405 (`net10.0`), PuppeteerSharp 26.1.0, chrome-headless-shell 159.0.8154.59, and Docker 29.10:

- The renderer of `SKILL.md` builds with `dotnet build -warnaserror` on both SDKs. `dotnet package list --vulnerable --include-transitive` shows no vulnerable package. On `net11.0`, a direct `Microsoft.Extensions.Options` reference gives NU1510 (the package is pruned), so the sample has none.
- The full `docker build` of the `container.md` Dockerfile (with the `curl` download stage) on `aspnet:11.0` and on `aspnet:10.0`, with the same package list. These results are the same in both images, as user `app` with the seccomp profile of `container.md` (ran):
  - An A4 PDF (`/MediaBox [0 0 595.91998 841.91998]`).
  - No request to a local listener from an unencoded `img`, `link` and `iframe` note with `Allowlist`.
  - Letter (`[0 0 612 792]`) from `new PdfOptions()`.
  - `OperationCanceledException` from a cancelled token in `SetContentOptions`.
  - `WaitTaskTimeoutException` (a `PuppeteerException`) from a missing selector.
- With the default seccomp profile of Docker, both images give "No usable sandbox!" (ran).
- `PUPPETEER_EXECUTABLE_PATH`, the `ChromeHeadlessShell` folder for `HeadlessMode.Shell`, the default `HeadlessMode.True`, and `PUPPETEER_DANGEROUS_NO_SANDBOX` are unchanged in the source of 26.1.0.
- Not run again: the `PrintBackground` fill check and the page-break check (no change to `PdfOptions` in 26.x).

## Credits

These sources gave ideas. The text is a paraphrase. The plugin `CREDITS.md` lists them.

- [Puppeteer](https://github.com/puppeteer/puppeteer) troubleshooting page and Dockerfile (Apache-2.0): non-root user, fonts, `LANG`, init process.
- [PuppeteerSharp](https://github.com/hardkoded/puppeteer-sharp) documentation (MIT): the Chrome build per version, the reuse of the browser.
