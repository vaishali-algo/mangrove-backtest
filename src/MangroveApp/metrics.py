import numpy as np
import numpy_financial as npf


class Metrics:
    @staticmethod
    def compute_metrics(
        trade_history, daily_returns, daily_balances, starting_balance, ending_balance
    ):
        metrics = {}

        metrics["starting_balance"] = starting_balance
        metrics["ending_balance"] = ending_balance
        metrics["num_days"] = len(daily_returns)

        if daily_returns and starting_balance > 0:
            total_return = ending_balance / starting_balance
            num_years = len(daily_returns) / 365
            cagr = (total_return ** (1 / num_years)) - 1
            metrics["annual_return"] = cagr * 100
        else:
            metrics["annual_return"] = None

        # --- Win Rate ---
        if trade_history:
            wins = sum(1 for t in trade_history if t.outcome == "win")
            metrics["win_rate"] = wins / len(trade_history) * 100
            metrics["total_trades"] = len(trade_history)
        else:
            metrics["win_rate"] = 0.0
            metrics["total_trades"] = 0

        # --- Average Daily Return ---
        if daily_returns:
            metrics["avg_daily_return"] = np.mean(daily_returns) * 100
        else:
            metrics["avg_daily_return"] = 0.0

        # --- IRR ---
        if daily_returns:
            cash_flows = (
                [-starting_balance] + [0] * (len(daily_returns) - 1) + [ending_balance]
            )

            irr_daily = npf.irr(cash_flows)
            metrics["irr_daily"] = irr_daily * 100 if irr_daily is not None else None

            if irr_daily is not None:
                annualized_irr = (1 + irr_daily) ** 365 - 1
                metrics["irr_annualized"] = annualized_irr * 100
            else:
                metrics["irr_annualized"] = None
        else:
            metrics["irr_daily"] = None
            metrics["irr_annualized"] = None

        # --- Sharpe Ratio ---
        if daily_returns:
            avg_return = np.mean(daily_returns)
            return_std = np.std(daily_returns, ddof=1)
            sharpe_ratio = (
                (avg_return / return_std) * np.sqrt(365) if return_std > 0 else 0.0
            )
            metrics["sharpe_ratio"] = sharpe_ratio
        else:
            metrics["sharpe_ratio"] = 0.0

        # --- Sortino Ratio ---
        if daily_returns:
            avg_return = np.mean(daily_returns)
            # Filter only negative returns (downside deviation)
            downside_returns = [r for r in daily_returns if r < 0]
            if downside_returns:
                downside_std = np.std(downside_returns, ddof=1)
                sortino_ratio = (
                    (avg_return / downside_std) * np.sqrt(365)
                    if downside_std > 0
                    else 0.0
                )
            else:
                sortino_ratio = 0.0  # No downside risk
            metrics["sortino_ratio"] = sortino_ratio
        else:
            metrics["sortino_ratio"] = 0.0

        # --- Max Drawdown ---
        if daily_balances:
            peak = daily_balances[0]
            max_dd = 0
            duration = 0
            max_duration = 0
            for value in daily_balances:
                if value > peak:
                    peak = value
                    duration = 0
                else:
                    dd = (peak - value) / peak
                    max_dd = max(max_dd, dd)
                    duration += 1
                    max_duration = max(max_duration, duration)

            metrics["max_drawdown"] = max_dd * 100
            metrics["max_drawdown_duration"] = max_duration
        else:
            metrics["max_drawdown"] = 0.0
            metrics["max_drawdown_duration"] = 0

        return metrics
