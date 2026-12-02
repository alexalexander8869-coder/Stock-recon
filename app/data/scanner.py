import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

def get_ticker_data(ticker: str, period: str = "6mo"):
    """Pull price history + basic fundamentals."""
    stock = yf.Ticker(ticker)
    hist = stock.history(period=period)
    info = stock.info or {}
    return hist, info

def compute_technicals(hist: pd.DataFrame):
    if hist.empty or len(hist) < 20:
        return {}
    close = hist["Close"]
    # Simple moving averages
    sma_20 = close.rolling(20).mean().iloc[-1]
    sma_50 = close.rolling(50).mean().iloc[-1] if len(close) >= 50 else None
    # RSI (14)
    delta = close.diff()
    gain = (delta.where(delta > 0, 0)).rolling(14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs)).iloc[-1]
    # Momentum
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
