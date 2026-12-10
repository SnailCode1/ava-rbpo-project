[CmdletBinding()]
param(
    [string]$BaseUrl = 'http://127.0.0.1:18082',
    [switch]$ExpectFixed
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Net.Http
$client = New-Object System.Net.Http.HttpClient
$client.Timeout = [TimeSpan]::FromSeconds(10)

function Check-Code([string]$Label, $Response, [int]$Expected) {
    $actual = [int]$Response.StatusCode
    Write-Host ('{0}: HTTP {1} (ожидали {2})' -f $Label, $actual, $Expected)
    if ($actual -ne $Expected) { throw ('{0}: неожиданный HTTP-код {1}' -f $Label, $actual) }
}

try {
    $health = $client.GetAsync("$BaseUrl/health").GetAwaiter().GetResult()
    Check-Code 'health' $health 200

    $nosniff = $health.Headers.Contains('X-Content-Type-Options') -and
        (($health.Headers.GetValues('X-Content-Type-Options') -join ',') -match '(^|,)\s*nosniff\s*(,|$)')
    Write-Host ('X-Content-Type-Options на /health: {0}' -f $(if ($nosniff) { 'nosniff' } else { 'отсутствует / значение иное' }))
    if ($ExpectFixed -and -not $nosniff) { throw 'После исправления ожидается nosniff.' }
    if (-not $ExpectFixed -and $nosniff) { throw 'Исходная версия неожиданно уже исправлена.' }

    $products = $client.GetAsync("$BaseUrl/api/products").GetAwaiter().GetResult()
    Check-Code 'products' $products 200

    $validLogin = [System.Net.Http.StringContent]::new('{"username":"demo","password":"demo-password"}', [System.Text.Encoding]::UTF8, 'application/json')
    $loginResult = $client.PostAsync("$BaseUrl/api/login", $validLogin).GetAwaiter().GetResult()
    Check-Code 'login тестового пользователя' $loginResult 200
    $loginText = $loginResult.Content.ReadAsStringAsync().GetAwaiter().GetResult()
    if (-not $loginText.Contains('lab-dast-training-2026')) { throw 'В успешном логине отсутствует ожидаемый тестовый токен.' }
    $wrongLogin = [System.Net.Http.StringContent]::new('{"username":"unknown","password":"wrong"}', [System.Text.Encoding]::UTF8, 'application/json')
    $wrongResult = $client.PostAsync("$BaseUrl/api/login", $wrongLogin).GetAwaiter().GetResult()
    Check-Code 'неверная пара логин-пароль' $wrongResult 401

    $anonymous = $client.GetAsync("$BaseUrl/api/orders").GetAwaiter().GetResult()
    Check-Code 'orders без токена' $anonymous 401

    $message = [System.Net.Http.HttpRequestMessage]::new([System.Net.Http.HttpMethod]::Get, "$BaseUrl/api/orders")
    [void]$message.Headers.TryAddWithoutValidation('Authorization', 'Bearer lab-dast-training-2026')
    $authenticated = $client.SendAsync($message).GetAwaiter().GetResult()
    Check-Code 'orders с тестовым токеном' $authenticated 200

    $debug = $client.GetAsync("$BaseUrl/api/debug/config").GetAwaiter().GetResult()
    Check-Code 'debug без токена (намеренный дефект)' $debug 200
    $debugText = $debug.Content.ReadAsStringAsync().GetAwaiter().GetResult()
    if (-not $debugText.Contains('internal.training.invalid')) {
        throw 'Неожиданное содержимое учебного debug-маршрута.'
    }
    Write-Host 'Пробные запросы соответствуют выбранной учебной версии.'
} catch {
    Write-Error ('Проверка HTTP завершилась ошибкой: ' + $_.Exception.Message)
    exit 1
} finally {
    $client.Dispose()
}
