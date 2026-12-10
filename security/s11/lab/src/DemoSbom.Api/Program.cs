using System.Text;
using DemoSbom.Api;
using Newtonsoft.Json;

var builder = WebApplication.CreateBuilder(args);
var app = builder.Build();

app.MapGet("/health", () => Results.Ok(new { status = "ok", application = "demo-sbom" }));

app.MapPost("/rules/preview", async (HttpRequest request) =>
{
    using var reader = new StreamReader(request.Body, Encoding.UTF8);
    string raw = await reader.ReadToEndAsync();

    try
    {
        var rules = JsonConvert.DeserializeObject<List<RuleInput>>(raw);
        if (rules is null || rules.Count == 0 ||
            rules.Any(r => string.IsNullOrWhiteSpace(r.Name)))
        {
            return Results.BadRequest(new { error = "Expected a non-empty list of named rules" });
        }

        return Results.Ok(new { accepted = rules.Count, first = rules[0].Name });
    }
    catch (JsonException)
    {
        return Results.BadRequest(new { error = "Invalid JSON document" });
    }
});

app.Run();

public partial class Program { }
