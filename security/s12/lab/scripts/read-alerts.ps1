[CmdletBinding()]
param(
    [ValidateSet('before','after')]
    [string]$Stage = 'before'
)

$root = Split-Path -Parent $PSScriptRoot
foreach ($run in @('anon','auth')) {
    $path = Join-Path $root "evidence/$Stage/$run.json"
    if (-not (Test-Path $path)) {
        Write-Warning "Нет файла $path; сначала запустите collect.ps1"
        continue
    }
    try { $report = Get-Content -LiteralPath $path -Raw -Encoding UTF8 | ConvertFrom-Json }
    catch { Write-Error "Не удалось разобрать JSON $path"; continue }
    Write-Host "=== $Stage / $run ==="
    $alerts = @($report.site | ForEach-Object { $_.alerts } | Where-Object { $null -ne $_ })
    if ($alerts.Count -eq 0) { Write-Host 'В отчёте нет alert (это не означает полного покрытия).'; continue }
    $alerts | ForEach-Object {
        $id = if ($_.pluginid) { $_.pluginid } else { $_.alertRef }
        $title = if ($_.name) { $_.name } else { $_.alert }
        [PSCustomObject]@{
            Rule = $id
            Risk = $_.riskdesc
            Alert = $title
            Instances = @($_.instances).Count
        }
    } | Format-Table -AutoSize
}
