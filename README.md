# GraphQL Response Readability Fix (Sentry SDK)

## 🧩 Problem
When using the Sentry SDK with the `requests` library, the SDK’s `StdlibIntegration` reads the HTTP response body in order to detect GraphQL errors. This consumes the underlying response stream, making `requests.Response.json()` return an empty result — breaking applications that need to read GraphQL response payloads.

## ✅ What I changed
### File updated
- `basecode/sentry_sdk/integrations/stdlib.py`

### Fix summary
When the SDK reads the response body for GraphQL error detection, it now preserves the full response stream so the calling application can still read it later.

This is done by:
- Reading the response bytes once
- Wrapping them in a `io.BytesIO` buffer
- Restoring the buffer to:
  - `rv.read`
  - `rv.fp` and `rv._fp` (used internally by urllib3/requests)
- Ensuring length/chunk metadata is kept consistent (`rv.length`, `rv.chunked`, `rv.chunk_left`)

## ✅ How to verify
Run the included test script:

```bash
python test_graphql_response.py
```

It should output:

```
PASSED: Response body is readable and correct after SDK processing.
```

## 🧪 Additional note
This fix ensures that SDK instrumentation (for GraphQL error capture) does not interfere with the normal behavior of HTTP clients like `requests`.
