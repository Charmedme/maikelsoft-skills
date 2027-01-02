# Never write: aspnetcore

The wrong code and the correct code for host-level .NET code.

| Wrong | Correct |
|-------|---------|
| `Startup.cs`, `WebHost.CreateDefaultBuilder(args)` | `WebApplication.CreateBuilder(args)` in `Program.cs` |
| `services.BuildServiceProvider()` to read a setting | `(sp, x) => sp.GetRequiredService<IOptions<T>>().Value` |
| `services.Configure<T>(config.GetSection("X"))` without validation | `AddOptions<T>().BindConfiguration("X").ValidateDataAnnotations().ValidateOnStart()` |
| `configuration["Payment:Url"]` in a service | Inject `IOptions<PaymentOptions>` |
| Scoped `DbContext` in a singleton or `BackgroundService` constructor | `IServiceScopeFactory.CreateAsyncScope()` per unit of work |
| `Results.Ok(x)` and `IResult` everywhere | `TypedResults.Ok(x)` with `Results<Ok<T>, NotFound>` |
| `try { } catch (Exception ex) { return StatusCode(500, ex.Message); }` | `UseExceptionHandler()` and an `IExceptionHandler` |
| `Detail = exception.Message` | A fixed title and a stable `code` |
| Own exception middleware class | `IExceptionHandler` or `StatusCodeSelector` |
| `app.UseDeveloperExceptionPage();` | Nothing: Development has it by default |
| `AddFluentValidation()`, `AddFluentValidationAutoValidation()` | `ValidateAsync` in an endpoint filter |
| `using var client = new HttpClient();` in a method | Typed client from `AddHttpClient<T>()` |
| `.AddTransientHttpErrorPolicy(p => p.WaitAndRetryAsync(3, ...))` | `.AddStandardResilienceHandler()` |
| `services.AddStandardResilienceHandler()` | It extends `IHttpClientBuilder`: `AddHttpClient<T>().AddStandardResilienceHandler()` |
| Two resilience handlers on one client | One handler, or `RemoveAllResilienceHandlers()` first |
| `Task.Run(() => SendMailAsync())` in a handler | `Channel<T>` and a `BackgroundService` |
| `while (true) { ...; await Task.Delay(10000); }` | `PeriodicTimer` with `TimeProvider` and `stoppingToken` |
| `AddSwaggerGen()` and `.WithOpenApi()` in a new API | `AddOpenApi()`, `MapOpenApi()` |
| `app.UseConcurrencyLimiter()`, `services.AddConcurrencyLimiter(...)` | `AddRateLimiter` with a concurrency policy, and `UseRateLimiter()` |
| `<PackageReference Include="Microsoft.Extensions.Options" />` in a `net11.0` project | No reference: the shared framework has it |
| `Microsoft.Extensions.Http.Resilience` 11.0.1 "to match the runtime" | 11.1.0, the version line of `dotnet/extensions` |
| `KnownNetworks.Add(new IPNetwork(...))` | `KnownIPNetworks.Add(IPNetwork.Parse("10.0.0.0/8"))` |
| `AllowAnyOrigin()` with `AllowCredentials()` | `WithOrigins(origins)` from configuration |
| `public partial class Program { }` for tests | Not needed since .NET 10 |
| MediatR `ISender.Send(...)`, AutoMapper `IMapper.Map(...)` | Handler class, manual mapping or Mapperly |
