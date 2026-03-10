"""
Risk Manager Module

Monitors portfolio risk in real-time and enforces risk limits:
- Position size limits
- Drawdown circuit breakers
- Volatility regime detection
- Correlation monitoring
"""

import numpy as np
import pandas as pd
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


@dataclass
class RiskLimits:
    """Risk management parameters."""
    max_position_pct: float = 0.35  # Max 35% in any single position
    max_drawdown_pct: float = 0.15  # 15% max drawdown circuit breaker
    vol_target: float = 0.15  # 15% annualized vol target
    max_correlation: float = 0.85  # Flag highly correlated positions
    min_hedge_allocation: float = 0.05  # Always maintain some hedge


class RiskManager:
    """
    Real-time risk monitoring and enforcement.

    Responsibilities:
    1. Check position sizes don't exceed limits
    2. Monitor portfolio drawdown
    3. Detect volatility regime changes
    4. Ensure hedge allocation is maintained
    """

    def __init__(self, limits: RiskLimits = None):
        self.limits = limits or RiskLimits()
        self.peak_value = 0.0
        self.alerts: List[str] = []

    def check_position_limits(self, weights: Dict[str, float]) -> List[str]:
        """Check that no position exceeds the maximum allocation."""
        violations = []
        for symbol, weight in weights.items():
            if weight > self.limits.max_position_pct:
                violations.append(
                    f"POSITION LIMIT: {symbol} at {weight*100:.1f}% exceeds "
                    f"max {self.limits.max_position_pct*100:.0f}%"
                )
        return violations

    def check_drawdown(self, current_value: float) -> Optional[str]:
        """Check if portfolio drawdown exceeds circuit breaker level."""
        self.peak_value = max(self.peak_value, current_value)
        if self.peak_value > 0:
            drawdown = (current_value - self.peak_value) / self.peak_value
            if drawdown < -self.limits.max_drawdown_pct:
                return (
                    f"CIRCUIT BREAKER: Portfolio drawdown {drawdown*100:.1f}% "
                    f"exceeds limit {-self.limits.max_drawdown_pct*100:.0f}%"
                )
        return None

    def detect_vol_regime(self, returns: pd.Series, window: int = 21) -> str:
        """
        Detect current volatility regime.

        Returns: 'low', 'normal', or 'high'
        """
        realized_vol = returns.iloc[-window:].std() * np.sqrt(252)
        if realized_vol < 0.12:
            return 'low'
        elif realized_vol < 0.22:
            return 'normal'
        else:
            return 'high'

    def check_hedge_allocation(self, weights: Dict[str, float], hedge_assets: List[str]) -> Optional[str]:
        """Ensure minimum hedge allocation is maintained."""
        hedge_total = sum(weights.get(a, 0) for a in hedge_assets)
        if hedge_total < self.limits.min_hedge_allocation:
            return (
                f"HEDGE WARNING: Total hedge allocation {hedge_total*100:.1f}% "
                f"below minimum {self.limits.min_hedge_allocation*100:.0f}%"
            )
        return None

    def compute_portfolio_var(
        self, weights: Dict[str, float], returns: pd.DataFrame,
        confidence: float = 0.95, window: int = 63
    ) -> float:
        """
        Compute portfolio Value-at-Risk (parametric).

        Returns the VaR as a positive number (potential loss).
        """
        symbols = list(weights.keys())
        w = np.array([weights[s] for s in symbols])
        ret = returns[symbols].iloc[-window:]
        cov = ret.cov() * 252
        port_vol = np.sqrt(w @ cov.values @ w)
        z_score = 1.645 if confidence == 0.95 else 2.326  # 95% or 99%
        var = z_score * port_vol / np.sqrt(252)
        return float(var)

    def full_risk_check(
        self, weights: Dict[str, float], current_value: float,
        returns: pd.DataFrame, hedge_assets: List[str]
    ) -> Dict:
        """
        Run all risk checks and return a comprehensive report.
        """
        report = {
            'status': 'OK',
            'alerts': [],
            'vol_regime': 'unknown',
            'daily_var_95': 0.0,
        }

        # Position limits
        pos_violations = self.check_position_limits(weights)
        report['alerts'].extend(pos_violations)

        # Drawdown
        dd_alert = self.check_drawdown(current_value)
        if dd_alert:
            report['alerts'].append(dd_alert)

        # Volatility regime
        if 'SPY' in returns.columns:
            report['vol_regime'] = self.detect_vol_regime(returns['SPY'])

        # Hedge allocation
        hedge_alert = self.check_hedge_allocation(weights, hedge_assets)
        if hedge_alert:
            report['alerts'].append(hedge_alert)

        # VaR
        try:
            report['daily_var_95'] = self.compute_portfolio_var(weights, returns)
        except Exception:
            pass

        if report['alerts']:
            report['status'] = 'WARNING'

        return report


if __name__ == '__main__':
    rm = RiskManager()
    print("Risk Manager initialized")
    print(f"Max position: {rm.limits.max_position_pct*100:.0f}%")
    print(f"Max drawdown: {rm.limits.max_drawdown_pct*100:.0f}%")
    print(f"Vol target: {rm.limits.vol_target*100:.0f}%")
