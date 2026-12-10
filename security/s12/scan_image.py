import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--stage', default='after')
    parser.add_argument('--syft', default='syft')
    parser.add_argument('--trivy', default='trivy')
    parser.add_argument('--gitleaks', default='gitleaks')
    args = parser.parse_args()
    if not args.stage.replace('-', '').isalnum():
        parser.error('Invalid stage')
    source = json.loads((HERE / 'evidence/product' / args.stage / 'run-info.json').read_text())
    out = HERE / 'evidence/integrated'
    out.mkdir(parents=True, exist_ok=True)
    info = {'started_utc': datetime.now(timezone.utc).isoformat(),
            'image_id': source['app_image_id'], 'commands': []}

    def run(name, argv, allowed=(0,), filename=None):
        argv = [str(x) for x in argv]
        result = subprocess.run(argv, cwd=ROOT, capture_output=True)
        (out / (name + '.log')).write_bytes(result.stdout + result.stderr)
        info['commands'].append({'step': name, 'argv': argv, 'exit_code': result.returncode})
        (out / 'run-info.json').write_bytes(json.dumps(info, indent=2).encode())
        if result.returncode not in allowed:
            raise RuntimeError(f'{name}: exit {result.returncode}')
        if filename:
            (out / filename).write_bytes(result.stdout)
        print(name, 'OK', flush=True)
        return result.stdout.decode('utf-8', errors='replace').strip()

    git = ['git', '-c', 'safe.directory=' + ROOT.as_posix()]
    info['commit'] = run('commit', [*git, 'rev-parse', 'HEAD'])
    info['refs'] = run('refs', [*git, 'show-ref'])
    info['tools'] = {
        'syft': run('syft-version', [args.syft, 'version']),
        'trivy': run('trivy-version', [args.trivy, '--version']),
        'gitleaks': run('gitleaks-version', [args.gitleaks, 'version']),
        'bandit': run('bandit-version', [sys.executable, '-m', 'bandit', '--version'])}
    image = info['image_id']
    run('packages', ['docker', 'run', '--rm', '--network', 'none', '--entrypoint', 'python',
                      image, '-m', 'pip', 'freeze', '--exclude', 'ava-club-service'],
        filename='requirements-runtime.txt')
    run('sbom', [args.syft, 'docker:' + image, '-o', 'cyclonedx-json@1.7=' + str(out / 'image.cdx.json')])
    with tempfile.TemporaryDirectory(prefix='s12-sca-') as tmp:
        Path(tmp, 'requirements.txt').write_bytes((out / 'requirements-runtime.txt').read_bytes())
        run('sca', [args.trivy, 'fs', '--scanners', 'vuln', '--format', 'json',
                    '--output', out / 'sca.json', tmp])
    run('image-scan', [args.trivy, 'image', '--image-src', 'docker', '--scanners', 'vuln',
                       '--format', 'json', '--output', out / 'image-scan.json', image])
    run('sbom-sca', [args.trivy, 'sbom', '--scanners', 'vuln', '--format', 'json',
                     '--output', out / 'sbom-sca.json', out / 'image.cdx.json'])
    run('bandit', [sys.executable, '-m', 'bandit', '-r', 'product/src', 'product/migrations',
                   'security/s12/app.py', '-c', 'security/s09/bandit.yaml', '-f', 'json',
                   '-o', out / 'bandit.json'], allowed=(0, 1))
    info['source_sha256'] = {}
    with tempfile.TemporaryDirectory(prefix='s12-secrets-') as tmp:
        paths = [p for p in (ROOT / 'product').rglob('*')
                 if p.is_file() and not any(x in ['__pycache__', '.pytest_cache', '.ruff_cache']
                                           for x in p.parts)] + [HERE / 'app.py']
        for path in paths:
            relative = path.relative_to(ROOT)
            info['source_sha256'][relative.as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
            destination = Path(tmp) / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, destination)
        common = ['--redact=100', '--no-banner', '--report-format=json']
        run('secrets-files', [args.gitleaks, 'dir', tmp, *common,
                             '--report-path=' + str(out / 'secrets-files.json')], allowed=(0, 1))
    run('secrets-history', [args.gitleaks, 'git', '.', '--log-opts=--all --full-history -- product',
                           '--redact=100', '--no-banner', '--report-format=json',
                           '--report-path=' + str(out / 'secrets-history.json')], allowed=(0, 1))
    info['trivy_database_after_scan'] = run('trivy-db', [args.trivy, '--version'])
    info['finished_utc'] = datetime.now(timezone.utc).isoformat()
    info['artifact_sha256'] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                               for p in out.iterdir() if p.is_file() and p.name != 'run-info.json'}
    (out / 'run-info.json').write_bytes(json.dumps(info, indent=2).encode())


if __name__ == '__main__':
    main()
