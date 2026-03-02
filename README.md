# Fix: Preserve GraphQL response body after Sentry SDK processing

## What changed

The `StdlibIntegration` in `basecode/sentry_sdk/integrations/stdlib.py` reads the response body for GraphQL endpoints to detect and report GraphQL errors.

However, the original implementation consumed the response stream by calling `rv.read()` and only patched `rv.read`, which left the underlying `fp` stream drained. As a result, downstream code (e.g., `requests.Response.json()`) could no longer access the response body, causing empty responses.

### The fix

When the integration reads the response bytes, it now:

- Stores the read bytes in a `BytesIO` buffer.
- Patches **both**:
  - `rv.read` (the high-level read method)
  - `rv.fp` (the underlying file-like object used by `requests/urllib3`)

This ensures that consumers can still read the full response body normally after Sentry processes it.

## How to verify

Run the provided test script:

```bash
python test_graphql_response.py
```

Expected output:

```
PASSED: Response body is readable and correct after SDK processing.
```

## Why this matters

Applications using `requests` to call GraphQL endpoints expect to parse the response body (e.g., `response.json()`). If Sentry consumes the HTTP stream internally, it breaks that behavior and can cause unexpected failures.

This change keeps Sentry’s error-capture behavior while preserving the response semantics for the application.
