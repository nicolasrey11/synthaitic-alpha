"""
Execution Module

Handles order generation and portfolio rebalancing logic.
Designed to work with the Alpaca Paper Trading API via external tools.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


@dataclass
class Order:
    """Represents a trade order."""
    symbol: str
    side: str  # 'buy' or 'sell'
    qty: int
    order_type: str = 'market'
    time_in_force: str = 'day'

    def to_dict(self) -> Dict:
        return {
            'symbol': self.symbol,
            'side': self.side,
            'qty': str(self.qty),
            'type': self.order_type,
            'timeInForce': self.time_in_force,
            'isPaperAPI': True,
        }


class ExecutionEngine:
    """
    Generates rebalancing orders by comparing current vs target positions.

    Workflow:
    1. Get current positions from Alpaca
    2. Compare to target weights
    3. Generate sell orders first (to free up capital)
    4. Generate buy orders
    5. Return ordered list of trades
    """

    def __init__(self, min_trade_value: float = 50.0):
        self.min_trade_value = min_trade_value  # Skip tiny rebalances

    def compute_rebalance_orders(
        self,
        current_positions: Dict[str, int],  # symbol -> shares held
        target_shares: Dict[str, int],  # symbol -> target shares
        current_prices: Dict[str, float],  # symbol -> current price
    ) -> List[Order]:
        """
        Compute the orders needed to rebalance from current to target.

        Returns sells first, then buys.
        """
        sells = []
        buys = []

        # All symbols involved
        all_symbols = set(list(current_positions.keys()) + list(target_shares.keys()))

        for symbol in all_symbols:
            current = current_positions.get(symbol, 0)
            target = target_shares.get(symbol, 0)
            diff = target - current
            price = current_prices.get(symbol, 0)

            if abs(diff) * price < self.min_trade_value:
                continue  # Skip tiny trades

            if diff < 0:
                sells.append(Order(
                    symbol=symbol,
                    side='sell',
                    qty=abs(diff),
                ))
            elif diff > 0:
                buys.append(Order(
                    symbol=symbol,
                    side='buy',
                    qty=diff,
                ))

        # Sells first to free up buying power
        return sells + buys

    def generate_initial_orders(
        self,
        target_shares: Dict[str, int],
    ) -> List[Order]:
        """Generate orders for a fresh portfolio (no existing positions)."""
        orders = []
        for symbol, qty in target_shares.items():
            if qty > 0:
                orders.append(Order(
                    symbol=symbol,
                    side='buy',
                    qty=qty,
                ))
        return orders

    def format_order_summary(self, orders: List[Order], prices: Dict[str, float]) -> str:
        """Pretty-print order summary."""
        lines = ["=" * 60, "ORDER SUMMARY", "=" * 60]
        total_value = 0.0

        for order in orders:
            price = prices.get(order.symbol, 0)
            value = order.qty * price
            total_value += value
            lines.append(
                f"  {order.side.upper():>4} {order.qty:>6} {order.symbol:<5} "
                f"@ ~${price:>8.2f} = ${value:>10,.2f}"
            )

        lines.append("-" * 60)
        lines.append(f"  Total Value: ${total_value:,.2f}")
        lines.append("=" * 60)
        return "\n".join(lines)


if __name__ == '__main__':
    engine = ExecutionEngine()
    print("Execution Engine initialized")
    print(f"Min trade value: ${engine.min_trade_value:.2f}")
