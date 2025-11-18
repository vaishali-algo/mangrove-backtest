"""Flask-RESTX routes for the indicators domain."""
from flask import request
from flask_restx import Namespace, Resource, fields

from MangroveApp.domains.indicators import services
from MangroveApp.domains.indicators.exceptions import SignalNotFoundError, DuplicateSignalError, InvalidSignalError
from MangroveApp.utils.structured_logger import get_structured_logger

logger = get_structured_logger(__name__)

ns = Namespace("indicators", description="Signal management and discovery")

# ============================================================================
# FLASK-RESTX MODELS
# ============================================================================

signal_param_model = ns.model('SignalParam', {
    'type': fields.String(required=True),
    'description': fields.String(),
    'min': fields.Float(),
    'max': fields.Float(),
    'optional': fields.Boolean()
})

signal_metadata_model = ns.model('SignalMetadata', {
    'rule_name': fields.String(required=True),
    'description': fields.String(),
    'requires': fields.List(fields.String),
    'min_history': fields.Integer(),
    'params': fields.Raw()
})

signal_item_model = ns.model('Signal', {
    'name': fields.String(required=True),
    'category': fields.String(required=True),
    'metadata': fields.Nested(signal_metadata_model),
    'code': fields.String(description='Python code (only for database signals)'),
    'usage_count': fields.Integer(description='Number of strategies using this signal (only for database signals)')
})

signal_list_response_model = ns.model('SignalListResponse', {
    'signals': fields.List(fields.Nested(signal_item_model)),
    'total': fields.Integer(),
    'limit': fields.Integer(),
    'offset': fields.Integer()
})

market_data_bar_model = ns.model('MarketDataBar', {
    'Close': fields.Float(required=True),
    'Open': fields.Float(),
    'High': fields.Float(),
    'Low': fields.Float(),
    'Volume': fields.Float()
})

evaluate_request_model = ns.model('EvaluateSignalRequest', {
    'market_data': fields.List(fields.Nested(market_data_bar_model), required=True),
    'parameters': fields.Raw(required=True)
})

evaluate_response_model = ns.model('SignalEvaluationResponse', {
    'success': fields.Boolean(required=True),
    'result': fields.Boolean(),
    'error': fields.String()
})

validate_request_model = ns.model('ValidateSignalParamsRequest', {
    'parameters': fields.Raw(required=True)
})

validate_response_model = ns.model('SignalValidationResponse', {
    'valid': fields.Boolean(required=True),
    'errors': fields.List(fields.String)
})

error_model = ns.model('Error', {
    'error': fields.String(),
    'message': fields.String(),
    'code': fields.String()
})

search_request_model = ns.model('SearchSignalsRequest', {
    'query': fields.String(required=True, description='Search query string'),
    'search_type': fields.String(enum=['name', 'params', 'keywords'], default='name', description='Type of search'),
    'limit': fields.Integer(default=50, description='Maximum results'),
    'offset': fields.Integer(default=0, description='Pagination offset')
})

search_response_model = ns.model('SearchSignalsResponse', {
    'signals': fields.List(fields.Nested(signal_item_model)),
    'total': fields.Integer(),
    'limit': fields.Integer(),
    'offset': fields.Integer(),
    'search_type': fields.String()
})

create_signal_request_model = ns.model('CreateSignalRequest', {
    'name': fields.String(required=True, description='Signal name (lowercase, no spaces)'),
    'code': fields.String(required=True, description='Python function code'),
    'params': fields.Raw(required=True, description='Parameter definitions (JSON object)'),
    'description': fields.String(required=True, description='Human-readable description')
})

create_signal_response_model = ns.model('CreateSignalResponse', {
    'id': fields.String(description='Signal ID (UUID)'),
    'name': fields.String(),
    'category': fields.String(),
    'metadata': fields.Nested(signal_metadata_model),
    'code': fields.String(),
    'usage_count': fields.Integer()
})

validate_signal_code_request_model = ns.model('ValidateSignalCodeRequest', {
    'code': fields.String(required=True, description='Python function code'),
    'params': fields.Raw(required=True, description='Parameter definitions (JSON object)'),
    'description': fields.String(required=True, description='Signal description'),
    'rule_name': fields.String(required=False, description='Expected function/rule name')
})

validation_result_model = ns.model('ValidationResult', {
    'valid': fields.Boolean(required=True),
    'syntax_valid': fields.Boolean(),
    'metadata_valid': fields.Boolean(),
    'execution_valid': fields.Boolean(),
    'trades_valid': fields.Boolean(),
    'errors': fields.List(fields.String),
    'warnings': fields.List(fields.String)
})

syntax_validation_result_model = ns.model('SyntaxValidationResult', {
    'valid': fields.Boolean(required=True),
    'errors': fields.List(fields.String)
})

metadata_validation_result_model = ns.model('MetadataValidationResult', {
    'valid': fields.Boolean(required=True),
    'errors': fields.List(fields.String)
})

execution_validation_result_model = ns.model('ExecutionValidationResult', {
    'valid': fields.Boolean(required=True),
    'errors': fields.List(fields.String)
})

trades_validation_result_model = ns.model('TradesValidationResult', {
    'valid': fields.Boolean(required=True),
    'errors': fields.List(fields.String)
})


# ============================================================================
# ENDPOINTS
# ============================================================================

@ns.route('/signals')
class SignalsList(Resource):
    """List all available signals and create new signals."""
    
    @ns.marshal_with(signal_list_response_model)
    @ns.param('limit', 'Maximum number of signals to return', type=int, default=50)
    @ns.param('offset', 'Pagination offset', type=int, default=0)
    @ns.response(200, 'Success')
    @ns.response(500, 'Server error', error_model)
    def get(self):
        """Get all available signals with metadata (built-in + database)."""
        try:
            # Get pagination params from query string
            limit = request.args.get('limit', 50, type=int)
            offset = request.args.get('offset', 0, type=int)
            
            # Validate pagination params
            if limit < 1 or limit > 100:
                limit = 50
            if offset < 0:
                offset = 0
            
            logger.info(f"GET /signals (limit={limit}, offset={offset})")
            result = services.list_signals(limit=limit, offset=offset)
            return result, 200
        except Exception as e:
            logger.error(f"Error listing signals: {e}", exc_info=True)
            return {"error": "INTERNAL_ERROR", "message": str(e)}, 500
    
    @ns.expect(create_signal_request_model, validate=False)
    @ns.marshal_with(create_signal_response_model)
    @ns.response(201, 'Signal created', create_signal_response_model)
    @ns.response(400, 'Validation error', error_model)
    @ns.response(409, 'Duplicate signal', error_model)
    @ns.response(500, 'Server error', error_model)
    def post(self):
        """Create a new signal in the signal bank."""
        try:
            logger.info("POST /signals")
            
            try:
                data = request.get_json()
            except Exception:
                logger.warning("Invalid JSON in request body")
                return {
                    "error": "VALIDATION_ERROR",
                    "message": "Request body must be valid JSON"
                }, 400
            
            if not data:
                logger.warning("Empty request body for signal creation")
                return {
                    "error": "VALIDATION_ERROR",
                    "message": "Request body must contain JSON data"
                }, 400
            
            name = data.get('name', '').strip()
            code = data.get('code', '').strip()
            params = data.get('params', {})
            description = data.get('description', '').strip()
            
            # Validate required fields
            if not name:
                return {
                    "error": "VALIDATION_ERROR",
                    "message": "name is required"
                }, 400
            
            if not code:
                return {
                    "error": "VALIDATION_ERROR",
                    "message": "code is required"
                }, 400
            
            if not description:
                return {
                    "error": "VALIDATION_ERROR",
                    "message": "description is required"
                }, 400
            
            if not isinstance(params, dict):
                return {
                    "error": "VALIDATION_ERROR",
                    "message": "params must be a JSON object"
                }, 400
            
            # Create signal via service layer
            signal = services.create_signal(name, code, params, description)
            
            # Convert to response format
            response = {
                "id": signal.id,
                "name": signal.name,
                "category": "database",
                "metadata": {
                    "rule_name": signal.name,
                    "description": signal.description,
                    "requires": params.get("requires", ["Close"]) if isinstance(params, dict) else ["Close"],
                    "min_history": params.get("min_history", 1) if isinstance(params, dict) else 1,
                    "params": params.get("params", {}) if isinstance(params, dict) else params
                },
                "code": signal.code,
                "usage_count": signal.usage_count
            }
            
            logger.info(f"Signal '{name}' created successfully", extra={"signal_id": signal.id})
            return response, 201
            
        except DuplicateSignalError as e:
            logger.warning(f"Duplicate signal: {e}")
            return {
                "error": "DUPLICATE_ERROR",
                "message": str(e),
                "code": "SIGNAL_ALREADY_EXISTS"
            }, 409
        except InvalidSignalError as e:
            logger.warning(f"Invalid signal: {e}")
            return {
                "error": "VALIDATION_ERROR",
                "message": str(e),
                "code": "INVALID_SIGNAL"
            }, 400
        except Exception as e:
            logger.error(f"Error creating signal: {e}", exc_info=True)
            return {"error": "INTERNAL_ERROR", "message": str(e)}, 500


@ns.route('/signals/<string:signal_name>')
@ns.param('signal_name', 'Signal name')
class SignalDetail(Resource):
    """Get details for a specific signal."""
    
    @ns.response(200, 'Success', signal_item_model)
    @ns.response(404, 'Not found', error_model)
    @ns.response(500, 'Server error', error_model)
    def get(self, signal_name):
        """Get detailed information about a signal."""
        try:
            logger.info(f"GET /signals/{signal_name}")
            signal = services.get_signal(signal_name)
            return signal, 200
        except SignalNotFoundError:
            logger.warning(f"Signal '{signal_name}' not found")
            return {
                "error": "NOT_FOUND",
                "message": f"Signal '{signal_name}' not found",
                "code": "SIGNAL_NOT_FOUND"
            }, 404
        except Exception as e:
            logger.error(f"Error getting signal '{signal_name}': {e}", exc_info=True)
            return {"error": "INTERNAL_ERROR", "message": str(e)}, 500


@ns.route('/signals/<string:signal_name>/evaluate')
@ns.param('signal_name', 'Signal name')
class SignalEvaluate(Resource):
    """Evaluate a signal against market data."""
    
    @ns.expect(evaluate_request_model, validate=False)
    @ns.response(200, 'Success', evaluate_response_model)
    @ns.response(400, 'Validation error', error_model)
    @ns.response(404, 'Not found', error_model)
    @ns.response(500, 'Server error', error_model)
    def post(self, signal_name):
        """Evaluate a signal against provided market data and parameters."""
        try:
            logger.info(f"POST /signals/{signal_name}/evaluate")
            
            try:
                data = request.get_json()
            except Exception:
                logger.warning(f"Invalid JSON in request body")
                return {
                    "error": "VALIDATION_ERROR",
                    "message": "Request body must be valid JSON"
                }, 400
            
            if not data:
                logger.warning(f"Empty request body for signal evaluation")
                return {
                    "error": "VALIDATION_ERROR",
                    "message": "Request body must contain JSON data"
                }, 400
            
            market_data = data.get('market_data', [])
            parameters = data.get('parameters', {})
            
            if not market_data:
                logger.warning(f"No market data provided for signal evaluation")
                return {
                    "error": "VALIDATION_ERROR",
                    "message": "market_data is required"
                }, 400
            
            result = services.evaluate_signal(signal_name, market_data, parameters)
            
            if result['success']:
                return result, 200
            else:
                # Check if it's a "not found" error
                if "not found" in result.get('error', '').lower():
                    return {
                        "error": "NOT_FOUND",
                        "message": result['error'],
                        "code": "SIGNAL_NOT_FOUND"
                    }, 404
                else:
                    return {
                        "error": "VALIDATION_ERROR",
                        "message": result['error']
                    }, 400
        except Exception as e:
            logger.error(f"Error evaluating signal '{signal_name}': {e}", exc_info=True)
            return {"error": "INTERNAL_ERROR", "message": str(e)}, 500


@ns.route('/signals/<string:signal_name>/validate-params')
@ns.param('signal_name', 'Signal name')
class SignalValidate(Resource):
    """Validate signal parameters."""
    
    @ns.expect(validate_request_model, validate=False)
    @ns.response(200, 'Success', validate_response_model)
    @ns.response(400, 'Validation error', error_model)
    @ns.response(404, 'Not found', error_model)
    @ns.response(500, 'Server error', error_model)
    def post(self, signal_name):
        """Validate parameters for a signal."""
        try:
            logger.info(f"POST /signals/{signal_name}/validate-params")
            
            try:
                data = request.get_json()
            except Exception:
                logger.warning(f"Invalid JSON in request body")
                return {
                    "error": "VALIDATION_ERROR",
                    "message": "Request body must be valid JSON"
                }, 400
            
            if not data:
                logger.warning(f"Empty request body for parameter validation")
                return {
                    "error": "VALIDATION_ERROR",
                    "message": "Request body must contain JSON data"
                }, 400
            
            parameters = data.get('parameters', {})
            result = services.validate_signal_params(signal_name, parameters)
            
            if result['valid']:
                return result, 200
            else:
                # Check if it's a "not found" error
                if "not found" in str(result.get('errors', [])).lower():
                    return {
                        "error": "NOT_FOUND",
                        "message": f"Signal '{signal_name}' not found",
                        "code": "SIGNAL_NOT_FOUND"
                    }, 404
                else:
                    return {
                        "error": "VALIDATION_ERROR",
                        "message": "Parameter validation failed",
                        "details": result['errors']
                    }, 400
        except Exception as e:
            logger.error(f"Error validating signal parameters for '{signal_name}': {e}", exc_info=True)
            return {"error": "INTERNAL_ERROR", "message": str(e)}, 500


@ns.route('/signals/validate-syntax')
class ValidateSyntaxEndpoint(Resource):
    """Validate signal code syntax only."""
    
    @ns.expect(validate_signal_code_request_model, validate=False)
    @ns.marshal_with(syntax_validation_result_model)
    @ns.response(200, 'Validation result')
    @ns.response(400, 'Bad request', error_model)
    @ns.response(500, 'Server error', error_model)
    def post(self):
        """Validate signal syntax (AST parsing, function definition, signature)."""
        try:
            from MangroveApp.domains.indicators.validation import validate_syntax
            
            logger.info("POST /signals/validate-syntax")
            
            try:
                data = request.get_json()
            except Exception:
                return {"error": "VALIDATION_ERROR", "message": "Invalid JSON"}, 400
            
            if not data:
                return {"error": "VALIDATION_ERROR", "message": "Request body required"}, 400
            
            code = data.get('code', '').strip()
            if not code:
                return {"error": "VALIDATION_ERROR", "message": "code is required"}, 400
            
            is_valid, errors = validate_syntax(code)
            return {"valid": is_valid, "errors": errors}, 200
            
        except Exception as e:
            logger.error(f"Error validating syntax: {e}", exc_info=True)
            return {"error": "INTERNAL_ERROR", "message": str(e)}, 500


@ns.route('/signals/validate-metadata')
class ValidateMetadataEndpoint(Resource):
    """Validate signal metadata matches code."""
    
    @ns.expect(validate_signal_code_request_model, validate=False)
    @ns.marshal_with(metadata_validation_result_model)
    @ns.response(200, 'Validation result')
    @ns.response(400, 'Bad request', error_model)
    @ns.response(500, 'Server error', error_model)
    def post(self):
        """Validate signal metadata matches function signature."""
        try:
            from MangroveApp.domains.indicators.validation import validate_metadata_matches_code
            
            logger.info("POST /signals/validate-metadata")
            
            try:
                data = request.get_json()
            except Exception:
                return {"error": "VALIDATION_ERROR", "message": "Invalid JSON"}, 400
            
            if not data:
                return {"error": "VALIDATION_ERROR", "message": "Request body required"}, 400
            
            code = data.get('code', '').strip()
            params = data.get('params', {})
            rule_name = data.get('rule_name', 'signal')
            
            if not code:
                return {"error": "VALIDATION_ERROR", "message": "code is required"}, 400
            if not isinstance(params, dict):
                return {"error": "VALIDATION_ERROR", "message": "params must be JSON object"}, 400
            
            is_valid, errors = validate_metadata_matches_code(code, params, rule_name)
            return {"valid": is_valid, "errors": errors}, 200
            
        except Exception as e:
            logger.error(f"Error validating metadata: {e}", exc_info=True)
            return {"error": "INTERNAL_ERROR", "message": str(e)}, 500


@ns.route('/signals/validate-execution')
class ValidateExecutionEndpoint(Resource):
    """Validate signal code executes without errors."""
    
    @ns.expect(validate_signal_code_request_model, validate=False)
    @ns.marshal_with(execution_validation_result_model)
    @ns.response(200, 'Validation result')
    @ns.response(400, 'Bad request', error_model)
    @ns.response(500, 'Server error', error_model)
    def post(self):
        """Validate signal execution with test data."""
        try:
            from MangroveApp.domains.indicators.validation import validate_execution, generate_test_data
            import pandas as pd
            
            logger.info("POST /signals/validate-execution")
            
            try:
                data = request.get_json()
            except Exception:
                return {"error": "VALIDATION_ERROR", "message": "Invalid JSON"}, 400
            
            if not data:
                return {"error": "VALIDATION_ERROR", "message": "Request body required"}, 400
            
            code = data.get('code', '').strip()
            params = data.get('params', {})
            
            if not code:
                return {"error": "VALIDATION_ERROR", "message": "code is required"}, 400
            if not isinstance(params, dict):
                return {"error": "VALIDATION_ERROR", "message": "params must be JSON object"}, 400
            
            requires = params.get("requires", ["Close"])
            min_history = params.get("min_history", 1)
            test_data = generate_test_data(requires, min_history)
            
            is_valid, errors = validate_execution(code, test_data, params)
            return {"valid": is_valid, "errors": errors}, 200
            
        except Exception as e:
            logger.error(f"Error validating execution: {e}", exc_info=True)
            return {"error": "INTERNAL_ERROR", "message": str(e)}, 500


@ns.route('/signals/validate-trades')
class ValidateTradesEndpoint(Resource):
    """Validate signal produces meaningful trades."""
    
    @ns.expect(validate_signal_code_request_model, validate=False)
    @ns.marshal_with(trades_validation_result_model)
    @ns.response(200, 'Validation result')
    @ns.response(400, 'Bad request', error_model)
    @ns.response(500, 'Server error', error_model)
    def post(self):
        """Validate signal produces both True and False results."""
        try:
            from MangroveApp.domains.indicators.validation import validate_trades, generate_test_data
            import pandas as pd
            
            logger.info("POST /signals/validate-trades")
            
            try:
                data = request.get_json()
            except Exception:
                return {"error": "VALIDATION_ERROR", "message": "Invalid JSON"}, 400
            
            if not data:
                return {"error": "VALIDATION_ERROR", "message": "Request body required"}, 400
            
            code = data.get('code', '').strip()
            params = data.get('params', {})
            
            if not code:
                return {"error": "VALIDATION_ERROR", "message": "code is required"}, 400
            if not isinstance(params, dict):
                return {"error": "VALIDATION_ERROR", "message": "params must be JSON object"}, 400
            
            requires = params.get("requires", ["Close"])
            min_history = params.get("min_history", 1)
            test_data = generate_test_data(requires, min_history)
            
            is_valid, errors = validate_trades(code, test_data, params)
            return {"valid": is_valid, "errors": errors}, 200
            
        except Exception as e:
            logger.error(f"Error validating trades: {e}", exc_info=True)
            return {"error": "INTERNAL_ERROR", "message": str(e)}, 500


@ns.route('/signals/validate')
class ValidateSignalEndpoint(Resource):
    """Validate signal code completely (all checks)."""
    
    @ns.expect(validate_signal_code_request_model, validate=False)
    @ns.marshal_with(validation_result_model)
    @ns.response(200, 'Validation result')
    @ns.response(400, 'Bad request', error_model)
    @ns.response(500, 'Server error', error_model)
    def post(self):
        """Run full signal validation (syntax, metadata, execution, trades)."""
        try:
            from MangroveApp.domains.indicators.validation import validate_signal
            
            logger.info("POST /signals/validate")
            
            try:
                data = request.get_json()
            except Exception:
                return {"error": "VALIDATION_ERROR", "message": "Invalid JSON"}, 400
            
            if not data:
                return {"error": "VALIDATION_ERROR", "message": "Request body required"}, 400
            
            code = data.get('code', '').strip()
            params = data.get('params', {})
            description = data.get('description', '').strip()
            rule_name = data.get('rule_name', 'signal')
            
            if not code:
                return {"error": "VALIDATION_ERROR", "message": "code is required"}, 400
            if not params:
                return {"error": "VALIDATION_ERROR", "message": "params is required"}, 400
            if not isinstance(params, dict):
                return {"error": "VALIDATION_ERROR", "message": "params must be JSON object"}, 400
            if not description:
                return {"error": "VALIDATION_ERROR", "message": "description is required"}, 400
            
            result = validate_signal(code, params, description, rule_name)
            return result, 200
            
        except Exception as e:
            logger.error(f"Error validating signal: {e}", exc_info=True)
            return {"error": "INTERNAL_ERROR", "message": str(e)}, 500


@ns.route('/signals/search')
class SignalsSearch(Resource):
    """Search signals by name, params, or keywords."""
    
    @ns.expect(search_request_model, validate=False)
    @ns.marshal_with(search_response_model)
    @ns.response(200, 'Success')
    @ns.response(400, 'Validation error', error_model)
    @ns.response(500, 'Server error', error_model)
    def post(self):
        """Search signals in the database."""
        try:
            logger.info("POST /signals/search")
            
            try:
                data = request.get_json()
            except Exception:
                logger.warning("Invalid JSON in request body")
                return {
                    "error": "VALIDATION_ERROR",
                    "message": "Request body must be valid JSON"
                }, 400
            
            if not data:
                logger.warning("Empty request body for signal search")
                return {
                    "error": "VALIDATION_ERROR",
                    "message": "Request body must contain JSON data"
                }, 400
            
            query = data.get('query', '').strip()
            if not query:
                return {
                    "error": "VALIDATION_ERROR",
                    "message": "query is required"
                }, 400
            
            search_type = data.get('search_type', 'name')
            if search_type not in ['name', 'params', 'keywords']:
                return {
                    "error": "VALIDATION_ERROR",
                    "message": "search_type must be 'name', 'params', or 'keywords'"
                }, 400
            
            limit = data.get('limit', 50)
            offset = data.get('offset', 0)
            
            # Validate pagination params
            if limit < 1 or limit > 100:
                limit = 50
            if offset < 0:
                offset = 0
            
            result = services.search_signals(
                query=query,
                search_type=search_type,
                limit=limit,
                offset=offset
            )
            
            return result, 200
            
        except Exception as e:
            logger.error(f"Error searching signals: {e}", exc_info=True)
            return {"error": "INTERNAL_ERROR", "message": str(e)}, 500

