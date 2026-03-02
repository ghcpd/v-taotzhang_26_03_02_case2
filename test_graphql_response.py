"""
Test script to verify that HTTP responses remain readable after Sentry SDK processing.
This test checks that responses from requests to GraphQL endpoints can be properly 
read by the application after the SDK has processed them.
"""
import json
import socket
import sys
from http.server import HTTPServer, BaseHTTPRequestHandler
from threading import Thread

# Add the basecode to the path
sys.path.insert(0, "basecode")

import requests
import sentry_sdk
from sentry_sdk.integrations.stdlib import StdlibIntegration


class MockGraphQLHandler(BaseHTTPRequestHandler):
    """Simple mock server that responds to GraphQL requests with error messages."""
    
    def log_message(self, format, *args):
        # Suppress logging
        pass
    
    def do_POST(self):
        # Respond with a GraphQL error response
        response_data = {"errors": [{"message": "Test error message"}]}
        response_bytes = json.dumps(response_data).encode("utf-8")
        
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(response_bytes)))
        self.end_headers()
        self.wfile.write(response_bytes)


def get_free_port():
    """Find an available port on localhost."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(("localhost", 0))
    _, port = s.getsockname()
    s.close()
    return port


def start_mock_server():
    """Start a mock HTTP server in a background thread."""
    port = get_free_port()
    server = HTTPServer(("localhost", port), MockGraphQLHandler)
    thread = Thread(target=server.serve_forever)
    thread.daemon = True
    thread.start()
    return port


def test_response_readable_after_sdk_processing():
    """
    Test that HTTP responses can be read by the application after 
    the SDK has processed them.
    
    When making requests to GraphQL endpoints, the SDK reads the response
    to capture any errors. This test verifies that the response body
    is still accessible to the application afterward.
    """
    # Initialize Sentry SDK with stdlib integration
    sentry_sdk.init(
        dsn="https://00000000000000000000000000000000@o0.ingest.sentry.io/0",
        integrations=[StdlibIntegration()],
    )
    
    # Start mock server
    port = start_mock_server()
    
    # Expected response data
    expected_data = {"errors": [{"message": "Test error message"}]}
    
    # Make a POST request to the GraphQL endpoint
    url = f"http://localhost:{port}/graphql"
    response = requests.post(url, json={"query": "{ test }"})
    
    # Verify the response can be read properly
    try:
        actual_data = response.json()
    except Exception as e:
        print(f"FAILED: Could not read response body: {e}")
        print("The response body was not accessible after SDK processing.")
        sys.exit(1)
    
    # Verify the response data matches expected
    if actual_data != expected_data:
        print(f"FAILED: Response data mismatch")
        print(f"Expected: {expected_data}")
        print(f"Got: {actual_data}")
        sys.exit(1)
    
    print("PASSED: Response body is readable and correct after SDK processing.")
    sys.exit(0)


if __name__ == "__main__":
    test_response_readable_after_sdk_processing()
