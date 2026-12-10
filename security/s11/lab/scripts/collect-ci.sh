set -euo pipefail
mkdir -p evidence .trivy-cache
workdir="$(pwd)"
docker run --rm -v /var/run/docker.sock:/var/run/docker.sock -v "$workdir:/workspace" -w /workspace anchore/syft:v1.57.1 \
  demo-sbom:ci -o 'cyclonedx-json@1.7=/workspace/evidence/image.cdx.json'
docker run --rm -v "$workdir:/workspace" -v "$workdir/.trivy-cache:/trivy-cache" -w /workspace aquasec/trivy:0.76.2 \
  --cache-dir /trivy-cache fs --scanners vuln --format json --output evidence/sca.json src/DemoSbom.Api
docker run --rm -v /var/run/docker.sock:/var/run/docker.sock -v "$workdir:/workspace" -v "$workdir/.trivy-cache:/trivy-cache" -w /workspace aquasec/trivy:0.76.2 \
  --cache-dir /trivy-cache image --scanners vuln --format json --output evidence/image-scan.json demo-sbom:ci
docker run --rm -v "$workdir:/workspace" -v "$workdir/.trivy-cache:/trivy-cache" -w /workspace aquasec/trivy:0.76.2 \
  --cache-dir /trivy-cache sbom --scanners vuln --format json --output evidence/sbom-sca.json evidence/image.cdx.json
sha256sum evidence/*.json > evidence/report-sha256.txt
