import matplotlib.pyplot as plt
import numpy as np


def plot_trading_results(balances, daily_returns, account_values):
    daily_returns_percent = np.array(daily_returns) * 100

    plt.figure(figsize=(9, 3))
    plt.plot(account_values, label="Account Value", linewidth=2)
    plt.xlabel("Days")
    plt.ylabel("Account Value ($)")
    plt.title("Sample Trace")
    plt.legend()
    plt.grid()
    plt.show()

    plt.figure(figsize=(9, 3))
    plt.plot(balances, label="Balance", linewidth=2)
    plt.xlabel("Days")
    plt.ylabel("Balance ($)")
    plt.title("Sample Trace")
    plt.legend()
    plt.grid()
    plt.show()

    plt.figure(figsize=(9, 3))
    bar_colors = ["green" if ret > 0 else "red" for ret in daily_returns_percent]
    plt.bar(
        range(1, len(daily_returns_percent) + 1),
        daily_returns_percent,
        color=bar_colors,
    )
    plt.xlabel("Days")
    plt.ylabel("Daily Return (%)")
    plt.title("Daily Trading Returns")
    plt.axhline(0, color="black", linewidth=1)
    plt.grid()
    plt.show()

    plt.figure(figsize=(9, 3))
    return_mean = np.mean(daily_returns_percent)
    plt.hist(daily_returns_percent, bins=25, density=True, alpha=0.6, color="purple")
    plt.axvline(
        return_mean,
        color="blue",
        linestyle="-",
        linewidth=5,
        label=f"Average Daily Return: {round(return_mean, 2)}%",
    )
    plt.title("Distribution of Daily Returns")
    plt.xlabel("Daily Return")
    plt.ylabel("Density")
    plt.grid()
    plt.legend(fontsize=16, loc="upper center")
    plt.show()
