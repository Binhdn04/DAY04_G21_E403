from __future__ import annotations

from typing import Any
import random

def get_stock_quote(symbol: str = "") -> dict[str, Any]:
    """
    Tra cứu thông tin giá cổ phiếu và biến động thị trường của một mã công ty.
    """
    symbol_upper = symbol.upper()
    mock_prices = {
        "NVDA": 130.5,
        "TSLA": 250.0,
        "AAPL": 175.2,
    }
    
    price = mock_prices.get(symbol_upper, round(random.uniform(10, 500), 2))
    
    return {
        "tool": "stock_quote",
        "symbol": symbol_upper,
        "price": price,
        "currency": "USD",
        "change_percent": round(random.uniform(-5.0, 5.0), 2)
    }
