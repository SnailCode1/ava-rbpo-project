import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from importlib.metadata import distributions

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--stage', choices=['before', 'after', 'ci'], required=True)
    parser.add_argument('--gitleaks', default='gitleaks')
    parser.add_argument('--dll-dir', help='Optional DLL directory for bundled Windows Python')
    args = parser.parse_args()
    ci_run = args.stage == 'ci'
    history_ref = 'HEAD' if ci_run else '--all'
    gitleaks_finding_code = 10 if ci_run else 1
    os.chdir(ROOT)
    output = ROOT / 'security/s09/evidence' / args.stage
    output.mkdir(parents=True, exist_ok=True)
    gitleaks = shutil.which(args.gitleaks)
    if not gitleaks:
        parser.error('Gitleaks executable not found')

    def git(*arguments):
        return subprocess.check_output(['git', *arguments]).decode('utf-8').strip()

    manifest = {}
    files = subprocess.check_output(
        ['git', 'ls-files', '-z', '--cached', '--others', '--exclude-standard']
    ).decode('utf-8').split('\0')
    scanned = sorted({f for f in files if f and not f.startswith('security/s09/evidence/')})
    for name in scanned:
        path = ROOT / name
        if path.is_file():
            manifest[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    info = {
        'started_utc': datetime.now(timezone.utc).isoformat(),
        'commit': git('rev-parse', 'HEAD'),
        'status': git('status', '--porcelain'),
        'refs': git('show-ref'),
        'reachable_commits': git('rev-list', '--count', history_ref),
        'python': sys.version,
        'gitleaks': subprocess.check_output([gitleaks, 'version']).decode().strip(),
        'bandit': subprocess.check_output([sys.executable, '-m', 'bandit', '--version']).decode().strip(),
        'source_sha256': manifest,
        'commands': [],
    }

    def run(name, command, allowed=(0, 1), cwd=ROOT):
        result = subprocess.run(command, cwd=cwd, capture_output=True)
        (output / (name + '.log')).write_bytes(result.stdout + result.stderr)
        info['commands'].append({'name': name, 'argv': command, 'exit_code': result.returncode})
        (output / 'run-info.json').write_text(
            json.dumps(info, indent=2, ensure_ascii=False), encoding='utf-8'
        )
        if result.returncode not in allowed:
            raise RuntimeError(f'{name} failed: exit {result.returncode}; see log')

    run('bandit', [sys.executable, '-m', 'bandit', '-r', 'product/src', 'product/migrations',
                   '-c', 'security/s09/bandit.yaml', '-f', 'json', '-o', str(output / 'bandit.json')])
    if ci_run and json.loads((output / 'bandit.json').read_text(encoding='utf-8'))['errors']:
        raise RuntimeError('Bandit skipped files due to scan errors; see bandit.json')

    common = ['--redact=100', '--no-banner', '--report-format=json',
              f'--exit-code={gitleaks_finding_code}']
    allowed_gitleaks = (0, gitleaks_finding_code)
    run('gitleaks-history', [gitleaks, 'git', '.', f'--log-opts=--full-history {history_ref}',
                            *common, '--report-path=' + str(output / 'gitleaks-history.json')],
        allowed=allowed_gitleaks)
    with tempfile.TemporaryDirectory(prefix='ava-s09-') as snapshot:
        for name in manifest:
            destination = Path(snapshot) / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, destination)
        run('gitleaks-files', [gitleaks, 'dir', snapshot, *common,
                              '--report-path=' + str(output / 'gitleaks-files.json')],
            allowed=allowed_gitleaks)
    if not ci_run:
        test_code = 'import pytest; raise SystemExit(pytest.main(["--tb=short", "--junitxml=' + (
            output / 'tests.xml'
        ).as_posix() + '"]))'
        if args.dll_dir:
            test_code = 'import os; dll = os.add_dll_directory(' + repr(args.dll_dir) + '); ' + test_code
        run('tests', [sys.executable, '-c', test_code], allowed=(0,), cwd=ROOT / 'product')
    (output / 'environment.txt').write_text(
        '\n'.join(sorted(f'{d.metadata["Name"]}=={d.version}' for d in distributions())) + '\n',
        encoding='utf-8',
    )
    info['finished_utc'] = datetime.now(timezone.utc).isoformat()
    info['artifact_sha256'] = {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in output.iterdir() if path.is_file() and path.name != 'run-info.json'
    }
    (output / 'run-info.json').write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding='utf-8')
    print(f'Completed {args.stage}; see {output.relative_to(ROOT)}/run-info.json')


if __name__ == '__main__':
    main()
