from flask import Flask, jsonify
from flask_cors import CORS
from flask_restx import Api, Resource
from .domains.strategies import strategies_bp
from .domains.strategies.routes import ns as strategies_ns
from .domains.ai_copilot.routes import ai_copilot_bp, ns as ai_copilot_ns
from .domains.backtesting import backtesting_bp
from .domains.backtesting.routes import ns as backtesting_ns
from .domains.backtesting.routes import jobs_ns as backtest_job_ns
from .domains.indicators.routes import ns as indicators_ns
from .health import get_health_status, create_health_model
from .utils.structured_logger import setup_structured_logging
from .utils.middleware import register_correlation_id_middleware
from .utils.error_handler import (
    MangroveAppError,
    format_error_response,
    get_error_from_exception,
    INTERNAL_ERROR,
    UNEXPECTED_ERROR
)
import os

def create_app():
    app = Flask(__name__)
    app.config.from_object('MangroveApp.config.Config')

    # Initialize structured logging
    environment = app.config.get('ENVIRONMENT', os.getenv('ENVIRONMENT', os.getenv('FLASK_ENV', 'production')))
    setup_structured_logging(
        name="MangroveApp",
        environment=environment,
    )
    
    # Register correlation ID middleware
    register_correlation_id_middleware(app)
    
    # Register global error handlers
    @app.errorhandler(MangroveAppError)
    def handle_mangrove_error(error: MangroveAppError):
        """Handle custom MangroveApp errors."""
        response, status_code = error.to_response()
        return jsonify(response), status_code
    
    @app.errorhandler(ValueError)
    def handle_value_error(error: ValueError):
        """Handle ValueError as validation error."""
        category, message, code, status = get_error_from_exception(error)
        response, status_code = format_error_response(category, message, code, status)
        return jsonify(response), status_code
    
    @app.errorhandler(404)
    def handle_not_found(error):
        """Handle 404 Not Found errors."""
        response, status_code = format_error_response(
            "validation_error",
            "Resource not found",
            "RESOURCE_NOT_FOUND",
            404
        )
        return jsonify(response), status_code
    
    @app.errorhandler(500)
    def handle_internal_error(error):
        """Handle unexpected 500 errors."""
        response, status_code = format_error_response(
            INTERNAL_ERROR,
            "An unexpected error occurred",
            UNEXPECTED_ERROR,
            500
        )
        return jsonify(response), status_code

    # Get API base route from configuration
    api_base_route = app.config.get('API_BASE_ROUTE', '/api/v1/')
    # Remove trailing slash for RESTX prefix
    api_prefix = api_base_route.rstrip('/')
    # Swagger docs path includes trailing slash for proper routing
    docs_path = api_base_route.rstrip('/') + '/docs/'
    
    # Create unified Flask-RESTX API
    api = Api(
        app,
        version='1.0',
        title='Mangrove Trading Platform API',
        description='Complete API for Mangrove trading strategies, AI copilot, and backtesting',
        doc=docs_path,
        prefix=api_prefix,
        # Use simple custom template to rename "Models" to "Data Models"
        template='swagger-ui.html'
    )

    # Create health model and namespace
    health_model = create_health_model(api)
    health_ns = api.namespace('health', description='Health check endpoints')
    
    @health_ns.route('')
    class Health(Resource):
        @health_ns.marshal_with(health_model)
        def get(self):
            """Unified health check endpoint for the entire application."""
            return get_health_status(), 200

    # Register namespaces
    api.add_namespace(health_ns)
    api.add_namespace(ai_copilot_ns)
    api.add_namespace(backtesting_ns)
    api.add_namespace(backtest_job_ns)
    api.add_namespace(strategies_ns)
    api.add_namespace(indicators_ns)

    # Register blueprints with the unified API
    app.register_blueprint(strategies_bp, url_prefix='/strategies')
    app.register_blueprint(ai_copilot_bp, url_prefix='/ai-copilot')
    app.register_blueprint(backtesting_bp, url_prefix='/backtesting')
    
    # Register health endpoint at root level for Docker healthcheck
    @app.route('/health')
    def root_health():
        """Root-level health endpoint for Docker healthcheck compatibility."""
        from flask import jsonify
        return jsonify(get_health_status()), 200
    
    CORS(app)
    
    # Load signals from database into in-memory SIGNALS_METADATA
    try:
        from MangroveApp.domains.indicators.services import load_signals_metadata
        load_signals_metadata()
        print("Signals loaded from database into SIGNALS_METADATA")
    except Exception as e:
        print(f"Warning: Failed to load signals on startup: {str(e)}")
        # App will continue with empty SIGNALS_METADATA
    
    # Initialize vector database with documents (one-time seeding on startup)
    try:
        from MangroveApp.domains.ai_copilot.rag.vector_db import init_vector_db
        inserted_count = init_vector_db()
        if inserted_count > 0:
            print(f"Vector database seeded with {inserted_count} documents")
        else:
            print("Vector database already seeded")
    except Exception as e:
        print(f"Warning: Failed to initialize vector database on startup: {str(e)}")
        # App will continue without vector database
    
    print("App created with Flask-RESTX API documentation at:")
    print(f"- Complete API: http://localhost:5001{docs_path}")
    print(f"- Health endpoint: http://localhost:5001/health (root) and http://localhost:5001{api_prefix}/health (versioned)")
    print("Blueprints registered.")

    return app