# Error Codes Documentation

This document describes the standardized error response format and all available error codes used across the MangroveApp API.

## Error Response Format

All error responses follow this standardized structure:

```json
{
  "error": "error_category",
  "message": "Human-readable error message",
  "code": "SPECIFIC_ERROR_CODE",
  "correlation_id": "uuid",
  "retry_after": 45
}
```

### Response Fields

- `error` (required): Error category string indicating the type of error
- `message` (required): Human-readable error message describing what went wrong
- `code` (required): Specific error code for programmatic handling
- `correlation_id` (optional): Request correlation ID for tracing and debugging
- `retry_after` (optional): Number of seconds to wait before retrying (only for `rate_limit_error` and `service_unavailable`)

## Error Categories

### validation_error (400 Bad Request)

Used when the request data is invalid, malformed, or missing required fields.

**HTTP Status:** 400

**Error Codes:**
- `INVALID_PROMPT_LENGTH` - Prompt length validation failed (must be between 10 and 1000 characters)
- `MISSING_FIELD` - Required field is missing from request
- `INVALID_FORMAT` - Invalid data format or structure
- `INVALID_REQUEST` - Invalid request structure or missing request body

**Example:**
```json
{
  "error": "validation_error",
  "message": "Request must include 'message'",
  "code": "MISSING_FIELD",
  "correlation_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

### authentication_error (401 Unauthorized)

Used when authentication is required but missing or invalid.

**HTTP Status:** 401

**Error Codes:**
- `MISSING_AUTH_TOKEN` - No JWT token provided in request
- `INVALID_AUTH_TOKEN` - Token is invalid, expired, or malformed
- `TOKEN_DECODE_ERROR` - Token cannot be decoded

**Example:**
```json
{
  "error": "authentication_error",
  "message": "Valid JWT token required",
  "code": "MISSING_AUTH_TOKEN",
  "correlation_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

### authorization_error (403 Forbidden)

Used when the authenticated user does not have sufficient permissions.

**HTTP Status:** 403

**Error Codes:**
- `INSUFFICIENT_PERMISSIONS` - User lacks required permission for the requested operation

**Example:**
```json
{
  "error": "authorization_error",
  "message": "User does not have permission to create strategies",
  "code": "INSUFFICIENT_PERMISSIONS",
  "correlation_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

### rate_limit_error (429 Too Many Requests)

Used when the rate limit has been exceeded.

**HTTP Status:** 429

**Error Codes:**
- `RATE_LIMIT_EXCEEDED` - Too many requests in the time window

**Example:**
```json
{
  "error": "rate_limit_error",
  "message": "Rate limit exceeded. Maximum 10 requests per minute.",
  "code": "RATE_LIMIT_EXCEEDED",
  "correlation_id": "550e8400-e29b-41d4-a716-446655440000",
  "retry_after": 45
}
```

### internal_error (500 Internal Server Error)

Used for internal server errors, including database failures and service layer errors.

**HTTP Status:** 500

**Error Codes:**
- `DATABASE_ERROR` - Database operation failed
- `SERVICE_ERROR` - Service layer error
- `UNEXPECTED_ERROR` - Unexpected exception occurred

**Example:**
```json
{
  "error": "internal_error",
  "message": "Failed to create strategy",
  "code": "DATABASE_ERROR",
  "correlation_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

### service_unavailable (503 Service Unavailable)

Used when external services (like AI services) are temporarily unavailable.

**HTTP Status:** 503

**Error Codes:**
- `AI_SERVICE_ERROR` - AI service (OpenAI) is temporarily unavailable
- `EXTERNAL_SERVICE_ERROR` - External service is unavailable

**Example:**
```json
{
  "error": "service_unavailable",
  "message": "AI service temporarily unavailable",
  "code": "AI_SERVICE_ERROR",
  "correlation_id": "550e8400-e29b-41d4-a716-446655440000",
  "retry_after": 60
}
```

## Error Code Reference

### Validation Errors (400)

| Code | Description | When to Use |
|------|-------------|-------------|
| `INVALID_PROMPT_LENGTH` | Prompt length is outside valid range | When prompt validation fails |
| `MISSING_FIELD` | Required field is missing | When required request field is absent |
| `INVALID_FORMAT` | Data format is invalid | When data structure or format is wrong |
| `INVALID_REQUEST` | Request structure is invalid | When request body is missing or malformed |

### Authentication Errors (401)

| Code | Description | When to Use |
|------|-------------|-------------|
| `MISSING_AUTH_TOKEN` | No authentication token provided | When token is required but not present |
| `INVALID_AUTH_TOKEN` | Token is invalid or expired | When token validation fails |
| `TOKEN_DECODE_ERROR` | Token cannot be decoded | When token parsing fails |

### Authorization Errors (403)

| Code | Description | When to Use |
|------|-------------|-------------|
| `INSUFFICIENT_PERMISSIONS` | User lacks required permission | When permission check fails |

### Rate Limit Errors (429)

| Code | Description | When to Use |
|------|-------------|-------------|
| `RATE_LIMIT_EXCEEDED` | Rate limit exceeded | When request rate exceeds limits |

### Internal Errors (500)

| Code | Description | When to Use |
|------|-------------|-------------|
| `DATABASE_ERROR` | Database operation failed | When database query/transaction fails |
| `SERVICE_ERROR` | Service layer error | When business logic fails |
| `UNEXPECTED_ERROR` | Unexpected exception | When unhandled exception occurs |

### Service Unavailable Errors (503)

| Code | Description | When to Use |
|------|-------------|-------------|
| `AI_SERVICE_ERROR` | AI service unavailable | When OpenAI API is unavailable |
| `EXTERNAL_SERVICE_ERROR` | External service unavailable | When external dependency is down |

## Correlation IDs

All error responses include a `correlation_id` field when available. This ID:
- Is generated or extracted from the `X-Correlation-ID` request header
- Allows tracing requests across services
- Appears in structured logs for debugging
- Can be used to correlate error responses with log entries

## Retry After

The `retry_after` field is only included for:
- `rate_limit_error` (429) - Indicates when to retry after rate limit
- `service_unavailable` (503) - Indicates when service might be available again

Value is in seconds. Clients should wait for this duration before retrying the request.

## Using Error Responses

### Client-Side Handling

```python
# Example: Handling error responses
try:
    response = requests.post(url, json=data)
    response.raise_for_status()
except requests.HTTPError as e:
    error_data = e.response.json()
    error_code = error_data.get('code')
    error_category = error_data.get('error')
    correlation_id = error_data.get('correlation_id')
    
    if error_category == 'rate_limit_error':
        retry_after = error_data.get('retry_after', 60)
        time.sleep(retry_after)
        # Retry request
    elif error_category == 'validation_error':
        # Handle validation error
        print(f"Validation error: {error_data['message']}")
    # ... handle other error categories
```

### Error Handling in Code

Error responses are automatically formatted using the `format_error_response()` helper function from `MangroveApp.utils.error_handler`:

```python
from MangroveApp.utils.error_handler import (
    format_error_response,
    VALIDATION_ERROR,
    MISSING_FIELD
)

# Return standardized error
return format_error_response(
    VALIDATION_ERROR,
    "Request must include 'message'",
    MISSING_FIELD,
    400
)
```

## Custom Exceptions

Custom exception classes are available for programmatic error handling:

- `ValidationError` - For validation errors (400)
- `AuthenticationError` - For authentication errors (401)
- `AuthorizationError` - For authorization errors (403)
- `RateLimitError` - For rate limit errors (429)
- `InternalServerError` - For internal errors (500)
- `ServiceUnavailableError` - For service unavailable errors (503)

These exceptions automatically convert to standardized error responses when raised.

## See Also

- [API Documentation](ai-copilot-api-documentation.md)
- [Roadmap](roadmap-epics.md)
- Error handler implementation: `src/MangroveApp/utils/error_handler.py`

# Testing and Verification Guide for Error Handling

This document describes how to test and verify the standardized error handling implementation.

## Test Coverage

### Unit Tests (`tests/utils/test_error_handler.py`)

Comprehensive unit tests covering:

1. **Error Response Formatting**
   - Basic error response structure
   - Error responses with `retry_after` field
   - Correlation ID inclusion from Flask context

2. **Correlation ID Handling**
   - Retrieval when Flask context is available
   - Handling when no Flask context exists

3. **Exception Mapping**
   - `ValueError` -> validation error
   - `KeyError` -> validation error (missing field)
   - Generic `Exception` -> internal error

4. **Custom Exception Classes**
   - `ValidationError` (400)
   - `AuthenticationError` (401)
   - `AuthorizationError` (403)
   - `RateLimitError` (429) with `retry_after`
   - `InternalServerError` (500)
   - `ServiceUnavailableError` (503) with `retry_after`

5. **Error Code Constants**
   - All error categories
   - All validation error codes
   - All authentication error codes
   - All internal error codes

### Integration Tests (Updated in `tests/api/test_ai_copilot.py`)

Updated existing integration tests to verify standardized error format:

- `test_chat_invalid_session_id` - Verifies 400 error with standardized format
- `test_conversation_history_invalid_session_id` - Verifies 400 error format
- `test_chat_missing_message` - Verifies validation error format with correlation ID

## Running Tests

### Run Unit Tests

```bash
# Run error handler unit tests
docker compose exec -e OPENAI_ASSISTANT_ID="${OPENAI_ASSISTANT_ID:-test}" mangrove-app pytest tests/utils/test_error_handler.py -v

# Run all tests
docker compose exec -e OPENAI_ASSISTANT_ID="${OPENAI_ASSISTANT_ID:-test}" mangrove-app pytest -v
```

### Run Integration Tests

```bash
# Ensure services are running
docker compose up -d

# Run API integration tests (requires running services)
docker compose exec -e OPENAI_ASSISTANT_ID="${OPENAI_ASSISTANT_ID:-test}" mangrove-app pytest tests/api/test_ai_copilot.py -v
```

## Manual Verification

### 1. Test Validation Error (400)

```bash
# Test missing message field
curl -X POST http://localhost:5001/api/v1/ai-copilot/chat/invalid-session-id \
  -H "Content-Type: application/json" \
  -d '{}' | jq

# Expected response:
# {
#   "error": "validation_error",
#   "message": "Request must include 'message'",
#   "code": "MISSING_FIELD",
#   "correlation_id": "..."
# }
```

### 2. Test Internal Error (500)

```bash
# Test with invalid conversation ID (will trigger internal error)
curl -X POST http://localhost:5001/api/v1/ai-copilot/chat/00000000-0000-0000-0000-000000000000 \
  -H 'Content-Type: application/json' \
  -d '{"message": "test message"}' | jq

# Expected response:
# {
#   "error": "validation_error",
#   "message": "Conversation not found: ...",
#   "code": "MISSING_FIELD",
#   "correlation_id": "..."
# }
```

### 3. Test Service Unavailable (503)

If OpenAI service is down, AI Copilot endpoints should return:

```json
{
  "error": "service_unavailable",
  "message": "AI service temporarily unavailable",
  "code": "AI_SERVICE_ERROR",
  "correlation_id": "...",
  "retry_after": 60
}
```

### 4. Verify Correlation IDs

All error responses should include a `correlation_id`:

```bash
# Make request and check headers and response
curl -v -X POST http://localhost:5001/api/v1/ai-copilot/chat/invalid \
  -H 'Content-Type: application/json' \
  -d '{"message": "test"}'

# Response should include:
# - X-Correlation-ID header (matches request or generated)
# - correlation_id in JSON response body
```

### 5. Test Backtesting Validation Errors

```bash
# Test missing required fields
curl -X POST http://localhost:5001/api/v1/backtesting/backtest \
  -H "Content-Type: application/json" \
  -d '{}' | jq

# Expected response:
# {
#   "error": "validation_error",
#   "message": "Missing required fields: ...",
#   "code": "MISSING_FIELD",
#   "correlation_id": "..."
# }
```

### 6. Test Strategies Validation Errors

```bash
# Test missing required fields in strategy creation
curl -X POST http://localhost:5001/api/v1/strategies/strategies \
  -H "Content-Type: application/json" \
  -d '{}' | jq

# Expected response:
# {
#   "error": "validation_error",
#   "message": "Missing required fields: ...",
#   "code": "MISSING_FIELD",
#   "correlation_id": "..."
# }
```

## Verification Checklist

- [ ] All error responses have `error`, `message`, and `code` fields
- [ ] Correlation IDs are present in all error responses
- [ ] HTTP status codes match error categories (400, 401, 403, 429, 500, 503)
- [ ] `retry_after` is included for rate limit and service unavailable errors
- [ ] Error codes match expected values (MISSING_FIELD, DATABASE_ERROR, etc.)
- [ ] All endpoints return standardized format (not old `{"success": false}` format)
- [ ] Swagger documentation shows error response models

## Testing in Swagger UI

1. Navigate to `http://localhost:5001/api/v1/docs/`
2. Test endpoints with invalid data
3. Verify error responses match the documented format
4. Check that error models are documented in Swagger

## Expected Test Results

When running `pytest tests/utils/test_error_handler.py -v`, you should see:

```
tests/utils/test_error_handler.py::TestErrorResponseFormatting::test_format_error_response_basic PASSED
tests/utils/test_error_handler.py::TestErrorResponseFormatting::test_format_error_response_with_retry_after PASSED
tests/utils/test_error_handler.py::TestErrorResponseFormatting::test_format_error_response_with_correlation_id PASSED
tests/utils/test_error_handler.py::TestCorrelationID::test_get_correlation_id_no_context PASSED
tests/utils/test_error_handler.py::TestCorrelationID::test_get_correlation_id_with_context PASSED
tests/utils/test_error_handler.py::TestExceptionMapping::test_get_error_from_value_error PASSED
tests/utils/test_error_handler.py::TestExceptionMapping::test_get_error_from_key_error PASSED
tests/utils/test_error_handler.py::TestExceptionMapping::test_get_error_from_generic_exception PASSED
tests/utils/test_error_handler.py::TestCustomExceptions::test_validation_error PASSED
tests/utils/test_error_handler.py::TestCustomExceptions::test_authentication_error PASSED
tests/utils/test_error_handler.py::TestCustomExceptions::test_authorization_error PASSED
tests/utils/test_error_handler.py::TestCustomExceptions::test_rate_limit_error PASSED
tests/utils/test_error_handler.py::TestCustomExceptions::test_internal_server_error PASSED
tests/utils/test_error_handler.py::TestCustomExceptions::test_service_unavailable_error PASSED
tests/utils/test_error_handler.py::TestErrorCodes::test_error_categories PASSED
tests/utils/test_error_handler.py::TestErrorCodes::test_validation_error_codes PASSED
tests/utils/test_error_handler.py::TestErrorCodes::test_authentication_error_codes PASSED
tests/utils/test_error_handler.py::TestErrorCodes::test_internal_error_codes PASSED
```

All tests should pass, verifying the error handling implementation is correct.

## Testing Error Handling Manually

Before testing, set your API base route (or use the default `/api/v1/`):

```bash
API_PREFIX=${API_BASE_ROUTE%/:-/api/v1}  # Remove trailing slash, default to /api/v1
```

Then use `$API_PREFIX` in your curl commands below.

