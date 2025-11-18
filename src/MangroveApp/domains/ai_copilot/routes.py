from pathlib import Path

from flask import Blueprint
from flask_restx import Namespace, Resource, fields

from MangroveApp.domains.ai_copilot import services
from MangroveApp.domains.ai_copilot.exceptions import ChatNotFoundError, InvalidChatDataError
from MangroveApp.domains.ai_copilot.domain_models.conversation_models import (
    ConversationResponse,
    ChatRequest,
    ChatResponse,
    Configuration,
)
from MangroveApp.utils.structured_logger import get_structured_logger
from MangroveApp.utils.error_handler import (
    format_error_response,
    INTERNAL_ERROR,
    SERVICE_UNAVAILABLE,
    VALIDATION_ERROR,
    DATABASE_ERROR,
    AI_SERVICE_ERROR,
    SERVICE_ERROR,
    MISSING_FIELD,
    UNEXPECTED_ERROR
)
from MangroveApp.utils.error_models import create_error_model

# Create blueprint
ai_copilot_bp = Blueprint('ai_copilot', __name__)

# Create namespace for AI Copilot
ns = Namespace('ai-copilot', description='AI Copilot operations')

# Setup structured logging
logger = get_structured_logger(__name__)

# Base directory references
_AI_COPILOT_DIR = Path(__file__).resolve().parent

# Define Flask-RESTX models for Swagger documentation
conversation_model = ns.model('Conversation', {
    'session_id': fields.String(required=True, description='Unique identifier for the conversation session'),
    'openai_thread_id': fields.String(required=True, description='OpenAI thread ID for the conversation'),
    'title': fields.String(required=True, description='Human-readable title for the conversation'),
    'created_at': fields.DateTime(required=True, description='Timestamp when the conversation was created'),
    'working_context': fields.Raw(description='Optional JSONB context for state machine data')
})

conversation_response_model = ns.model('ConversationResponse', {
    'success': fields.Boolean(required=True, description='Whether the operation completed successfully'),
    'conversation': fields.Nested(conversation_model, description='Conversation data if successful', allow_none=True),
    'error': fields.String(description='Error message if operation failed', allow_none=True)
})

configuration_model = ns.model('Configuration', {
    'success': fields.Boolean(required=True, description='Whether the configuration was retrieved successfully'),
    'agentic_files': fields.List(fields.String, description='Files present in the agentic/ directory', allow_none=True),
    'context_files': fields.List(fields.String, description='Files present in the context/ directory', allow_none=True),
    'prompt_files': fields.List(fields.String, description='Files present in the prompts/ directory', allow_none=True),
    'error': fields.String(description='Error message if retrieval failed', allow_none=True)
})

chat_request_model = ns.model('ChatRequest', {
    'message': fields.String(required=True, description='The user message content')
})

chat_response_content_model = ns.model('ChatResponseContent', {
    'role': fields.String(description='Message role (user or assistant)', allow_none=True),
    'content': fields.String(description='Message content', allow_none=True),
    'saved_files': fields.List(fields.String, description='List of saved file names', allow_none=True),
    'error': fields.String(description='Error message if chat operation failed', allow_none=True)
})

chat_response_model = ns.model('ChatResponse', {
    'success': fields.Boolean(required=True, description='Whether the chat operation completed successfully'),
    'response': fields.Nested(chat_response_content_model, description='The AI response', allow_none=True)
})

conversation_list_model = ns.model('ConversationList', {
    'success': fields.Boolean(required=True, description='Whether the operation completed successfully'),
    'conversations': fields.List(fields.Nested(conversation_model), description='List of conversations')
})

message_history_item_model = ns.model('MessageHistoryItem', {
    'role': fields.String(required=True, description='Message role (user or assistant)'),
    'content': fields.String(required=True, description='Message content')
})

conversation_history_model = ns.model('ConversationHistory', {
    'success': fields.Boolean(required=True, description='Whether the operation completed successfully'),
    'history': fields.List(fields.Nested(message_history_item_model), description='Message history')
})

# Use standard error model
error_model = create_error_model(ns)


def _list_directory_files(directory: Path) -> list[str]:
    """Return sorted file names within a directory, excluding package markers."""
    if not directory.exists():
        return []

    files: list[str] = []
    for entry in sorted(directory.iterdir()):
        if entry.is_file() and entry.name != "__init__.py":
            files.append(entry.name)
    return files


# API Routes
@ns.route('/configuration')
class ConfigurationEndpoint(Resource):
    @ns.doc(responses={200: 'Configuration retrieved successfully', 500: 'Internal server error'})
    @ns.response(200, 'Configuration retrieved successfully', configuration_model)
    @ns.response(500, 'Internal server error', error_model)
    def get(self):
        """List the key reference files used by the AI Copilot workflows."""
        try:
            agentic_files = _list_directory_files(_AI_COPILOT_DIR / 'agentic')
            context_files = _list_directory_files(_AI_COPILOT_DIR / 'context')
            prompt_files = _list_directory_files(_AI_COPILOT_DIR / 'prompts')

            config = Configuration(
                success=True,
                agentic_files=agentic_files,
                context_files=context_files,
                prompt_files=prompt_files,
            )
            return config.__dict__, 200
        except Exception as e:
            logger.error(f"Error fetching configuration: {e}", exc_info=True)
            return format_error_response(
                INTERNAL_ERROR,
                "Failed to fetch configuration",
                DATABASE_ERROR,
                500
            )

@ns.route('/start_new_conversation')
class StartConversation(Resource):
    @ns.doc(responses={201: 'Conversation created', 500: 'Internal server error', 503: 'Service unavailable'})
    @ns.response(201, 'Conversation created', conversation_response_model)
    @ns.response(500, 'Internal server error', error_model)
    @ns.response(503, 'Service unavailable', error_model)
    def post(self):
        """Start a new conversation session"""
        logger.info("=== START NEW CONVERSATION ENDPOINT CALLED ===")
        try:
            logger.info("Calling services.create_conversation()...")
            conversation_data = services.create_conversation()
            logger.info(f"Conversation created successfully: {conversation_data}")
            
            # Create ConversationResponse using the dataclass
            response = ConversationResponse(
                success=True,
                conversation=conversation_data
            )
            
            logger.info(f"Response created: {response.__dict__}")
            return response.__dict__, 201
        except Exception as e:
            logger.error(f"=== START NEW CONVERSATION FAILED ===")
            logger.error(f"Error creating conversation: {e}", exc_info=True)
            # Check if it's an OpenAI service error
            error_str = str(e).lower()
            if 'openai' in error_str or 'api' in error_str:
                return format_error_response(
                    SERVICE_UNAVAILABLE,
                    "AI service temporarily unavailable",
                    AI_SERVICE_ERROR,
                    503,
                    retry_after=60
                )
            return format_error_response(
                INTERNAL_ERROR,
                "Failed to start conversation",
                DATABASE_ERROR,
                500
            )

@ns.route('/get_latest_conversation')
class GetLatestConversation(Resource):
    @ns.doc(responses={200: 'Conversation retrieved', 500: 'Internal server error'})
    @ns.response(200, 'Conversation retrieved', conversation_response_model)
    @ns.response(500, 'Internal server error', error_model)
    def get(self):
        """Get the most recently created conversation"""
        try:
            conversation_data = services.get_latest_conversation()
            response = ConversationResponse(success=True, conversation=conversation_data)
            return response.__dict__, 200
        except Exception as e:
            logger.error(f"Error getting latest conversation: {e}", exc_info=True)
            return format_error_response(
                INTERNAL_ERROR,
                "Failed to get latest conversation",
                DATABASE_ERROR,
                500
            )

@ns.route('/list_conversations')
class ListConversations(Resource):
    @ns.doc(responses={200: 'Conversations listed', 500: 'Internal server error'})
    @ns.response(200, 'Conversations listed', conversation_list_model)
    @ns.response(500, 'Internal server error', error_model)
    def get(self):
        """List all stored conversations"""
        try:
            conversations = services.list_conversations()
            return {"success": True, "conversations": conversations}, 200
        except Exception as e:
            logger.error(f"Error listing conversations: {e}", exc_info=True)
            return format_error_response(
                INTERNAL_ERROR,
                "Failed to list conversations",
                DATABASE_ERROR,
                500
            )

@ns.route('/chat/<string:session_id>')
class Chat(Resource):
    @ns.expect(chat_request_model)
    @ns.doc(responses={200: 'Message sent', 400: 'Validation error', 500: 'Internal server error', 503: 'Service unavailable'})
    @ns.response(200, 'Message sent', chat_response_model)
    @ns.response(400, 'Validation error', error_model)
    @ns.response(500, 'Internal server error', error_model)
    @ns.response(503, 'Service unavailable', error_model)
    def post(self, session_id):
        """Send a message to an existing conversation"""
        try:
            payload = ns.payload
            if not payload or 'message' not in payload:
                return format_error_response(
                    VALIDATION_ERROR,
                    "Request must include 'message'",
                    MISSING_FIELD,
                    400
                )

            logger.info("=== CHAT ENDPOINT CALLED ===")
            logger.info(f"Session ID: {session_id}")
            logger.info("Calling services.post_message()...")
            response = services.post_message(session_id, payload['message'])
            logger.info("Message sent successfully")
            return {"success": True, "response": response}, 200
        except (ChatNotFoundError, InvalidChatDataError) as e:
            logger.error(f"Chat error: {e}")
            return format_error_response(
                VALIDATION_ERROR,
                str(e),
                MISSING_FIELD,
                400
            )
        except ValueError as e:
            logger.error(f"Conversation not found: {e}")
            return format_error_response(
                VALIDATION_ERROR,
                f"Conversation not found: {str(e)}",
                MISSING_FIELD,
                400
            )
        except Exception as e:
            logger.error(f"Error sending message: {e}", exc_info=True)
            # Check if it's an OpenAI service error
            error_str = str(e).lower()
            if 'openai' in error_str or 'api' in error_str:
                return format_error_response(
                    SERVICE_UNAVAILABLE,
                    "AI service temporarily unavailable",
                    AI_SERVICE_ERROR,
                    503,
                    retry_after=60
                )
            return format_error_response(
                INTERNAL_ERROR,
                "Failed to send message",
                SERVICE_ERROR,
                500
            )

@ns.route('/save_strategy')
class SaveStrategy(Resource):
    def post(self):
        """Save generated strategy files from AI response"""
        data = ns.payload
        if not data or 'ai_response_text' not in data:
            return format_error_response(
                VALIDATION_ERROR,
                "Request must include 'ai_response_text'",
                MISSING_FIELD,
                400
            )

        try:
            result = services.save_strategy_files(data['ai_response_text'])
            return {"success": True, "result": result}, 200
        except Exception as e:
            logger.error(f"Error saving strategy: {e}", exc_info=True)
            return format_error_response(
                INTERNAL_ERROR,
                "Failed to save strategy files",
                DATABASE_ERROR,
                500
            )

@ns.route('/conversations/<string:session_id>/history')
class ConversationHistory(Resource):
    @ns.doc(responses={200: 'History retrieved', 400: 'Validation error', 500: 'Internal server error'})
    @ns.response(200, 'History retrieved', conversation_history_model)
    @ns.response(400, 'Validation error', error_model)
    @ns.response(500, 'Internal server error', error_model)
    def get(self, session_id):
        """Get full message history of a conversation"""
        try:
            history = services.get_conversation_history(session_id)
            return {"success": True, "history": history}, 200
        except (ChatNotFoundError, InvalidChatDataError) as e:
            logger.error(f"Chat error: {e}")
            return format_error_response(
                VALIDATION_ERROR,
                str(e),
                MISSING_FIELD,
                400
            )
        except ValueError as e:
            return format_error_response(
                VALIDATION_ERROR,
                f"Conversation not found: {str(e)}",
                MISSING_FIELD,
                400
            )
        except Exception as e:
            logger.error(f"Error retrieving conversation: {e}", exc_info=True)
            return format_error_response(
                INTERNAL_ERROR,
                "Failed to retrieve conversation",
                DATABASE_ERROR,
                500
            )
