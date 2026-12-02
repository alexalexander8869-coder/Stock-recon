#!/usr/bin/env python3
"""Simple CLI for Stock-Recon. Works well on Termux."""
import sys
from app.data.scanner import get_ticker_data, compute_technicals, get_fundamentals
from app.agents.specialists import run_recon

def main():
    if len(sys.argv) < 2:
        print("Usage: python cli.py TICKER [TICKER ...]")
        print("Example: python cli.py AAPL MSFT NVDA TSLA AMZN")
        sys.exit(1)

    tickers = [t.upper() for t in sys.argv[1:]]
    results = []

    print(f"\n{'Ticker':<8} {'Action':<6} {'Score':>6}  Horizon")
    print("-" * 40)

    for t in tickers:
        try:
            hist, info = get_ticker_data(t)
            tech = compute_technicals(hist)
            fund = get_fundamentals(info)
            r = run_recon(t, tech, fund)
            results.append(r)
            v = r["verdict"]
            print(f"{t:<8} {v['action']:<6} {v['avg_score']:>6.1f}  {v['horizon']}")
        except Exception as e:
            print(f"{t:<8} ERROR  {e}")

    print("\n" + "=" * 60)
    print("DETAILED REPORTS")
    print("=" * 60)

    for r in sorted(results, key=lambda x: x["verdict"]["avg_score"], reverse=True):
        v = r["verdict"]
        print(f"\n{r['ticker']} — {v['action']} ({v['confidence']}% confidence) | {v['horizon']}")
        print(f"Score: {v['avg_score']}")
        print(f"Judge: {v['reasoning']}")
        print("Specialists:")
        for rep in v["reports"]:
            print(f"  {rep['agent'].title():<12} {rep['score']:.0f}  {', '.join(rep['notes'][:2])}")
        print("Critic:")
        for c in r["critic"]["critiques"]:
            print(f"  • {c}")

if __name__ == "__main__":
    main()
