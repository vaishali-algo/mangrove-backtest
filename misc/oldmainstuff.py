def test(df, account_manager):
    fast = indicator_params["sma_fast"]
    slow = indicator_params["sma_slow"]

    hourly_balances = []

    daily_balances = []
    daily_returns = []

    daily_values = []

    prices = []
    num_days = 0

    for i in range(1, len(df)):
        row = df.iloc[i]
        prev = df.iloc[i - 1]
        price = row["Close"]
        prices.append(price)

        # Record cash_balance
        current_balance = account_manager.cash_balance
        hourly_balances.append(current_balance)

        # === Check crossover for entry ===
        crossed_up = (
            prev[f"SMA_{fast}"] < prev[f"SMA_{slow}"]
            and row[f"SMA_{fast}"] >= row[f"SMA_{slow}"]
        )

        if crossed_up:
            trade_id = account_manager.place_trade(
                asset=row["Asset"],
                entry_price=price,
                stop_loss_pct=stop_loss_pct,
                reward_factor=reward_factor,
                order_type=OrderType.MARKET,
            )

        for pos_info in account_manager.active_positions.values():
            pos = pos_info["position"]
            # Skip if position is not open
            if not pos.open:
                continue

            print(price, pos)

            # Current price of this asset
            current_price = price  # or df.iloc[i]['Close'] if multi-asset and you need to look up asset price

            if pos.stop_loss_price is not None and current_price <= pos.stop_loss_price:
                print(
                    f"Position {pos.id} hit STOP LOSS at {current_price} (SL: {pos.stop_loss_price})"
                )

            if (
                pos.take_profit_price is not None
                and current_price >= pos.take_profit_price
            ):
                print(
                    f"Position {pos.id} hit TAKE PROFIT at {current_price} (TP: {pos.take_profit_price})"
                )

        account_manager.step({row["Asset"]: price})

        # === Daily calculation every 24 hours ===
        if len(hourly_balances) % 24 == 0:
            daily_balance = hourly_balances[
                -1
            ]  # Last cash_balance of the last hour of the day
            daily_balances.append(daily_balance)
            daily_values.append(account_manager.account_value)

            if len(daily_values) > 1:
                prev = daily_values[-2]
                daily_return = (account_manager.account_value - prev) / prev
            else:
                daily_return = 0.0

            daily_returns.append(daily_return)
            num_days += 1

    account_manager.force_close_all_at_entry()

    return daily_balances, daily_returns, hourly_balances, daily_values


def test_loader(loader, account_manager):
    fast = indicator_params["sma_fast"]
    slow = indicator_params["sma_slow"]

    hourly_balances = []
    daily_balances = []
    daily_returns = []
    daily_values = []
    num_hours = 0

    for bar_bundle in loader:
        btc_bar = bar_bundle[("Coinbase", "BTC")]
        current_price = btc_bar["Close"]

        # Record cash_balance
        current_balance = account_manager.cash_balance
        hourly_balances.append(current_balance)
        num_hours += 1

        # === Calculate SMA using rolling window ===
        window = loader.get_window(
            "Coinbase", "BTC", slow + 1
        )  # +1 to have current + past slow bars

        if len(window) >= slow + 1:
            closes = [b["Close"] for b in window]

            # Previous period SMAs
            prev_fast_sma = sum(closes[-fast - 1 : -1]) / fast
            prev_slow_sma = sum(closes[-slow - 1 : -1]) / slow

            # Current period SMAs
            curr_fast_sma = sum(closes[-fast:]) / fast
            curr_slow_sma = sum(closes[-slow:]) / slow

            # Check crossover
            crossed_up = (
                prev_fast_sma < prev_slow_sma and curr_fast_sma >= curr_slow_sma
            )

            if crossed_up:
                trade_id = account_manager.place_trade(
                    asset="BTC",
                    entry_price=current_price,
                    stop_loss_pct=stop_loss_pct,
                    reward_factor=reward_factor,
                    order_type=OrderType.MARKET,
                )

        # === Evaluate active positions for SL/TP ===
        for pos_info in account_manager.active_positions.values():
            pos = pos_info["position"]

            if not pos.open:
                continue

            if pos.stop_loss_price is not None and current_price <= pos.stop_loss_price:
                print(
                    f"Position {pos.id} hit STOP LOSS at {current_price} (SL: {pos.stop_loss_price})"
                )

            if (
                pos.take_profit_price is not None
                and current_price >= pos.take_profit_price
            ):
                print(
                    f"Position {pos.id} hit TAKE PROFIT at {current_price} (TP: {pos.take_profit_price})"
                )

        # Step account manager (to process orders, SL/TP fills)
        account_manager.step({"BTC": current_price})

        # === Daily calculation every 24 hours ===
        if num_hours % 24 == 0:
            daily_balance = hourly_balances[-1]
            daily_balances.append(daily_balance)
            daily_values.append(account_manager.account_value)

            if len(daily_values) > 1:
                prev_value = daily_values[-2]
                daily_return = (account_manager.account_value - prev_value) / prev_value
            else:
                daily_return = 0.0

            daily_returns.append(daily_return)

    # Force close any open positions at entry price at end of sim
    account_manager.force_close_all_at_entry()

    return daily_balances, daily_returns, hourly_balances, daily_values


def test_strategy(loader, account_manager, strategy):
    """
    Run backtest using a given strategy, market data loader, and account manager.
    """

    hourly_balances = []
    daily_balances = []
    daily_returns = []
    daily_values = []
    num_hours = 0

    # Main simulation loop
    for bar_bundle in loader:
        btc_bar = bar_bundle[("Coinbase", "BTC")]
        current_price = btc_bar["Close"]

        # Record cash_balance
        current_balance = account_manager.cash_balance
        hourly_balances.append(current_balance)
        num_hours += 1

        # Get market window for this asset
        window_size = (
            getattr(strategy, "long_period", None)
            or getattr(strategy, "slow_period", None)
            or 1
        )
        window = loader.get_window(
            "Coinbase", "BTC", window_size + 1
        )  # +1 to include current bar

        # --- Entry Signal ---
        if strategy.generate_entry_signal(window):
            trade_id = account_manager.place_trade(
                asset="BTC",
                entry_price=current_price,
                stop_loss_pct=stop_loss_pct,
                reward_factor=reward_factor,
                order_type=OrderType.MARKET,
            )

        # --- Evaluate Active Positions (SL / TP only for now) ---
        for pos_info in account_manager.active_positions.values():
            pos = pos_info["position"]

            if not pos.open:
                continue

            if pos.stop_loss_price is not None and current_price <= pos.stop_loss_price:
                print(
                    f"Position {pos.id} hit STOP LOSS at {current_price} (SL: {pos.stop_loss_price})"
                )

            if (
                pos.take_profit_price is not None
                and current_price >= pos.take_profit_price
            ):
                print(
                    f"Position {pos.id} hit TAKE PROFIT at {current_price} (TP: {pos.take_profit_price})"
                )

        # Step AccountManager (fills, SL/TP execution, balance update)
        account_manager.step({"BTC": current_price})

        # --- Daily Metrics (every 24 hours) ---
        if num_hours % 24 == 0:
            daily_balance = hourly_balances[-1]
            daily_balances.append(daily_balance)
            daily_values.append(account_manager.account_value)

            if len(daily_values) > 1:
                prev_value = daily_values[-2]
                daily_return = (account_manager.account_value - prev_value) / prev_value
            else:
                daily_return = 0.0

            daily_returns.append(daily_return)

    # Force close any open positions at end of simulation
    account_manager.force_close_all_at_entry()

    return daily_balances, daily_returns, hourly_balances, daily_values

    # df = Utils.load_and_prep_data('btc_coinbase_2020-01-01-00_2025-04-26-23_1HRS.csv', indicator_params)
    # df['Asset'] = 'BTC'

    # daily_balances, daily_returns, hourly_balances, daily_values = test_strategy(df, account_manager)
    # daily_balances, daily_returns, hourly_balances, daily_values = test_loader(loader, account_manager)
    # daily_balances, daily_returns, hourly_balances, daily_values = test_strategy(loader, account_manager, strategy)
