"""The built-browser check uses the same-origin API path as Vite."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from backend.scripts.check_built_offline import PreviewHandler


class PreviewProxyTests(unittest.TestCase):
    def test_only_chat_posts_are_proxied_and_outages_return_502(self):
        received = []

        class FakeBackend(BaseHTTPRequestHandler):
            def do_POST(self):
                received.append((self.path, self.rfile.read(int(self.headers['Content-Length']))))
                data = b'{"status":"clarification"}'
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *args):
                pass

        backend = ThreadingHTTPServer(('127.0.0.1', 0), FakeBackend)

        class Proxy(PreviewHandler):
            backend_port = backend.server_port

            def log_message(self, *args):
                pass

        proxy = ThreadingHTTPServer(('127.0.0.1', 0), Proxy)
        threads = [threading.Thread(target=s.serve_forever, daemon=True) for s in (backend, proxy)]
        for thread in threads:
            thread.start()
        base = f'http://127.0.0.1:{proxy.server_port}'
        payload = b'{"question":"what is the return cost?"}'
        try:
            with urlopen(Request(base + '/api/chat', data=payload, headers={'Content-Type': 'application/json'})) as response:
                self.assertEqual(response.status, 200)
                self.assertEqual(response.read(), b'{"status":"clarification"}')
            self.assertEqual(received, [('/api/chat', payload)])
            with self.assertRaises(HTTPError) as missing:
                urlopen(Request(base + '/api/other', data=b'{}'))
            self.assertEqual(missing.exception.code, 404)
            backend.shutdown()
            backend.server_close()
            with self.assertRaises(HTTPError) as unavailable:
                urlopen(Request(base + '/api/chat', data=payload))
            self.assertEqual(unavailable.exception.code, 502)
        finally:
            proxy.shutdown()
            proxy.server_close()
            if backend.fileno() != -1:
                backend.shutdown()
                backend.server_close()
            for thread in threads:
                thread.join(timeout=2)


if __name__ == '__main__':
    unittest.main()
