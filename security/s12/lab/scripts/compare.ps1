$root = Split-Path -Parent $PSScriptRoot
$before = Join-Path $root 'evidence/before/run-info.json'
$after = Join-Path $root 'evidence/after/run-info.json'
if (-not (Test-Path $before) -or -not (Test-Path $after)) {
    throw 'Нужны реальные evidence/before и evidence/after. Запустите collect.ps1 для обеих стадий.'
}
$b = Get-Content $before -Raw | ConvertFrom-Json
$a = Get-Content $after -Raw | ConvertFrom-Json
Write-Host 'Привязка к версиям:'
Write-Host ('before: commit={0} | appImage={1} | ZAP={2}' -f $b.gitCommit, $b.appImageId, $b.zapImageId)
Write-Host ('after : commit={0} | appImage={1} | ZAP={2}' -f $a.gitCommit, $a.appImageId, $a.zapImageId)
if ($b.appImageId -eq $a.appImageId) { Write-Warning 'Image ID одинаковый: сборка не отразила изменение или исходное состояние не менялось.' }
if ($b.zapImageId -ne $a.zapImageId) { Write-Warning 'Образ ZAP изменился: динамику нужно интерпретировать с учётом разных версий инструмента.' }
if ($b.scanScope -ne $a.scanScope) { Write-Warning 'Область проверки изменилась.' }
& (Join-Path $PSScriptRoot 'read-alerts.ps1') -Stage before
& (Join-Path $PSScriptRoot 'read-alerts.ps1') -Stage after
Write-Host 'Исчезновение alert не равно доказанному исправлению: проверьте HTTP-заголовок и охват /api/orders.'
