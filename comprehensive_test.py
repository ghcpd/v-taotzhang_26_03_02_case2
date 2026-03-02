#!/usr/bin/env python
"""
Comprehensive test suite for Sentry SDK GraphQL response buffering fix.
Tests various scenarios to ensure responses remain readable after SDK processing.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'basecode'))

import json
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
import sentry_sdk
from sentry_sdk.integrations.stdlib import StdlibIntegration
import requests
import time

# Test server setup
class GraphQLHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path == '/graphql':
            content_length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(content_length)
            
            # Check if this is a GraphQL error test
            try:
                request_data = json.loads(body.decode())
                if 'error_response' in request_data:
                    # Return error response
                    response = {
                        "data": None,
                        "errors": [{"message": "Test GraphQL error", "extensions": {"code": "INTERNAL_ERROR"}}]
                    }
                else:
                    # Return success response
                    response = {"data": {"hello": "world"}}
            except (json.JSONDecodeError, KeyError):
                response = {"data": {"hello": "world"}}
            
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            response_data = json.dumps(response).encode()
            self.send_header('Content-Length', len(response_data))
            self.end_headers()
            self.wfile.write(response_data)
        else:
            self.send_response(404)
            self.end_headers()
    
    def log_message(self, format, *args):
        # Suppress log output
        pass

def start_test_server(port=8888):
    """Start a test HTTP server in a background thread."""
    server = HTTPServer(('localhost', port), GraphQLHandler)
    thread = threading.Thread(target=server.serve_forever)
    thread.daemon = True
    thread.start()
    return server

def test_graphql_response_readable():
    """Test that GraphQL responses are readable after SDK processing."""
    print("\n=== Test 1: Response readable for successful GraphQL query ===")
    
    server = start_test_server(8888)
    time.sleep(0.5)  # Give server time to start
    
    try:
        sentry_sdk.init(
            "http://examplePublicKey@localhost:8000/1",
            integrations=[StdlibIntegration(capture_graphql_errors=True)],
        )
        
        response = requests.post(
            "http://localhost:8888/graphql",
            json={"query": "{ hello }"},
            headers={"Content-Type": "application/json"},
        )
        
        # Verify response can be read
        assert response.status_code == 200
        data = response.json()
        assert data == {"data": {"hello": "world"}}
        print("✓ GraphQL successful response is readable")
        
    finally:
        server.shutdown()
        sentry_sdk.Hub.current.flush()
        sentry_sdk.Hub.current.bind_client(None)

def test_graphql_error_response_readable():
    """Test that GraphQL error responses are readable after SDK processing."""
    print("\n=== Test 2: Response readable for GraphQL error response ===")
    
    server = start_test_server(8889)
    time.sleep(0.5)  # Give server time to start
    
    try:
        sentry_sdk.init(
            "http://examplePublicKey@localhost:8000/1",
            integrations=[StdlibIntegration(capture_graphql_errors=True)],
        )
        
        response = requests.post(
            "http://localhost:8889/graphql",
            json={"query": "{ hello }", "error_response": True},
            headers={"Content-Type": "application/json"},
        )
        
        # Verify response can be read even with errors
        assert response.status_code == 200
        data = response.json()
        assert "errors" in data
        assert len(data["errors"]) > 0
        print("✓ GraphQL error response is readable")
        
    finally:
        server.shutdown()
        sentry_sdk.Hub.current.flush()
        sentry_sdk.Hub.current.bind_client(None)

def test_response_multiple_reads():
    """Test that response content can be read multiple times."""
    print("\n=== Test 3: Response content can be read multiple times ===")
    
    server = start_test_server(8890)
    time.sleep(0.5)  # Give server time to start
    
    try:
        sentry_sdk.init(
            "http://examplePublicKey@localhost:8000/1",
            integrations=[StdlibIntegration(capture_graphql_errors=True)],
        )
        
        response = requests.post(
            "http://localhost:8890/graphql",
            json={"query": "{ hello }"},
            headers={"Content-Type": "application/json"},
        )
        
        # Read content multiple times
        data1 = response.json()
        content1 = response.content
        
        # Verify second read returns same data
        content2 = response.content
        assert content1 == content2
        print(f"✓ Response content readable across multiple accesses: {data1}")
        
    finally:
        server.shutdown()
        sentry_sdk.Hub.current.flush()
        sentry_sdk.Hub.current.bind_client(None)

def test_graphql_disabled():
    """Test that SDK works correctly when GraphQL error capturing is disabled."""
    print("\n=== Test 4: Response readable when GraphQL capture is disabled ===")
    
    server = start_test_server(8891)
    time.sleep(0.5)  # Give server time to start
    
    try:
        sentry_sdk.init(
            "http://examplePublicKey@localhost:8000/1",
            integrations=[StdlibIntegration(capture_graphql_errors=False)],
        )
        
        response = requests.post(
            "http://localhost:8891/graphql",
            json={"query": "{ hello }"},
            headers={"Content-Type": "application/json"},
        )
        
        # Verify response can be read
        assert response.status_code == 200
        data = response.json()
        assert data == {"data": {"hello": "world"}}
        print("✓ Response readable with GraphQL capture disabled")
        
    finally:
        server.shutdown()
        sentry_sdk.Hub.current.flush()
        sentry_sdk.Hub.current.bind_client(None)

def main():
    print("=" * 60)
    print("Sentry SDK GraphQL Response Buffering Fix - Comprehensive Tests")
    print("=" * 60)
    
    try:
        test_graphql_response_readable()
        test_graphql_error_response_readable()
        test_response_multiple_reads()
        test_graphql_disabled()
        
        print("\n" + "=" * 60)
        print("✅ All tests PASSED!")
        print("=" * 60)
        return 0
        
    except AssertionError as e:
        print(f"\n❌ Test FAILED: {e}")
        return 1
    except Exception as e:
        print(f"\n❌ Test ERROR: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())
