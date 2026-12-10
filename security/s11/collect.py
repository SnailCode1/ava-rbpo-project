import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--stage', required=True)
    parser.add_argument('--syft', default='syft')
    parser.add_argument('--trivy', default='trivy')
    parser.add_argument('--dockerfile', default='product/Dockerfile')
    args = parser.parse_args()
    if not args.stage.replace('-', '').isalnum():
        parser.error('stage must contain only letters, numbers and hyphens')
    out = ROOT / 'security/s11/evidence/product' / args.stage
    out.mkdir(parents=True, exist_ok=True)
    info = {'started_utc': datetime.now(timezone.utc).isoformat(), 'commands': []}
    info['collector_sha256'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()

    def save():
        (out / 'run-info.json').write_text(json.dumps(info, indent=2), encoding='utf-8')

    def run(name, command, stdout_file=None, cwd=ROOT):
        result = subprocess.run([str(x) for x in command], cwd=cwd, capture_output=True)
        (out / (name + '.log')).write_bytes(result.stdout + result.stderr)
        info['commands'].append({'step': name, 'argv': [str(x) for x in command],
                                 'exit_code': result.returncode})
        save()
        if result.returncode:
            raise RuntimeError(f'{name}: exit {result.returncode}; see {out}')
        if stdout_file:
            (out / stdout_file).write_bytes(result.stdout)
        print(name, 'OK', flush=True)
        return result.stdout.decode('utf-8', errors='replace').strip()

    git = ['git', '-c', 'safe.directory=' + ROOT.as_posix()]
    info['commit'] = run('commit', [*git, 'rev-parse', 'HEAD'])
    info['status'] = run('status', [*git, 'status', '--porcelain'])
    info['source_sha256'] = {
        p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in (ROOT / 'product').rglob('*')
        if p.is_file() and not any(x in ['__pycache__', '.pytest_cache', '.ruff_cache']
                                  for x in p.parts)
    }
    info['dockerfile'] = args.dockerfile
    info['dockerfile_sha256'] = hashlib.sha256((ROOT / args.dockerfile).read_bytes()).hexdigest()
    info['tools'] = {
        'docker': run('docker-version', ['docker', 'version']),
        'syft': run('syft-version', [args.syft, 'version']),
        'trivy': run('trivy-version', [args.trivy, '--version']),
    }
    image = 'ava-club-s11:' + args.stage.lower()
    run('build', ['docker', 'build', '--pull', '-f', ROOT / args.dockerfile,
                  '-t', image, ROOT / 'product'])
    inspect = json.loads(run('inspect', ['docker', 'image', 'inspect', image], 'image-inspect.json'))[0]
    info['image_tag'] = image
    info['image_id'] = inspect['Id']
    info['repo_digests'] = inspect.get('RepoDigests', [])
    image_id = info['image_id']
    run('runtime-packages', ['docker', 'run', '--rm', '--network', 'none',
                            '--entrypoint', 'python', image_id, '-m', 'pip',
                            'list', '--format=json'], 'runtime-packages.json')
    run('freeze', ['docker', 'run', '--rm', '--network', 'none', '--entrypoint', 'python',
                   image_id, '-m', 'pip', 'freeze', '--exclude', 'ava-club-service'],
        'requirements-runtime.txt')
    run('sbom', [args.syft, 'docker:' + image_id, '-o',
                 'cyclonedx-json@1.7=' + str(out / 'image.cdx.json')])
    with tempfile.TemporaryDirectory(prefix='ava-s11-') as tmp:
        Path(tmp, 'requirements.txt').write_bytes((out / 'requirements-runtime.txt').read_bytes())
        run('sca', [args.trivy, 'fs', '--scanners', 'vuln', '--format', 'json',
                    '--output', out / 'sca.json', tmp])
    run('image-scan', [args.trivy, 'image', '--image-src', 'docker', '--scanners', 'vuln',
                       '--format', 'json', '--output', out / 'image-scan.json', image_id])
    run('sbom-sca', [args.trivy, 'sbom', '--scanners', 'vuln', '--format', 'json',
                     '--output', out / 'sbom-sca.json', out / 'image.cdx.json'])
    info['trivy_database_after_scan'] = run('trivy-db', [args.trivy, '--version'])
    info['finished_utc'] = datetime.now(timezone.utc).isoformat()
    info['artifact_sha256'] = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in out.iterdir() if p.is_file() and p.name != 'run-info.json'
    }
    save()


if __name__ == '__main__':
    main()
