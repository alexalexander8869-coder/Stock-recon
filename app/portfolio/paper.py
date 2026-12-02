"""Simple in-memory paper portfolio. Persists to disk as JSON."""
import json
from pathlib import Path
from datetime import datetime

PORTFOLIO_FILE = Path(__file__).parent.parent.parent / "paper_portfolio.json"

def load_portfolio():
    if PORTFOLIO_FILE.exists():
        return json.loads(PORTFOLIO_FILE.read_text())
    return {"cash": 100000.0, "positions": {}, "history": []}

def save_portfolio(p):
    PORTFOLIO_FILE.write_text(json.dumps(p, indent=2, default=str))

def buy(ticker: str, shares: float, price: float):
    p = load_portfolio()
    cost = shares * price
    if p["cash"] < cost:
        return False, "Insufficient cash"
    p["cash"] -= cost
    pos = p["positions"].get(ticker, {"shares": 0, "avg_cost": 0})
    total_shares = pos["shares"] + shares
    pos["avg_cost"] = (pos["shares"] * pos["avg_cost"] + cost) / total_shares
    pos["shares"] = total_shares
    p["positions"][ticker] = pos
    p["history"].append({
        "time": datetime.utcnow().isoformat(),
        "action": "BUY",
        "ticker": ticker,
        "shares": shares,
        "price": price,
    })
    save_portfolio(p)
    return True, f"Bought {shares} {ticker} @ ${price:.2f}"

def sell(ticker: str, shares: float, price: float):
    p = load_portfolio()
    pos = p["positions"].get(ticker)
    if not pos or pos["shares"] < shares:
        return False, "Not enough shares"
    proceeds = shares * price
    p["cash"] += proceeds
    pos["shares"] -= shares
    if pos["shares"] <= 0:
        del p["positions"][ticker]
    else:
        p["positions"][ticker] = pos
    p["history"].append({
        "time": datetime.utcnow().isoformat(),
        "action": "SELL",
        "ticker": ticker,
        "shares": shares,
        "price": price,
    })
    save_portfolio(p)
    return True, f"Sold {shares} {ticker} @ ${price:.2f}"

def get_value(prices: dict):
    p = load_portfolio()
    equity = p["cash"]
    for t, pos in p["positions"].items():
        equity += pos["shares"] * prices.get(t, pos["avg_cost"])
    return equity
