import random
from MangroveApp.domains.strategies.optimizer.base_optimizer import Optimizer
from MangroveApp.trading.account_manager import AccountManager
from MangroveApp.utils.market_data_loader import MarketDataLoader
from MangroveApp.analyzer import Analyzer  # You will build or already have


class GeneticOptimizer(Optimizer):
    """
    Genetic Algorithm Optimizer for Trading System parameters.
    """

    def __init__(
        self,
        strategy_class,
        param_space,
        population_size=10,
        generations=10,
        mutation_rate=0.1,
    ):
        """
        Args:
            strategy_class (type): The strategy class to instantiate.
            param_space (dict): Parameter space to search.
            population_size (int): Number of candidates per generation.
            generations (int): Number of generations to evolve.
            mutation_rate (float): Probability of mutation per parameter.
        """
        self.strategy_class = strategy_class
        self.param_space = param_space
        self.population_size = population_size
        self.generations = generations
        self.mutation_rate = mutation_rate

    def sample_params(self):
        """
        Sample a random parameter configuration from the param space.
        """
        params = {}
        for key, value in self.param_space.items():
            if isinstance(value, tuple):
                params[key] = random.uniform(*value)
            else:
                params[key] = value  # Fixed value (e.g., None)

        return params

    def mutate(self, params):
        """
        Mutate parameter configuration.
        """
        new_params = params.copy()
        for key, value in self.param_space.items():
            if random.random() < self.mutation_rate:
                if isinstance(value, tuple):
                    new_params[key] = random.uniform(*value)

        return new_params

    def run(self, df):
        population = [self.sample_params() for _ in range(self.population_size)]
        best_config = None
        best_fitness = float("-inf")
        best_metrics = None

        for generation in range(self.generations):
            print(f"Generation {generation + 1}/{self.generations}")

            scores = []
            for params in population:
                # Build Strategy
                strategy = self.strategy_class(**params)

                # Setup components
                loader = MarketDataLoader(
                    df, frequency="1H", window_size=100
                )  # adjust window if needed
                account_manager = AccountManager(initial_balance=1000000)

                # Run simulation
                from MangroveApp.domains.backtesting.services import (
                    SimulationRunner,
                )  # Assuming you will create this

                runner = SimulationRunner(loader, account_manager, strategy)
                runner.run()

                # Analyze performance
                analyzer = Analyzer(account_manager.trade_history)
                metrics = analyzer.calculate_metrics()

                # Use PNL or Sharpe as fitness (customizable)
                fitness = metrics.get("total_pnl", 0)

                scores.append((fitness, params, metrics))

                if fitness > best_fitness:
                    best_fitness = fitness
                    best_config = params
                    best_metrics = metrics

            # Select top performers
            scores.sort(reverse=True, key=lambda x: x[0])
            parents = scores[: max(2, self.population_size // 2)]

            # Generate new population
            population = [p[1] for p in parents]

            while len(population) < self.population_size:
                parent = random.choice(parents)[1]
                child = self.mutate(parent)
                population.append(child)

        return best_config, best_metrics
