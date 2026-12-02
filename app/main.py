import streamlit as st
import pandas as pd
from app.data.scanner import get_ticker_data, compute_technicals, get_fundamentals
from app.agents.specialists import run_recon
from app.portfolio import paper

st.set_page_config(page_title="Stock Recon", layout="wide", initial_sidebar_state="expanded")
st.markdown("""
<style>
    .stApp { background-color: #070708; color: #F3F1EC; }
    h1, h2, h3 { color: #C47A3A; }
    .metric-card { background: #12161A; padding: 1rem; border-radius: 8px; }
</style>
""", unsafe_allow_html=True)

st.title("Stock Recon")
st.caption("Multi-agent scanner · Judge + Critic · Paper trading")

# Sidebar
st.sidebar.header("Scan")
tickers_input = st.sidebar.text_area("Tickers (comma or newline)", "AAPL, MSFT, NVDA, TSLA, AMZN", height=100)
run_scan = st.sidebar.button("Run Recon", type="primary")

st.sidebar.header("Paper Portfolio")
portfolio = paper.load_portfolio()
st.sidebar.metric("Cash", f"${portfolio['cash']:,.0f}")
st.sidebar.metric("Positions", len(portfolio["positions"]))

# Main
if run_scan or "results" not in st.session_state:
    tickers = [t.strip().upper() for t in tickers_input.replace("\n", ",").split(",") if t.strip()]
    results = []
    progress = st.progress(0)
    for i, t in enumerate(tickers):
        try:
            hist, info = get_ticker_data(t)
            tech = compute_technicals(hist)
            fund = get_fundamentals(info)
            recon = run_recon(t, tech, fund)
            results.append(recon)
        except Exception as e:
            st.warning(f"{t}: {e}")
        progress.progress((i + 1) / len(tickers))
    st.session_state["results"] = results
    progress.empty()

if "results" in st.session_state and st.session_state["results"]:
    # Summary table
    rows = []
    for r in st.session_state["results"]:
        v = r["verdict"]
        rows.append({
            "Ticker": r["ticker"],
            "Action": v["action"],
            "Confidence": v["confidence"],
            "Horizon": v["horizon"],
            "Score": v["avg_score"],
            "Price": r["raw"]["tech"].get("price"),
        })
    df = pd.DataFrame(rows).sort_values("Score", ascending=False)
    st.subheader("Ranked Opportunities")
    st.dataframe(df, use_container_width=True, hide_index=True)

    # Detail cards
    st.subheader("Agent Reports")
    for r in sorted(st.session_state["results"], key=lambda x: x["verdict"]["avg_score"], reverse=True):
        v = r["verdict"]
        with st.expander(f"{r['ticker']} — {v['action']} ({v['confidence']}% confidence)"):
            cols = st.columns(3)
            for i, rep in enumerate(v["reports"]):
                with cols[i % 3]:
                    st.metric(rep["agent"].title(), f"{rep['score']:.0f}")
                    for n in rep["notes"]:
                        st.caption(f"• {n}")
            st.markdown(f"**Judge:** {v['reasoning']}")
            st.markdown(f"**Horizon:** {v['horizon']}")
            st.markdown("**Critic:**")
            for c in r["critic"]["critiques"]:
                st.info(c)

            # One-tap paper trade
            price = r["raw"]["tech"].get("price") or 0
            if price > 0:
                shares = st.number_input(f"Shares of {r['ticker']}", min_value=1, value=10, key=f"shares_{r['ticker']}")
                c1, c2 = st.columns(2)
                if c1.button(f"Buy {r['ticker']}", key=f"buy_{r['ticker']}"):
                    ok, msg = paper.buy(r["ticker"], shares, price)
                    st.success(msg) if ok else st.error(msg)
                if c2.button(f"Sell {r['ticker']}", key=f"sell_{r['ticker']}"):
                    ok, msg = paper.sell(r["ticker"], shares, price)
                    st.success(msg) if ok else st.error(msg)

# Portfolio view
st.subheader("Paper Portfolio")
if portfolio["positions"]:
    pos_rows = []
    for t, pos in portfolio["positions"].items():
        pos_rows.append({"Ticker": t, "Shares": pos["shares"], "Avg Cost": f"${pos['avg_cost']:.2f}"})
    st.dataframe(pd.DataFrame(pos_rows), hide_index=True)
else:
    st.info("No open positions yet.")

if portfolio["history"]:
    st.caption("Recent trades")
    st.dataframe(pd.DataFrame(portfolio["history"][-10:]).iloc[::-1], hide_index=True)
