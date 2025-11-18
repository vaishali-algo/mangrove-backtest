"""Tests for context loader."""

import pytest
from pathlib import Path
from MangroveApp.domains.ai_copilot.context_loader import ContextLoader


class TestContextLoader:
    """Tests for ContextLoader class."""

    @pytest.fixture
    def context_loader(self):
        """Create a context loader instance."""
        return ContextLoader()

    def test_context_dir_exists(self, context_loader):
        """Test that context directory exists."""
        assert context_loader.context_dir.exists()

    def test_load_strategy_schema(self, context_loader):
        """Test loading strategy_schema.json."""
        schema = context_loader.get_strategy_schema()
        assert isinstance(schema, str)
        assert len(schema) > 0
        assert "strategy" in schema.lower()

    def test_load_example_bundle(self, context_loader):
        """Test loading example_bundle.txt."""
        examples = context_loader.get_example_bundle()
        assert isinstance(examples, str)
        assert len(examples) > 0
        assert "sma_cross" in examples

    def test_strategy_schema_is_valid_json(self, context_loader):
        """Test that strategy_schema.json is valid JSON."""
        import json
        schema = context_loader.get_strategy_schema()
        json_obj = json.loads(schema)
        assert "title" in json_obj
        assert json_obj["title"] == "Trading Strategy"

    def test_file_exists_returns_true_for_valid_files(self, context_loader):
        """Test file_exists returns True for valid files."""
        assert context_loader.file_exists("strategy_schema.json")
        assert context_loader.file_exists("example_bundle.txt")

    def test_file_exists_returns_false_for_missing_files(self, context_loader):
        """Test file_exists returns False for missing files."""
        assert not context_loader.file_exists("nonexistent_file.txt")

    def test_load_file_raises_error_for_missing_file(self, context_loader):
        """Test load_file raises FileNotFoundError for missing files."""
        with pytest.raises(FileNotFoundError):
            context_loader.load_file("nonexistent_file.txt")

    def test_context_content_contains_examples(self, context_loader):
        """Test that example bundle contains expected signal definitions."""
        examples = context_loader.get_example_bundle()
        expected_signals = ["sma_cross_entry", "is_above_sma", "sma_cross_exit"]
        for signal in expected_signals:
            assert signal in examples, f"Expected signal '{signal}' not found in examples"

    def test_schema_contains_required_fields(self, context_loader):
        """Test that strategy schema contains required field definitions."""
        import json
        schema = context_loader.get_strategy_schema()
        json_obj = json.loads(schema)
        assert "required" in json_obj
        assert "name" in json_obj["required"]
        assert "entry" in json_obj["required"]

