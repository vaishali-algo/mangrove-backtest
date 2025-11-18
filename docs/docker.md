# MangroveApp Docker Setup

This guide describes how to run MangroveApp entirely inside Docker using the bundled PostgreSQL service and the new multi-table schema defined in `scripts/mangrove_schema.sql`.

## 1. Prerequisites
- Docker Desktop or Docker Engine 24+
- Docker Compose v2 (bundled with Docker Desktop)

## 2. Configure Environment Variables
1. Copy the provided template and adjust values as needed:
   ```bash
   cp environment-copy.txt .env
   ```
2. At minimum the following variables must be set in `.env`:
   ```env
   DB_HOST=postgres          # override to localhost only when running outside Docker
   DB_PORT=5432
   DB_NAME=mangrove_db
   DB_USER=postgres
   DB_PASSWORD=postgres

   OPENAI_KEY=...
   GCP_PROJECT=...
   ```
3. Additional values (OpenAI assistant/vector store IDs, strategy directory, etc.) can remain from the template or be customised per environment.

> **Tip:** Keep Docker-specific values in `.env`. If you also run the app locally outside Docker, create a `.env.local` (ignored by git) that overrides `DB_HOST=localhost` and any other machine-specific settings.

## 3. Start the Stack
```bash
docker compose up -d --build
```

The first startup will:
- Build the `mangrove-app` image using the root `Dockerfile`.
- Launch PostgreSQL (`postgres:15-alpine`).
- Automatically execute `scripts/mangrove_schema.sql` inside the database (mounted via `/docker-entrypoint-initdb.d/`).
- Start the Flask application once PostgreSQL reports healthy.

Once running, the API entrypoint is <http://localhost:5001>. Open the RESTX Swagger UI at the path configured by `API_BASE_ROUTE` in your `.env` file (defaults to <http://localhost:5001/api/v1/docs/>) to explore namespaces.

## 4. Verify the Services
Run the health check and AI Copilot smoke tests:

```bash
# (Temporary) health check used by Docker
curl -i http://localhost:5001/backtesting/health   # expect 404 until dedicated endpoint is added

# AI Copilot workflow (configure API_BASE_ROUTE if needed)
API_PREFIX=${API_BASE_ROUTE%/}  # Remove trailing slash
curl -s http://localhost:5001${API_PREFIX}/ai-copilot/configuration | jq
curl -s -X POST http://localhost:5001${API_PREFIX}/ai-copilot/start_new_conversation | jq
curl -s -X POST http://localhost:5001${API_PREFIX}/ai-copilot/chat/<SESSION_ID> \
  -H 'Content-Type: application/json' \
  -d '{"message": "..."}' | jq
curl -s http://localhost:5001${API_PREFIX}/ai-copilot/conversations/<SESSION_ID>/history | jq

# Note: The API_BASE_ROUTE environment variable (default `/api/v1/`) controls the versioning path.
```

The application logs are written to `logs/`

## 5. Example Docker Commands

### Basic Operations
```bash
# Start services in detached mode
docker compose up -d

# Start services and rebuild images
docker compose up -d --build

# Stop services
docker compose down

# Stop services and remove volumes (WARNING: deletes database data)
docker compose down -v

# View running containers
docker compose ps

# View logs (all services)
docker compose logs

# View logs for specific service
docker compose logs mangrove-app
docker compose logs postgres

# Follow logs in real-time
docker compose logs -f

# Restart a specific service
docker compose restart mangrove-app
```

### Rebuilding and Cleanup
```bash
# Rebuild images without cache
docker compose build --no-cache

# Rebuild specific service
docker compose build --no-cache mangrove-app

# Remove all stopped containers, unused networks, and dangling images
docker system prune

# Remove all unused images, containers, networks, and volumes (WARNING: aggressive cleanup)
docker system prune -a --volumes

# Remove specific image
docker rmi <image_id>

# Remove all unused images
docker image prune -a
```

### Database Access
```bash
# Connect to PostgreSQL container
docker compose exec postgres psql -U postgres -d mangrove_db

# Execute SQL file
docker compose exec -T postgres psql -U postgres -d mangrove_db < scripts/mangrove_schema.sql

# Backup database
docker compose exec postgres pg_dump -U postgres mangrove_db > backup.sql

# Restore database
docker compose exec -T postgres psql -U postgres -d mangrove_db < backup.sql
```

### Application Container
```bash
# Execute command in application container
docker compose exec mangrove-app bash

# Run Python script in container
docker compose exec mangrove-app python examples/signals_demo.py

# Run tests in container
docker compose exec mangrove-app pytest tests/unit/test_signals_data_layer.py -v

# View environment variables
docker compose exec mangrove-app env
```

### Troubleshooting
```bash
# Check container status and health
docker compose ps

# Inspect container configuration
docker compose config

# View resource usage
docker stats

# Check Docker disk usage
docker system df

# Remove orphaned containers
docker compose down --remove-orphans
```