param()
$ErrorActionPreference = 'Stop'
Set-Location (Resolve-Path (Join-Path $PSScriptRoot '..'))
foreach ($stage in @('before','after')) {
    $dir = "reports/$stage"
    if (-not (Test-Path "$dir/run-info.json")) {
        Write-Warning "Нет реального прогона '$stage'; сравнение неполно."
        continue
    }
    $metadata = Get-Content "$dir/run-info.json" -Raw | ConvertFrom-Json
    Write-Host "`n=== $stage ==="
    Write-Host "Commit: $($metadata.commit)"
    Write-Host "Image ID: $($metadata.image_id)"
    foreach ($name in @('sca.json','image-scan.json','sbom-sca.json')) {
        $path = "$dir/$name"
        $report = Get-Content $path -Raw | ConvertFrom-Json
        $allFindings = @($report.Results | ForEach-Object { $_.Vulnerabilities } | Where-Object { $null -ne $_ })
        $newtonsoft = @($allFindings | Where-Object { $_.PkgName -eq 'Newtonsoft.Json' -and $_.VulnerabilityID -eq 'CVE-2024-21907' })
        $drawing = @($allFindings | Where-Object { $_.PkgName -eq 'System.Drawing.Common' -and $_.VulnerabilityID -eq 'CVE-2021-24112' })
        Write-Host "$name : всего=$($allFindings.Count), Newtonsoft=$($newtonsoft.Count), Drawing=$($drawing.Count)"
    }
}
Write-Host "`nСравните scope, версии DB и исходники: ноль находок не означает автоматическую безопасность."
