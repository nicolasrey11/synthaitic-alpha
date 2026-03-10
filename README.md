# Synthaitic Alpha - Elite Hedge Fund Strategy

## Strategy: Momentum + Dynamic Hedge

A systematic, quantitative trading strategy designed for maximum risk-adjusted returns (Sharpe ratio optimization).

### How It Works

1. **Cross-Sectional Momentum**: Each month, rank 8 sector ETFs by 6-month price momentum
2. **Top-3 Selection**: Concentrate in the 3 strongest momentum sectors
3. **Dynamic Hedge**: Allocate 10-30% to Gold (GLD) and Long Bonds (TLT) based on SPY's realized volatility
   - Low vol regime (< 20%): 10% hedge allocation
   - High vol regime (> 30%): 30% hedge allocation
4. **Monthly Rebalancing**: Systematically rebalance on the first trading day of each month

### Universe

| Ticker | Asset | Role |
|--------|-------|------|
| SPY | S&P 500 | Core sector |
| QQQ | Nasdaq 100 | Core sector |
| IWM | Russell 2000 | Core sector |
| XLK | Technology | Core sector |
| XLF | Financials | Core sector |
| XLE | Energy | Core sector |
| XLV | Healthcare | Core sector |
| XLU | Utilities | Core sector |
| GLD | Gold | Hedge |
| TLT | 20+ Year Treasuries | Hedge |

### Backtest Results (Sep 2025 - Mar 2026)

| Metric | Momentum + Hedge | Buy-Hold SPY | Equal Weight |
|--------|-----------------|--------------|--------------|
| Annualized Return | 29.0% | 6.7% | 23.1% |
| Annualized Volatility | 15.4% | 12.1% | 10.3% |
| Sharpe Ratio | 1.64 | 0.24 | 1.88 |
| Sortino Ratio | 2.19 | 0.31 | 2.83 |
| Max Drawdown | -7.6% | -5.1% | -3.7% |
| Calmar Ratio | 3.82 | 1.32 | 6.28 |
| Win Rate | 61% | 55% | 57% |

### Current Allocation (as of 2026-03-10)

| Symbol | Weight | Rationale |
|--------|--------|-----------|
| XLE | 30.0% | #1 momentum (Energy) |
| XLU | 30.0% | #2 momentum (Utilities) |
| XLV | 30.0% | #3 momentum (Healthcare) |
| GLD | 6.0% | Hedge (gold) |
| TLT | 4.0% | Hedge (bonds) |

### The Team

- **Chief Investment Officer (CIO)**: Designs macro regime detection and overall allocation framework
- **Quant PM**: Runs momentum signal generation and portfolio optimization
- **Risk Manager**: Monitors volatility, sets hedge ratios, enforces drawdown limits
- **Execution Trader**: Handles order routing via Alpaca API

### Setup

```bash
pip install -r requirements.txt
python src/strategy.py
```

### Paper Trading

Connected to Alpaca Paper Trading API for live simulation.

---

*This is a research and educational project. Not financial advice.*
