namespace Orders.Api.Partners;

public sealed class PartnerOptions
{
    public const string SectionName = "Partners";

    public List<PartnerEndpoint> Endpoints { get; set; } = [];
}

public sealed class PartnerEndpoint
{
    public string Name { get; set; } = "";

    public Uri? Url { get; set; }

    public string SigningSecret { get; set; } = "";
}
