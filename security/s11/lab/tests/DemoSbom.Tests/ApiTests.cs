using System.Net;
using System.Net.Http.Json;
using Microsoft.AspNetCore.Mvc.Testing;
using Xunit;

namespace DemoSbom.Tests;

public sealed class ApiTests : IClassFixture<WebApplicationFactory<Program>>
{
    private readonly HttpClient _client;

    public ApiTests(WebApplicationFactory<Program> factory)
    {
        _client = factory.CreateClient();
    }

    [Fact]
    public async Task Health_returns_ok()
    {
        using var response = await _client.GetAsync("/health");
        Assert.Equal(HttpStatusCode.OK, response.StatusCode);
        var text = await response.Content.ReadAsStringAsync();
        Assert.Contains("\"status\":\"ok\"", text);
    }

    [Fact]
    public async Task Preview_accepts_valid_rules()
    {
        using var response = await _client.PostAsJsonAsync("/rules/preview",
            new[] { new { Name = "alpha", Enabled = true }, new { Name = "beta", Enabled = false } });
        Assert.Equal(HttpStatusCode.OK, response.StatusCode);
        var text = await response.Content.ReadAsStringAsync();
        Assert.Contains("\"accepted\":2", text);
        Assert.Contains("\"first\":\"alpha\"", text);
    }

    [Fact]
    public async Task Preview_rejects_invalid_json()
    {
        using var content = new StringContent("{invalid json", System.Text.Encoding.UTF8, "application/json");
        using var response = await _client.PostAsync("/rules/preview", content);
        Assert.Equal(HttpStatusCode.BadRequest, response.StatusCode);
    }
}
