import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
HOST = 'http://127.0.0.1:18083'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--stage', required=True)
    image_options = parser.add_mutually_exclusive_group()
    image_options.add_argument('--fixed', action='store_true')
    image_options.add_argument('--app-image', help='Prebuilt product image with security headers')
    parser.add_argument('--zap-image', default='zaproxy/zap-stable')
    args = parser.parse_args()
    if not args.stage.replace('-', '').isalnum():
        parser.error('Invalid stage')
    out = HERE / 'evidence/product' / args.stage
    out.mkdir(parents=True, exist_ok=True)
    work = HERE / '.work' / args.stage
    work.mkdir(parents=True, exist_ok=True)
    (work / 'reports').mkdir(exist_ok=True)
    work.chmod(0o777)
    (work / 'reports').chmod(0o777)
    tokens = []
    expect_nosniff = args.fixed or args.app_image is not None
    info = {'started_utc': datetime.now(timezone.utc).isoformat(), 'commands': [],
            'scope': json.loads((HERE / 'scope.json').read_text()), 'fixed': expect_nosniff}

    def redact(data):
        for token in tokens:
            data = data.replace(token.encode(), b'REDACTED-TEST-TOKEN')
        return data

    def save():
        (out / 'run-info.json').write_bytes(json.dumps(info, indent=2).encode())

    def run(name, argv, env=None):
        result = subprocess.run([str(x) for x in argv], cwd=ROOT, env=env, capture_output=True)
        (out / (name + '.log')).write_bytes(redact(result.stdout + result.stderr))
        info['commands'].append({'step': name, 'argv': [str(x) for x in argv],
                                 'exit_code': result.returncode})
        save()
        if result.returncode:
            raise RuntimeError(f'{name}: exit {result.returncode}; see {out}')
        print(name, 'OK', flush=True)
        return result.stdout.decode('utf-8', errors='replace').strip()

    def http(path, token=None, body=None):
        headers = {'Content-Type': 'application/json'}
        if token:
            headers['Authorization'] = 'Bearer ' + token
        request = Request(HOST + path, headers=headers,
                          data=json.dumps(body).encode() if body is not None else None)
        try:
            response = urlopen(request, timeout=3)
        except HTTPError as error:
            response = error
        with response:
            data = response.read()
            return {'path': path, 'status': response.code, 'headers': dict(response.headers),
                    'body': data.decode('utf-8', errors='replace')}

    git = ['git', '-c', 'safe.directory=' + ROOT.as_posix()]
    info['commit'] = run('commit', [*git, 'rev-parse', 'HEAD'])
    info['git_status'] = run('git-status', [*git, 'status', '--porcelain'])
    info['source_sha256'] = {
        p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for base in [ROOT / 'product', HERE]
        for p in base.rglob('*')
        if p.is_file() and not any(x in ['evidence', '.work', 'lab', '__pycache__',
                                        '.pytest_cache', '.ruff_cache'] for x in p.parts)
    }
    if args.app_image is not None:
        image = args.app_image
    else:
        info['base_image_id'] = run('base-image', ['docker', 'image', 'inspect',
                                                  'ava-club-s11:after', '--format', '{{.Id}}'])
        image = 'ava-club-s12:fixed' if args.fixed else 'ava-club-s11:after'
        if args.fixed:
            run('build', ['docker', 'build', '-t', image, HERE])
    expected_image_id = run('expected-image', ['docker', 'image', 'inspect',
                                               image, '--format', '{{.Id}}'])
    compose = ['docker', 'compose', '-p', 'ava-s12', '-f', HERE / 'compose.yaml']
    compose_env = dict(os.environ, S12_APP_IMAGE=image)
    run('compose-config', [*compose, 'config'], compose_env)
    try:
        run('up', [*compose, 'up', '-d', '--force-recreate', 'app', 'loopback'], compose_env)
        for attempt in range(60):
            try:
                if http('/api/v1/health/ready')['status'] == 200:
                    break
            except OSError:
                pass
            time.sleep(1)
        else:
            raise RuntimeError('Application did not become ready')
        users = json.loads(run('seed', [*compose, 'exec', '-T', 'app', 'python', '/s12/seed.py'], compose_env))
        identity = run('container-id', [*compose, 'ps', '-q', 'app'], compose_env)
        info['app_image_id'] = run('app-image', ['docker', 'inspect', '--format', '{{.Image}}', identity])
        if info['app_image_id'] != expected_image_id:
            raise RuntimeError('DAST container is not running the selected image')
        info['zap_image_id'] = run('zap-image', ['docker', 'image', 'inspect', args.zap_image,
                                               '--format', '{{.Id}}'])
        info['zap_version'] = run('zap-version', ['docker', 'run', '--rm', '--network', 'none',
                                                 args.zap_image, 'zap.sh', '-version'])
        modes = {'anon': None}
        for role in ['client', 'employee', 'admin']:
            reply = http('/api/v1/auth/login', body={'email': f's12-{role}@example.com',
                                                    'password': 'S12-demo-password-2026'})
            assert reply['status'] == 200
            token = json.loads(reply['body'])['access_token']
            tokens.append(token)
            modes[role] = token
        checks = [http('/api/v1/auth/login', body={'email': 's12-client@example.com',
                                                  'password': 'wrong-password'}),
                  http('/api/v1/users/me', token='invalid-training-token')]
        assert all(x['status'] == 401 for x in checks)
        openapi = http('/openapi.json')
        assert openapi['status'] == 200
        (out / 'openapi.json').write_text(openapi['body'], encoding='utf-8')
        for mode, token in modes.items():
            requests = [('/api/v1/health/live', 200), ('/api/v1/health/ready', 200),
                        ('/api/v1/membership-plans', 200),
                        ('/api/v1/users/me', 401 if mode == 'anon' else 200),
                        (f'/api/v1/users/{users["client"]}',
                         401 if mode == 'anon' else 403 if mode == 'client' else 200),
                        ('/api/v1/admin/membership-plans',
                         200 if mode == 'admin' else 401 if mode == 'anon' else 403)]
            for path, expected in requests:
                reply = http(path, token)
                reply.update({'mode': mode, 'expected_status': expected})
                checks.append(reply)
                assert reply['status'] == expected, (mode, path, reply['status'])
                has_header = {k.lower(): v for k, v in reply['headers'].items()}.get('x-content-type-options') == 'nosniff'
                assert has_header == expect_nosniff, (mode, path, 'nosniff')
            plan = {'env': {'contexts': [{'name': 'product', 'urls': ['http://app:8000'],
                                         'includePaths': ['http://app:8000/api/v1/.*']}],
                            'parameters': {'failOnError': True, 'failOnWarning': True,
                                           'progressToStdout': True}},
                    'jobs': [{'type': 'requestor', 'requests': [
                        {'name': mode + '-' + str(i), 'url': 'http://app:8000' + path,
                         'method': 'GET', 'responseCode': code}
                        for i, (path, code) in enumerate(requests)]},
                        {'type': 'passiveScan-wait', 'parameters': {'maxDuration': 2}},
                        {'type': 'report', 'parameters': {'template': 'traditional-json',
                         'reportDir': '/zap/wrk/reports', 'reportFile': mode + '.json',
                         'reportTitle': 'S12 product ' + mode, 'displayReport': False}}]}
            (out / 'http.json').write_bytes(redact(json.dumps(checks, indent=2).encode()))
            plan_file = work / (mode + '.yaml')
            plan_file.write_bytes(json.dumps(plan, indent=2).encode())
            (out / plan_file.name).write_bytes(plan_file.read_bytes())
            zap_env = dict(os.environ)
            zap_env.pop('ZAP_AUTH_HEADER_VALUE', None)
            command = ['docker', 'run', '--rm', '--network', 'ava-s12_isolated',
                       '--mount', f'type=bind,source={work},target=/zap/wrk']
            if token:
                zap_env.update(ZAP_AUTH_HEADER='Authorization',
                               ZAP_AUTH_HEADER_VALUE='Bearer ' + token,
                               ZAP_AUTH_HEADER_SITE='app')
                command += ['-e', 'ZAP_AUTH_HEADER', '-e', 'ZAP_AUTH_HEADER_VALUE', '-e', 'ZAP_AUTH_HEADER_SITE']
            command += [args.zap_image, 'zap.sh', '-cmd', '-autorun', '/zap/wrk/' + mode + '.yaml']
            run('zap-' + mode, command, zap_env)
            raw = (work / 'reports' / (mode + '.json')).read_bytes()
            info.setdefault('raw_report_sha256', {})[mode] = hashlib.sha256(raw).hexdigest()
            (out / (mode + '.json')).write_bytes(redact(raw))
        (out / 'http.json').write_bytes(redact(json.dumps(checks, indent=2).encode()))
        info['finished_utc'] = datetime.now(timezone.utc).isoformat()
    finally:
        run('logs', [*compose, 'logs', '--no-color', 'app'], compose_env)
        run('down', [*compose, 'down', '--volumes'], compose_env)
        info['artifact_sha256'] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                                   for p in out.iterdir() if p.is_file() and p.name != 'run-info.json'}
        save()


if __name__ == '__main__':
    main()
