"""
Synthaitic Alpha - Momentum + Dynamic Hedge Strategy

This module implements the core strategy logic:
1. Cross-sectional momentum ranking on sector ETFs
2. Top-3 sector selection
3. Dynamic hedge allocation (GLD + TLT) based on realized volatility
4. Monthly rebalancing
"""

import numpy as np
import pandas as pd
from dataclasses import dataclass
from typing import Dict, List, Tuple


@dataclass
class StrategyConfig:
    """Configuration for the Momentum + Hedge strategy."""
    core_etfs: List[str] = None
    hedge_assets: Dict[str, float] = None  # asset -> proportion within hedge
    momentum_lookback: int = 126  # ~6 months in trading days
    vol_lookback: int = 21  # 1 month for vol calculation
    top_n: int = 3  # Number of top momentum sectors
    min_hedge_pct: float = 0.10  # Minimum hedge allocation
    max_hedge_pct: float = 0.30  # Maximum hedge allocation
    vol_base: float = 0.10  # Volatility threshold for hedge scaling
    risk_free_rate: float = 0.0375  # Annual risk-free rate

    def __post_init__(self):
        if self.core_etfs is None:
            self.core_etfs = ['SPY', 'QQQ', 'IWM', 'XLF', 'XLK', 'XLE', 'XLV', 'XLU']
        if self.hedge_assets is None:
            self.hedge_assets = {'GLD': 0.6, 'TLT': 0.4}

    @property
    def all_symbols(self) -> List[str]:
        return self.core_etfs + list(self.hedge_assets.keys())


class MomentumHedgeStrategy:
    """
    Cross-sectional momentum with dynamic hedge allocation.

    Signal Generation:
    - Rank core ETFs by 6-month total return
    - Select top 3 momentum winners
    - Allocate 70-90% to core (equal weight among top 3)
    - Allocate 10-30% to hedge assets (GLD/TLT) inversely proportional to vol

    Risk Management:
    - Higher realized vol → larger hedge allocation
    - Hedge assets (Gold, Long Bonds) have low correlation to equities
    - Monthly rebalancing reduces transaction costs while capturing trends
    """

    def __init__(self, config: StrategyConfig = None):
        self.config = config or StrategyConfig()

    def compute_momentum(self, prices: pd.DataFrame) -> pd.Series:
        """Compute 6-month momentum for core ETFs."""
        lookback = min(self.config.momentum_lookback, len(prices) - 1)
        momentum = prices.iloc[-1] / prices.iloc[-lookback - 1] - 1
        return momentum[self.config.core_etfs].sort_values(ascending=False)

    def compute_hedge_ratio(self, returns: pd.DataFrame) -> float:
        """
        Compute hedge allocation based on SPY's realized volatility.
        Higher vol → more hedge allocation.
        """
        spy_returns = returns['SPY'].iloc[-self.config.vol_lookback:]
        realized_vol = spy_returns.std() * np.sqrt(252)
        hedge_pct = np.clip(
            realized_vol - self.config.vol_base,
            self.config.min_hedge_pct,
            self.config.max_hedge_pct
        )
        return float(hedge_pct)

    def generate_weights(self, prices: pd.DataFrame, returns: pd.DataFrame) -> Dict[str, float]:
        """
        Generate target portfolio weights.

        Returns:
            Dictionary of {symbol: weight} summing to ~1.0
        """
        # Step 1: Rank momentum
        momentum = self.compute_momentum(prices)
        top_n = momentum.index[:self.config.top_n].tolist()

        # Step 2: Determine hedge ratio
        hedge_pct = self.compute_hedge_ratio(returns)
        core_pct = 1.0 - hedge_pct

        # Step 3: Build allocation
        weights = {}
        for symbol in top_n:
            weights[symbol] = core_pct / self.config.top_n

        for asset, proportion in self.config.hedge_assets.items():
            weights[asset] = hedge_pct * proportion

        return weights

    def compute_target_shares(
        self, weights: Dict[str, float], prices: Dict[str, float], portfolio_value: float
    ) -> Dict[str, int]:
        """Convert weights to integer share counts."""
        shares = {}
        for symbol, weight in weights.items():
            dollar_amount = portfolio_value * weight
            price = prices[symbol]
            shares[symbol] = int(dollar_amount / price)
        return shares

    def backtest(
        self, prices: pd.DataFrame, returns: pd.DataFrame, 
        rebal_freq: str = 'M'
    ) -> Dict:
        """
        Run a full backtest of the strategy.

        Returns performance metrics dict.
        """
        # Monthly rebalance dates
        rebal_dates = []
        prev_month = None
        for d in returns.index:
            month = str(d)[:7]
            if month != prev_month:
                rebal_dates.append(d)
                prev_month = month

        start_date = returns.index[self.config.momentum_lookback]
        valid_rebal = [d for d in rebal_dates if d >= start_date]

        portfolio_returns = []
        all_symbols = self.config.all_symbols

        for i in range(len(valid_rebal) - 1):
            rebal_date = valid_rebal[i]
            next_rebal = valid_rebal[i + 1]

            rebal_pos = returns.index.get_loc(rebal_date)
            prices_window = prices.iloc[:rebal_pos + 1]
            returns_window = returns.iloc[:rebal_pos + 1]

            weights = self.generate_weights(prices_window, returns_window)
            weights_series = pd.Series(0.0, index=all_symbols)
            for k, v in weights.items():
                weights_series[k] = v

            period_mask = (returns.index > rebal_date) & (returns.index <= next_rebal)
            period_returns = returns.loc[period_mask, all_symbols]

            for _, row in period_returns.iterrows():
                portfolio_returns.append((weights_series * row).sum())

        pr = np.array(portfolio_returns)
        return self._compute_metrics(pr)

    def _compute_metrics(self, returns_array: np.ndarray) -> Dict:
        """Compute strategy performance metrics."""
        n = len(returns_array)
        if n == 0:
            return {}

        total_return = (1 + returns_array).prod() - 1
        ann_return = (1 + total_return) ** (252 / n) - 1
        ann_vol = returns_array.std() * np.sqrt(252)
        sharpe = (ann_return - self.config.risk_free_rate) / ann_vol if ann_vol > 0 else 0

        cum = (1 + returns_array).cumprod()
        running_max = np.maximum.accumulate(cum)
        drawdowns = (cum - running_max) / running_max
        max_dd = drawdowns.min()

        calmar = ann_return / abs(max_dd) if max_dd != 0 else 0

        downside = returns_array[returns_array < 0]
        downside_vol = downside.std() * np.sqrt(252) if len(downside) > 0 else 0.001
        sortino = (ann_return - self.config.risk_free_rate) / downside_vol

        win_rate = (returns_array > 0).sum() / n

        return {
            'total_return': total_return,
            'annualized_return': ann_return,
            'annualized_volatility': ann_vol,
            'sharpe_ratio': sharpe,
            'sortino_ratio': sortino,
            'max_drawdown': max_dd,
            'calmar_ratio': calmar,
            'win_rate': win_rate,
            'num_days': n,
        }


if __name__ == '__main__':
    # Example usage
    config = StrategyConfig()
    strategy = MomentumHedgeStrategy(config)

    print("Synthaitic Alpha - Momentum + Dynamic Hedge Strategy")
    print(f"Universe: {config.all_symbols}")
    print(f"Momentum lookback: {config.momentum_lookback} days")
    print(f"Top N sectors: {config.top_n}")
    print(f"Hedge range: {config.min_hedge_pct*100:.0f}% - {config.max_hedge_pct*100:.0f}%")
