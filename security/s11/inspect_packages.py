import argparse
import json
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--stage', required=True)
    parser.add_argument('--trivy', default='trivy')
    args = parser.parse_args()
    if not args.stage.replace('-', '').isalnum():
        parser.error('Invalid stage')
    out = ROOT / 'security/s11/evidence/product' / args.stage
    image = json.loads((out / 'run-info.json').read_text())['image_id']
    commands = []

    def run(name, argv, stdout_file=None):
        result = subprocess.run(argv, capture_output=True)
        (out / (name + '.log')).write_bytes(result.stdout + result.stderr)
        commands.append({'step': name, 'argv': argv, 'exit_code': result.returncode})
        (out / 'inspection-commands.json').write_text(json.dumps(commands, indent=2), encoding='utf-8')
        if result.returncode:
            raise RuntimeError(name)
        if stdout_file:
            (out / stdout_file).write_bytes(result.stdout)

    run('image-packages', [args.trivy, 'image', '--image-src', 'docker', '--scanners', 'vuln',
                          '--list-all-pkgs', '--format', 'json', '--output',
                          str(out / 'image-packages.json'), image])
    code = '''import os,json
locations=[]
embedded=[]
for directory, dirs, files in os.walk('/'):
    if directory in ['/proc','/sys','/dev']:
        dirs[:]=[]
        continue
    for name in files + dirs:
        if 'setuptools' in name.lower():
            locations.append(os.path.join(directory,name))
    for name in files:
        if not name.endswith(('.cdx.json','.spdx.json','.cdx','.spdx')):
            continue
        path=os.path.join(directory,name)
        try:
            with open(path) as stream:
                document=json.load(stream)
            found=[{'name':c.get('name'),'version':c.get('version') or c.get('versionInfo')}
                   for c in document.get('components',document.get('packages',[]))
                   if c.get('name')=='setuptools']
            if found:
                embedded.append({'path':path,'components':found})
        except (ValueError,OSError):
            pass
print(json.dumps({'locations':locations,'embedded':embedded},indent=2))
'''
    run('embedded-inspection', ['docker', 'run', '--rm', '--user', '0', '--network', 'none',
                                '--entrypoint', 'python', image, '-c', code], 'inspection.json')
    result = json.loads((out / 'inspection.json').read_text())
    (out / 'embedded-sbom.json').write_text(json.dumps(result['embedded'], indent=2), encoding='utf-8')
    (out / 'setuptools-locations.json').write_text(json.dumps(result['locations'], indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
