$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$manifest = Get-Content (Join-Path $root 'zap/scan-scope.yaml') -Raw -Encoding UTF8
$compose = Get-Content (Join-Path $root 'compose.yaml') -Raw -Encoding UTF8
$anon = Get-Content (Join-Path $root 'zap/plan-anon.yaml') -Raw -Encoding UTF8
$auth = Get-Content (Join-Path $root 'zap/plan-auth.yaml') -Raw -Encoding UTF8

function Read-ManifestField([string]$Name) {
    $match = [regex]::Match($manifest, '(?m)^\s*' + [regex]::Escape($Name) + ':\s*[\x27\x22]?([^\x27\x22\r\n]+)')
    if (-not $match.Success) { throw "Не найдено поле $Name в scan-scope.yaml" }
    return $match.Groups[1].Value.Trim()
}

$origin = Read-ManifestField 'internalOrigin'
$hostUrl = Read-ManifestField 'hostOrigin'
$pattern = Read-ManifestField 'includePathRegex'
$token = Read-ManifestField 'demoToken'
if ($origin -ne 'http://app:8080') { throw 'Изменена разрешённая внутренняя цель.' }
if ($hostUrl -ne 'http://127.0.0.1:18082') { throw 'Изменена разрешённая локальная цель.' }
if (-not $manifest.Contains('activeScanningAllowed: false')) { throw 'Манифест больше не запрещает активное сканирование.' }
if (-not $compose.Contains('127.0.0.1:18082:8081')) { throw 'Docker Compose не ограничивает публикацию порта loopback.' }
if (-not ($compose -match 'internal:\s*true')) { throw 'Compose должен содержать изолированную internal-сеть.' }
if (-not $compose.Contains("Bearer $token")) { throw 'Тестовый токен не согласован с auth-планом.' }
$plans = @{ anon = $anon; auth = $auth }
foreach ($name in $plans.Keys) {
    $body = $plans[$name]
    if (-not $body.Contains($origin) -or -not $body.Contains($pattern)) {
        throw "ZAP-план $name не согласован с разрешённой областью."
    }
    if ($body -match 'type:\s*activeScan') { throw "В план $name добавлена неразрешённая активная проверка." }
    if ($body -match 'https?://(?!app:8080)([^/\s]+)') {
        throw "ZAP-план $name указывает на посторонний хост: $($matches[1])"
    }
}
Write-Host 'Проверка контракта scan-scope.yaml / Compose / двух ZAP-планов пройдена.'
