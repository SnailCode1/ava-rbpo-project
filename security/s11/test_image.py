import argparse
import json
from pathlib import Path
import subprocess
import time
import uuid


ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--stage', required=True)
    args = parser.parse_args()
    if not args.stage.replace('-', '').isalnum():
        parser.error('Invalid stage')
    out = ROOT / 'security/s11/evidence/product' / args.stage
    info = json.loads((out / 'run-info.json').read_text(encoding='utf-8'))
    suffix = uuid.uuid4().hex[:12]
    network = 's11-test-' + suffix
    database = 's11-db-' + suffix
    commands = []

    def run(name, cmd, check=True):
        result = subprocess.run([str(x) for x in cmd], capture_output=True)
        (out / (name + '.log')).write_bytes(result.stdout + result.stderr)
        commands.append({'step': name, 'argv': [str(x) for x in cmd], 'exit_code': result.returncode})
        (out / 'test-commands.json').write_text(json.dumps(commands, indent=2), encoding='utf-8')
        if check and result.returncode:
            raise RuntimeError(f'{name}: exit {result.returncode}')
        return result

    run('test-network', ['docker', 'network', 'create', network])
    try:
        run('test-postgres', ['docker', 'run', '-d', '--name', database, '--network', network,
                             '-e', 'POSTGRES_PASSWORD=s11-local-test', '-e', 'POSTGRES_DB=s11',
                             'postgres:18'])
        for attempt in range(60):
            ready = subprocess.run(['docker', 'exec', database, 'pg_isready', '-U', 'postgres',
                                    '-d', 's11'], capture_output=True)
            if ready.returncode == 0:
                break
            time.sleep(1)
        else:
            raise RuntimeError('PostgreSQL did not become ready')
        script = (
            'python -m pip install --no-cache-dir -c /evidence/requirements-runtime.txt '
            '"pytest>=8.3,<9" "httpx>=0.28,<1" && '
            'python -m pip list --format=json > /evidence/test-environment.json && '
            'cd /work && python -m pytest -p no:cacheprovider '
            '--junitxml=/evidence/tests.xml'
        )
        run('tests', ['docker', 'run', '--rm', '--user', '0', '--network', network,
                      '-e', 'PYTHONDONTWRITEBYTECODE=1',
                      '-e', f'TEST_DATABASE_URL=postgresql+psycopg://postgres:s11-local-test@{database}:5432/s11',
                      '--mount', f'type=bind,source={ROOT / "product"},target=/work,readonly',
                      '--mount', f'type=bind,source={out},target=/evidence',
                      '--entrypoint', 'sh', info['image_id'], '-c', script])
    finally:
        run('test-db-remove', ['docker', 'rm', '-f', '-v', database], check=False)
        run('test-network-remove', ['docker', 'network', 'rm', network], check=False)


if __name__ == '__main__':
    main()
