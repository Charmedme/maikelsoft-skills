using Microsoft.AspNetCore.Http.HttpResults;
using Microsoft.EntityFrameworkCore;
using Orders.Api.Data;

namespace Orders.Api.Partners;

public static class PartnerEndpoints
{
    public static IEndpointRouteBuilder MapPartners(this IEndpointRouteBuilder app)
    {
        var group = app.MapGroup("/partner").WithTags("Partner").RequireCors("partners").RequireRateLimiting("partner-api");
        group.MapPost("/orders/{id:guid}/resend", ResendAsync);
        return app;
    }

    private static async Task<Results<Accepted, NotFound>> ResendAsync(
        Guid id,
        OrdersDbContext db,
        PartnerNotifier notifier,
        CancellationToken ct)
    {
        var order = await db.Orders
            .AsNoTracking()
            .Include(o => o.Lines)
            .FirstOrDefaultAsync(o => o.Id == id, ct);
        if (order is null)
        {
            return TypedResults.NotFound();
        }

        var payload = new OrderCreatedEvent(order.Id, order.CustomerId, order.Total, order.PlacedAt);
        _ = Task.Run(() => notifier.NotifyAsync(payload, CancellationToken.None));
        return TypedResults.Accepted($"/orders/{id}");
    }
}
