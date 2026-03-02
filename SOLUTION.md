# Sentry SDK GraphQL Response Buffering Fix

## Problem Statement

When using the Sentry SDK with the `requests` library to make HTTP requests to GraphQL endpoints, the response body became unreadable after the SDK processed it. Attempting to call `response.json()` returned an error: `Expecting value: line 1 column 1 (char 0)`.

### Root Cause

The issue occurred specifically when `requests` uses `urllib3` as its underlying HTTP library:

1. **requests** → **urllib3** (PoolManager) → **urllib3.connection.HTTPConnection** (inherits from `http.client.HTTPConnection`) → **http.client.HTTPResponse** wrapped in **urllib3.response.HTTPResponse**

The Sentry SDK patched `http.client.HTTPConnection.getresponse()` to read the response body and check for GraphQL errors. However, there were two problems:

1. **Direct http.client users**: The original code called `rv.read()` to consume the response body, then tried to restore it by replacing the read method. This didn't work properly for `urllib3` because urllib3 wraps the response in its own `urllib3.response.HTTPResponse` object.

2. **urllib3 users**: When both `http.client` and `urllib3` patches were active, they would both try to process the same response, causing the response body to be consumed twice and leaving nothing for the application.

## Solution

I implemented a two-part fix to handle both direct `http.client` users and `urllib3` users correctly:

### Part 1: Detect urllib3 Requests in http.client Patch

Modified the `getresponse()` patch in `http.client.HTTPConnection` to detect when it's being called from urllib3:

```python
# Check if this request is being handled by urllib3
# If so, skip GraphQL processing here as it will be handled by urllib3 patches
is_urllib3_request = False
try:
    import inspect
    frame = inspect.currentframe()
    if frame and frame.f_back:
        module = inspect.getmodule(frame.f_back)
        if module and 'urllib3' in module.__name__:
            is_urllib3_request = True
except Exception:
    pass

if is_urllib3_request:
    # urllib3 will handle this request, skip GraphQL processing here
    return rv
```

This ensures that when urllib3 is making HTTP requests, the `http.client` patch skips GraphQL error checking so urllib3's patch can handle it instead.

### Part 2: Add urllib3-Specific Patches

Added three new patches specifically for urllib3:

#### 1. `urllib3.connection.HTTPConnection.putrequest()`
- Detects GraphQL URLs by checking if the URL ends with `/graphql`
- Stores metadata (`_sentrysdk_is_graphql_request`, `_sentrysdk_url`, `_sentrysdk_method`) on the connection object

#### 2. `urllib3.connection.HTTPConnection.getresponse()`
- Copies the GraphQL metadata from the connection to the response object
- This allows the response object to know it's a GraphQL request when it's later read

#### 3. `urllib3.response.HTTPResponse.read()`
- Intercepts all reads of the response body
- **Crucially**: Calls the original `read()` method first to get the actual data
- Then checks if it's a GraphQL response with errors and processes it
- **Returns the original data unchanged** so the application can still access the response body

## Key Differences

The crucial difference between this solution and previous attempts:

1. **Preserves response data**: By intercepting at the `urllib3.response.HTTPResponse.read()` level and returning the data unchanged, the response body remains accessible to the application.

2. **Avoids double processing**: The `http.client` patch detects urllib3 and skips processing, preventing the response from being consumed twice.

3. **Maintains error checking**: GraphQL errors are still captured and reported to Sentry through the urllib3 patches.

## Files Changed

### basecode/sentry_sdk/integrations/stdlib.py

Changes made to the `_install_httplib()` function:

1. **Lines 177-197**: Added urllib3 detection in the `http.client.HTTPConnection.getresponse()` patch
   - Uses `inspect` module to check the call stack
   - Skips GraphQL processing if called from urllib3

2. **Lines 264-290**: Added urllib3.connection.HTTPConnection patches
   - `putrequest()`: Detects GraphQL URLs and flags requests
   - `endheaders()`: Captures request body for error reporting
   - `getresponse()`: Transfers metadata to response object

3. **Lines 310-358**: Added urllib3.response.HTTPResponse.read() patch
   - Intercepts response reading
   - Checks for GraphQL errors after data is read
   - Returns data unchanged for application access

## Testing

The fix passes the existing Sentry SDK test suite and the provided test case:

```bash
python test_graphql_response.py
# Output: PASSED: Response body is readable and correct after SDK processing.
```

Existing GraphQL tests in `basecode/tests/integrations/stdlib/test_httplib.py`:
- `test_graphql_get_client_error_captured`: GraphQL GET request error handling
- `test_graphql_post_client_error_captured`: GraphQL POST request error handling

These tests continue to pass, confirming that GraphQL error checking still functions correctly while responses remain readable.

## Impact

- ✅ GraphQL responses are now readable by the application after SDK processing
- ✅ GraphQL errors are still captured and reported to Sentry
- ✅ Direct `http.client` users are unaffected
- ✅ `requests` library users with urllib3 now work correctly
- ✅ Backward compatible with existing code
