"""API routes for strategies domain."""

from flask import request, Blueprint
from flask_restx import Namespace, Resource, fields
from dataclasses import asdict

from MangroveApp.domains.strategies import services
from MangroveApp.domains.strategies.domain_models import CreateStrategyRequest
from MangroveApp.utils.structured_logger import get_structured_logger
from MangroveApp.utils.error_handler import format_error_response

logger = get_structured_logger(__name__)

# Create blueprint
strategies_bp = Blueprint('strategies', __name__)

ns = Namespace('strategies', description='Strategy management')

# Flask-RESTX models
create_request_model = ns.model('CreateStrategyRequest', {
    'name': fields.String(required=True, description='Strategy name'),
    'org_id': fields.String(required=True, description='Organization ID'),
    'asset': fields.String(required=True, description='Asset symbol (e.g., BTC)'),
    'rules': fields.Raw(required=True, description='Entry/exit rules (JSON)'),
})

strategy_detail_model = ns.model('StrategyDetail', {
    'id': fields.Integer(description='Strategy ID'),
    'name': fields.String(description='Strategy name'),
    'user_id': fields.String(description='User ID (owner)'),
    'org_id': fields.String(description='Organization ID'),
    'asset': fields.String(description='Asset symbol'),
    'rules': fields.Raw(description='Rules (JSON)'),
    'created_at': fields.String(description='Creation timestamp'),
})

strategy_list_model = ns.model('StrategyListItem', {
    'id': fields.Integer(description='Strategy ID'),
    'name': fields.String(description='Strategy name'),
    'asset': fields.String(description='Asset symbol'),
    'created_at': fields.String(description='Creation timestamp'),
})

error_model = ns.model('Error', {
    'error': fields.String(),
    'message': fields.String(),
})


@ns.route('')
class StrategyListCreate(Resource):
    """List strategies and create new strategy."""
    
    @ns.doc('list_strategies')
    def get(self):
        """List all strategies for authenticated user."""
        try:
            user_id = request.headers.get('X-User-ID')
            org_id = request.headers.get('X-Org-ID')
            
            if not user_id or not org_id:
                logger.warning("Missing user_id or org_id in headers")
                return format_error_response(
                    "VALIDATION_ERROR",
                    "Missing X-User-ID or X-Org-ID headers",
                    "INVALID_REQUEST",
                    400
                )
            
            skip = request.args.get('skip', 0, type=int)
            limit = request.args.get('limit', 100, type=int)
            
            strategies = services.list_strategies(user_id, org_id, skip=skip, limit=limit)
            logger.info(f"Listed {len(strategies)} strategies for user {user_id}")
            
            return {
                'success': True,
                'strategies': [asdict(s) for s in strategies],
                'total': len(strategies),
                'skip': skip,
                'limit': limit
            }, 200
            
        except Exception as e:
            logger.error(f"Error listing strategies: {e}", exc_info=True)
            return format_error_response(
                "INTERNAL_ERROR",
                str(e),
                "SERVICE_ERROR",
                500
            )
    
    @ns.expect(create_request_model, validate=False)
    def post(self):
        """Create new strategy."""
        try:
            user_id = request.headers.get('X-User-ID')
            if not user_id:
                logger.warning("Missing user_id in headers")
                return format_error_response(
                    "VALIDATION_ERROR",
                    "Missing X-User-ID header",
                    "INVALID_REQUEST",
                    400
                )
            
            try:
                data = request.get_json()
            except Exception:
                logger.warning("Invalid JSON in request body")
                return format_error_response(
                    "VALIDATION_ERROR",
                    "Request body must be valid JSON",
                    "INVALID_REQUEST",
                    400
                )
            
            if not data:
                logger.warning("Empty request body")
                return format_error_response(
                    "VALIDATION_ERROR",
                    "Request body must contain JSON data",
                    "INVALID_REQUEST",
                    400
                )
            
            # Validate required fields
            required = ['name', 'org_id', 'asset', 'rules']
            missing = [f for f in required if f not in data]
            if missing:
                logger.warning(f"Missing fields: {missing}")
                return format_error_response(
                    "VALIDATION_ERROR",
                    f"Missing required fields: {', '.join(missing)}",
                    "MISSING_FIELD",
                    400
                )
            
            # Create request
            req = CreateStrategyRequest(
                name=data['name'],
                org_id=data['org_id'],
                asset=data['asset'],
                rules=data['rules']
            )
            
            # Create strategy
            result = services.create_strategy(user_id, req)
            logger.info(f"Strategy created: {result.name}")
            
            return {
                'success': True,
                'strategy': asdict(result)
            }, 201
            
        except ValueError as e:
            logger.warning(f"Validation error: {e}")
            return format_error_response(
                "VALIDATION_ERROR",
                str(e),
                "INVALID_REQUEST",
                400
            )
        except Exception as e:
            logger.error(f"Error creating strategy: {e}", exc_info=True)
            return format_error_response(
                "INTERNAL_ERROR",
                str(e),
                "SERVICE_ERROR",
                500
            )


@ns.route('/<uuid:strategy_id>')
class StrategyDetail(Resource):
    """Get and delete specific strategy."""
    
    @ns.doc('get_strategy')
    def get(self, strategy_id):
        """Get strategy by ID."""
        try:
            user_id = request.headers.get('X-User-ID')
            org_id = request.headers.get('X-Org-ID')
            
            if not user_id or not org_id:
                logger.warning("Missing user_id or org_id in headers")
                return format_error_response(
                    "VALIDATION_ERROR",
                    "Missing X-User-ID or X-Org-ID headers",
                    "INVALID_REQUEST",
                    400
                )
            
            strategy = services.get_strategy(user_id, org_id, strategy_id)
            logger.info(f"Strategy retrieved: {strategy.name}")
            
            return {
                'success': True,
                'strategy': asdict(strategy)
            }, 200
            
        except ValueError as e:
            logger.warning(f"Strategy not found: {e}")
            return format_error_response(
                "VALIDATION_ERROR",
                str(e),
                "MISSING_FIELD",
                404
            )
        except Exception as e:
            logger.error(f"Error getting strategy: {e}", exc_info=True)
            return format_error_response(
                "INTERNAL_ERROR",
                str(e),
                "SERVICE_ERROR",
                500
            )
    
    @ns.doc('delete_strategy')
    def delete(self, strategy_id):
        """Delete strategy."""
        try:
            user_id = request.headers.get('X-User-ID')
            org_id = request.headers.get('X-Org-ID')
            
            if not user_id or not org_id:
                logger.warning("Missing user_id or org_id in headers")
                return format_error_response(
                    "VALIDATION_ERROR",
                    "Missing X-User-ID or X-Org-ID headers",
                    "INVALID_REQUEST",
                    400
                )
            
            success = services.delete_strategy(user_id, org_id, strategy_id)
            
            if not success:
                logger.warning(f"Strategy {strategy_id} not found for deletion")
                return format_error_response(
                    "VALIDATION_ERROR",
                    f"Strategy {strategy_id} not found",
                    "MISSING_FIELD",
                    404
                )
            
            logger.info(f"Strategy {strategy_id} deleted")
            return {
                'success': True,
                'message': f'Strategy {strategy_id} deleted'
            }, 200
            
        except Exception as e:
            logger.error(f"Error deleting strategy: {e}", exc_info=True)
            return format_error_response(
                "INTERNAL_ERROR",
                str(e),
                "SERVICE_ERROR",
                500
            )
