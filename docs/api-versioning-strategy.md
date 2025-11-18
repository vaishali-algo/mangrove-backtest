# API Versioning Strategy

## Overview

This document outlines the API versioning strategy for Mangrove App. The strategy establishes guidelines for version management, backward compatibility, deprecation, and migration planning for future API versions.

## Current Implementation

### Version v1

**Status:** Current  
**Release Date:** Q4 2025  
**Base URL:** `http://localhost:5001/api/v1`

### API Endpoints Structure

All API endpoints follow the versioned pattern:

```
http://localhost:5001/api/v1/<domain>/<resource>
```

Where:
- `v1` = API version
- `<domain>` = Feature domain (ai-copilot, backtesting, strategies, health)
- `<resource>` = Specific endpoint

**Example endpoints:**
- `GET /api/v1/health` - Health check (versioned)
- `GET /api/v1/ai-copilot/configuration` - AI Copilot configuration
- `POST /api/v1/ai-copilot/start_new_conversation` - Create conversation
- `POST /api/v1/backtesting/backtest` - Run backtest
- `GET /api/v1/strategies/strategies` - List strategies

### Unversioned Endpoints

Certain endpoints remain unversioned for operational purposes:

- `GET /health` - Root-level health endpoint (Docker healthchecks)

## Versioning Policy

### When to Increment Version

A new major version (v2, v3, etc.) is required when:

1. **Breaking Changes to Request Format**
   - Required fields are removed
   - Existing fields change data type or validation rules
   - Request structure fundamentally changes

2. **Breaking Changes to Response Format**
   - Response fields are removed or renamed
   - Response data structure significantly changes
   - HTTP status code meanings change

3. **Breaking Changes to Endpoint Paths**
   - Endpoint paths are removed
   - Endpoint paths are significantly restructured
   - Domain organization changes

4. **Breaking Changes to Authentication/Authorization**
   - Authentication mechanism changes
   - Authorization requirements change

### What Does NOT Require Version Increment

Minor version increments (via API refinement, not shown in URL) are appropriate for:

- Adding new optional request fields
- Adding new response fields
- Adding new endpoints
- Improving error messages
- Performance optimizations
- Internal implementation changes

These changes maintain backward compatibility and do not require URL changes.

## Backward Compatibility Strategy

### Commitment

Mangrove App commits to maintaining backward compatibility within a major version (v1, v2, etc.) for a minimum of 12 months after a new version is released.

### Deprecation Timeline

When a field or endpoint becomes deprecated:

1. **Announcement Phase (Month 1-3)**
   - Deprecation notices added to API documentation
   - Developer alerts sent (when available)
   - Swagger/OpenAPI documentation updated with deprecation markers

2. **Maintenance Phase (Month 4-12)**
   - Deprecated features continue to work
   - Warnings included in API responses (via headers or response bodies)
   - Documentation emphasizes alternatives

3. **Removal Phase (Month 13+)**
   - Deprecated features removed in next major version
   - Migration guide provided for customers

### Backward Compatibility Example

**Before Migration (v1 continues working):**
```bash
curl -X POST http://localhost:5001/api/v1/ai-copilot/chat/<session_id> \
  -H 'Content-Type: application/json' \
  -d '{"message": "Your request"}'
```

**During Transition (both v1 and v2 work):**
- v1 endpoints remain available
- v2 endpoints offer improved functionality
- Customers migrate at their own pace

**Removal (v1 endpoints retired):**
- Only v2 endpoints available
- v1 users must migrate to v2

## Future Version Roadmap

### v1 (Current)

**Focus Areas:**
- API versioning infrastructure
- Health checks and service observability
- Standardized error responses
- AI Copilot conversational workflow
- Backtesting capabilities
- Strategy management

**Endpoints:**
- Health: `/api/v1/health`, `/health`
- AI Copilot: `/api/v1/ai-copilot/*`
- Backtesting: `/api/v1/backtesting/*`
- Strategies: `/api/v1/strategies/*`

### v2 (Planned - Future)

**Potential Enhancement Areas:**
- Enhanced authentication and authorization
- Webhook support for background jobs
- Batch operations (process multiple backtests)
- GraphQL query interface (alongside REST)
- Rate limiting and quota management
- Pagination and filtering standards
- Response compression
- Caching headers and ETags

**Migration Strategy (When Released):**
- Full documentation guide provided
- Migration examples and code samples
- Compatibility layer for common use cases
- Extended support period for v1

## URL Pattern Standards

### Current v1 Pattern

```
/api/v1/<domain>/<resource>/<action>
```

**Examples:**
- `GET /api/v1/ai-copilot/configuration` - Get configuration
- `POST /api/v1/ai-copilot/start_new_conversation` - Create resource
- `GET /api/v1/ai-copilot/conversations/<id>/history` - Get sub-resource
- `POST /api/v1/backtesting/backtest` - Execute action

### Future Pattern Enhancements (v2+)

Proposed improvements for future versions:

- Cleaner collection resource names (e.g., `/api/v2/conversations` instead of `/api/v2/ai-copilot/conversations`)
- Consistent HTTP verb usage
- Standardized filtering: `?filter[status]=active`
- Standardized pagination: `?page=2&per_page=50`
- Standardized sorting: `?sort=-created_at`

## Documentation and Communication

### API Documentation Updates

When versioning changes occur:

1. **README.md** - Update quickstart examples
2. **docs/ai-copilot-api-documentation.md** - Update endpoint references
3. **Swagger/RESTX Docs** - Auto-updated at `/api/v1/docs/`
4. **Migration Guide** - Create when introducing breaking changes

### Change Communication

- Deprecation notices in API responses
- Email notifications to registered API consumers (future feature)
- Blog post or release notes for major versions
- Slack/Discord channel announcements (if applicable)

## Implementation Notes

### Current Setup

The current v1 implementation uses Flask-RESTX with:

- **Prefix:** `/api/v1` (configured in `src/MangroveApp/__init__.py`)
- **Documentation:** `/api/v1/docs/` (Swagger UI)
- **Health Check:** `/health` (root level, unversioned)

### Deployment Consistency

To ensure versioning works across environments:

1. Development: API available at `http://localhost:5001/api/v1`
2. Docker: API available at `http://mangrove-app:5001/api/v1`
3. Production: API available at `https://api.mangrove-technologies.ai/v1` (or similar)

## Migration Guide Template (For Future Use)

When creating v2 or later, use this template:

```markdown
# Migration Guide: v1 to v2

## What's Changed

[List breaking changes]

## Migration Steps

1. [Step 1]
2. [Step 2]
3. [Validation step]

## Examples

### Before (v1)
\`\`\`bash
curl -X POST http://localhost:5001/api/v1/...
\`\`\`

### After (v2)
\`\`\`bash
curl -X POST http://localhost:5001/api/v2/...
\`\`\`

## Support

[Contact/support information]
```

## Related Documents

- `docs/ai-copilot-api-documentation.md` - Full API reference
- `README.md` - Quick start guide
- `docs/commit-message-format.md` - Development conventions

## Success Criteria

The API versioning strategy is considered successful when:

- All endpoints properly versioned with v1 prefix
- Documentation clearly indicates API version
- Tests reference versioned endpoints
- Swagger documentation accessible at versioned path
- Breaking changes identified and documented
- Deprecation timeline established and communicated
