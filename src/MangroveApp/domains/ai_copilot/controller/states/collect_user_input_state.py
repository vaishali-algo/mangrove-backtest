"""
Collect User Input state implementation.

This state handles the initial entry point to gather the user's strategy request
or subsequent clarification answers/display name. It parses user input and
determines whether sufficient information is available to proceed or if
clarification is needed.
"""

import re
from typing import Dict, List
from ...domain_models.state_machine_models import WorkingContext, StateResult
from .base_state import BaseState


class CollectUserInputState(BaseState):
    """
    State for collecting and parsing user input for strategy creation.
    
    This state serves as the entry point for the strategy creation workflow.
    It parses user input to extract key information about the desired strategy
    and determines whether sufficient information is available to proceed or
    if clarification is needed.
    """
    
    def execute(self, context: WorkingContext) -> WorkingContext:
        """
        Execute the collect user input state logic.
        
        Parses the user's strategy request to extract key information such as
        asset, timeframe, indicators, and strategy type. Determines whether
        sufficient information is available to proceed to planning or if
        clarification is needed. Builds a conversational response based on
        what information is still needed.
        
        Args:
            context: Current working context containing session state
            
        Returns:
            Updated WorkingContext with parsed strategy_request, response, and next_mode set
        """
        self._log_state_entry(context)
        
        try:
            # Get user input from context metadata
            user_input = context.metadata.get('user_message', '')
            
            self.logger.info(f"[PROCESSING] Received user input: {user_input[:100]}")
            
            if not user_input:
                self.logger.warning("[PROCESSING] No user input provided")
                response_text = "I'm ready to help you create a trading strategy. Please tell me what you'd like to trade (e.g., 'I want to trade BTC on 4 hour bars')."
                context.metadata['response'] = response_text
                context.next_mode = "collect_user_input"  # Self-transition
                self.logger.info(f"[STATE EXIT] {self.__class__.__name__}")
                self.logger.info(f"  success: False")
                self.logger.info(f"  next_mode: collect_user_input")
                self.logger.info(f"  error: No user input provided")
                return context
            
            # Parse the user input
            parsed_request = self._parse_strategy_request(user_input)
            
            # Update context with parsed information (merge with existing, preserving prior values)
            if not context.strategy_request:
                context.strategy_request = parsed_request
            else:
                # Merge: only overwrite if parsed value is non-empty, preserve existing values
                for key, value in parsed_request.items():
                    if key == 'raw_input':
                        # Always update raw_input with latest
                        context.strategy_request[key] = value
                    elif isinstance(value, list):
                        # For lists (indicators, entry_conditions, exit_conditions), extend if not empty
                        if value:
                            context.strategy_request[key] = value
                    elif isinstance(value, str):
                        # For strings, only update if non-empty (preserve existing if new is empty)
                        if value:
                            context.strategy_request[key] = value
                    else:
                        # For other types, update normally
                        context.strategy_request[key] = value
            
            self.logger.info(f"[DECISION] Checking sufficiency of parsed request")
            
            # Determine if we have sufficient information
            asset = context.strategy_request.get('asset', '')
            timeframe = context.strategy_request.get('timeframe', '')
            strategy_type = context.strategy_request.get('strategy_type', '')
            
            self.logger.info(f"[DECISION] Current state - Asset: '{asset}', Timeframe: '{timeframe}', Strategy: '{strategy_type}'")
            
            has_all_info = bool(asset and timeframe and strategy_type)
            
            if has_all_info:
                # Sufficient information - build summary and transition to plan_signals
                self.logger.info(f"[DECISION] Sufficient information - transitioning to plan_signals")
                response_text = f"""Great! I have all the information I need:

- Asset: {asset}
- Timeframe: {timeframe}
- Strategy Type: {strategy_type}

Now I'll plan the signals needed for your strategy."""
                context.next_mode = "plan_signals"
            
            else:
                # Insufficient information - build request for missing items and self-loop
                self.logger.info(f"[DECISION] Insufficient information - self-looping (clarify loop)")
                
                # Identify what we found and what's missing
                found_items = []
                missing_items = []
                
                if asset:
                    found_items.append(f"Asset: {asset}")
                else:
                    missing_items.append("Asset (e.g., BTC, ETH, SOL, DOGE)")
                
                if timeframe:
                    found_items.append(f"Timeframe: {timeframe}")
                else:
                    missing_items.append("Timeframe (e.g., 1MIN, 5MIN, 15MIN, 1HR, 4HR, 1D)")
                
                if strategy_type:
                    found_items.append(f"Strategy: {strategy_type}")
                else:
                    missing_items.append("Strategy type (e.g., mean reversion, momentum, crossover)")
                
                # Build response
                response_parts = []
                if found_items:
                    response_parts.append("I found:")
                    for item in found_items:
                        response_parts.append(f"  - {item}")
                
                if missing_items:
                    response_parts.append("\nI still need:")
                    for item in missing_items:
                        response_parts.append(f"  - {item}")
                
                response_text = "\n".join(response_parts) + "\n\nPlease provide the missing information so I can create your strategy."
                context.next_mode = "collect_user_input"  # Self-loop/clarify loop
            
            # Store response in metadata for later retrieval
            context.metadata['response'] = response_text
            
            self.logger.info(f"[STATE EXIT] {self.__class__.__name__}")
            self.logger.info(f"  success: True")
            self.logger.info(f"  next_mode: {context.next_mode}")
            self.logger.info(f"  response: {response_text[:80]}...")
            
            return context
            
        except Exception as e:
            self.logger.error(f"[ERROR] Exception in collect_user_input state: {e}", exc_info=True)
            response_text = f"I encountered an error processing your request. Please try again."
            context.metadata['response'] = response_text
            context.next_mode = "collect_user_input"
            self.logger.info(f"[STATE EXIT] {self.__class__.__name__}")
            self.logger.info(f"  success: False")
            self.logger.info(f"  next_mode: collect_user_input")
            self.logger.info(f"  error: {str(e)}")
            return context
    
    def _parse_strategy_request(self, user_input: str) -> Dict[str, any]:
        """
        Parse user input to extract strategy information.
        
        Args:
            user_input: Raw user input text
            
        Returns:
            Dictionary containing parsed strategy information
        """
        self.logger.info(f"[PARSE] Starting strategy request parsing")
        
        asset = self._extract_asset(user_input)
        self.logger.info(f"[PARSE] Asset extraction result: {asset}")
        
        timeframe = self._extract_timeframe(user_input)
        self.logger.info(f"[PARSE] Timeframe extraction result: {timeframe}")
        
        indicators = self._extract_indicators(user_input)
        self.logger.info(f"[PARSE] Indicators extraction result: {indicators}")
        
        strategy_type = self._extract_strategy_type(user_input)
        self.logger.info(f"[PARSE] Strategy type extraction result: {strategy_type}")
        
        entry_conditions = self._extract_entry_conditions(user_input)
        self.logger.info(f"[PARSE] Entry conditions extraction result: {entry_conditions}")
        
        exit_conditions = self._extract_exit_conditions(user_input)
        self.logger.info(f"[PARSE] Exit conditions extraction result: {exit_conditions}")
        
        parsed = {
            "raw_input": user_input,
            "asset": asset,
            "timeframe": timeframe,
            "indicators": indicators,
            "strategy_type": strategy_type,
            "entry_conditions": entry_conditions,
            "exit_conditions": exit_conditions
        }
        
        self.logger.info(f"[PARSE] Final parsed strategy request: {parsed}")
        return parsed
    
    def _extract_asset(self, text: str) -> str:
        """
        Extract asset symbol from user input.
        
        Args:
            text: User input text
            
        Returns:
            Asset symbol (e.g., 'BTC', 'ETH') or empty string
        """
        self.logger.info(f"[EXTRACT_ASSET] Starting asset extraction from: {text[:50]}...")
        
        # Common crypto symbols
        crypto_symbols = ['BTC', 'ETH', 'ADA', 'SOL', 'DOGE', 'XRP', 'LTC', 'LINK', 'UNI', 'MANA']
        
        text_upper = text.upper()
        self.logger.info(f"[EXTRACT_ASSET] Checking crypto symbols: {crypto_symbols}")
        
        for symbol in crypto_symbols:
            if symbol in text_upper:
                self.logger.info(f"[EXTRACT_ASSET] Found symbol '{symbol}' in text")
                return symbol
        
        # Look for patterns like "bitcoin", "ethereum", etc.
        text_lower = text.lower()
        self.logger.info(f"[EXTRACT_ASSET] Checking for named assets (bitcoin, ethereum, etc.)")
        
        if 'bitcoin' in text_lower or 'btc' in text_lower:
            self.logger.info(f"[EXTRACT_ASSET] Found bitcoin reference, returning BTC")
            return 'BTC'
        elif 'ethereum' in text_lower or 'eth' in text_lower:
            self.logger.info(f"[EXTRACT_ASSET] Found ethereum reference, returning ETH")
            return 'ETH'
        
        self.logger.info(f"[EXTRACT_ASSET] No asset found, returning empty string")
        return ""
    
    def _extract_timeframe(self, text: str) -> str:
        """
        Extract timeframe from user input.
        
        Args:
            text: User input text
            
        Returns:
            Timeframe (e.g., '1h', '4h', '1d') or empty string
        """
        self.logger.info(f"[EXTRACT_TIMEFRAME] Starting timeframe extraction from: {text[:50]}...")
        
        # Common timeframe patterns
        timeframe_patterns = [
            r'(\d+)\s*hour', r'(\d+)\s*hr', r'(\d+)h',
            r'(\d+)\s*day', r'(\d+)\s*d',
            r'(\d+)\s*minute', r'(\d+)\s*min', r'(\d+)m'
        ]
        
        text_lower = text.lower()
        self.logger.info(f"[EXTRACT_TIMEFRAME] Checking {len(timeframe_patterns)} regex patterns")
        
        for pattern in timeframe_patterns:
            match = re.search(pattern, text_lower)
            if match:
                value = match.group(1)
                self.logger.info(f"[EXTRACT_TIMEFRAME] Pattern '{pattern}' matched with value '{value}'")
                if 'hour' in pattern or 'hr' in pattern or 'h' in pattern:
                    result = f"{value}h"
                    self.logger.info(f"[EXTRACT_TIMEFRAME] Returning hour timeframe: {result}")
                    return result
                elif 'day' in pattern or 'd' in pattern:
                    result = f"{value}d"
                    self.logger.info(f"[EXTRACT_TIMEFRAME] Returning day timeframe: {result}")
                    return result
                elif 'minute' in pattern or 'min' in pattern or 'm' in pattern:
                    result = f"{value}m"
                    self.logger.info(f"[EXTRACT_TIMEFRAME] Returning minute timeframe: {result}")
                    return result
        
        self.logger.info(f"[EXTRACT_TIMEFRAME] No regex patterns matched, checking common words")
        
        # Check for common timeframe words
        if 'daily' in text_lower or 'day' in text_lower:
            self.logger.info(f"[EXTRACT_TIMEFRAME] Found 'daily' or 'day', returning 1d")
            return '1d'
        elif 'hourly' in text_lower or 'hour' in text_lower:
            self.logger.info(f"[EXTRACT_TIMEFRAME] Found 'hourly' or 'hour', returning 1h")
            return '1h'
        elif 'minute' in text_lower:
            self.logger.info(f"[EXTRACT_TIMEFRAME] Found 'minute', returning 1m")
            return '1m'
        
        self.logger.info(f"[EXTRACT_TIMEFRAME] No timeframe found, returning empty string")
        return ""
    
    def _extract_indicators(self, text: str) -> List[str]:
        """
        Extract technical indicators from user input.
        
        Args:
            text: User input text
            
        Returns:
            List of indicator names
        """
        self.logger.info(f"[EXTRACT_INDICATORS] Starting indicator extraction from: {text[:50]}...")
        
        indicators = []
        text_lower = text.lower()
        
        # TODO implement this better, should not have this hardcoded, this should be tied to the actual indicators we have
        indicator_keywords = {
            'sma': ['sma', 'simple moving average', 'moving average'],
            'ema': ['ema', 'exponential moving average'],
            'rsi': ['rsi', 'relative strength index'],
            'macd': ['macd', 'moving average convergence divergence'],
            'bollinger': ['bollinger', 'bollinger bands', 'bb'],
            'stochastic': ['stochastic'],
            'adx': ['adx', 'average directional index'],
            'cci': ['cci', 'commodity channel index']
        }
        
        self.logger.info(f"[EXTRACT_INDICATORS] Checking {len(indicator_keywords)} indicator types")
        
        for indicator, keywords in indicator_keywords.items():
            if any(keyword in text_lower for keyword in keywords):
                indicators.append(indicator)
                self.logger.info(f"[EXTRACT_INDICATORS] Found indicator: {indicator}")
        
        self.logger.info(f"[EXTRACT_INDICATORS] Final indicators list: {indicators}")
        return indicators
    
    def _extract_strategy_type(self, text: str) -> str:
        """
        Extract strategy type from user input.
        
        Args:
            text: User input text
            
        Returns:
            Strategy type or empty string
        """
        self.logger.info(f"[EXTRACT_STRATEGY_TYPE] Starting strategy type extraction from: {text[:50]}...")
        
        text_lower = text.lower()
        
        if 'crossover' in text_lower or 'cross' in text_lower:
            self.logger.info(f"[EXTRACT_STRATEGY_TYPE] Found 'crossover' strategy")
            return 'crossover'
        elif 'momentum' in text_lower:
            self.logger.info(f"[EXTRACT_STRATEGY_TYPE] Found 'momentum' strategy")
            return 'momentum'
        elif 'mean reversion' in text_lower or 'reversion' in text_lower:
            self.logger.info(f"[EXTRACT_STRATEGY_TYPE] Found 'mean reversion' strategy")
            return 'mean_reversion'
        elif 'trend' in text_lower:
            self.logger.info(f"[EXTRACT_STRATEGY_TYPE] Found 'trend' strategy")
            return 'trend_following'
        elif 'scalping' in text_lower or 'scalp' in text_lower:
            self.logger.info(f"[EXTRACT_STRATEGY_TYPE] Found 'scalping' strategy")
            return 'scalping'
        
        self.logger.info(f"[EXTRACT_STRATEGY_TYPE] No strategy type found, returning empty string")
        return ""
    
    def _extract_entry_conditions(self, text: str) -> List[str]:
        """
        Extract entry conditions from user input.
        
        Args:
            text: User input text
            
        Returns:
            List of entry conditions
        """
        self.logger.info(f"[EXTRACT_ENTRY_CONDITIONS] Starting entry conditions extraction from: {text[:50]}...")
        
        conditions = []
        text_lower = text.lower()
        
        # Look for entry-related keywords
        if 'buy' in text_lower or 'long' in text_lower:
            conditions.append('buy_signal')
            self.logger.info(f"[EXTRACT_ENTRY_CONDITIONS] Found 'buy' or 'long' keyword")
        if 'sell' in text_lower or 'short' in text_lower:
            conditions.append('sell_signal')
            self.logger.info(f"[EXTRACT_ENTRY_CONDITIONS] Found 'sell' or 'short' keyword")
        
        self.logger.info(f"[EXTRACT_ENTRY_CONDITIONS] Final entry conditions: {conditions}")
        return conditions
    
    def _extract_exit_conditions(self, text: str) -> List[str]:
        """
        Extract exit conditions from user input.
        
        Args:
            text: User input text
            
        Returns:
            List of exit conditions
        """
        self.logger.info(f"[EXTRACT_EXIT_CONDITIONS] Starting exit conditions extraction from: {text[:50]}...")
        
        conditions = []
        text_lower = text.lower()
        
        # Look for exit-related keywords
        if 'stop loss' in text_lower or 'stop' in text_lower:
            conditions.append('stop_loss')
            self.logger.info(f"[EXTRACT_EXIT_CONDITIONS] Found 'stop loss' or 'stop' keyword")
        if 'take profit' in text_lower or 'profit' in text_lower:
            conditions.append('take_profit')
            self.logger.info(f"[EXTRACT_EXIT_CONDITIONS] Found 'take profit' or 'profit' keyword")
        if 'trailing' in text_lower:
            conditions.append('trailing_stop')
            self.logger.info(f"[EXTRACT_EXIT_CONDITIONS] Found 'trailing' keyword")
        
        self.logger.info(f"[EXTRACT_EXIT_CONDITIONS] Final exit conditions: {conditions}")
        return conditions
    
    def _has_sufficient_information(self, parsed_request: Dict[str, any]) -> bool:
        """
        Determine if parsed request has sufficient information to proceed.
        
        Args:
            parsed_request: Parsed strategy request dictionary
            
        Returns:
            True if sufficient information is available, False otherwise
        """
        # Check for minimum required information
        has_asset = bool(parsed_request.get('asset'))
        has_timeframe = bool(parsed_request.get('timeframe'))
        has_indicators = len(parsed_request.get('indicators', [])) > 0
        
        # At least asset and timeframe are required
        sufficient = has_asset and has_timeframe
        
        self.logger.info(f"Information sufficiency check - Asset: {has_asset}, Timeframe: {has_timeframe}, Indicators: {has_indicators}, Sufficient: {sufficient}")
        
        return sufficient
