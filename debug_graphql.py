import json
import socket
from http.server import HTTPServer, BaseHTTPRequestHandler
from threading import Thread
import sys

# Ensure basecode is on path
sys.path.insert(0, "basecode")

import requests
import sentry_sdk
from sentry_sdk.integrations.stdlib import StdlibIntegration


class MockGraphQLHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def do_POST(self):
        response_data = {"errors": [{"message": "Test error message"}]}
        response_bytes = json.dumps(response_data).encode("utf-8")

        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(response_bytes)))
        self.end_headers()
        self.wfile.write(response_bytes)


def get_free_port():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(("localhost", 0))
    _, port = s.getsockname()
    s.close()
    return port


def start_mock_server():
    port = get_free_port()
    server = HTTPServer(("localhost", port), MockGraphQLHandler)
    thread = Thread(target=server.serve_forever)
    thread.daemon = True
    thread.start()
    return port


if __name__ == "__main__":
    sentry_sdk.init(
        dsn="https://00000000000000000000000000000000@o0.ingest.sentry.io/0",
        integrations=[StdlibIntegration()],
    )
    port = start_mock_server()
    url = f"http://localhost:{port}/graphql"
    response = requests.post(url, json={"query": "{ test }"})

    print("response.raw type", type(response.raw))
    print("raw repr", response.raw)

    # if a BytesIO buffer was attached to the patched read, inspect its position
    fp = getattr(response.raw, '_fp', None)
    if fp is not None and hasattr(fp.read, '__self__'):
        buf = fp.read.__self__
        try:
            print('patched buffer tell', buf.tell())
            print('buffer length', len(buf.getvalue()))
        except Exception as e:
            print('error inspecting buffer', e)

    # Try to access underlying original response if available
    orig = getattr(response.raw, "_original_response", None)
    print("_original_response", orig)
    if orig is not None:
        print("orig read attr", orig.read)
        # NOTE: Do not call orig.read() here; it would consume the buffer

    fp = getattr(response.raw, '_fp', None)
    print("raw._fp", fp)
    print("raw._fp is original_response?", fp is orig)
    print("raw._fp.closed", getattr(fp, 'closed', None))
    print("raw._fp.isclosed()", getattr(fp, 'isclosed', lambda: 'no attr')())

    print("raw._body", getattr(response.raw, '_body', None))
    print("raw.length_remaining", getattr(response.raw, 'length_remaining', None))
    print("raw._fp_bytes_read", getattr(response.raw, '_fp_bytes_read', None))

    print("content property", response.content)
    # inspect buffer pointer after reading
    if fp is not None and hasattr(fp.read, '__self__'):
        try:
            print('patched buffer tell after content', buf.tell())
        except Exception as e:
            print('error inspecting buffer after content', e)

    try:
        print("json() result", response.json())
    except Exception as e:
        print("json error", e)
    
    print("_content_consumed", response._content_consumed, "_content", response._content)
