import streamlit as st
import pandas as pd
from app.data.scanner import get_ticker_data, compute_technicals, get_fundamentals, get_universe
from app.agents.specialists import run_recon
from app.portfolio import paper

st.set_page_config(page_title="Stock Recon", layout="wide", initial_sidebar_state="expanded")
st.markdown("""
<style>
    .stApp { background-color: #070708; color: #F3F1EC; }
    h1, h2, h3 { color: #C47A3A; }
</style>
""", unsafe_allow_html=True)

st.title("Stock Recon")
st.caption("Multi-agent scanner · Judge + Critic · Paper trading")

# Sidebar
st.sidebar.header("Mode")
mode = st.sidebar.radio(
    "Strategy",
    ["balanced", "long_term", "short_term"],
    format_func=lambda x: {
        "balanced": "Balanced (1-3 mo)",
        "long_term": "Long-term (2+ months)",
        "short_term": "Short-term / Day-Swing",
    }[x],
)

use_universe = st.sidebar.checkbox("Scan built-in universe", value=True)
tickers_input = st.sidebar.text_area(
    "Or enter custom tickers",
    "AAPL, MSFT, NVDA" if not use_universe else "",
    height=80,
    disabled=use_universe,
)

run_scan = st.sidebar.button("Run Recon", type="primary")

st.sidebar.header("Paper Portfolio")
portfolio = paper.load_portfolio()
st.sidebar.metric("Cash", f"${portfolio['cash']:,.0f}")
st.sidebar.metric("Positions", len(portfolio["positions"]))

if run_scan or "results" not in st.session_state:
    if use_universe:
        tickers = get_universe(mode)
    else:
        tickers = [t.strip().upper() for t in tickers_input.replace("\n", ",").split(",") if t.strip()]
    results = []
    progress = st.progress(0, text="Scanning...")
    for i, t in enumerate(tickers):
        try:
            hist, info = get_ticker_data(t)
            tech = compute_technicals(hist)
            fund = get_fundamentals(info)
            recon = run_recon(t, tech, fund, mode=mode)
            results.append(recon)
        except Exception as e:
            st.warning(f"{t}: {e}")
        progress.progress((i + 1) / max(len(tickers), 1))
    st.session_state["results"] = results
    st.session_state["mode"] = mode
    progress.empty()

if "results" in st.session_state and st.session_state["results"]:
    current_mode = st.session_state.get("mode", mode)
    st.subheader(f"Ranked Opportunities — {current_mode.replace('_', ' ').title()}")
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
    st.dataframe(df, use_container_width=True, hide_index=True)

    st.subheader("Agent Reports & Explanations")
    sorted_results = sorted(st.session_state["results"], key=lambda x: x["verdict"]["avg_score"], reverse=True)
    for idx, r in enumerate(sorted_results):
        v = r["verdict"]
        with st.expander(f"{r['ticker']} — {v['action']} ({v['confidence']}% confidence) | {v['horizon']}"):
            cols = st.columns(3)
            for i, rep in enumerate(v["reports"]):
                with cols[i % 3]:
                    st.metric(rep["agent"].title(), f"{rep['score']:.0f}")
                    for n in rep["notes"]:
                        st.caption(f"• {n}")
            st.markdown(f"**Judge:** {v['reasoning']}")
            st.markdown(f"**Suggested horizon:** {v['horizon']}")
            st.markdown("**Critic:**")
            for c in r["critic"]["critiques"]:
                st.info(c)

            price = r["raw"]["tech"].get("price") or 0
            if price > 0:
                shares = st.number_input(
                    f"Shares of {r['ticker']}",
                    min_value=0.1,
                    value=1.0,
                    step=0.1,
                    key=f"shares_{r['ticker']}_{idx}"
                )
                c1, c2 = st.columns(2)
                if c1.button(f"Buy {r['ticker']}", key=f"buy_{r['ticker']}_{idx}"):
                    ok, msg = paper.buy(r["ticker"], shares, price)
                    st.success(msg) if ok else st.error(msg)
                if c2.button(f"Sell {r['ticker']}", key=f"sell_{r['ticker']}_{idx}"):
                    ok, msg = paper.sell(r["ticker"], shares, price)
                    st.success(msg) if ok else st.error(msg)

st.subheader("Paper Portfolio")
if portfolio["positions"]:
    pos_rows = [{"Ticker": t, "Shares": pos["shares"], "Avg Cost": f"${pos['avg_cost']:.2f}"} for t, pos in portfolio["positions"].items()]
    st.dataframe(pd.DataFrame(pos_rows), hide_index=True)
else:
    st.info("No open positions yet.")

if portfolio["history"]:
    st.caption("Recent trades")
    st.dataframe(pd.DataFrame(portfolio["history"][-10:]).iloc[::-1], hide_index=True)
