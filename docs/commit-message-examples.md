# Commit Message Format Reference

This document describes the commit message format used in MangroveApp, following the [Conventional Commits](https://www.conventionalcommits.org/) specification. A Husky `commit-msg` hook runs automatically (via `npm install`'s `prepare` script) and blocks commits that do not comply, printing a helpful reminder of the required format.

## Format

```
<type>(<scope>): <subject>
```

Where:
- **type** - Required. One of the valid types below
- **scope** - Optional. Component or area of the codebase affected
- **subject** - Required. Short description of the change

## Valid Types

| Type | Description | Example |
|------|-------------|---------|
| `feat` | New feature | `feat(ai-copilot): add state machine integration` |
| `fix` | Bug fix | `fix(backtesting): resolve calculation error` |
| `docs` | Documentation changes | `docs(readme): update setup instructions` |
| `style` | Code style changes (formatting, whitespace) | `style: format code with black` |
| `refactor` | Code refactoring (no bug fix or feature) | `refactor(strategies): reorganize strategy loader` |
| `perf` | Performance improvements | `perf(database): optimize query performance` |
| `test` | Adding or modifying tests | `test(api): add integration tests` |
| `chore` | Build/tooling changes | `chore: update dependencies` |
| `ci` | CI/CD configuration changes | `ci: fix commitlint workflow` |
| `revert` | Reverting a previous commit | `revert: revert previous feature` |

## Valid Scopes

Based on the MangroveApp project structure, the following scopes are commonly used:

### Domain Scopes

| Scope | Description | Example |
|-------|-------------|---------|
| `ai-copilot` | AI Copilot domain (strategy creation, conversations) | `feat(ai-copilot): add state machine` |
| `backtesting` | Backtesting engine | `fix(backtesting): correct performance calculation` |
| `strategies` | Strategy management and registry | `feat(strategies): add new strategy type` |
| `indicators` | Technical indicators and signals | `perf(indicators): optimize SMA calculation` |
| `positions` | Position and order management | `fix(positions): correct order status tracking` |
| `wallets` | Wallet integration and management | `feat(wallets): add MetaMask support` |
| `users` | User management and authentication | `feat(users): add user registration` |

### Infrastructure Scopes

| Scope | Description | Example |
|-------|-------------|---------|
| `docker` | Docker containerization | `feat(docker): add docker-compose setup` |
| `ci` | Continuous Integration | `ci: fix GitHub Actions workflow` |
| `config` | Configuration files | `fix(config): correct database URL` |
| `api` | API endpoints and routing | `feat(api): add new endpoint` |
| `database` | Database schema and migrations | `feat(database): add conversations table` |
| `tests` | Test infrastructure | `test: add unit test framework` |
| `docs` | Documentation | `docs: update API documentation` |

### General Scopes

| Scope | Description | Example |
|-------|-------------|---------|
| `readme` | README file updates | `docs(readme): add Docker instructions` |
| `deps` | Dependency updates | `chore(deps): update flask to 3.0` |
| `logging` | Logging infrastructure | `feat(logging): add structured logging` |

## Rules

1. **Type is required** and must be lowercase
2. **Type must be one** of the valid types listed above
3. **Subject is required** and cannot be empty
4. **Subject cannot end** with a period (`.`)
5. **Total header length** (type + scope + subject) must be <= 72 characters
6. **Scope is optional** but recommended for clarity
7. **Scope should be lowercase** with hyphens (kebab-case)

## Examples

### Valid Commit Headers

```
feat(ai-copilot): add state machine integration
fix(backtesting): resolve calculation error in returns
docs(readme): update Docker setup instructions
style: format code with black formatter
refactor(strategies): reorganize strategy loader
perf(database): optimize query performance
test(api): add integration tests for endpoints
chore(deps): update pandas to 2.0
ci: fix commitlint configuration
revert: revert previous feature commit
```

### Invalid Commit Headers

```
invalid commit message          # Missing type
Added docker support            # Missing type colon
FEAT: add docker               # Type must be lowercase
feature: add docker            # Invalid type (should be 'feat')
feat:                          # Empty subject
feat: added docker support.    # Subject ends with period
fix bug                        # Missing colon after type
feat: This is a very long commit message that exceeds the maximum allowed length of 72 characters
```

## Benefits

Following this format provides:

- **Clear commit history** - Easy to understand what changed and why
- **Automated changelogs** - Tools can generate release notes automatically
- **Better collaboration** - Team members can quickly scan commit history
- **Automated versioning** - Semantic versioning based on commit types
- **CI/CD integration** - GitHub Actions and other tools can parse commits

## Testing

Test your commit message locally:

```bash
echo "feat(ai-copilot): add state machine" | npx commitlint
```

Or validate the last commit:

```bash
git log -1 --pretty=format:"%s" | npx commitlint
```

## Resources

- [Conventional Commits Specification](https://www.conventionalcommits.org/)
- [Commitlint Documentation](https://commitlint.js.org/)
- [Semantic Versioning](https://semver.org/)





# Commit Message Examples

This document contains real examples from the MangroveApp project that follow the Conventional Commits format.

## Epic 1 Story 1.4: API Versioning

```
chore(api): implement api versioning with /api/v1 prefix (#9)

- Update all routes to follow /api/v1/<domain> pattern
- Implement configurable API_BASE_ROUTE from environment
- Update Swagger documentation and tests

Completes Epic 1 Story 1.4
Closes #9
```

**What changed:**
- Added `API_BASE_ROUTE` environment configuration
- Updated RESTX prefix to use `/api/v1` dynamically
- Modified all tests to use configurable routes
- Updated documentation with new paths
- All 63 tests passing

---

## Epic 1 Story 1.3: Standardized Error Responses

```
chore(api): finalize standardized error responses (#8)

- Convert AI Copilot endpoints to ns.response for consistent schemas
- Document shared error handling and update env template
- Refresh unit/integration tests for standardized responses

Completes Epic 1 Story 1.3
Closes #8
```

---

## Epic 1 Story 1.2: Structured Logging

```
refactor(logging): complete migration to structured logging (#7)

- Migrate all services/managers/positions modules to get_structured_logger
- Update roadmap to reflect completed migrations
- Restore ENVIRONMENT build arg in docker-compose.yml

Completes Epic 1 Story 1.2
Closes #7
```

---

## Epic 5 Story 5.11: Index All Existing Signals and Specs

```
feat(rag): implement vectorization and vector database seeding (#76)

- Add OpenAIEmbedder with L2 normalization and text truncation
- Implement VectorizerService for batch document vectorization
- Add VectorDocumentRepository for vector storage and search
- Seed 27 documents at app startup via init_vector_db()
- Update SQL schema with all document types (signal, state, state_machine, etc)
- Add 19 comprehensive unit tests (all passing, 385 total tests pass)

Completes Epic 5 Story 5.11

Closes #76
```

**What changed:**
- Created `vectorization.py` with OpenAIEmbedder and VectorizerService
- Created `vector_db.py` with VectorDocumentRepository and init_vector_db()
- Implemented L2 normalization of embeddings using numpy
- Added text truncation at 8,191 characters with warning logging
- Fixed brittle path handling using environment variables
- Updated SQL constraint to support all document types
- Successfully seeded vector database with 27 embedded documents

---

## Notes

- Use `chore` for infrastructure and configuration changes
- Use `refactor` for code reorganization without new features
- Use `feat` for new features like RAG vectorization
- Always include the issue number in parentheses after subject
- Keep body bullets brief and focused (2-3 lines max per bullet)
- End with "Completes Epic X Story Y.Z" and "Closes #X"
- Reference commitlint.config.js for validation rules
