from typing import Dict
import pandas as pd
from MangroveApp.domains.indicators.signal_interface import SignalInterface
from MangroveApp.domains.indicators.registry import RuleRegistry


class Strategy(SignalInterface):
    def __init__(self, config: Dict):
        print()
        self.entry_rules = (
            config["entry"] if isinstance(config["entry"], list) else [config["entry"]]
        )
        self.exit_rules = config.get("exit", [])
        if isinstance(self.exit_rules, dict):
            self.exit_rules = [self.exit_rules]
        self.required_timeframes = set(
            rule["timeframe"] for rule in self.entry_rules + self.exit_rules
        )
        self.name = config.get("name", "not named")
        self.Asset = config["asset"]
        # what to do about timeframe if there are multiple timeframes?
        self.stop_loss_pct = config.get("stop_loss_pct", 0.02)
        self.reward_factor = config.get("reward_factor", 2.0)

        assert self.stop_loss_pct > 0.001, "stop_loss_pct must be greater than .001"

    def generate_entry_signal(
        self, market_data_windows: Dict[str, pd.DataFrame]
    ) -> bool:
        for rule in self.entry_rules:
            tf = rule["timeframe"]
            df = market_data_windows.get(tf)
            if df is None:
                return False  # Missing timeframe
            if not RuleRegistry.evaluate(rule, df):
                return False
        return True

    def generate_exit_signal(
        self, position, market_data_windows: Dict[str, pd.DataFrame]
    ) -> bool:
        if not self.exit_rules:
            return False
        for rule in self.exit_rules:
            tf = rule["timeframe"]
            df = market_data_windows.get(tf)
            if df is None:
                return False
            if RuleRegistry.evaluate(rule, df):
                return True
        return False
