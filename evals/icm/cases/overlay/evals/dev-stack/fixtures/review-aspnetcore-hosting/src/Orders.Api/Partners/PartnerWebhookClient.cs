using System.Net.Http.Json;

namespace Orders.Api.Partners;

public sealed class PartnerWebhookClient(HttpClient http)
{
    public async Task SendAsync(Uri url, OrderCreatedEvent payload, CancellationToken ct)
    {
        using var response = await http.PostAsJsonAsync(url, payload, ct);
        response.EnsureSuccessStatusCode();
    }
}

public sealed record OrderCreatedEvent(Guid OrderId, Guid CustomerId, decimal Total, DateTimeOffset PlacedAt);
