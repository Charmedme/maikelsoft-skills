# Sources: angular

The author checked all facts on 2026-11-02 and 2026-11-03, unless a line says otherwise. The npm registry versions on 2026-12-11:

- `@angular/core` 22.3.3 (next 22.4.0-next.1, LTS line 21.2.27), `@angular/build` 22.3.1.
- `typescript` 6.0.3. Angular 22.3 needs `>=6.0 <6.1`, so TypeScript 7.0.2 is not supported.
- `vitest` 5.1.2. `@angular/build` accepts `^4.0.8 || ^5.0.0`.
- `@jsverse/transloco` 8.4.0, `@ngrx/store` 22.0.1 (peer `@angular/core ^22.0.0`), `angular-eslint` 22.8.0.
- `axe-core` 4.14.1, `@axe-core/playwright` 4.14.1, `@playwright/test` 1.66.0, `zone.js` 0.16.4.

On 2026-12-11, `ngc` with `strictTemplates` compiled the code of `references/errors-forms.md`. It also compiled the dialog and focus code of `references/a11y-testing.md`. The versions were Angular 22.3.3, `@angular/cdk` 22.3.3, and TypeScript 6.0.3. `toDateOnly` gave `2026-12-01` in the time zone Pacific/Auckland.

## Contents

- The official skills
- Versions and support
- Framework
- Forms and errors
- Accessibility
- State and translations
- Tests

## The official skills

- `angular/skills` at commit dc7f943 (2026-12-10): https://github.com/angular/skills. The skill `angular-developer` with 44 reference files, and the skill `angular-new-app`. The changes since 39cea51 are a new `error-boundary.md` (`@boundary`, Angular 22.2) and router resources in `data-resolvers.md` (`withRouterResources`, 22.2). Also new are a section on expensive template expressions in `components.md` and the `@angular/core:service` migration. The files of the section "Corrections to the official skill" did not change, so each correction still applies. The gap analysis of 2026-11-02 searched all 46 files: no hits for NgRx, `takeUntilDestroyed`, `HttpTestingController`, ProblemDetails, `aria-live`, `aria-describedby`, or axe.

## Versions and support

- Release and support table, the yearly major release from version 22, and version 23 in about June 2027: https://angular.dev/reference/releases
- The support status on 2026-12-11 (same page): 22 is active, 21 is in LTS to 2027-06, and 2 to 20 have no support.
- What is new in 22.0 (OnPush default, `Eager`, Fetch default, `withFetch()` deprecated, `strictTemplates` default, `@Service()`, Signal Forms and resources stable, migrations): https://blog.ninja-squad.com/2026/06/03/what-is-new-angular-22.0
- Release dates: the npm registry (`npm view @angular/core time`).
- The changes in 22.3.0 (2026-11-18, no breaking changes): https://github.com/angular/angular/blob/main/CHANGELOG.md

## Framework

- Zoneless: the default since 21, the steps to remove zone.js, and TestBed without zone.js by default. Existing suites can keep `detectChanges()`. Reactive forms do not notify. https://angular.dev/guide/zoneless
- `takeUntilDestroyed` in and outside an injection context: https://angular.dev/ecosystem/rxjs-interop/take-until-destroyed
- `@Service()` signatures (`autoProvided: false`): https://angular.dev/api/core/Service
- Route and component providers: https://angular.dev/guide/di/defining-dependency-providers
- `withAutoCleanupInjectors` (stable in 22.2): https://angular.dev/api/router/withAutoCleanupInjectors
- Control flow and `track`: https://angular.dev/guide/templates/control-flow
- HTTP requests (unsubscribe cancels the request): https://angular.dev/guide/http/making-requests
- CDK dialog `restoreFocus` (default `true`), `autoFocus` targets: `@angular/cdk` 22.2 package, `types/dialog.d.ts` and `fesm2022/dialog.mjs`.

## Forms and errors

- Signal Forms submission. The action returns errors with `kind`, `message`, and `fieldTree`. `submitting()` is true while the action runs. A second call during the action returns `false`. https://angular.dev/guide/forms/signals/form-submission
- Problem Details for HTTP APIs: https://www.rfc-editor.org/rfc/rfc9457.html
- Conditional requests, `If-Match` and 412: https://www.rfc-editor.org/rfc/rfc9110.html
- `DatePipe` uses the local time zone by default: https://angular.dev/api/common/DatePipe

## Accessibility

- WCAG 2.2 (1.3.1, 1.4.10 Reflow at 320 CSS px, 2.4.11 Focus Not Obscured, 2.5.8 Target Size 24 px, 3.3.1 Error Identification, 4.1.3 Status Messages): https://www.w3.org/TR/WCAG22/
- Live regions: https://developer.mozilla.org/en-US/docs/Web/Accessibility/ARIA/Reference/Attributes/aria-live
- The dialog element: https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/dialog
- angular-eslint rules (`prefer-inject`, `prefer-on-push-component-change-detection`, `template/prefer-control-flow`, `template/label-has-associated-control` in the accessibility preset): https://github.com/angular-eslint/angular-eslint

## State and translations

- NgRx selectors and `selectSignal`, effects and error handling, ESLint rules: the NgRx docs in https://github.com/ngrx/platform (`projects/www/src/app/pages/guide/`), checked on 2026-11-03.
- Transloco installation and template use (the structural directive is the recommended form): https://jsverse.gitbook.io/transloco/getting-started/installation and https://jsverse.gitbook.io/transloco/core-concepts/translation-in-the-template

## Tests

- HTTP testing (`provideHttpClient()` before `provideHttpClientTesting()`, `verify()`): https://angular.dev/guide/http/testing
- Testing and the Vitest runner: https://angular.dev/guide/testing
- The move from Karma to Vitest (schematic `refactor-jasmine-vitest`): https://angular.dev/guide/testing/migrating-to-vitest
