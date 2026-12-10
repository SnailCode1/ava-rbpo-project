[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)]
    [ValidateSet('before','after')]
    [string]$Stage
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Push-Location $root

function Check-Exit([string]$Action) {
    if ($LASTEXITCODE -ne 0) { throw ("{0}: код завершения {1}" -f $Action, $LASTEXITCODE) }
}

try {
    foreach ($tool in @('docker')) {
        if (-not (Get-Command $tool -ErrorAction SilentlyContinue)) {
            throw "Команда $tool не обнаружена. Проверьте Docker Desktop / Linux Engine."
        }
    }
    & (Join-Path $PSScriptRoot 'check-scope.ps1')
    if (-not $?) { throw 'Проверка области завершилась ошибкой.' }
    $gitCommit = 'unversioned-archive' 
    $gitDirty = $null
    if ((Test-Path .git) -and (Get-Command git -ErrorAction SilentlyContinue)) {
        $gitCommit = (git rev-parse HEAD).Trim()
        Check-Exit 'git rev-parse HEAD'
        $gitDirty = -not [string]::IsNullOrWhiteSpace((git status --porcelain | Out-String).Trim())
        Check-Exit 'git status'
    }

    $env:BUILD_REVISION = $gitCommit
    Write-Host "S12 $Stage : сборка приложения, commit=$gitCommit, dirty=$gitDirty"
    docker compose up -d --build app loopback
    Check-Exit 'docker compose up'

    $healthy = $false
    for ($i = 0; $i -lt 25; $i++) {
        try {
            $reply = Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:18082/health' -TimeoutSec 2
            if ($reply.StatusCode -eq 200) { $healthy = $true; break }
        } catch { Start-Sleep -Seconds 1 }
    }
    if (-not $healthy) { throw 'Приложение не ответило /health: проверьте docker compose logs app.' }

    & (Join-Path $PSScriptRoot 'smoke.ps1') -ExpectFixed:($Stage -eq 'after')
    if (-not $? -or $LASTEXITCODE -ne 0) { throw 'Локальная HTTP-проверка не прошла.' }

    foreach ($scan in @('zap-anon','zap-auth')) {
        Write-Host "Запуск ZAP: $scan"
        docker compose --profile scan run --rm $scan
        Check-Exit $scan
    }

    $folder = Join-Path $root ('evidence/' + $Stage)
    New-Item -ItemType Directory -Path $folder -Force | Out-Null
    $hashes = @{}
    foreach ($name in @('anon.json','auth.json')) {
        $source = Join-Path $root ('zap/reports/' + $name)
        if (-not (Test-Path $source)) { throw "ZAP не создал $source" }
        $target = Join-Path $folder $name
        Copy-Item -LiteralPath $source -Destination $target -Force
        $hashes[$name] = (Get-FileHash -Algorithm SHA256 -LiteralPath $target).Hash
    }

    $cid = (docker compose ps -q app)
    Check-Exit 'docker compose ps'
    if (-not $cid) { throw 'Не найден контейнер приложения.' }
    $appImageId = (docker inspect --format '{{.Image}}' $cid)
    Check-Exit 'docker inspect app'
    $zapImage = if ($env:ZAP_IMAGE) { $env:ZAP_IMAGE } else { 'zaproxy/zap-stable' }
    $zapImageId = (docker image inspect --format '{{.Id}}' $zapImage)
    Check-Exit 'docker image inspect zap'

    $sourcePaths = @('src/LabDast.Api/Program.cs', 'compose.yaml', 'zap/openapi.yaml', 'zap/plan-anon.yaml', 'zap/plan-auth.yaml')
    $sourceHashes = @{}
    foreach ($path in $sourcePaths) {
        $sourceHashes[$path] = (Get-FileHash -Algorithm SHA256 -LiteralPath (Join-Path $root $path)).Hash
    }
    $info = [ordered]@{
        stage = $Stage
        capturedAtUtc = (Get-Date).ToUniversalTime().ToString('o')
        gitCommit = $gitCommit
        gitWorkingTreeDirty = $gitDirty
        appImageId = $appImageId
        zapImageReference = $zapImage
        zapImageId = $zapImageId
        dockerComposeVersion = ((docker compose version) | Out-String).Trim()
        sourceSha256 = $sourceHashes
        reportSha256 = $hashes
        scanScope = 'http://app:8080/(health|api/.*)'
        authMode = 'Bearer demo token (test only)'
        note = 'Scanner reports are raw ZAP output; decisions must be verified manually. No release gate at S12.'
    }
    $info | ConvertTo-Json -Depth 8 | Set-Content -Path (Join-Path $folder 'run-info.json') -Encoding UTF8
    Write-Host "Готово: $folder"
    Write-Host 'Следующий шаг: .\scripts\read-alerts.ps1 -Stage ' $Stage
} catch {
    Write-Error ('Сбор свидетельств не завершён: ' + $_.Exception.Message)
    exit 1
} finally {
    Remove-Item Env:BUILD_REVISION -ErrorAction SilentlyContinue
    Pop-Location
}
