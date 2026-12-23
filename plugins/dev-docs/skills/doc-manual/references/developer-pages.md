# Developer pages

This file gives the parts of the profile `developer`. These are the section order, the writer of each page, the landing page, and the rules for each required page. `page-types.md` gives the types, the front matter, and the headings. The developer section of `doc-rules.md` gives the rules for code samples (DR-51 to DR-56).

## Contents

- Purpose
- Section order
- Writers
- Landing page
- Quickstart
- Authentication
- Guides
- API reference from OpenAPI
- Errors and limits
- Webhooks
- SDKs
- Changelog and migration
- Support

## Purpose

The set takes a developer to a first working call in a few minutes. Then it gives each fact of the API, the SDK, or the integration.

## Section order

Use this order. Leave out a section without content.

| No | English | Dutch | Content |
|---|---|---|---|
| 1 | Get started | Aan de slag | Quickstart, authentication |
| 2 | Concepts | Concepten | How the API works, the object model |
| 3 | Guides | Handleidingen | Integration tasks by goal, webhooks |
| 4 | API reference | API-naslag | Generated from the OpenAPI file, one group for each tag |
| 5 | SDKs | SDK's | One group for each language: install, configure, examples |
| 6 | Errors and limits | Fouten en limieten | Error catalogue, rate limits, pagination, idempotency |
| 7 | Changelog | Wijzigingen | One entry for each version. Each breaking change has a mark |
| 8 | Migration guides | Migratiehandleidingen | One for each major version |
| 9 | Support | Ondersteuning | Contact, status page |

## Writers

Each page with code, also the quickstart and each guide, has `samples_tested` in the front matter (DR-53).

| Page | Type | Writer |
|---|---|---|
| Landing page | `start` | `doc-manual` |
| Support | `about` | `doc-manual` |
| Quickstart | `quickstart` | `doc-tutorial` (template "Quickstart") |
| Authentication, guides, webhooks, migration, SDK install | `how-to` | `doc-howto` |
| Errors, limits, pagination, idempotency, versions, SDK options | `reference` | `doc-reference` |
| Concepts | `explanation` | `doc-explanation` |
| Changelog | `changelog` | `doc-changelog` |
| API reference | `api-reference` | Generated from the OpenAPI file |
| SDK reference | In the source code | `doc-code-comments` |

## Landing page

- The H1 and one summary line that says what the API does.
- Links in this order: Quickstart first, then Guides, API reference, and SDKs.
- The last 3 changelog entries with their dates.
- A link to the Support page.
- No picture.

## Quickstart

The quickstart stops at the first working call, in about 600 words. It is not a tutorial.

- Use the headings in this order: `## Authentication`, `## First request`, `## Response`, `## Next steps` (PC-QS). The authentication comes before the first request, because the request fails without it.
- One request, in one language. Give the other languages in the SDK section.
- Show the real response of the request, with the fields that the next step uses.
- Give 2 or 3 next steps as links.
- Use a sandbox or test key when the product has one. Show a key as a placeholder, for example `YOUR_API_KEY`.

## Authentication

- Name the method: API key, OAuth 2.0 flow, or another method of the OpenAPI `securitySchemes`.
- Give the steps to get the credential, to send it, and to renew or rotate it.
- Say where the credential goes (header name or query), and the response when it is missing or wrong.
- A fact about an identity provider of another vendor comes from a live fetch (`facts.md`).

## Guides

- One guide for each integration goal of the reader: "Receive payment events", not "The events endpoint".
- A guide is a how-to: the steps, the check that it works, and the roll-back when the steps change data.
- Each code sample has an intro sentence that ends with a colon, and the expected output after it (DR-52).

## API reference from OpenAPI

The reference comes from the OpenAPI file. Nobody writes it by hand. The OpenAPI file is an input, so it stays read-only (DR-56 of `doc-rules.md`).

1. Run `scripts/oascheck.py` on the OpenAPI file (3.0, 3.1, or 3.2). It reads JSON. It reads YAML only when the machine has PyYAML. For YAML without PyYAML, it gives exit code 3 and a Redocly command that writes a JSON copy. Run that command and check the copy. When the set has an error catalogue page, add `--errors <page>`. When `style.md` has the table "Try-it servers", add `--style`.
2. Take each finding with the full path that the script prints, for example `components.schemas.Order.properties.customerId`.
3. Give the list in the report: one row for each path, with a proposed text for each missing description. Do not group the paths. The owner of the contract changes the file.

`doc-site` renders the reference page from the file with Scalar (`scaffold.py --openapi`).

The rules of `oascheck.py`:

| Rule | Check |
|---|---|
| OA-DESC | Each operation, parameter, and schema property has a description that says more than its name. A schema or the API without a description is a warning |
| OA-OPID | Each operation has a unique `operationId` and a summary. A summary that does not start with a verb is a warning (a Dutch summary ends with the verb) |
| OA-TAGS | Each operation has a tag. Each tag has a description in the `tags` list (warning) |
| OA-ERR | Each operation has a 4xx or 5xx response. Each such response has a description and a schema. A media type other than `application/problem+json` is a warning. With `--errors`, each error code has a catalogue row with cause, fix, and retry |
| OA-DEPR | Each deprecated item has the lines "Replacement:" and "End date:" in its description |
| OA-EXAMPLE | Each request body has an example. Each operation with a response body has a response example |
| OA-AUTH | The file has security schemes, each with a description. Each security requirement names a scheme of the file |
| OA-SERVER | The file has servers, and no server is a local host. With `--style`, each server is a row with `sandbox` yes in "Try-it servers" |
| OA-REF | Each local `$ref` resolves. An external `$ref` is a warning: bundle the file first |

## Errors and limits

- The error catalogue gives each error code with its HTTP status, its cause, its fix, and whether a retry helps (DR-55).
- When the API uses RFC 9457 problem details, show one full example, and give the `type` URI of each problem.
- The rate limit page gives the limit, the headers that show it, the status code at the limit, and the wait before a retry. A limit that depends on a plan gets its condition and a fact row.
- The pagination page gives the method (cursor or page), the parameters, and one example of two pages.
- The idempotency page gives the header, the period that the server keeps a key, and the result of a repeat call.

## Webhooks

- Give each event type with its trigger and one example payload.
- Give the steps to verify the signature, with a code sample.
- Give the retry policy, the order of the events, and how a receiver handles a duplicate event.
- Give the test route: a test event, or a tool that sends one.

## SDKs

- One group for each language: install, configure, and examples, as `how-to` pages. The options are a `reference` page.
- The SDK reference stays in the source code as doc comments. `doc-code-comments` writes them. The site links to the generated reference.
- Each SDK page has `samples_tested`: the CI job that runs the samples, or `no`.

## Changelog and migration

- The changelog uses the Keep a Changelog form. Each breaking change has a mark and a link to its migration guide.
- A migration guide covers one major version. It lists each breaking change with the old call, the new call, and the steps.
- A deprecation gives the date of the end of support, the replacement, and the response headers that announce it.

## Support

The Support page is the `about` type. `## Owner and version` gives the owner, the check date, and the API version. `## Report an error` gives the contact route and the status page.
