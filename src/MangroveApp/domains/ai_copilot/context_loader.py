"""[This is overly complicated. we just need to either load all files, or load files specified if a list is provided]
Context file loader for AI Copilot strategy templates and examples."""


import os
from pathlib import Path
from typing import Optional


class ContextLoader:
    """Loads context files (strategy schema, examples) from disk."""

    def __init__(self, context_dir: Optional[str] = None):
        """
        Initialize context loader.

        Args:
            context_dir: Path to context directory. If None, uses CONTEXT_DIR_PATH env var
                        or default location.
        """
        if context_dir is None:
            context_dir = os.getenv(
                "CONTEXT_DIR_PATH",
                str(Path(__file__).parent / "context")
            )
        self.context_dir = Path(context_dir)

    def load_file(self, filename: str) -> str:
        """
        Load a context file and return its content.

        Args:
            filename: Name of file to load (e.g., 'strategy_schema.json')

        Returns:
            File content as string

        Raises:
            FileNotFoundError: If file does not exist
        """
        filepath = self.context_dir / filename
        if not filepath.exists():
            raise FileNotFoundError(f"Context file not found: {filepath}")
        return filepath.read_text(encoding='utf-8')

    def get_strategy_schema(self) -> str:
        """
        Load strategy_schema.json.

        Returns:
            Strategy schema JSON as string
        """
        return self.load_file("strategy_schema.json")

    def get_example_bundle(self) -> str:
        """
        Load example_bundle.txt.

        Returns:
            Example bundle content as string
        """
        return self.load_file("example_bundle.txt")

    def file_exists(self, filename: str) -> bool:
        """
        Check if a context file exists.

        Args:
            filename: Name of file to check

        Returns:
            True if file exists, False otherwise
        """
        filepath = self.context_dir / filename
        return filepath.exists()

