# Test Suite Optimization

## Overview

The test suite is optimized using pytest markers to allow selective test execution. This enables fast feedback during development while maintaining comprehensive testing in CI/CD.

## Test Categories

Tests are categorized into 4 markers:

- **`@pytest.mark.fast`**: Fast unit tests (<0.1s, mocked dependencies)
  - Entity models, validation logic, exception handling
  - Mocked utility functions
  - No I/O operations
  - **~70 tests, runs in <1s**

- **`@pytest.mark.slow`**: Slow tests (0.1-5s, database operations)
  - Real database CRUD operations
  - Data layer tests
  - API endpoint tests with database
  - **~103 tests, runs in ~2-3min with fast tests**

- **`@pytest.mark.integration`**: Integration tests (>5s, full workflows)
  - End-to-end API workflows
  - External service calls (OpenAI API)
  - Complete user scenarios
  - **~4 tests, runs in ~1min**

- **`@pytest.mark.performance`**: Performance and profiling tests
  - Load testing, benchmarks
  - **Currently none defined**

## Test Suite Selection

### Environment Variable

Set `TEST_SUITE` environment variable to control which tests run:

```bash
export TEST_SUITE=fast     # Default for local development
export TEST_SUITE=slow     # Includes database tests
export TEST_SUITE=integration  # All except performance
export TEST_SUITE=performance  # Only performance tests
export TEST_SUITE=all      # Everything (default for PRs)
```

### Command Line

Override via pytest command line:

```bash
pytest --test-suite=fast          # Fast tests only
pytest --test-suite=slow          # Fast + slow tests
pytest --test-suite=integration   # Fast + slow + integration
pytest --test-suite=all           # All tests
```

## Usage

### Local Development (Fast Feedback)

```bash
# Quick check before commit (~1s)
pytest --test-suite=fast

# Full validation before push (~3min)
pytest --test-suite=slow
```

### CI/CD

**Push to dev/main:**
- Runs `TEST_SUITE=fast` (default)
- Quick validation in ~30s
- Catches obvious breaks

**Pull Request:**
- Runs `TEST_SUITE=all`
- Full validation including integration tests
- Ensures nothing breaks before merge

### Pre-commit Hook

Husky pre-commit hook runs fast tests only:

```bash
# Automatically runs on git commit
TEST_SUITE=fast pytest --tb=short -q
```

## Test Execution Times

| Suite | Tests | Time | Use Case |
|-------|-------|------|----------|
| `fast` | 122 | ~1s | Pre-commit, rapid iteration |
| `slow` | 173 | ~3min | Pre-push, local validation |
| `integration` | 177 | ~5min | PR validation |
| `all` | 177 | ~5min | PR validation, release |

## Marking New Tests

When adding new tests, mark them appropriately:

```python
import pytest

@pytest.mark.fast
class TestEntityModel:
    """Fast unit tests with mocked dependencies."""
    def test_creation(self):
        # Pure logic, no I/O
        pass

@pytest.mark.slow
class TestDataLayer:
    """Tests with database operations."""
    def test_create_record(self, test_db_conn):
        # Real database interaction
        pass

@pytest.mark.integration
class TestAPIWorkflow:
    """End-to-end workflow tests."""
    def test_complete_flow(self):
        # Full API workflow with external services
        pass
```

## GitHub Actions Workflow

The `.github/workflows/tests.yaml` automatically selects the appropriate suite:

- **Push events**: `TEST_SUITE=fast` (unless overridden)
- **Pull requests**: `TEST_SUITE=all` (unless overridden)
- **Manual runs**: Can override via `TEST_SUITE` environment variable

## Known Issues

- **Flaky Integration Tests**: Tests that call external APIs (OpenAI) may occasionally timeout or fail due to rate limiting. These tests pass when run individually but may fail in full suite runs. This is expected behavior.

## Implementation Details

- **Configuration**: `pyproject.toml` defines markers
- **Logic**: `tests/conftest.py` implements `pytest_collection_modifyitems()`
- **Default**: Tests default to `TEST_SUITE=fast` if not specified
- **Husky**: `.husky/pre-commit` uses fast suite for pre-commit checks
- **CI/CD**: `.github/workflows/tests.yaml` uses appropriate suite per event type

## Benefits

1. **Fast Feedback**: Developers get sub-second feedback on most code changes
2. **Efficient CI/CD**: Push events run quickly, PRs get full validation
3. **Resource Management**: Database-heavy tests run only when needed
4. **Developer Experience**: No waiting for slow tests during rapid iteration
5. **Comprehensive Coverage**: Still run all tests before merge

