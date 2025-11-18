from abc import ABC, abstractmethod


class SignalInterface(ABC):
    """
    Abstract base class for position strategies.
    """

    @abstractmethod
    def generate_entry_signal(self, market_data_window):
        """
        Determine whether to enter a new position.

        Args:
            market_data_window (list of dict): List of recent market bars (oldest to newest).

        Returns:
            bool: True if entry signal, False otherwise.
        """
        pass

    @abstractmethod
    def generate_exit_signal(self, position, market_data_window):
        """
        Determine whether to exit an open position.

        Args:
            position (Position): The current open position.
            market_data_window (list of dict): List of recent market bars (oldest to newest).

        Returns:
            bool: True if exit signal, False otherwise.
        """
        pass
