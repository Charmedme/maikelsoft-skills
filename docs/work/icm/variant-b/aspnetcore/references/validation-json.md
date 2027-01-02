# Validation, JSON, controllers, OpenAPI

Detail for validation, JSON settings, controllers in an existing code base, and the OpenAPI setup. Each code block compiled with SDK 11.0.101 on `net11.0` and with SDK 10.0.405 on `net10.0`, with `-warnaserror`.

## Validation with AddValidation

Minimal APIs (decision API-08):

```csharp
builder.Services.AddValidation();
```

- A source generator finds the types of the handler parameters and writes the validation code. Invalid input gets a 400 ProblemDetails with an `errors` object per field. A run returned `"errors":{"Sku":["The field Sku must be ..."],"Qty":["The field Qty must be between 1 and 10."]}`.
- It supports DataAnnotations attributes, `IValidatableObject`, nested objects, and collections.
- The generator sees only the types in the assembly that calls `AddValidation`. For types in a class library, mark them `[ValidatableType]`. Since ASP.NET Core 11, `[ValidatableType]` and `[SkipValidation]` are stable: remove each ASP0029 suppression.
- It does not apply to MVC controllers. `[ApiController]` model validation does that work.
- `[SkipValidation]` turns it off for one parameter or type.
- It does not run FluentValidation validators.
- ASP.NET Core 11 runs async validation in `AddValidation`: `AsyncValidationAttribute` and `IAsyncValidatableObject`. Keep I/O out of request validation by default. A uniqueness check still needs a unique index (next paragraph).
- ASP.NET Core 11 localizes the messages without an extra package: call `AddLocalization()` before `AddValidation()`. The `ErrorMessage` value is the resource key. This matters for decision CFG-10 only when the server must return localized text.

Keep rules about shape in the request: required, length, range, format. Keep rules about state (an order can only ship when paid) in the handler or the domain. Other paths, such as jobs and imports, must also follow them. A uniqueness check needs a unique index in the database, because two requests can pass a check at the same time.

## Validation with FluentValidation

When the project uses FluentValidation, validate explicitly. The owner deprecated the package `FluentValidation.AspNetCore` and `AddFluentValidationAutoValidation()`. They are MVC only and run async rules synchronously. For minimal APIs, one generic endpoint filter does the work:

```csharp
using FluentValidation;

namespace Api.Infrastructure;

// Runs the FluentValidation validator of T before the handler. Use only when the project uses FluentValidation.
public sealed class ValidationFilter<T>(IValidator<T> validator) : IEndpointFilter
{
    public async ValueTask<object?> InvokeAsync(EndpointFilterInvocationContext context, EndpointFilterDelegate next)
    {
        if (context.Arguments.OfType<T>().FirstOrDefault() is not { } argument)
        {
            return TypedResults.Problem(statusCode: StatusCodes.Status400BadRequest, title: "The request body is missing.");
        }

        var result = await validator.ValidateAsync(argument, context.HttpContext.RequestAborted);
        return result.IsValid ? await next(context) : TypedResults.ValidationProblem(result.ToDictionary());
    }
}
```

```csharp
builder.Services.AddValidatorsFromAssemblyContaining<CreateOrderValidator>();
group.MapPost("/", Create).AddEndpointFilter<ValidationFilter<CreateOrderRequest>>();
```

- `AddValidatorsFromAssemblyContaining` is in the namespace `FluentValidation` (package `FluentValidation.DependencyInjectionExtensions`).
- Always call `ValidateAsync` with the request token. `Validate` throws when a validator has an async rule.
- In a controller or in code without HTTP, inject `IValidator<T>` and call `ValidateAsync` in the method.
- Do not validate one type with both FluentValidation and `AddValidation`. The client then gets two error formats.

The rules for validators (cascade mode, error codes, rule sets, tests) are in `dev-stack:fluentvalidation`.

## JSON settings

Minimal APIs read `ConfigureHttpJsonOptions`. Controllers read `AddJsonOptions`. They are two different option objects: set both when a project has both.

```csharp
builder.Services.ConfigureHttpJsonOptions(options =>
{
    options.SerializerOptions.Converters.Add(new JsonStringEnumConverter());
    options.SerializerOptions.NumberHandling = JsonNumberHandling.Strict;
});
```

- The web defaults: camelCase names, case-insensitive read, numbers readable from strings.
- `JsonStringEnumConverter` writes enum names, not numbers. Removing an enum value is a breaking change for clients.
- `NumberHandling.Strict` rejects `"5"` for a number. The OpenAPI schema then says `integer`, not `["integer","string"]`.
- New projects can also reject duplicate properties (`AllowDuplicateProperties = false`) and match names with the exact case (`PropertyNameCaseInsensitive = false`). In an existing API, keep the settings, because each change can break a client.
- A custom `JsonConverter` must handle `Utf8JsonReader.HasValueSequence`. From .NET 10, MVC and minimal APIs read JSON from a `PipeReader`, and a converter that ignores the sequence can lose data.

## Controllers in an existing code base

Keep controllers when the project has them (decision API-01). The rules are the same: records, ProblemDetails, a token in each action, a handler class. Differences:

- `[ApiController]` validates the model and returns a ProblemDetails 400. `AddValidation` does not apply.
- Return `ActionResult<T>` and declare each status code with `[ProducesResponseType]`.
- A create returns `CreatedAtRoute` or `CreatedAtAction`.

Example: `references/template-worker-controller.md`, section "Controller".

## OpenAPI and versioning

Short rules. The full rules are in `dev-stack:aspnetcore-openapi`.

- `builder.Services.AddOpenApi()` and `app.MapOpenApi()` inside `if (app.Environment.IsDevelopment())`. A UI (Scalar or Swagger UI) also only in Development (decision API-09).
- Do not add Swashbuckle to a new project. Keep it where it exists.
- Do not call `.WithOpenApi()`. Microsoft deprecated it (ASPDEPR002), and it does not feed the built-in generator.
- Declare each status code: a `Results<...>` union, `.ProducesProblem(status)`, `.ProducesValidationProblem()`.
- ASP.NET Core 11 writes OpenAPI 3.2 with `Microsoft.OpenApi` 3.x. `Asp.Versioning.OpenApi` 10.2.3 does not run with it yet (`references/net10.md`, "Status and advice").
- With a fallback authorization policy, mark the document endpoint `AllowAnonymous()` or protect it on purpose.
- Versioning (decision API-10): no versioning for an internal API with one consumer. Else ask, and use `dev-stack:aspnetcore-openapi`.
