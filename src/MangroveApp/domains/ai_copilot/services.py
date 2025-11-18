import os
import time
import uuid
import re
import json
from dotenv import load_dotenv
from openai import OpenAI
from MangroveApp.utils.utils import Utils
from MangroveApp.domains.ai_copilot.db import ChatDataLayer
from MangroveApp.domains.ai_copilot.context_loader import ContextLoader
from MangroveApp.domains.ai_copilot.domain_models.state_machine_models import WorkingContext
from MangroveApp.domains.ai_copilot.controller.state_machine import StateMachine

load_dotenv(override=True)

# Setup structured logging
from MangroveApp.utils.structured_logger import get_structured_logger
logger = get_structured_logger(__name__)

# Initialize data layer (single instance)
chat_layer = ChatDataLayer()

# Initialize state machine (single instance)
_state_machine = None

def get_state_machine() -> StateMachine:
    global _state_machine
    if _state_machine is None:
        _state_machine = StateMachine(logger)
    return _state_machine

_tenant_context = None
PROVIDER_ALIAS = os.getenv("COPILOT_PROVIDER", "openai")


def _get_default_tenant() -> tuple[str, str]:
    global _tenant_context
    if _tenant_context is None:
        user = Utils.get_default_user()
        org_id = user.get("org_id")
        user_id = user.get("id")
        if not org_id or not user_id:
            raise ValueError("Default user record is missing org_id or id")
        _tenant_context = (org_id, user_id)
    return _tenant_context


# --- Client and Assistant Management ---
_openai_client = None
_assistant_id = None


def get_openai_client() -> OpenAI:
    """Get OpenAI client preferring local environment, falling back to Google Secrets."""
    print("🟡=== GET OPENAI CLIENT START ===🟡")
    
    try:
        api_key = os.getenv("OPENAI_API_KEY")
        if api_key:
            print("🟢 Using OpenAI API key from local environment")
        else:
            print("🟡 OPENAI_API_KEY not set locally, fetching from Google Secret Manager...")
            res = Utils.get_google_secret()
            print("🟢 Google Secret retrieved successfully: ", getattr(res, 'payload', None))
            api_key = res.payload.data.decode("UTF-8")
            print(f"🟡 API key decoded, length: {len(api_key)} characters")
        
        print("🟢 Creating OpenAI client...")
        client = OpenAI(api_key=api_key)
        print("🟢 OpenAI client created successfully")
        
        print("🟢=== GET OPENAI CLIENT SUCCESS ===🟢")
        return client
        
    except Exception as e:
        print(f"🔴=== GET OPENAI CLIENT FAILED ===🔴")
        print(f"🔴 Error: {str(e)}")
        print(f"🔴 Exception type: {type(e).__name__}")
        import traceback
        print(f"🔴 Traceback: {traceback.format_exc()}")
        raise

def get_assistant_id() -> str:
    """
    Get the OpenAI Assistant ID from environment.
    
    Returns:
        str: The assistant ID if set in environment
        
    Raises:
        ValueError: If OPENAI_ASSISTANT_ID is not set in environment
        
    Note:
        This is optional - assistant is only needed for MCP tool execution,
        which is not yet integrated. If not needed, this can be skipped.
    """
    global _assistant_id
    if _assistant_id:
        return _assistant_id

    assistant_id = os.getenv("OPENAI_ASSISTANT_ID")
    if not assistant_id:
        logger.warning("[OPENAI] OPENAI_ASSISTANT_ID not set in environment. Assistant-based tool execution will not be available.")
        return None

    _assistant_id = assistant_id
    logger.info("[OPENAI] Using OpenAI assistant ID from environment")
    return _assistant_id


def create_conversation() -> dict:
    """Creates a new OpenAI thread and stores its metadata in the database."""
    client = get_openai_client()
    logger.info("[OPENAI] Creating new conversation thread")
    thread = client.beta.threads.create()
    logger.info(f"[OPENAI] Thread created: {thread.id}")
    session_id = uuid.uuid4()
    title = "New Conversation"
    org_id, user_id = _get_default_tenant()

    # Delegate to data layer
    chat = chat_layer.create_chat(
        org_id=org_id,
        user_id=user_id,
        provider=PROVIDER_ALIAS,
        session_id=session_id,
        thread_id=thread.id,
        title=title,
        working_context={}
    )
    
    return {
        "session_id": str(chat.session_id),
        "openai_thread_id": chat.thread_id,
        "created_at": chat.created_at.isoformat(),
        "title": chat.title,
        "org_id": chat.org_id,
        "user_id": chat.user_id,
        "provider": chat.provider,
    }



def list_conversations() -> list:
    """Lists all stored conversations from the database."""
    org_id, user_id = _get_default_tenant()

    # Delegate to data layer
    conversations = chat_layer.list_chats_by_user(
        org_id=org_id,
        user_id=user_id
    )
    
    # Convert entities to dictionaries (matching API contract)
    return [
        {
            "session_id": conv.session_id,
            "openai_thread_id": conv.thread_id,
            "title": conv.title,
            "created_at": conv.created_at.isoformat(),
            "provider": conv.provider,
            "org_id": conv.org_id,
            "user_id": conv.user_id,
        }
        for conv in conversations
    ]


def get_latest_conversation() -> dict:
    """Retrieves the most recently created conversation from the database."""
    org_id, user_id = _get_default_tenant()

    # Delegate to data layer
    conversation = chat_layer.get_latest_chat(
        org_id=org_id,
        user_id=user_id
    )
    
    # Return empty dict if no conversation found (matches API contract)
    if not conversation:
        return {}
    
    return {
        "session_id": conversation.session_id,
        "openai_thread_id": conversation.thread_id,
        "title": conversation.title,
        "created_at": conversation.created_at.isoformat(),
        "provider": conversation.provider,
        "org_id": conversation.org_id,
        "user_id": conversation.user_id,
    }


def get_conversation_thread_id(session_id: str) -> str:
    """Retrieves the OpenAI thread_id for a given session_id."""
    org_id, user_id = _get_default_tenant()

    # Delegate to data layer (handles UUID validation and lookup)
    return chat_layer.get_thread_id(
        session_id=session_id,
        org_id=org_id,
        user_id=user_id
    )


def post_message(session_id: str, user_message: str) -> dict:
    """Posts a message through the state machine workflow."""
    import uuid as uuid_module
    
    org_id, user_id = _get_default_tenant()
    thread_id = get_conversation_thread_id(session_id)
    
    # Ensure session_id is UUID for database lookups
    if isinstance(session_id, str):
        try:
            session_id = uuid_module.UUID(session_id)
        except ValueError:
            logger.error(f"[STATE MACHINE] Invalid session_id format: {session_id}")
            raise ValueError(f"Invalid session_id format: {session_id}")
    
    logger.info(f"[STATE MACHINE] Processing message for session: {session_id}")
    logger.info(f"[STATE MACHINE] User message: {user_message[:100]}...")
    
    # Get the chat to retrieve existing working context
    chat = chat_layer.get_chat_by_session(session_id, org_id, user_id)
    logger.info(f"[STATE MACHINE] Chat lookup result: {chat is not None}")
    
    if not chat:
        logger.error(f"[STATE MACHINE] Chat not found for session {session_id}. This should have been created by start_new_conversation.")
        raise ValueError(f"Chat not found for session {session_id}")
    
    # Initialize or restore WorkingContext from database
    if chat and chat.working_context:
        # Restore existing context from database
        logger.info(f"[STATE MACHINE] Restoring context from database")
        context = WorkingContext(
            session_id=session_id,
            user_id=chat.user_id,
            current_mode=chat.working_context.get("current_mode", "collect_user_input"),
            next_mode=chat.working_context.get("next_mode", ""),
            strategy_request=chat.working_context.get("strategy_request", {}),
            clarification_answers=chat.working_context.get("clarification_answers", {}),
            rules_needed=chat.working_context.get("rules_needed", []),
            generated_rules=chat.working_context.get("generated_rules", {}),
            metadata={"user_message": user_message}
        )
        logger.info(f"[STATE MACHINE] Restored current_mode: {context.current_mode}, next_mode: {context.next_mode}")
    else:
        # First message, start fresh
        logger.info(f"[STATE MACHINE] Starting new context at collect_user_input")
        context = WorkingContext(
            session_id=session_id,
            current_mode="collect_user_input",
            next_mode="",
            metadata={"user_message": user_message}
        )
    
    # Execute state machine
    try:
        state_machine = get_state_machine()
        updated_context = state_machine.execute(context)
        
        logger.info(f"[STATE MACHINE] State execution complete")
        logger.info(f"[STATE MACHINE] Current mode: {updated_context.current_mode}")
        logger.info(f"[STATE MACHINE] Next mode (pending): {updated_context.next_mode}")
        logger.info(f"[STATE MACHINE] Strategy request: {updated_context.strategy_request}")
        
        # Save updated context back to database
        try:
            if chat:  # Only save if chat exists
                working_context_dict = {
                    "current_mode": updated_context.current_mode,
                    "next_mode": updated_context.next_mode,
                    "strategy_request": updated_context.strategy_request,
                    "clarification_answers": updated_context.clarification_answers,
                    "rules_needed": updated_context.rules_needed,
                    "generated_rules": updated_context.generated_rules,
                }
                chat_layer.update_working_context(chat.id, working_context_dict)
                logger.info(f"[STATE MACHINE] Working context saved to database")
                logger.info(f"[STATE MACHINE] Saved state - current_mode: {updated_context.current_mode}, next_mode: {updated_context.next_mode}")
            else:
                logger.warning(f"[STATE MACHINE] No chat found for session {session_id}, skipping context save")
        except Exception as save_error:
            logger.error(f"[STATE MACHINE] Failed to save working context: {save_error}", exc_info=True)
        
        # Get response from state (state is responsible for generating it)
        response_text = updated_context.metadata.get('response', 
            f"Processing in {updated_context.current_mode} state. Awaiting next instruction.")
        
        # Add messages to OpenAI thread for conversation history
        try:
            client = get_openai_client()
            
            # Add user message to thread
            client.beta.threads.messages.create(
                thread_id=thread_id,
                role="user",
                content=user_message
            )
            logger.info(f"[STATE MACHINE] Added user message to thread {thread_id}")
            
            # Add assistant response to thread
            client.beta.threads.messages.create(
                thread_id=thread_id,
                role="assistant",
                content=response_text
            )
            logger.info(f"[STATE MACHINE] Added assistant response to thread {thread_id}")
        except Exception as openai_error:
            logger.error(f"[STATE MACHINE] Failed to add messages to OpenAI thread: {openai_error}", exc_info=True)
        
        return {
            "role": "assistant",
            "content": response_text,
            "state_info": {
                "current_mode": updated_context.current_mode,
                "strategy_request": updated_context.strategy_request
            },
            "saved_files": []
        }
        
    except Exception as e:
        logger.error(f"[STATE MACHINE] Error executing state machine: {e}", exc_info=True)
        return {
            "role": "assistant",
            "content": f"Error processing request: {str(e)}",
            "error": str(e),
            "saved_files": []
        }


def get_conversation_history(session_id: str) -> list:
    """Retrieves all messages for a given conversation thread."""
    thread_id = get_conversation_thread_id(session_id)
    client = get_openai_client()
    messages = client.beta.threads.messages.list(thread_id=thread_id, order="asc")
    return [
        {"role": msg.role, "content": content.text.value}
        for msg in messages.data
        for content in msg.content if content.type == 'text'
    ]


def save_strategy_files(ai_response_text: str) -> dict:
    """Extracts JSON and Python code from the AI's response and saves them to files."""
    strategies_dir = os.getenv("USER_STRATEGIES_DIRECTORY", "examples/strategies")
    if "~" in strategies_dir:
        strategies_dir = os.path.expanduser(strategies_dir)
    os.makedirs(strategies_dir, exist_ok=True)

    saved_files = {}
    strategy_name = None

    # Extract JSON code and strategy name
    json_match = re.search(r"```json\n(.*?)\n```", ai_response_text, re.DOTALL)
    if json_match:
        json_code = json_match.group(1)
        try:
            strategy_dict = json.loads(json_code)
            strategy_name = strategy_dict.get("name")
            if strategy_name:
                json_file_path = os.path.join(strategies_dir, f"{strategy_name}.json")
                with open(json_file_path, "w") as f:
                    json.dump(strategy_dict, f, indent=4)
                saved_files["json"] = json_file_path
            else:
                saved_files["json_error"] = "Strategy name not found in JSON."
        except json.JSONDecodeError as e:
            saved_files["json_error"] = f"Failed to parse JSON: {e}"
    else:
        saved_files["json_error"] = "No JSON code block found."

    # Extract Python code
    python_match = re.search(r"```python\n(.*?)\n```", ai_response_text, re.DOTALL)
    if python_match:
        if strategy_name:
            python_code = python_match.group(1)
            py_file_path = os.path.join(strategies_dir, f"{strategy_name}.py")
            with open(py_file_path, "w") as f:
                f.write(python_code)
            saved_files["python"] = py_file_path
        else:
            saved_files["python_error"] = "Cannot save Python file without a strategy name from JSON."
    else:
        saved_files["python_error"] = "No Python code block found."

    return saved_files
