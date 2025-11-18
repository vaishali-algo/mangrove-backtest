"""
Generate Signal state implementation (stub).

This state produces exactly one Python function and its associated META JSON
block per rule. In Phase 1, this is a stub implementation that returns
mock Python code and metadata.
"""

from typing import Dict
from ...domain_models.state_machine_models import WorkingContext, StateResult
from .base_state import BaseState


class GenerateSignalState(BaseState):
    """
    State for generating signal functions (stub implementation).
    
    This state would normally produce Python functions and META JSON blocks
    for each required rule. In Phase 1, this is a stub that returns
    mock implementations.
    """
    
    def execute(self, context: WorkingContext) -> StateResult:
        """
        Execute the generate signal state logic (stub implementation).
        
        In Phase 1, this returns mock Python code and metadata for each
        rule in rules_needed. In future phases, this would generate actual
        signal functions using AI.
        
        Args:
            context: Current working context containing planned rules
            
        Returns:
            StateResult containing mock generated rules and next state
        """
        self._log_state_entry(context)
        
        try:
            rules_needed = context.rules_needed
            
            if not rules_needed:
                return StateResult(
                    success=False,
                    next_mode="plan_signals",
                    data={"error": "No rules needed for generation"},
                    error="No rules needed for generation"
                )
            
            # Generate mock rules for each required rule
            generated_rules = {}
            for rule_name in rules_needed:
                mock_code, mock_meta = self._generate_mock_rule(rule_name)
                generated_rules[rule_name] = {
                    "code": mock_code,
                    "meta": mock_meta
                }
            
            # Update context with generated rules
            context.generated_rules = generated_rules
            
            result = StateResult(
                success=True,
                next_mode="validate_signal",
                data={
                    "message": f"Generated {len(generated_rules)} mock signal functions",
                    "generated_rules": list(generated_rules.keys()),
                    "next_action": "Validating generated signals"
                }
            )
            
            self._log_state_exit(context, result)
            return result
            
        except Exception as e:
            self.logger.error(f"Error in generate_signal state: {e}")
            result = StateResult(
                success=False,
                next_mode="generate_signal",
                data={"error": str(e)},
                error=str(e)
            )
            self._log_state_exit(context, result)
            return result
    
    def _generate_mock_rule(self, rule_name: str) -> tuple[str, Dict]:
        """
        Generate mock Python code and metadata for a rule.
        
        Args:
            rule_name: Name of the rule to generate
            
        Returns:
            Tuple of (python_code, metadata_dict)
        """
        # Mock Python code
        mock_code = f'''
def {rule_name}(data, params):
    """
    Mock implementation of {rule_name} signal function.
    
    Args:
        data: Market data dictionary
        params: Strategy parameters
        
    Returns:
        Signal dictionary with buy/sell indication
    """
    # Mock implementation - always returns buy signal
    return {{
        "signal": "buy",
        "strength": 0.8,
        "timestamp": data.get("timestamp", "2024-01-01T00:00:00Z"),
        "rule_name": "{rule_name}"
    }}
'''
        
        # Mock metadata
        mock_meta = {
            "rule_name": rule_name,
            "description": f"Mock implementation of {rule_name}",
            "parameters": {
                "lookback_period": 20,
                "threshold": 0.5
            },
            "dependencies": ["pandas", "numpy"],
            "version": "1.0.0",
            "author": "AI Copilot (Mock)"
        }
        
        return mock_code.strip(), mock_meta

