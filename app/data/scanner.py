import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

# Small starter universes. Expand later with real screeners.
LARGE_CAP = [
    "AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "TSLA", "BRK-B",
    "UNH", "JNJ", "V", "XOM", "JPM", "WMT", "PG", "MA", "HD", "CVX",
    "ABBV", "PEP", "KO", "COST", "AVGO", "MRK", "BAC", "LLY"
]

GROWTH_WATCH = [
    "NVDA", "AMD", "TSLA", "AMZN", "META", "GOOGL", "AVGO", "CRM",
    "NOW", "SNOW", "PLTR", "CRWD", "NET", "DDOG", "ZS", "SHOP"
]

def get_ticker_data(ticker: str, period: str = "6mo"):
    stock = yf.Ticker(ticker)
    hist = stock.history(period=period)
    info = stock.info or {}
    return hist, info

def compute_technicals(hist: pd.DataFrame):
    if hist.empty or len(hist) < 20:
        return {}
    close = hist["Close"]
    sma_20 = close.rolling(20).mean().iloc[-1]
    sma_50 = close.rolling(50).mean().iloc[-1] if len(close) >= 50 else None
    delta = close.diff()
    gain = (delta.where(delta > 0, 0)).rolling(14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs)).iloc[-1]
    pct_change_1m = (close.iloc[-1] / close.iloc[-21] - 1) * 100 if len(close) >= 21 else None
    return {
        "price": float(close.iloc[-1]),
        "sma_20": float(sma_20) if pd.notna(sma_20) else None,
        "sma_50": float(sma_50) if sma_50 and pd.notna(sma_50) else None,
        "rsi": float(rsi) if pd.notna(rsi) else None,
        "pct_1m": float(pct_change_1m) if pct_change_1m is not None else None,
        "volume_avg": float(hist["Volume"].tail(20).mean()),
    }

def get_fundamentals(info: dict):
    return {
        "pe": info.get("trailingPE") or info.get("forwardPE"),
        "market_cap": info.get("marketCap"),
        "revenue_growth": info.get("revenueGrowth"),
        "debt_to_equity": info.get("debtToEquity"),
        "sector": info.get("sector"),
        "industry": info.get("industry"),
        "summary": info.get("longBusinessSummary", "")[:500],
    }

def get_universe(mode: str = "balanced"):
    if mode == "long_term":
        tickers = LARGE_CAP
    elif mode == "short_term":
        tickers = GROWTH_WATCH + ["AAPL", "MSFT", "COIN", "MARA", "RIOT"]
    else:
        tickers = LARGE_CAP[:12]
    # Deduplicate while preserving order
    seen = set()
    unique = []
    for t in tickers:
        if t not in seen:
            seen.add(t)
            unique.append(t)
    return unique
