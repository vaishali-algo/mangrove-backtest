import uuid
from copy import deepcopy

from flask import Blueprint
from flask_restx import Namespace, Resource, fields
from MangroveApp.domains.backtesting.domain_models import BacktestRequest, BacktestResult
from MangroveApp.domains.backtesting import services
from MangroveApp.utils.structured_logger import get_structured_logger
from MangroveApp.utils.error_handler import (
    format_error_response,
    INTERNAL_ERROR,
    VALIDATION_ERROR,
    INVALID_REQUEST,
    MISSING_FIELD,
    SERVICE_ERROR,
    UNEXPECTED_ERROR
)
from MangroveApp.utils.error_models import create_error_model

# Create blueprint
backtesting_bp = Blueprint('backtesting', __name__)

# Create namespace for Backtesting
ns = Namespace('backtesting', description='Backtesting operations')
jobs_ns = Namespace('backtest', description='Backtest job operations')

# Setup structured logging
logger = get_structured_logger(__name__)

# Define data models
backtest_request_model = ns.model('BacktestRequest', {
    'hourly_data_file': fields.String(required=True, description='Path to hourly CSV data file'),
    'asset': fields.String(required=True, description='Asset symbol (e.g., "BTC")'),
    'interval': fields.String(required=True, description='Time interval (e.g., "1HRS")'),
    'exchange': fields.String(required=True, description='Exchange name (e.g., "coinbase")'),
    'initial_balance': fields.Float(required=True, description='Initial account balance'),
    'min_balance_threshold': fields.Float(required=True, description='Minimum balance threshold'),
    'min_trade_amount': fields.Float(required=True, description='Minimum trade amount'),
    'max_open_positions': fields.Integer(required=True, description='Maximum open positions'),
    'max_trades_per_day': fields.Integer(required=True, description='Maximum trades per day'),
    'max_risk_per_trade': fields.Float(required=True, description='Maximum risk per trade'),
    'max_units_per_trade': fields.Float(required=True, description='Maximum units per trade'),
    'max_trade_amount': fields.Float(required=True, description='Maximum trade amount'),
    'volatility_window': fields.Integer(required=True, description='Volatility calculation window'),
    'target_volatility': fields.Float(required=True, description='Target volatility'),
    'volatility_mode': fields.String(required=True, description='Volatility mode'),
    'enable_volatility_adjustment': fields.Boolean(required=True, description='Enable volatility adjustment'),
    'cooldown_bars': fields.Integer(required=True, description='Cooldown bars between trades'),
    'daily_momentum_limit': fields.Float(required=True, description='Daily momentum limit'),
    'weekly_momentum_limit': fields.Float(required=True, description='Weekly momentum limit'),
    'strategy_names': fields.List(fields.String, description='Optional list of strategy names to run (loads all if not specified)')
})

backtest_result_model = ns.model('BacktestResult', {
    'success': fields.Boolean(required=True, description='Whether backtest completed successfully'),
    'metrics': fields.Raw(description='Performance metrics'),
    'error': fields.String(description='Error message if backtest failed'),
    'execution_time_seconds': fields.Float(description='Time taken to run backtest'),
    'trade_count': fields.Integer(description='Number of trades executed'),
    'strategy_names': fields.List(fields.String, description='List of strategy names that were run')
})

# Use standard error model
error_model = create_error_model(ns)

backtest_job_request_model = jobs_ns.model('BacktestJobRequest', {
    'session_id': fields.String(required=True, description='Conversation or workflow session requesting the backtest')
})

backtest_job_status_model = jobs_ns.model('BacktestJobStatus', {
    'backtest_id': fields.String(required=True, description='Unique identifier for the queued backtest'),
    'status': fields.String(required=True, description='Current status of the backtest job'),
    'message': fields.String(required=True, description='Human readable status message'),
    'result': fields.Raw(description='Backtest result payload when available')
})

# In-memory store for quick prototype backtest jobs
_BACKTEST_JOBS = {}

# Default payload used when running backtests via the job endpoint.
DEFAULT_BACKTEST_PAYLOAD = {
    "hourly_data_file": "data/btc_coinbase_2020-01-01-00_2025-04-26-23_1HRS.csv",
    "asset": "BTC",
    "interval": "1HRS",
    "exchange": "coinbase",
    "initial_balance": 100000.0,
    "min_balance_threshold": 1000.0,
    "min_trade_amount": 100.0,
    "max_open_positions": 2,
    "max_trades_per_day": 5,
    "max_risk_per_trade": 0.01,
    "max_units_per_trade": 5.0,
    "max_trade_amount": 50000.0,
    "volatility_window": 24,
    "target_volatility": 0.02,
    "volatility_mode": "stddev",
    "enable_volatility_adjustment": False,
    "cooldown_bars": 24,
    "daily_momentum_limit": 3.0,
    "weekly_momentum_limit": 3.0,
    "strategy_names": None,
    "max_hold_time_hours": None
}

# API Routes
@ns.route('/backtest')
class Backtest(Resource):
    @ns.expect(backtest_request_model)
    @ns.response(200, 'Backtest completed successfully', backtest_result_model)
    @ns.response(400, 'Validation error', error_model)
    @ns.response(500, 'Internal server error', error_model)
    def post(self):
        """
        Run a backtest
        
        Strategies are loaded from USER_STRATEGIES_DIRECTORY environment variable.
        
        Request body should contain:
        - hourly_data_file: Path to hourly CSV data file
        - asset: Asset symbol (e.g., "BTC")
        - interval: Time interval (e.g., "1HRS")
        - exchange: Exchange name (e.g., "coinbase")
        - Account configuration (initial_balance, min_balance_threshold, etc.)
        - Risk management configuration (max_open_positions, max_risk_per_trade, etc.)
        - strategy_names: Optional list of specific strategy names to run
        
        Returns:
        - success: Boolean indicating if backtest completed successfully
        - metrics: Dict with performance metrics
        - error: Error message if backtest failed
        - execution_time_seconds: Time taken to run backtest
        - trade_count: Number of trades executed
        - strategy_names: List of strategy names that were run
        """
        try:
            data = ns.payload
            if not data:
                logger.warning("Empty request body for backtest")
                return format_error_response(
                    VALIDATION_ERROR,
                    'Request body must contain JSON data',
                    INVALID_REQUEST,
                    400
                )
            
            # Validate required fields
            required_fields = [
                'hourly_data_file', 'asset', 'interval', 'exchange',
                'initial_balance', 'min_balance_threshold', 'min_trade_amount',
                'max_open_positions', 'max_trades_per_day', 'max_risk_per_trade',
                'max_units_per_trade', 'max_trade_amount', 'volatility_window',
                'target_volatility', 'volatility_mode', 'enable_volatility_adjustment',
                'cooldown_bars', 'daily_momentum_limit', 'weekly_momentum_limit'
            ]
            
            missing_fields = [field for field in required_fields if field not in data]
            if missing_fields:
                logger.warning(f"Missing required fields: {missing_fields}")
                return format_error_response(
                    VALIDATION_ERROR,
                    f'Missing required fields: {", ".join(missing_fields)}',
                    MISSING_FIELD,
                    400
                )
            
            # Create BacktestRequest object
            backtest_request = BacktestRequest(
                hourly_data_file=data['hourly_data_file'],
                asset=data['asset'],
                interval=data['interval'],
                exchange=data['exchange'],
                initial_balance=data['initial_balance'],
                min_balance_threshold=data['min_balance_threshold'],
                min_trade_amount=data['min_trade_amount'],
                max_open_positions=data['max_open_positions'],
                max_trades_per_day=data['max_trades_per_day'],
                max_risk_per_trade=data['max_risk_per_trade'],
                max_units_per_trade=data['max_units_per_trade'],
                max_trade_amount=data['max_trade_amount'],
                volatility_window=data['volatility_window'],
                target_volatility=data['target_volatility'],
                volatility_mode=data['volatility_mode'],
                enable_volatility_adjustment=data['enable_volatility_adjustment'],
                cooldown_bars=data['cooldown_bars'],
                daily_momentum_limit=data['daily_momentum_limit'],
                weekly_momentum_limit=data['weekly_momentum_limit'],
                strategy_names=data.get('strategy_names'),
                max_hold_time_hours=data.get('max_hold_time_hours')
            )
            
            logger.info(f"Processing backtest request: {backtest_request}")
            
            # Call service function directly (function-based pattern like ai_copilot)
            result = services.run_backtest(backtest_request)
            
            # Return result
            if result['success']:
                logger.info(f"Backtest successful: {result['trade_count']} trades executed")
                return {
                    'success': True,
                    'metrics': result['metrics'],
                    'execution_time_seconds': result['execution_time_seconds'],
                    'trade_count': result['trade_count'],
                    'strategy_names': result['strategy_names']
                }, 200
            else:
                logger.error(f"Backtest failed: {result.get('error')}")
                return format_error_response(
                    INTERNAL_ERROR,
                    f'Backtest failed: {result.get("error")}',
                    SERVICE_ERROR,
                    500
                )
                
        except Exception as e:
            logger.error(f"Unexpected error in backtest endpoint: {e}", exc_info=True)
            return format_error_response(
                INTERNAL_ERROR,
                f'Internal server error: {str(e)}',
                UNEXPECTED_ERROR,
                500
            )


@jobs_ns.route('')
class BacktestJob(Resource):
    """Queue a backtest job and return a job identifier."""

    @jobs_ns.expect(backtest_job_request_model)
    @jobs_ns.marshal_with(backtest_job_status_model, code=202, description='Backtest job queued successfully')
    def post(self):
        """Queue a backtest request and return its identifier."""
        payload = jobs_ns.payload or {}
        session_id = payload.get('session_id')

        if not session_id:
            return {
                "backtest_id": None,
                "status": "failure",
                "message": "session_id is required",
                "result": None
            }, 400

        backtest_id = str(uuid.uuid4())
        _BACKTEST_JOBS[backtest_id] = {
            "session_id": session_id,
            "status": "pending",
            "message": "Backtest scheduled and waiting to be processed.",
            "result": None,
            "payload": deepcopy(DEFAULT_BACKTEST_PAYLOAD)
        }

        logger.info(f"Queued backtest job {backtest_id} for session {session_id}")

        return {
            "backtest_id": backtest_id,
            "status": "pending",
            "message": "Backtest request accepted and queued.",
            "result": None
        }, 202


@jobs_ns.route('/<string:backtest_id>')
class BacktestJobResult(Resource):
    """Execute or fetch the result of a queued backtest job."""

    @jobs_ns.marshal_with(backtest_job_status_model, code=200, description='Backtest job status retrieved')
    def get(self, backtest_id: str):
        job = _BACKTEST_JOBS.get(backtest_id)
        if not job:
            return {
                "backtest_id": backtest_id,
                "status": "failure",
                "message": "Backtest job not found.",
                "result": None
            }, 404

        if job["status"] in {"pending", "processing"}:
            job["status"] = "processing"
            job["message"] = "Backtest is running."
            logger.info(f"Executing backtest job {backtest_id}")

            try:
                payload = deepcopy(job["payload"])
                backtest_request = BacktestRequest(
                    hourly_data_file=payload["hourly_data_file"],
                    asset=payload["asset"],
                    interval=payload["interval"],
                    exchange=payload["exchange"],
                    initial_balance=payload["initial_balance"],
                    min_balance_threshold=payload["min_balance_threshold"],
                    min_trade_amount=payload["min_trade_amount"],
                    max_open_positions=payload["max_open_positions"],
                    max_trades_per_day=payload["max_trades_per_day"],
                    max_risk_per_trade=payload["max_risk_per_trade"],
                    max_units_per_trade=payload["max_units_per_trade"],
                    max_trade_amount=payload["max_trade_amount"],
                    volatility_window=payload["volatility_window"],
                    target_volatility=payload["target_volatility"],
                    volatility_mode=payload["volatility_mode"],
                    enable_volatility_adjustment=payload["enable_volatility_adjustment"],
                    cooldown_bars=payload["cooldown_bars"],
                    daily_momentum_limit=payload["daily_momentum_limit"],
                    weekly_momentum_limit=payload["weekly_momentum_limit"],
                    strategy_names=payload.get("strategy_names"),
                    max_hold_time_hours=payload.get("max_hold_time_hours")
                )

                result = services.run_backtest(backtest_request)
                job["result"] = result

                if result.get("success"):
                    job["status"] = "success"
                    job["message"] = "Backtest completed successfully."
                else:
                    job["status"] = "failure"
                    job["message"] = f"Backtest failed: {result.get('error', 'unknown error')}"

            except Exception as exc:  # pylint: disable=broad-except
                logger.error(f"Backtest job {backtest_id} failed: {exc}", exc_info=True)
                job["status"] = "failure"
                job["message"] = f"Backtest execution raised an exception: {exc}"
                job["result"] = {"success": False, "error": str(exc)}

        return {
            "backtest_id": backtest_id,
            "status": job["status"],
            "message": job["message"],
            "result": job["result"]
        }, 200

