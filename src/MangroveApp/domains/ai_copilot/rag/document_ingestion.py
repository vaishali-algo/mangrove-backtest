"""
Document Ingestion Pipeline for RAG.

Handles reading, parsing, and preparing documents for vector embedding.
Supports signals, specs, prompts, state machines, and agent profiles.
"""

import json
import os
import logging
from enum import Enum
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Generator, Any, Tuple
from pathlib import Path
from functools import lru_cache


class DocumentType(Enum):
    """Types of documents that can be ingested."""
    SIGNAL = "signal"
    TOOL_SPEC = "tool_spec"  # MCP tool definitions
    SIGNAL_SPEC = "signal_spec"  # Signal generation specification
    STRATEGY_VALIDATION_SPEC = "strategy_validation_spec"  # Preflight checks
    THRESHOLD_SPEC = "threshold_spec"  # Backtest performance thresholds
    STATE = "state"  # Individual state (collect_user_input, plan_signals, etc)
    STATE_MACHINE = "state_machine"  # Overall workflow structure
    AGENT_PROFILE = "agent_profile"  # Agent system prompt and behavioral guidelines
    PROMPT = "prompt"
    EXAMPLE = "example"
    STRATEGY = "strategy"


@dataclass
class Document:
    """
    Represents a single document to be embedded in the vector database.
    
    Stores semantic content for retrieval, metadata for context, and source tracking.
    Content can be: signal signatures, spec sections, state instructions, examples, etc.
    Not all documents are executable code - some are reference/context material.
    """
    doc_type: DocumentType
    name: str  # signal name, spec name, state name, etc
    description: str  # Human-readable summary
    content: str  # Content for embedding (signature, instructions, reference material)
    metadata: Dict[str, Any] = field(default_factory=dict)  # Custom metadata (domain, params, structure, etc)
    source_file: Optional[str] = None  # Original file path for audit trail
    
    def validate(self) -> Tuple[bool, List[str]]:
        """
        Validate document has all required fields.
        
        Returns:
            Tuple of (is_valid, list of error messages)
        """
        errors = []
        
        if not self.name or not isinstance(self.name, str):
            errors.append("name must be a non-empty string")
        if not self.description or not isinstance(self.description, str):
            errors.append("description must be a non-empty string")
        if not self.content or not isinstance(self.content, str):
            errors.append("content must be a non-empty string")
        if not isinstance(self.metadata, dict):
            errors.append("metadata must be a dictionary")
        if not isinstance(self.doc_type, DocumentType):
            errors.append("doc_type must be a DocumentType enum")
        
        return len(errors) == 0, errors


class SignalParser:
    """Parse signal metadata and create documents."""
    
    @staticmethod
    def parse_signals(signals_metadata_file: str) -> List[Document]:
        """
        Parse signals_metadata.json and create documents for each signal.
        
        Args:
            signals_metadata_file: Path to signals_metadata.json
            
        Returns:
            List of Document objects
        """
        documents = []
        
        try:
            with open(signals_metadata_file, 'r') as f:
                signals = json.load(f)
        except Exception as e:
            logging.warning(f"Failed to parse signals_metadata.json: {e}")
            return documents
        
        for signal_name, signal_info in signals.items():
            description = signal_info.get("description", "")
            params = signal_info.get("params", {})
            requires = signal_info.get("requires", [])
            min_history = signal_info.get("min_history", 1)
            
            # Read enriched content from JSON, fall back to basic content if not provided
            content = signal_info.get("content")
            if not content:
                content = f"""{description}

Parameters:
"""
                for param_name, param_info in params.items():
                    param_type = param_info.get("type", "unknown")
                    param_desc = param_info.get("description", "")
                    content += f"  - {param_name} ({param_type}): {param_desc}\n"
                
                content += f"""
Requires columns: {', '.join(requires)}
Minimum history: {min_history} bars
"""
            
            doc = Document(
                doc_type=DocumentType.SIGNAL,
                name=signal_name,
                description=description,
                content=content.strip(),
                metadata={
                    "domain": signal_info.get("domain"),
                    "params": params,
                    "requires": requires,
                    "min_history": min_history
                },
                source_file="signals_metadata.json"
            )
            
            is_valid, errors = doc.validate()
            if is_valid:
                documents.append(doc)
            else:
                logging.warning(f"Invalid signal document for {signal_name}: {errors}")
        
        return documents


class ToolSpecParser:
    """Parse tool_spec.json for MCP tool definitions."""
    
    @staticmethod
    def parse_tool_spec(tool_spec_file: str) -> List[Document]:
        """
        Parse tool_spec.json and create documents for each tool definition.
        
        Args:
            tool_spec_file: Path to tool_spec.json
            
        Returns:
            List of Document objects
        """
        documents = []
        
        try:
            with open(tool_spec_file, 'r') as f:
                spec = json.load(f)
        except Exception as e:
            logging.warning(f"Failed to parse tool_spec.json: {e}")
            return documents
        
        # Extract tool definitions from "tools" list
        if "tools" in spec:
            for tool in spec.get("tools", []):
                # Skip non-function tools (like code_interpreter)
                if tool.get("type") != "function":
                    continue
                
                func_def = tool.get("function", {})
                tool_name = func_def.get("name", "unknown_tool")
                tool_desc = func_def.get("description", "")
                params = func_def.get("parameters", {})
                
                # Build content from tool spec
                content = f"""{tool_name}

Description: {tool_desc}

Parameters:
{json.dumps(params, indent=2)}
"""
                
                doc = Document(
                    doc_type=DocumentType.TOOL_SPEC,
                    name=tool_name,
                    description=f"Tool specification for {tool_name}",
                    content=content.strip(),
                    metadata={
                        "spec_section": "tools",
                        "tool_type": "function"
                    },
                    source_file="agentic/tool_spec.json"
                )
                
                is_valid, errors = doc.validate()
                if is_valid:
                    documents.append(doc)
                else:
                    logging.warning(f"Invalid tool spec document for {tool_name}: {errors}")
        
        return documents


class SignalSpecParser:
    """Parse signal_spec.json for signal generation requirements."""
    
    @staticmethod
    def parse_signal_spec(signal_spec_file: str) -> List[Document]:
        """
        Parse signal_spec.json and create documents for each key section.
        
        Args:
            signal_spec_file: Path to signal_spec.json
            
        Returns:
            List of Document objects
        """
        documents = []
        
        try:
            with open(signal_spec_file, 'r') as f:
                spec = json.load(f)
        except Exception as e:
            logging.warning(f"Failed to parse signal_spec.json: {e}")
            return documents
        
        # meta_schema section
        if "meta_schema" in spec:
            content = json.dumps(spec["meta_schema"], indent=2)
            doc = Document(
                doc_type=DocumentType.SIGNAL_SPEC,
                name="signal_spec_meta_schema",
                description="Meta schema requirements for signal metadata",
                content=content,
                metadata={"spec_section": "meta_schema"},
                source_file="agentic/signal_spec.json"
            )
            is_valid, errors = doc.validate()
            if is_valid:
                documents.append(doc)
        
        # signature_contract section
        if "signature_contract" in spec:
            sig_contract = spec["signature_contract"]
            content = f"""Signature Pattern: {sig_contract.get('signature_pattern', '')}

Rules:
{chr(10).join('  - ' + rule for rule in sig_contract.get('rules', []))}

Disallowed patterns: {', '.join(sig_contract.get('disallowed', []))}
"""
            doc = Document(
                doc_type=DocumentType.SIGNAL_SPEC,
                name="signal_spec_signature_contract",
                description="Function signature requirements for signals",
                content=content.strip(),
                metadata={"spec_section": "signature_contract"},
                source_file="agentic/signal_spec.json"
            )
            is_valid, errors = doc.validate()
            if is_valid:
                documents.append(doc)
        
        # behavior_contract section
        if "behavior_contract" in spec:
            behavior = spec["behavior_contract"]
            content = f"""Returns: {behavior.get('returns', '')}

Side Effects: {behavior.get('side_effects', '')}

Error Handling: {behavior.get('errors', '')}

Insufficient History: {behavior.get('insufficient_history', '')}

Determinism: {behavior.get('determinism', '')}
"""
            doc = Document(
                doc_type=DocumentType.SIGNAL_SPEC,
                name="signal_spec_behavior_contract",
                description="Behavioral requirements for signal functions",
                content=content.strip(),
                metadata={"spec_section": "behavior_contract"},
                source_file="agentic/signal_spec.json"
            )
            is_valid, errors = doc.validate()
            if is_valid:
                documents.append(doc)
        
        return documents


class StrategyValidationSpecParser:
    """Parse strategy_validation_spec.json for preflight checks."""
    
    @staticmethod
    def parse_strategy_validation_spec(spec_file: str) -> List[Document]:
        """
        Parse strategy_validation_spec.json and create documents.
        
        Args:
            spec_file: Path to strategy_validation_spec.json
            
        Returns:
            List of Document objects
        """
        documents = []
        
        try:
            with open(spec_file, 'r') as f:
                spec = json.load(f)
        except Exception as e:
            logging.warning(f"Failed to parse strategy_validation_spec.json: {e}")
            return documents
        
        # checks section
        if "checks" in spec:
            checks_content = "Preflight Validation Checks:\n\n"
            for check in spec.get("checks", []):
                check_id = check.get("id", "unknown")
                check_desc = check.get("desc", "")
                checks_content += f"  {check_id}: {check_desc}\n"
            
            doc = Document(
                doc_type=DocumentType.STRATEGY_VALIDATION_SPEC,
                name="strategy_validation_checks",
                description="Preflight validation checks for signal functions",
                content=checks_content.strip(),
                metadata={
                    "spec_section": "checks",
                    "violation_codes": spec.get("violation_codes", [])
                },
                source_file="agentic/strategy_validation_spec.json"
            )
            is_valid, errors = doc.validate()
            if is_valid:
                documents.append(doc)
        
        # result_schema section
        if "result_schema" in spec:
            content = json.dumps(spec["result_schema"], indent=2)
            doc = Document(
                doc_type=DocumentType.STRATEGY_VALIDATION_SPEC,
                name="strategy_validation_result_schema",
                description="Expected result schema from validation checks",
                content=content,
                metadata={"spec_section": "result_schema"},
                source_file="agentic/strategy_validation_spec.json"
            )
            is_valid, errors = doc.validate()
            if is_valid:
                documents.append(doc)
        
        return documents


class ThresholdSpecParser:
    """Parse threshold_spec.json for backtest performance thresholds."""
    
    @staticmethod
    def parse_threshold_spec(spec_file: str) -> List[Document]:
        """
        Parse threshold_spec.json and create documents.
        
        Args:
            spec_file: Path to threshold_spec.json
            
        Returns:
            List of Document objects
        """
        documents = []
        
        try:
            with open(spec_file, 'r') as f:
                spec = json.load(f)
        except Exception as e:
            logging.warning(f"Failed to parse threshold_spec.json: {e}")
            return documents
        
        # thresholds section
        if "thresholds" in spec:
            thresholds = spec["thresholds"]
            content = "Backtest Performance Thresholds:\n\n"
            for metric, value in thresholds.items():
                content += f"  {metric}: {value}\n"
            
            decision_rule = spec.get("decision_rule", "")
            if decision_rule:
                content += f"\nDecision Rule:\n  {decision_rule}\n"
            
            doc = Document(
                doc_type=DocumentType.THRESHOLD_SPEC,
                name="threshold_spec_thresholds",
                description="Performance thresholds for backtest pass/fail decision",
                content=content.strip(),
                metadata={
                    "spec_section": "thresholds",
                    "thresholds": thresholds
                },
                source_file="agentic/threshold_spec.json"
            )
            is_valid, errors = doc.validate()
            if is_valid:
                documents.append(doc)
        
        return documents


class StateMachineParser:
    """Parse state machine definition from state_machine.json."""
    
    @staticmethod
    def parse_state_machine(state_machine_file: str) -> List[Document]:
        """
        Parse state_machine.json and create documents for the workflow structure.
        
        Args:
            state_machine_file: Path to state_machine.json
            
        Returns:
            List of Document objects
        """
        documents = []
        
        try:
            with open(state_machine_file, 'r') as f:
                data = json.load(f)
        except Exception as e:
            logging.warning(f"Failed to parse state_machine.json: {e}")
            return documents
        
        # Create document for state machine definition
        sm_def = data.get("state_machine", {})
        routes = sm_def.get("routes", [])
        
        # Build content from state machine structure
        content = f"""State Machine Definition

Start State: {sm_def.get('start', 'unknown')}

Routes:
"""
        for route in routes:
            from_state = route.get("from", "?")
            condition = route.get("condition", "?")
            to_state = route.get("to", "?")
            content += f"  {from_state} -[{condition}]-> {to_state}\n"
        
        doc = Document(
            doc_type=DocumentType.STATE_MACHINE,
            name="state_machine_definition",
            description="Overall state machine workflow structure",
            content=content.strip(),
            metadata={
                "start_state": sm_def.get("start"),
                "num_routes": len(routes),
                "states": list(data.get("states", {}).keys())
            },
            source_file="context/state_machine.json"
        )
        
        is_valid, errors = doc.validate()
        if is_valid:
            documents.append(doc)
        else:
            logging.warning(f"Invalid state machine document: {errors}")
        
        return documents


class StateParser:
    """Parse state definitions from state_prompts.json."""
    
    @staticmethod
    def parse_states(state_prompts_file: str) -> List[Document]:
        """
        Parse state_prompts.json and create documents for each state.
        
        Args:
            state_prompts_file: Path to state_prompts.json
            
        Returns:
            List of Document objects
        """
        documents = []
        
        try:
            with open(state_prompts_file, 'r') as f:
                data = json.load(f)
        except Exception as e:
            logging.warning(f"Failed to parse state_prompts.json: {e}")
            return documents
        
        for state_name, state_info in data.get("states", {}).items():
            purpose = state_info.get("purpose", "")
            
            # Build content with state details
            content = f"""{purpose}

Input Types: {', '.join(state_info.get('input_types', []))}
"""
            
            if "output_format" in state_info:
                content += f"\nOutput Format:\n{json.dumps(state_info['output_format'], indent=2)}"
            
            doc = Document(
                doc_type=DocumentType.STATE,
                name=state_name,
                description=purpose,
                content=content.strip(),
                metadata={
                    "state_name": state_name,
                    "input_types": state_info.get("input_types", []),
                    "output_format": state_info.get("output_format")
                },
                source_file="prompts/state_prompts.json"
            )
            
            is_valid, errors = doc.validate()
            if is_valid:
                documents.append(doc)
            else:
                logging.warning(f"Invalid state document for {state_name}: {errors}")
        
        return documents


class MetadataExtractor:
    """Extract and enrich metadata from documents for vector storage."""
    
    @staticmethod
    def extract_metadata(doc: Document) -> Dict[str, Any]:
        """
        Extract and enrich metadata from a document.
        
        Ensures consistent metadata structure across all document types:
        - doc_type: always present
        - source_file: original source
        - content_length: for size awareness
        - searchable_tags: tokens for filtering
        
        Args:
            doc: Document to extract metadata from
            
        Returns:
            Enriched metadata dictionary
        """
        metadata = doc.metadata.copy() if doc.metadata else {}
        
        # Add standard fields
        metadata["doc_type"] = doc.doc_type.value
        metadata["source_file"] = doc.source_file or "unknown"
        metadata["content_length"] = len(doc.content)
        metadata["name"] = doc.name
        metadata["description"] = doc.description
        
        # Generate searchable tags based on document type and specific keywords
        tags = set()
        tags.add(doc.doc_type.value)  # e.g., "signal", "state", "tool_spec"
        
        # Add document-specific tags based on name and type
        if doc.doc_type == DocumentType.STATE:
            tags.add("state_machine")
            if doc.name == "collect_user_input":
                tags.update(["user-interaction", "input", "clarify"])
            elif doc.name == "plan_signals":
                tags.update(["planning", "signal-discovery", "state_machine"])
            elif doc.name == "generate_signal":
                tags.update(["rule", "indicator", "registry"])
            elif doc.name == "signal_validation":
                tags.update(["validation", "testing"])
            elif doc.name == "validate_signal":
                tags.update(["signal", "indicator"])
        
        elif doc.doc_type == DocumentType.SIGNAL:
            tags.add(doc.name)
            tags.add("entry-signal")  if "entry" in doc.name.lower() else None
            tags.add("exit-signal") if "exit" in doc.name.lower() else None
            
        elif doc.doc_type == DocumentType.TOOL_SPEC:
            tags.add(doc.name)
            tags.add("tool")
            if doc.name == "signal_validation":
                tags.update(["signal", "indicator"])
            elif doc.name == "validate_json_strategy":
                tags.update(["signal", "indicator"])
            elif doc.name == "validate_signal":
                tags.update(["signal", "indicator"])
        
        elif doc.doc_type == DocumentType.SIGNAL_SPEC:
            tags.add("spec")
            tags.add("signal")
            
        elif doc.doc_type == DocumentType.STRATEGY_VALIDATION_SPEC:
            tags.add("spec")
            tags.add("strategy")
            tags.add("validation")
            
        elif doc.doc_type == DocumentType.THRESHOLD_SPEC:
            tags.add("spec")
            tags.add("strategy")
            tags.add("threshold")
            
        elif doc.doc_type == DocumentType.STATE_MACHINE:
            tags.add("state_machine")
            tags.add("workflow")
        
        # Convert set to sorted list, filter out None, and limit to 2-5 tags
        tags = [t for t in sorted(tags) if t is not None][:5]
        metadata["searchable_tags"] = tags
        
        return metadata


class DocumentIngestionService:
    """Orchestrates document ingestion from all sources."""
    
    def ingest_state_machine(self, state_machine_file: str) -> Generator[Document, None, None]:
        """
        Ingest state machine definition from state_machine.json.
        
        Args:
            state_machine_file: Path to state_machine.json
            
        Yields:
            Valid Document objects
        """
        for doc in StateMachineParser.parse_state_machine(state_machine_file):
            yield doc
    
    def ingest_signals(self, signals_metadata_file: str) -> Generator[Document, None, None]:
        """
        Ingest signal definitions from signals_metadata.json.
        
        Args:
            signals_metadata_file: Path to signals_metadata.json
            
        Yields:
            Valid Document objects
        """
        for doc in SignalParser.parse_signals(signals_metadata_file):
            yield doc
    
    def ingest_tool_spec(self, tool_spec_file: str) -> Generator[Document, None, None]:
        """
        Ingest tool definitions from tool_spec.json.
        
        Args:
            tool_spec_file: Path to tool_spec.json
            
        Yields:
            Valid Document objects
        """
        for doc in ToolSpecParser.parse_tool_spec(tool_spec_file):
            yield doc
    
    def ingest_signal_spec(self, signal_spec_file: str) -> Generator[Document, None, None]:
        """
        Ingest signal specification from signal_spec.json.
        
        Args:
            signal_spec_file: Path to signal_spec.json
            
        Yields:
            Valid Document objects
        """
        for doc in SignalSpecParser.parse_signal_spec(signal_spec_file):
            yield doc
    
    def ingest_strategy_validation_spec(self, spec_file: str) -> Generator[Document, None, None]:
        """
        Ingest strategy validation specification.
        
        Args:
            spec_file: Path to strategy_validation_spec.json
            
        Yields:
            Valid Document objects
        """
        for doc in StrategyValidationSpecParser.parse_strategy_validation_spec(spec_file):
            yield doc
    
    def ingest_threshold_spec(self, spec_file: str) -> Generator[Document, None, None]:
        """
        Ingest threshold specification.
        
        Args:
            spec_file: Path to threshold_spec.json
            
        Yields:
            Valid Document objects
        """
        for doc in ThresholdSpecParser.parse_threshold_spec(spec_file):
            yield doc
    
    def ingest_state_prompts(self, state_prompts_file: str) -> Generator[Document, None, None]:
        """
        Ingest state definitions from state_prompts.json.
        
        Args:
            state_prompts_file: Path to state_prompts.json
            
        Yields:
            Valid Document objects
        """
        for doc in StateParser.parse_states(state_prompts_file):
            yield doc
    
    def ingest_all(
        self,
        state_machine_file: Optional[str] = None,
        agent_profile_file: Optional[str] = None,
        state_prompts_file: Optional[str] = None,
        signals_metadata_file: Optional[str] = None,
        tool_spec_file: Optional[str] = None,
        signal_spec_file: Optional[str] = None,
        strategy_validation_spec_file: Optional[str] = None,
        threshold_spec_file: Optional[str] = None,
    ) -> Generator[Document, None, None]:
        """
        Ingest all document types from their respective files.
        
        Args:
            state_machine_file: Path to state_machine.json (workflow structure)
            agent_profile_file: Path to agent_profile.json (agent system prompt)
            state_prompts_file: Path to state_prompts.json
            signals_metadata_file: Path to signals_metadata.json
            tool_spec_file: Path to tool_spec.json
            signal_spec_file: Path to signal_spec.json
            strategy_validation_spec_file: Path to strategy_validation_spec.json
            threshold_spec_file: Path to threshold_spec.json
            
        Yields:
            Valid Document objects in order
        """
        # Foundational context first - state machine structure
        if state_machine_file:
            for doc in self.ingest_state_machine(state_machine_file):
                yield doc
        
        # Agent profile and state prompts
        if agent_profile_file:
            pass  # TODO: Implement agent profile parsing
        
        if state_prompts_file:
            for doc in self.ingest_state_prompts(state_prompts_file):
                yield doc
        
        # Signal definitions and metadata
        if signals_metadata_file:
            for doc in self.ingest_signals(signals_metadata_file):
                yield doc
        
        # Specifications (all types)
        if tool_spec_file:
            for doc in self.ingest_tool_spec(tool_spec_file):
                yield doc
        
        if signal_spec_file:
            for doc in self.ingest_signal_spec(signal_spec_file):
                yield doc
        
        if strategy_validation_spec_file:
            for doc in self.ingest_strategy_validation_spec(strategy_validation_spec_file):
                yield doc
        
        if threshold_spec_file:
            for doc in self.ingest_threshold_spec(threshold_spec_file):
                yield doc
