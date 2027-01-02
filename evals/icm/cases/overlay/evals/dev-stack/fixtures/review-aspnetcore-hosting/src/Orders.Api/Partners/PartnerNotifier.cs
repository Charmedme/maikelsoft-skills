using Microsoft.Extensions.Options;

namespace Orders.Api.Partners;

public sealed partial class PartnerNotifier(
    PartnerWebhookClient client,
    IOptionsMonitor<PartnerOptions> options,
    ILogger<PartnerNotifier> logger)
{
    public async Task NotifyAsync(OrderCreatedEvent payload, CancellationToken ct)
    {
        foreach (var partner in options.CurrentValue.Endpoints)
        {
            await client.SendAsync(partner.Url!, payload, ct);
            LogSent(logger, payload.OrderId, partner.Name);
        }
    }

    [LoggerMessage(Level = LogLevel.Information, Message = "Sent order {OrderId} to partner {Partner}")]
    private static partial void LogSent(ILogger logger, Guid orderId, string partner);
}
