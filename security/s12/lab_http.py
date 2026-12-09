import argparse
import json
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen


parser = argparse.ArgumentParser()
parser.add_argument('--stage', required=True)
parser.add_argument('--fixed', action='store_true')
args = parser.parse_args()
if not args.stage.replace('-', '').isalnum():
    parser.error('Invalid stage')
out = Path(__file__).resolve().parent / 'evidence/lab' / args.stage
out.mkdir(parents=True, exist_ok=True)
results = []
for path, headers, expected in [('/health', {}, 200),
                                ('/api/orders', {}, 401),
                                ('/api/orders', {'Authorization': 'Bearer lab-dast-training-2026'}, 200),
                                ('/api/debug/config', {}, 200)]:
    try:
        response = urlopen(Request('http://127.0.0.1:18082' + path, headers=headers), timeout=5)
    except HTTPError as error:
        response = error
    with response:
        item = {'path': path, 'request_headers': headers, 'status': response.code,
                'response_headers': dict(response.headers), 'body': response.read().decode()}
    results.append(item)
    assert item['status'] == expected
    present = {k.lower(): v for k, v in item['response_headers'].items()}.get('x-content-type-options') == 'nosniff'
    assert present == args.fixed
(out / 'http.json').write_bytes(json.dumps(results, indent=2).encode())
print('Lab HTTP checks passed')
