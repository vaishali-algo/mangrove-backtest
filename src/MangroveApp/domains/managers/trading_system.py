from MangroveApp.domains.managers.account_manager import AccountManager
from MangroveApp.domains.managers.trade_manager import TradeManager
from MangroveApp.domains.managers.risk_manager import RiskManager
from MangroveApp.domains.indicators.signal_interface import SignalInterface


class TradingSystem:
    def __init__(self, account_manager, risk_manager, trade_manager, strategies):
        self.account_manager = account_manager
        self.risk_manager = risk_manager
        self.trade_manager = trade_manager
        self.strategies = strategies

    @property
    def required_timeframes(self):
        return set().union(*(s.required_timeframes for s in self.strategies.values()))
