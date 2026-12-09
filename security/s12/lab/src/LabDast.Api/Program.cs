var builder = WebApplication.CreateBuilder(args);
var app = builder.Build();

const bool AddNosniffHeader = true;

app.Use(async (context, next) =>
{
    if (AddNosniffHeader)
    {
        context.Response.Headers["X-Content-Type-Options"] = "nosniff";
    }

    await next();
});

var demoToken = Environment.GetEnvironmentVariable("LAB_DAST_DEMO_TOKEN")
    ?? "lab-dast-training-2026";

app.MapGet("/health", () => Results.Ok(new { status = "ok" }));

app.MapGet("/api/products", () => Results.Ok(new[]
{
    new Product(1, "Notebook", 250),
    new Product(2, "Pen", 15)
}));

app.MapPost("/api/login", (LoginRequest request) =>
{
    if (request.Username == "demo" && request.Password == "demo-password")
    {
        return Results.Ok(new { tokenType = "Bearer", accessToken = demoToken });
    }

    return Results.Unauthorized();
});

app.MapGet("/api/orders", (HttpRequest request) =>
{
    var expected = $"Bearer {demoToken}";
    var authorized = request.Headers.TryGetValue("Authorization", out var actual)
        && string.Equals(actual.ToString(), expected, StringComparison.Ordinal);

    if (!authorized)
    {
        return Results.Unauthorized();
    }

    return Results.Ok(new[]
    {
        new Order(101, "demo", 1, 2),
        new Order(102, "demo", 2, 1)
    });
});

app.MapGet("/api/debug/config", () => Results.Ok(new
{
    environment = "training-only",
    internalApi = "http://internal.training.invalid/api",
    infrastructure = "sample-private-zone",
    password = "NOT-A-REAL-PASSWORD"
}));

app.Run();

record Product(int Id, string Name, int Price);
record Order(int Id, string Owner, int ProductId, int Quantity);
record LoginRequest(string Username, string Password);
