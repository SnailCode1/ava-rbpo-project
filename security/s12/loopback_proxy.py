from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os


class Handler(BaseHTTPRequestHandler):
    def forward(self):
        connection = HTTPConnection('app', int(os.environ['UPSTREAM_PORT']), timeout=10)
        try:
            length = int(self.headers.get('Content-Length', '0'))
            body = self.rfile.read(length) if length else None
            headers = {key: value for key, value in self.headers.items()
                       if key.lower() not in {'host', 'connection', 'transfer-encoding'}}
            connection.request(self.command, self.path, body, headers)
            response = connection.getresponse()
            data = response.read()
            self.send_response_only(response.status)
            for key, value in response.getheaders():
                if key.lower() not in {'content-length', 'transfer-encoding', 'connection'}:
                    self.send_header(key, value)
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        except OSError:
            self.send_error(502)
        finally:
            connection.close()

    do_GET = forward
    do_POST = forward


ThreadingHTTPServer(('0.0.0.0', 8081), Handler).serve_forever()
