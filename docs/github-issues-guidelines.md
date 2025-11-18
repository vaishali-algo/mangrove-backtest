# GitHub Issues Guidelines

This document defines standards for creating GitHub issues in the MangroveApp project. Issues follow a simple, focused format that emphasizes clarity and actionability.

---

## Issue Format

All issues follow this structure:

**Title:** `Epic X, Story X.Y: <Action-oriented description>`

**Labels:** `epic-X`, plus 1-2 category labels

**Body:**
```
Implement Epic X, Story X.Y: [Description]

[Optional: Brief context if needed]

**Tasks:**
- [ ] Task 1
- [ ] Task 2
- [ ] Task 3

[Optional: Goals or additional context]

**Reference:** Epic X, Story X.Y from docs/[relevant-doc].md
```

---

## Title Format

**Pattern:** `Epic X, Story X.Y: <Clear description of what will be done>`

**Examples:**
- `Epic 4, Story 4.4: Integrate Signal Bank with AI Copilot`
- `Epic 2, Story 2.9: Database Connection Pooling and Query Optimization`
- `Epic 7, Story 7.1: Update Main README`

**Rules:**
- Must include Epic number and Story number
- Clear, action-oriented description (what will be accomplished)
- Keep it concise

---

## Labels

Every issue must have:
- **One epic label:** `epic-0` through `epic-8`
- **One or two category labels** from:
  - `refactoring` - Code reorganization without new features
  - `testing` - Tests and test infrastructure
  - `documentation` - Documentation changes
  - `infrastructure` - Infrastructure and configuration
  - `performance` - Performance improvements
  - `monitoring` - Metrics and monitoring
  - `authorization` - Authorization and access control
  - `api` - API endpoints and routing
  - `organization` - Code organization and structure
  - `signals` - Signal library and indicator work
  - `ai-copilot` - AI Copilot feature work
  - `housekeeping` - Cleanup and maintenance
  - `deployment` - Deployment and operations tasks

Example: `epic-4` + `signals` or `epic-7` + `documentation`

---

## Body Format

### Line 1: Description (Required)

Start with the story title:
```
Implement Epic X, Story X.Y: [Description]
```

### Lines 2-N: Optional Context

If helpful, add brief context:
```
**Extracted from Story 2.6 for separate focus on performance and robustness**
```

or

```
**Tasks:**
```

(If no context needed, go straight to Tasks)

### Tasks Section (Required)

List all tasks clearly and specifically:

```
**Tasks:**
- Implement connection pooling (psycopg2.pool or pgbouncer)
- Add connection validation and health checks
- Implement auto-reconnect on connection failure
- Add connection timeout and retry logic
```

**Task Guidelines:**
- Be specific about implementation details
- Each task should be independently completable
- 3-10 tasks per story is typical
- Use sub-bullets for related subtasks if needed

### Optional Sections

For complex stories, add goals or success criteria:

```
**Performance Goals:**
- Reduce connection overhead for high-frequency operations
- Support concurrent requests without connection exhaustion
- Graceful degradation on database connection issues
```

### Reference Section (Required)

Always end with a reference:

```
**Reference:** Epic X, Story X.Y from docs/roadmap-epics.md
```

Or for new epics:
```
**Reference:** Epic X from docs/[relevant-doc].md
```

---

## Real Examples from Repository

### Simple Example
```
title: Epic 7, Story 7.1: Update Main README
labels: documentation, epic-7

Implement Epic 7, Story 7.1: Update Main README

**Tasks:**
- Document service boundaries clearly
- Update architecture snapshot with current structure
- Add service integration notes
- Document all three active domains
- Add getting started guide improvements
- Update API quickstart examples

**Reference:** Epic 7, Story 7.1 from docs/roadmap-epics.md
```

### Medium Example
```
title: Epic 4, Story 4.4: Integrate Signal Bank with AI Copilot
labels: epic-4, signals

Implement Epic 4, Story 4.4: Integrate Signal Bank with AI Copilot

**Tasks:**
- Add signal bank check to plan_signals state in state machine
- Search signal bank before generating new signals
- Reference existing signals in strategy if found (use signal name, not generate code)
- Generate new signal only if not found in bank
- Validate newly generated signal before adding to library
- Automatically add validated signals to library
- Update AI Copilot prompts to encourage signal reuse

**Reference:** Epic 4, Story 4.4 from docs/roadmap-epics.md
```

### Complex Example with Context
```
title: Epic 2, Story 2.9: Database Connection Pooling and Query Optimization
labels: epic-2, performance, refactoring

Implement Epic 2, Story 2.9: Database Connection Pooling and Query Optimization

**Extracted from Story 2.6 for separate focus on performance and robustness**

**Tasks:**
- Implement connection pooling (psycopg2.pool or pgbouncer)
- Add connection validation and health checks
- Implement auto-reconnect on connection failure
- Add connection timeout and retry logic
- Create query optimization helpers:
  - Safe parameter binding utilities
  - IN clause helpers for bulk operations
  - Pagination helpers with cursor-based pagination
  - Query performance monitoring/logging
- Add connection pool configuration (min/max connections, timeout)
- Implement connection leak detection
- Add metrics for connection pool utilization
- Document connection pool usage patterns and best practices

**Performance Goals:**
- Reduce connection overhead for high-frequency operations
- Support concurrent requests without connection exhaustion
- Graceful degradation on database connection issues
- Query performance monitoring and optimization

**Reference:** Extracted from Epic 2, Story 2.6 from docs/roadmap-epics.md
```

---

## Quick Checklist

Before creating an issue, verify:

- [ ] Title includes `Epic X, Story X.Y`
- [ ] Title describes what will be accomplished
- [ ] Labels include one `epic-X` and one category label
- [ ] Body starts with `Implement Epic X, Story X.Y:`
- [ ] Tasks are specific and actionable
- [ ] Reference section points to relevant documentation
- [ ] No unnecessary sections or templates

---

## Creating Issues from Plans

When breaking down an Epic from a plan document:

1. Use the plan document structure to identify stories
2. Create one issue per story with clear title
3. Extract tasks from the plan into the Tasks section
4. Reference the plan document in the Reference section
5. Apply appropriate labels

That's it. Keep it simple and focused.
