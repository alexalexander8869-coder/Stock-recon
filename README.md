# Stock-Recon

Multi-agent stock recon system that scans tickers, evaluates fundamentals / technicals / sentiment, ranks opportunities, explains decisions in plain English, and supports one-tap paper trading (Alpaca live later).

## Architecture

- **Specialist agents** (run in parallel):
  - Fundamental agent
  - Technical / momentum agent
  - News & sentiment agent
- **Judge agent** synthesizes the three reports into a buy/sell/hold call with time horizon and confidence.
- **Critic agent** (optional) tries to poke holes in the judge's conclusion before anything is shown.

## Quick start

```bash
pip install -r requirements.txt
streamlit run app/main.py
```

Copy `.env.example` to `.env` and add API keys when ready (Polygon, Alpaca, LLM).

Paper trading works out of the box with no keys.

## Roadmap

- [x] Multi-agent skeleton
- [x] Paper portfolio
- [x] Basic technical + fundamental scoring
- [ ] Real LLM agents (xAI / OpenAI)
- [ ] Alpaca live order execution
- [ ] Watchlist persistence
- [ ] News sentiment feed
