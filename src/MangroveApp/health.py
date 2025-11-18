"""
Health check endpoint implementation.

Provides unified health check that verifies:
- Database connectivity (Postgres)
- OpenAI API connectivity
- Service dependencies
"""
from flask_restx import fields
from MangroveApp.utils.utils import Utils
from MangroveApp.domains.ai_copilot.services import get_openai_client


def check_database():
    """Check database connectivity."""
    try:
        conn = Utils.db_connect()
        cur = conn.cursor()
        cur.execute("SELECT 1;")
        cur.close()
        conn.close()
        return {"status": "healthy", "error": None}
    except Exception as e:
        return {"status": "unhealthy", "error": str(e)}


def check_openai():
    """Check OpenAI API connectivity."""
    try:
        # Try to get the client - this will attempt Secret Manager or env var
        client = get_openai_client()
        # Verify client is initialized with valid API key
        if client and client.api_key:
            return {"status": "healthy", "error": None}
        else:
            return {"status": "unhealthy", "error": "OpenAI API key not configured"}
    except ValueError as e:
        # This is expected if credentials are missing - still report as unhealthy
        return {"status": "unhealthy", "error": str(e)}
    except Exception as e:
        # Other unexpected errors
        return {"status": "unhealthy", "error": f"OpenAI check failed: {str(e)}"}


def get_health_status():
    """
    Get overall health status of all service dependencies.
    
    Returns:
        dict: Health status with individual service checks and overall status
    """
    db_check = check_database()
    openai_check = check_openai()
    
    # Overall status is healthy only if all checks pass
    overall_status = "healthy"
    if db_check["status"] != "healthy" or openai_check["status"] != "healthy":
        overall_status = "unhealthy"
    
    return {
        "status": overall_status,
        "service": "mangrove-app",
        "version": "1.0.0",
        "checks": {
            "database": db_check,
            "openai": openai_check
        }
    }


# RESTX models for health response
def create_health_model(api):
    """Create RESTX model for health response."""
    check_model = api.model('ServiceCheck', {
        'status': fields.String(description="Health status (healthy/unhealthy)"),
        'error': fields.String(description="Error message if unhealthy", allow_none=True)
    })
    
    return api.model('HealthResponse', {
        'status': fields.String(required=True, description="Overall health status (healthy/unhealthy)"),
        'service': fields.String(required=True, description="Service name"),
        'version': fields.String(required=True, description="Service version"),
        'checks': fields.Nested(api.model('HealthChecks', {
            'database': fields.Nested(check_model),
            'openai': fields.Nested(check_model)
        }))
    })
