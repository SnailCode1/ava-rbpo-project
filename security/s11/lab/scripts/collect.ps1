
param(
    [Parameter(Mandatory)]
    [ValidateSet('before', 'after')]
    [string] $Stage
)
$ErrorActionPreference = 'Stop'
Set-Location (Resolve-Path (Join-Path $PSScriptRoot '..'))

function Require-Program([string] $name) {
    if (-not (Get-Command $name -ErrorAction SilentlyContinue)) {
        throw "Отсутствует программа '$name'. Проверьте PATH и установку."
    }
}
function Check-Exit([string] $step) {
    if ($LASTEXITCODE -ne 0) { throw "Сбой шага '$step' (exit code $LASTEXITCODE). Не объявляйте результат успешным." }
}
@('git', 'dotnet', 'docker', 'syft', 'trivy') | ForEach-Object { Require-Program $_ }
$revision = (git rev-parse --verify HEAD).Trim(); Check-Exit 'git rev-parse'
$dirty = @((git status --porcelain)); Check-Exit 'git status'
if ($dirty.Count -gt 0) {
    throw "Рабочее дерево содержит незакоммиченные изменения. Сначала зафиксируйте исходный код и packages.lock.json: $($dirty -join ', ')"
}
$root = (Get-Location).Path
$folder = Join-Path $root ("reports/" + $Stage)
New-Item -ItemType Directory -Force -Path $folder | Out-Null
$image = "demo-sbom:$Stage"

Write-Host "[1/7] SDK, restore, tests. Revision $revision"
$dotnetVersion = (dotnet --version).Trim(); Check-Exit 'dotnet --version'
dotnet restore 'tests/DemoSbom.Tests/DemoSbom.Tests.csproj'; Check-Exit 'dotnet restore'
dotnet test 'tests/DemoSbom.Tests/DemoSbom.Tests.csproj' -c Release --no-restore --logger 'trx;LogFileName=s11-tests.trx' --results-directory $folder
Check-Exit 'dotnet test'

Write-Host "[2/7] Docker image $image"
docker build --build-arg "BUILD_REVISION=$revision" -t $image .; Check-Exit 'docker build'
$imageId = (docker image inspect $image --format '{{.Id}}').Trim(); Check-Exit 'docker image inspect'
$repoDigests = (docker image inspect $image --format '{{json .RepoDigests}}').Trim(); Check-Exit 'docker image inspect RepoDigests'

Write-Host '[3/7] CycloneDX SBOM of the same image'
$sbom = Join-Path $folder 'image.cdx.json'
syft $image -o "cyclonedx-json@1.7=$sbom"; Check-Exit 'syft image'

Write-Host '[4/7] SCA from NuGet lock graph'
trivy fs --scanners vuln --format json --output (Join-Path $folder 'sca.json') 'src/DemoSbom.Api'
Check-Exit 'trivy fs'

Write-Host '[5/7] Image vulnerabilities'
trivy image --scanners vuln --format json --output (Join-Path $folder 'image-scan.json') $image
Check-Exit 'trivy image'

Write-Host '[6/7] Scan of third-party CycloneDX (comparison, may differ)'
trivy sbom --scanners vuln --format json --output (Join-Path $folder 'sbom-sca.json') $sbom
Check-Exit 'trivy sbom'

Write-Host '[7/7] Record real metadata and result hashes'
$toolVersions = [ordered]@{
    dotnet = $dotnetVersion
    docker = (docker --version) -join "`n"
    syft = (syft version) -join "`n"
    trivy = (trivy --version) -join "`n"
}
$files = @('image.cdx.json', 'sca.json', 'image-scan.json', 'sbom-sca.json', 's11-tests.trx')
$digests = [ordered]@{}
foreach ($file in $files) {
    $item = Join-Path $folder $file
    if (-not (Test-Path $item)) { throw "Ожидаемый результат $file отсутствует" }
    $digests[$file] = (Get-FileHash $item -Algorithm SHA256).Hash.ToLowerInvariant()
}
$record = [ordered]@{
    stage = $Stage
    timestamp_utc = [DateTime]::UtcNow.ToString('o')
    commit = $revision
    git_worktree_clean_at_start = $true
    image_tag = $image
    image_id = $imageId
    repo_digests_as_reported = $repoDigests
    tools = $toolVersions
    files_sha256 = $digests
    note = 'Actual commands executed on this machine; no release decision is made by this script.'
}
$record | ConvertTo-Json -Depth 10 | Set-Content (Join-Path $folder 'run-info.json') -Encoding utf8
Write-Host "Успешно созданы реальные результаты в $folder. Image ID: $imageId"
