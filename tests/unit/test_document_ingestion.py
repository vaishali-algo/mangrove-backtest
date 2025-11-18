"""
Unit tests for RAG document ingestion pipeline.

Tests document parsing, metadata extraction, and ingestion orchestration.
"""

import json
import pytest
import tempfile
from pathlib import Path

from MangroveApp.domains.ai_copilot.rag.document_ingestion import (
    DocumentType,
    Document,
    SignalParser,
    ToolSpecParser,
    SignalSpecParser,
    StrategyValidationSpecParser,
    ThresholdSpecParser,
    StateMachineParser,
    StateParser,
    MetadataExtractor,
    DocumentIngestionService,
)


class TestMetadataExtractor:
    """Test metadata extraction and enrichment"""
    
    def test_extract_metadata_basic(self):
        """Verify metadata extraction adds standard fields"""
        doc = Document(
            doc_type=DocumentType.SIGNAL,
            name="test_signal",
            description="Test description",
            content="Test content for testing purposes",
            metadata={"domain": "entry"}
        )
        
        extracted = MetadataExtractor.extract_metadata(doc)
        
        assert extracted["doc_type"] == "signal"
        assert extracted["source_file"] == "unknown"
        assert extracted["content_length"] == len(doc.content)
        assert extracted["name"] == "test_signal"
        assert extracted["description"] == "Test description"
        assert "searchable_tags" in extracted
    
    def test_extract_metadata_searchable_tags(self):
        """Verify searchable tags are generated"""
        doc = Document(
            doc_type=DocumentType.TOOL_SPEC,
            name="get_reference_context",
            description="Get context",
            content="Tool definition",
            metadata={"spec_type": "tool"}
        )
        
        extracted = MetadataExtractor.extract_metadata(doc)
        
        tags = extracted["searchable_tags"]
        assert "tool_spec" in tags
        assert "get_reference_context" in tags
        assert "tool" in tags
    
    def test_extract_metadata_with_source_file(self):
        """Verify source file is preserved"""
        doc = Document(
            doc_type=DocumentType.SIGNAL,
            name="sma_cross",
            description="SMA crossing",
            content="Content",
            metadata={"domain": "entry"},
            source_file="signals_metadata.json"
        )
        
        extracted = MetadataExtractor.extract_metadata(doc)
        
        assert extracted["source_file"] == "signals_metadata.json"
    
    def test_extract_metadata_preserves_existing_metadata(self):
        """Verify existing metadata is preserved"""
        doc = Document(
            doc_type=DocumentType.SIGNAL,
            name="test",
            description="Test",
            content="Content",
            metadata={"domain": "entry", "params": {"period": 20}, "custom_field": "custom_value"}
        )
        
        extracted = MetadataExtractor.extract_metadata(doc)
        
        assert extracted["domain"] == "entry"
        assert extracted["params"] == {"period": 20}
        assert extracted["custom_field"] == "custom_value"


class TestDocumentValidation:
    """Test Document.validate() method"""
    
    def test_valid_document(self):
        """Verify valid document passes validation"""
        doc = Document(
            doc_type=DocumentType.SIGNAL,
            name="test_signal",
            description="Test signal",
            content="Test content",
            metadata={"domain": "entry"}
        )
        is_valid, errors = doc.validate()
        assert is_valid is True
        assert len(errors) == 0
    
    def test_missing_name(self):
        """Verify validation fails with missing name"""
        doc = Document(
            doc_type=DocumentType.SIGNAL,
            name="",
            description="Test signal",
            content="Test content",
            metadata={}
        )
        is_valid, errors = doc.validate()
        assert is_valid is False
        assert any("name" in e for e in errors)
    
    def test_missing_description(self):
        """Verify validation fails with missing description"""
        doc = Document(
            doc_type=DocumentType.SIGNAL,
            name="test_signal",
            description="",
            content="Test content",
            metadata={}
        )
        is_valid, errors = doc.validate()
        assert is_valid is False
        assert any("description" in e for e in errors)
    
    def test_missing_content(self):
        """Verify validation fails with missing content"""
        doc = Document(
            doc_type=DocumentType.SIGNAL,
            name="test_signal",
            description="Test signal",
            content="",
            metadata={}
        )
        is_valid, errors = doc.validate()
        assert is_valid is False
        assert any("content" in e for e in errors)


class TestSignalParser:
    """Test signal metadata parsing"""
    
    def test_parse_signals_valid(self):
        """Verify signal parsing creates correct documents"""
        signals_data = {
            "test_signal": {
                "rule_name": "test_signal",
                "description": "Test signal description",
                "params": {
                    "period": {"type": "int", "description": "Period in bars"}
                },
                "min_history": 2,
                "requires": ["Close"],
                "domain": "entry"
            }
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(signals_data, f)
            temp_file = f.name
        
        try:
            docs = SignalParser.parse_signals(temp_file)
            assert len(docs) == 1
            
            doc = docs[0]
            assert doc.doc_type == DocumentType.SIGNAL
            assert doc.name == "test_signal"
            assert doc.description == "Test signal description"
            assert "Test signal description" in doc.content
            assert "Parameters" in doc.content
            assert doc.metadata["domain"] == "entry"
            assert doc.metadata["min_history"] == 2
            assert doc.source_file == "signals_metadata.json"
        finally:
            Path(temp_file).unlink()
    
    def test_parse_signals_missing_file(self):
        """Verify graceful handling of missing file"""
        docs = SignalParser.parse_signals("/nonexistent/signals_metadata.json")
        assert len(docs) == 0


class TestToolSpecParser:
    """Test tool specification parsing"""
    
    def test_parse_tool_spec_valid(self):
        """Verify tool spec parsing creates correct documents"""
        spec_data = {
            "tools": [
                {
                    "type": "function",
                    "function": {
                        "name": "get_reference_context",
                        "description": "Get reference context",
                        "parameters": {"type": "object"}
                    }
                }
            ]
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(spec_data, f)
            temp_file = f.name
        
        try:
            docs = ToolSpecParser.parse_tool_spec(temp_file)
            assert len(docs) == 1
            
            doc = docs[0]
            assert doc.doc_type == DocumentType.TOOL_SPEC
            assert doc.name == "get_reference_context"
            assert "get_reference_context" in doc.content
            assert doc.metadata["spec_section"] == "tools"
        finally:
            Path(temp_file).unlink()
    
    def test_parse_tool_spec_skips_non_function_tools(self):
        """Verify non-function tools are skipped"""
        spec_data = {
            "tools": [
                {"type": "code_interpreter"},
                {
                    "type": "function",
                    "function": {
                        "name": "valid_tool",
                        "description": "Valid tool",
                        "parameters": {}
                    }
                }
            ]
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(spec_data, f)
            temp_file = f.name
        
        try:
            docs = ToolSpecParser.parse_tool_spec(temp_file)
            assert len(docs) == 1
            assert docs[0].name == "valid_tool"
        finally:
            Path(temp_file).unlink()


class TestSignalSpecParser:
    """Test signal specification parsing"""
    
    def test_parse_signal_spec_creates_documents(self):
        """Verify signal spec parsing creates documents for sections"""
        spec_data = {
            "meta_schema": {
                "type": "object",
                "required": ["rule_name"]
            },
            "signature_contract": {
                "signature_pattern": "def <name>(df: pd.DataFrame, <params>) -> bool",
                "rules": ["Rule 1", "Rule 2"],
                "disallowed": ["*args", "**kwargs"]
            },
            "behavior_contract": {
                "returns": "bool",
                "side_effects": "None",
                "errors": "Return False on error",
                "insufficient_history": "Guard early",
                "determinism": "Pure function"
            }
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(spec_data, f)
            temp_file = f.name
        
        try:
            docs = SignalSpecParser.parse_signal_spec(temp_file)
            assert len(docs) == 3
            
            names = {doc.name for doc in docs}
            assert "signal_spec_meta_schema" in names
            assert "signal_spec_signature_contract" in names
            assert "signal_spec_behavior_contract" in names
            
            for doc in docs:
                assert doc.doc_type == DocumentType.SIGNAL_SPEC
        finally:
            Path(temp_file).unlink()


class TestStrategyValidationSpecParser:
    """Test strategy validation specification parsing"""
    
    def test_parse_strategy_validation_spec(self):
        """Verify strategy validation spec creates documents"""
        spec_data = {
            "checks": [
                {"id": "import_whitelist", "desc": "Check imports"},
                {"id": "decorator_present", "desc": "Check decorator"}
            ],
            "violation_codes": ["import_fail", "decorator_missing"],
            "result_schema": {
                "type": "object",
                "required": ["status", "violations"]
            }
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(spec_data, f)
            temp_file = f.name
        
        try:
            docs = StrategyValidationSpecParser.parse_strategy_validation_spec(temp_file)
            assert len(docs) == 2
            
            names = {doc.name for doc in docs}
            assert "strategy_validation_checks" in names
            assert "strategy_validation_result_schema" in names
            
            for doc in docs:
                assert doc.doc_type == DocumentType.STRATEGY_VALIDATION_SPEC
        finally:
            Path(temp_file).unlink()


class TestStateMachineParser:
    """Test state machine specification parsing"""
    
    def test_parse_state_machine_valid(self):
        """Verify state machine parsing creates correct documents"""
        sm_data = {
            "state_machine": {
                "start": "collect_user_input",
                "routes": [
                    {"from": "collect_user_input", "condition": "info_sufficient", "to": "plan_signals"},
                    {"from": "plan_signals", "condition": "rules_needed", "to": "generate_signal"}
                ]
            },
            "states": {
                "collect_user_input": {"purpose": "Collect input"},
                "plan_signals": {"purpose": "Plan signals"},
                "generate_signal": {"purpose": "Generate signal"}
            }
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(sm_data, f)
            temp_file = f.name
        
        try:
            docs = StateMachineParser.parse_state_machine(temp_file)
            assert len(docs) == 1
            
            doc = docs[0]
            assert doc.doc_type == DocumentType.STATE_MACHINE
            assert doc.name == "state_machine_definition"
            assert "collect_user_input" in doc.content
            assert "plan_signals" in doc.content
            assert doc.metadata["start_state"] == "collect_user_input"
            assert doc.metadata["num_routes"] == 2
            assert len(doc.metadata["states"]) == 3
        finally:
            Path(temp_file).unlink()
    
    def test_parse_state_machine_missing_file(self):
        """Verify graceful handling of missing file"""
        docs = StateMachineParser.parse_state_machine("/nonexistent/state_machine.json")
        assert len(docs) == 0


class TestThresholdSpecParser:
    """Test threshold specification parsing"""
    
    def test_parse_threshold_spec(self):
        """Verify threshold spec creates documents"""
        spec_data = {
            "thresholds": {
                "sortino_min": 1.5,
                "sharpe_min": 1.2,
                "max_drawdown_max": 0.7
            },
            "decision_rule": "PASS if sortino >= sortino_min AND sharpe >= sharpe_min"
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(spec_data, f)
            temp_file = f.name
        
        try:
            docs = ThresholdSpecParser.parse_threshold_spec(temp_file)
            assert len(docs) == 1
            
            doc = docs[0]
            assert doc.doc_type == DocumentType.THRESHOLD_SPEC
            assert doc.name == "threshold_spec_thresholds"
            assert "sortino_min: 1.5" in doc.content
            assert "PASS if" in doc.content
        finally:
            Path(temp_file).unlink()


class TestStateParser:
    """Test state definition parsing"""
    
    def test_parse_states_valid(self):
        """Verify state parsing creates correct documents"""
        state_data = {
            "states": {
                "collect_user_input": {
                    "purpose": "Collect user input",
                    "input_types": ["initial_request"],
                    "output_format": {"type": "object"}
                },
                "generate_signal": {
                    "purpose": "Generate signal code",
                    "input_types": ["signal_request"]
                }
            }
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(state_data, f)
            temp_file = f.name
        
        try:
            docs = StateParser.parse_states(temp_file)
            assert len(docs) == 2
            
            names = {doc.name for doc in docs}
            assert "collect_user_input" in names
            assert "generate_signal" in names
            
            for doc in docs:
                assert doc.doc_type == DocumentType.STATE
                assert "Input Types:" in doc.content
        finally:
            Path(temp_file).unlink()
    
    def test_parse_states_missing_file(self):
        """Verify graceful handling of missing state prompts"""
        docs = StateParser.parse_states("/nonexistent/state_prompts.json")
        assert len(docs) == 0


class TestDocumentIngestionService:
    """Test document ingestion orchestration"""
    
    def test_ingest_state_machine(self):
        """Verify state machine ingestion"""
        sm_data = {
            "state_machine": {
                "start": "collect_user_input",
                "routes": [
                    {"from": "collect_user_input", "condition": "ok", "to": "plan_signals"}
                ]
            },
            "states": {"collect_user_input": {}}
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(sm_data, f)
            temp_file = f.name
        
        try:
            service = DocumentIngestionService()
            docs = list(service.ingest_state_machine(temp_file))
            
            assert len(docs) == 1
            assert docs[0].doc_type == DocumentType.STATE_MACHINE
        finally:
            Path(temp_file).unlink()
    
    def test_ingest_signals(self):
        """Verify signal ingestion"""
        signals_data = {
            "sma_cross": {
                "rule_name": "sma_cross",
                "description": "SMA crossover",
                "params": {},
                "min_history": 2,
                "requires": ["Close"]
            }
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(signals_data, f)
            temp_file = f.name
        
        try:
            service = DocumentIngestionService()
            docs = list(service.ingest_signals(temp_file))
            
            assert len(docs) == 1
            assert docs[0].doc_type == DocumentType.SIGNAL
        finally:
            Path(temp_file).unlink()
    
    def test_ingest_tool_spec(self):
        """Verify tool spec ingestion"""
        spec_data = {
            "tools": [
                {
                    "type": "function",
                    "function": {
                        "name": "test_tool",
                        "description": "Test",
                        "parameters": {}
                    }
                }
            ]
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(spec_data, f)
            temp_file = f.name
        
        try:
            service = DocumentIngestionService()
            docs = list(service.ingest_tool_spec(temp_file))
            
            assert len(docs) == 1
            assert docs[0].doc_type == DocumentType.TOOL_SPEC
        finally:
            Path(temp_file).unlink()
    
    def test_ingest_signal_spec(self):
        """Verify signal spec ingestion"""
        spec_data = {
            "meta_schema": {"type": "object"},
            "signature_contract": {
                "signature_pattern": "def f(df) -> bool",
                "rules": [],
                "disallowed": []
            }
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(spec_data, f)
            temp_file = f.name
        
        try:
            service = DocumentIngestionService()
            docs = list(service.ingest_signal_spec(temp_file))
            
            assert len(docs) == 2
            for doc in docs:
                assert doc.doc_type == DocumentType.SIGNAL_SPEC
        finally:
            Path(temp_file).unlink()
    
    def test_ingest_strategy_validation_spec(self):
        """Verify strategy validation spec ingestion"""
        spec_data = {
            "checks": [{"id": "test", "desc": "Test check"}],
            "result_schema": {"type": "object"}
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(spec_data, f)
            temp_file = f.name
        
        try:
            service = DocumentIngestionService()
            docs = list(service.ingest_strategy_validation_spec(temp_file))
            
            assert len(docs) == 2
            for doc in docs:
                assert doc.doc_type == DocumentType.STRATEGY_VALIDATION_SPEC
        finally:
            Path(temp_file).unlink()
    
    def test_ingest_threshold_spec(self):
        """Verify threshold spec ingestion"""
        spec_data = {
            "thresholds": {"sortino_min": 1.5}
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(spec_data, f)
            temp_file = f.name
        
        try:
            service = DocumentIngestionService()
            docs = list(service.ingest_threshold_spec(temp_file))
            
            assert len(docs) == 1
            assert docs[0].doc_type == DocumentType.THRESHOLD_SPEC
        finally:
            Path(temp_file).unlink()
    
    def test_ingest_state_prompts(self):
        """Verify state prompt ingestion"""
        state_data = {
            "states": {
                "test_state": {
                    "purpose": "Test purpose",
                    "input_types": []
                }
            }
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(state_data, f)
            temp_file = f.name
        
        try:
            service = DocumentIngestionService()
            docs = list(service.ingest_state_prompts(temp_file))
            
            assert len(docs) == 1
            assert docs[0].doc_type == DocumentType.STATE
        finally:
            Path(temp_file).unlink()
    
    def test_document_types_are_distinct(self):
        """Verify different spec types are distinct"""
        assert DocumentType.TOOL_SPEC != DocumentType.SIGNAL_SPEC
        assert DocumentType.SIGNAL_SPEC != DocumentType.STRATEGY_VALIDATION_SPEC
        assert DocumentType.STRATEGY_VALIDATION_SPEC != DocumentType.THRESHOLD_SPEC
        assert DocumentType.TOOL_SPEC != DocumentType.THRESHOLD_SPEC
