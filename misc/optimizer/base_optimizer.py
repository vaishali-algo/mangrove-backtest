from abc import ABC, abstractmethod


class Optimizer(ABC):
    """
    Abstract base class for optimizers.
    """

    @abstractmethod
    def run(self, df):
        """
        Run optimization process.

        Args:
            df (pd.DataFrame): The historical market data.

        Returns:
            best_config (dict): Best parameter configuration found.
            best_metrics (dict): Performance metrics for the best config.
        """
        pass
