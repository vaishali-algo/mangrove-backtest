import os
import time
from openai import OpenAI
from typing import Dict


class LLMAssistant:
    """A wrapper for the OpenAI Assistants API focused on strategy generation."""

    def __init__(self, assistant_id: str = None):
        self.client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
        self.assistant_id = assistant_id or self._create_strategy_assistant()

    def _create_strategy_assistant(self) -> str:
        """Creates or retrieves the OpenAI Assistant configured for strategy generation."""
        from MangroveApp.domains.ai_copilot.prompts.prompts import load_prompt, load_context

        template = load_prompt("q_prompt")
        context = load_context("reference_context.txt")

        system_instructions = template.get("system_prompt", "")
        if context:
            system_instructions += f"\n\n### Reference Context\n{context}"

        assistant = self.client.beta.assistants.create(
            name="Mangrove Strategy Generation Assistant",
            instructions=system_instructions,
            model="gpt-4o",
            tools=[{"type": "code_interpreter"}, {"type": "file_search"}]
        )
        return assistant.id

    def create_thread(self) -> str:
        """Creates a new conversation thread."""
        return self.client.beta.threads.create().id

    def add_message(self, thread_id: str, content: str, role: str = "user"):
        """Adds a message to a thread."""
        self.client.beta.threads.messages.create(thread_id=thread_id, role=role, content=content)

    def run_assistant(self, thread_id: str, strategy_name: str) -> Dict:
        """Runs the assistant on the thread and waits for the response."""
        run = self.client.beta.threads.runs.create(
            thread_id=thread_id,
            assistant_id=self.assistant_id,
            instructions=f"The user wants to create a strategy named '{strategy_name}'. Please generate the required JSON and Python code."
        )

        while run.status in ['queued', 'in_progress']:
            time.sleep(1)
            run = self.client.beta.threads.runs.retrieve(thread_id=thread_id, run_id=run.id)

        if run.status == 'completed':
            messages = self.client.beta.threads.messages.list(thread_id=thread_id, order="desc", limit=1)
            response = messages.data[0].content[0].text.value
            return {"status": "success", "response": response}
        else:
            return {"status": "error", "error": f"Run failed with status: {run.status}"}

    def upload_file_to_thread(self, thread_id: str, file_path: str):
        """Uploads a file and attaches it to a message in the thread for context."""
        try:
            with open(file_path, "rb") as file:
                uploaded_file = self.client.files.create(file=file, purpose="assistants")

            self.client.beta.threads.messages.create(
                thread_id=thread_id,
                role="user",
                content=f"For your context, here is the content of `{os.path.basename(file_path)}` that was just generated.",
                attachments=[{"file_id": uploaded_file.id, "tools": [{"type": "file_search"}]}]
            )
        except Exception as e:
            print(f"Warning: Could not upload {file_path} to thread {thread_id}: {e}")
