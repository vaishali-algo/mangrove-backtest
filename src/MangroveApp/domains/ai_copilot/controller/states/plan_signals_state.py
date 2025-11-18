"""
Plan Signals state implementation.

This state analyzes the strategy request and clarification answers to determine
the complete set of unique indicator rule names required by the user's strategy
(entry + exit). It creates a list of rules_needed that will be used in
subsequent states to generate the actual signal functions.
"""

from typing import Dict, List, Set
from ...domain_models.state_machine_models import WorkingContext, StateResult
from .base_state import BaseState


class PlanSignalsState(BaseState):
    """
    State for planning required signal functions for strategy implementation.
    
    This state analyzes the complete strategy request (including clarification
    answers) to determine all the signal functions that need to be generated.
    It creates a comprehensive list of rules_needed for both entry and exit
    conditions.
    """
    
    def execute(self, context: WorkingContext) -> StateResult:
        """
        Execute the plan signals state logic.
        
        Analyzes the strategy request and clarification answers to determine
        all required signal functions. Creates a comprehensive list of rules
        needed for both entry and exit conditions.
        
        Args:
            context: Current working context containing strategy request and answers
            
        Returns:
            StateResult containing planned rules and next state
        """
        self._log_state_entry(context)
        
        try:
            # Get strategy request and clarification answers
            strategy_request = context.strategy_request
            clarification_answers = context.clarification_answers
            
            if not strategy_request:
                return StateResult(
                    success=False,
                    next_mode="collect_user_input",
                    data={"error": "No strategy request available for planning"},
                    error="No strategy request available for planning"
                )
            
            # Plan entry rules
            entry_rules = self._plan_entry_rules(strategy_request, clarification_answers)
            
            # Plan exit rules
            exit_rules = self._plan_exit_rules(strategy_request, clarification_answers)
            
            # Combine all rules
            all_rules = entry_rules + exit_rules
            
            # Update context with planned rules
            context.rules_needed = all_rules
            
            result = StateResult(
                success=True,
                next_mode="generate_signal",  # Move to signal generation
                data={
                    "message": "Signal planning completed",
                    "entry_rules": entry_rules,
                    "exit_rules": exit_rules,
                    "total_rules": len(all_rules),
                    "next_action": "Generating signal functions"
                }
            )
            
            self._log_state_exit(context, result)
            return result
            
        except Exception as e:
            self.logger.error(f"Error in plan_signals state: {e}")
            result = StateResult(
                success=False,
                next_mode="plan_signals",
                data={"error": str(e)},
                error=str(e)
            )
            self._log_state_exit(context, result)
            return result
    
    def _plan_entry_rules(self, strategy_request: Dict[str, any], clarification_answers: Dict[str, any]) -> List[str]:
        """
        Plan entry signal rules based on strategy request and answers.
        
        Args:
            strategy_request: Parsed strategy request
            clarification_answers: User's clarification answers
            
        Returns:
            List of entry rule names
        """
        entry_rules = []
        
        # Get strategy type
        strategy_type = strategy_request.get('strategy_type', '')
        if not strategy_type and 'strategy_type' in clarification_answers:
            strategy_type = clarification_answers['strategy_type']
        
        # Get indicators
        indicators = strategy_request.get('indicators', [])
        if not indicators and 'indicators' in clarification_answers:
            indicators = clarification_answers['indicators']
        
        # Get entry conditions
        entry_conditions = strategy_request.get('entry_conditions', [])
        if not entry_conditions and 'entry_conditions' in clarification_answers:
            entry_conditions = clarification_answers['entry_conditions']
        
        # Generate entry rules based on strategy type and indicators
        if strategy_type == 'crossover':
            entry_rules.extend(self._generate_crossover_entry_rules(indicators))
        elif strategy_type == 'momentum':
            entry_rules.extend(self._generate_momentum_entry_rules(indicators))
        elif strategy_type == 'trend_following':
            entry_rules.extend(self._generate_trend_entry_rules(indicators))
        elif strategy_type == 'mean_reversion':
            entry_rules.extend(self._generate_reversion_entry_rules(indicators))
        else:
            # Default to crossover if no specific type
            entry_rules.extend(self._generate_crossover_entry_rules(indicators))
        
        # Add specific entry conditions
        if 'buy_signal' in entry_conditions:
            entry_rules.append('buy_signal_entry')
        if 'sell_signal' in entry_conditions:
            entry_rules.append('sell_signal_entry')
        
        self.logger.info(f"Planned {len(entry_rules)} entry rules: {entry_rules}")
        return entry_rules
    
    def _plan_exit_rules(self, strategy_request: Dict[str, any], clarification_answers: Dict[str, any]) -> List[str]:
        """
        Plan exit signal rules based on strategy request and answers.
        
        Args:
            strategy_request: Parsed strategy request
            clarification_answers: User's clarification answers
            
        Returns:
            List of exit rule names
        """
        exit_rules = []
        
        # Get exit conditions
        exit_conditions = strategy_request.get('exit_conditions', [])
        if not exit_conditions and 'exit_conditions' in clarification_answers:
            exit_conditions = clarification_answers['exit_conditions']
        
        # Generate exit rules based on conditions
        if 'stop_loss' in exit_conditions:
            exit_rules.append('stop_loss_exit')
        if 'take_profit' in exit_conditions:
            exit_rules.append('take_profit_exit')
        if 'trailing_stop' in exit_conditions:
            exit_rules.append('trailing_stop_exit')
        
        # Add default exit rules if none specified
        if not exit_rules:
            exit_rules.extend(['stop_loss_exit', 'take_profit_exit'])
        
        self.logger.info(f"Planned {len(exit_rules)} exit rules: {exit_rules}")
        return exit_rules
    
    def _generate_crossover_entry_rules(self, indicators: List[str]) -> List[str]:
        """
        Generate entry rules for crossover strategy.
        
        Args:
            indicators: List of indicators to use
            
        Returns:
            List of crossover entry rule names
        """
        rules = []
        
        if 'sma' in indicators:
            rules.append('sma_crossover_entry')
        if 'ema' in indicators:
            rules.append('ema_crossover_entry')
        if 'macd' in indicators:
            rules.append('macd_crossover_entry')
        
        return rules
    
    def _generate_momentum_entry_rules(self, indicators: List[str]) -> List[str]:
        """
        Generate entry rules for momentum strategy.
        
        Args:
            indicators: List of indicators to use
            
        Returns:
            List of momentum entry rule names
        """
        rules = []
        
        if 'rsi' in indicators:
            rules.append('rsi_momentum_entry')
        if 'macd' in indicators:
            rules.append('macd_momentum_entry')
        if 'adx' in indicators:
            rules.append('adx_momentum_entry')
        
        return rules
    
    def _generate_trend_entry_rules(self, indicators: List[str]) -> List[str]:
        """
        Generate entry rules for trend following strategy.
        
        Args:
            indicators: List of indicators to use
            
        Returns:
            List of trend entry rule names
        """
        rules = []
        
        if 'sma' in indicators:
            rules.append('sma_trend_entry')
        if 'ema' in indicators:
            rules.append('ema_trend_entry')
        if 'bollinger' in indicators:
            rules.append('bollinger_trend_entry')
        
        return rules
    
    def _generate_reversion_entry_rules(self, indicators: List[str]) -> List[str]:
        """
        Generate entry rules for mean reversion strategy.
        
        Args:
            indicators: List of indicators to use
            
        Returns:
            List of reversion entry rule names
        """
        rules = []
        
        if 'rsi' in indicators:
            rules.append('rsi_reversion_entry')
        if 'bollinger' in indicators:
            rules.append('bollinger_reversion_entry')
        if 'stochastic' in indicators:
            rules.append('stochastic_reversion_entry')
        
        return rules
