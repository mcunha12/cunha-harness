# Serve a pasta atual em 127.0.0.1:QA_PORT, com Cache-Control no-store, para o render nunca pegar componente velho; rode atrás do portless.
import http.server, os
class H(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()
http.server.ThreadingHTTPServer(('127.0.0.1', int(os.environ.get('QA_PORT', '8766'))), H).serve_forever()
