from dotenv import load_dotenv
from smolagents import CodeAgent
import litellm

from MangroveApp.domains.ai_copilot.prompts.prompts import *

load_dotenv()


class Agent(CodeAgent):
    """An agent that uses a python interpreter and can respond in string or python objects.

    The agent is given access to source code of a module. It uses that to write code.
    The results of the code written can be persistent or not (by default persistent).
    The agent can return string answers or python objects.
    If the answer is a python object, its creation should be part of the internal
    thought process of the agent for documentation.

    The agent can save its memory as a string, and the executor state is saved as a python object.
    The agent can load memory and state.

    Example usage:
        agent = Agent(
            name="sc_agent",
            tools=[],
            prompt_templates=prepare_sc_prompt_templates(),
            model_name="gpt-4o",
        )
        agent.run("Create a supply chain graph with 3 nodes and 2 edges.")
        # agent will create a graph object.
        agent.run("What is the shortest path between node 1 and node 3?")
        # agent will use the graph object to find the shortest path and return it as a string.
    """

    def __init__(
        self,
        name="q_agent",
        tools=None,
        prompt_templates=None,
        model_name=None,
        persistent=True,
        **kwargs,
    ):
        if tools is None:
            tools = []
        if prompt_templates is None:
            prompt_templates = prepare_prompt_templates()
        # Use litellm for model if provided
        model = kwargs.pop("model", None)
        if model is None and model_name is not None:
            # Use litellm to get model
            model = litellm.Model(model_name)
        super().__init__(
            tools=tools,
            model=model,
            prompt_templates=prompt_templates,
            name=name,
            **kwargs,
        )
        self.persistent = persistent

    def run(
        self,
        task,
        stream=False,
        reset=False,
        images=None,
        additional_args=None,
        max_steps=None,
    ):
        """
        Run the agent on a given task. Returns either a string or a python object, depending on the result.
        """
        result = super().run(
            task=task,
            stream=stream,
            reset=reset,
            images=images,
            additional_args=additional_args,
            max_steps=max_steps,
        )
        # If the result is a string, return as is. If it's a python object, return the object.
        return result.output if hasattr(result, "output") else result

    def save_memory(self, path):
        """Save agent memory to a file as a string."""
        with open(path, "w") as f:
            f.write(str(self.memory))

    def load_memory(self, path):
        """Load agent memory from a file."""
        with open(path, "r") as f:
            mem_str = f.read()
        # If AgentMemory supports from_string, use it
        if hasattr(self.memory, "from_string"):
            self.memory = self.memory.from_string(mem_str)
        else:
            self.memory = mem_str

    def save_state(self, path):
        """Save executor state as a python object using pickle."""
        import pickle

        with open(path, "wb") as f:
            pickle.dump(self.state, f)

    def load_state(self, path):
        """Load executor state from a pickle file."""
        import pickle

        with open(path, "rb") as f:
            self.state = pickle.load(f)
