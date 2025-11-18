# Moved from utils/prompts.py
import importlib.resources
import re
import yaml
import importlib
from MangroveApp.domains.ai_copilot import prompts as prompts_package

def prepare_prompt_templates(template, context=None):
    if context is None:
        return template
    context_instructions = f"""Here is the reference information necessary to understand how to generate the functions and json output.\n\n"        \`\`\`\n{context}\n\`\`\`\n"""
    template["system_prompt"] = template["system_prompt"] + context_instructions
    return template

def substitute_variables(
    template: str, variables: dict, pattern: str = r"{{(.*?)}}") -> str:
    """Replace variables matching pattern with values.
    Args:
        template (str): The template string
        pattern (str): The regex pattern to match
        variables (dict): The variables and substitutions
    Returns: str
        The populated template
    """
    def replacer(match):
        key = match.group(1)
        return str(variables.get(key, match.group(0)))
    return re.sub(pattern, replacer, template)

def load_context(context_file_name: str) -> str:
    """Loads context from a text file within the domain's prompts package."""
    with importlib.resources.open_text(prompts_package, context_file_name) as f:
        return f.read()

def load_prompt(prompt_file_name: str) -> dict:
    """Loads prompts from a YAML file within the domain's prompts package."""
    with importlib.resources.open_text(prompts_package, prompt_file_name + ".yaml") as f:
        return yaml.safe_load(f)

def list_prompts() -> list[str]:
    """List all available prompts in the prompts package."""
    try:
        return [
            f.name[:-5]
            for f in importlib.resources.files(prompts_package).iterdir()
            if f.name.endswith(".yaml")
        ]
    except:
        # Fallback to file system
        import os
        prompts_dir = os.path.dirname(__file__) + "/prompts"
        return [
            f[:-5] for f in os.listdir(prompts_dir)
            if f.endswith(".yaml")
        ]
