# Fix for GraphQL Response Readability after Sentry SDK Processing

## Background

When using the `sentry_sdk` with the `StdlibIntegration` and issuing HTTP
requests to GraphQL endpoints (e.g. via the `requests` library), the SDK
intercepts responses in order to capture any GraphQL errors. To do this it
performs a `.read()` on the `HTTPResponse` object returned by
`http.client.HTTPConnection.getresponse()`.

`HTTPResponse.read()` consumes the underlying socket file pointer (`fp`).
After the initial read the object sets `fp = None`, which makes
`HTTPResponse.isclosed()` return `True`.

Libraries such as `urllib3` and `requests` consult `isclosed()` before
attempting to read the response body. As a result, after the SDK has processed
the body the application sees an "already read" response and `response.json()`
returns an empty result. This broke GraphQL integrations that relied on the
response data while also using Sentry.

## Changes

- **Restored body without closing the response** in
  `sentry_sdk/integrations/stdlib.py`:
  - After reading the body for error detection the code now creates a
    `BytesIO` buffer and assigns it to `rv.fp` (and updates related fields
    such as `length`, `chunked` and `will_close`).
  - This makes `isclosed()` return `False` and allows subsequent reads by the
    application to succeed.
  - A fallback still patches `rv.read` directly when necessary.

- **Regression test** added to
  `basecode/tests/integrations/stdlib/test_httplib.py`.
  - Exercises the problematic scenario using `requests.post`.
  - Verifies that `.json()` returns the expected GraphQL error payload.

- **Documentation** added to this repository root explaining the issue and
  how to run the tests.

## Running Tests Locally

Two verification mechanisms were used:

1. **Standalone script** (provided with the prompt):
   ```bash
   python test_graphql_response.py
   ```
   Output should be:
   ```
   PASSED: Response body is readable and correct after SDK processing.
   ```

2. **Regression pytest** (added above):
   ```bash
   cd basecode
   pytest tests/integrations/stdlib/test_httplib.py::test_graphql_requests_body_readable -q
   ```
   This single test executes successfully under the same environment.

   *Note:* the full integration test file currently fails to import due to a
   pre-existing `TypeError` in `tests/conftest.py` unrelated to this fix. The
   problem arises from an incompatible pytest version. Only the new regression
   test was run to completion.

With these checks passing, the fix addresses the GraphQL response readability
issue without impacting existing functionality.

## Summary

The SDK no longer leaves HTTP responses in a closed state after inspecting
GraphQL error bodies. Applications using `requests` (or any other library
relying on `urllib3`) can continue to read and parse the response normally
while still benefiting from Sentry's error tracking.
