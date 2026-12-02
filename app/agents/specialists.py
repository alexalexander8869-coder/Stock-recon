"""Multi-agent recon layer.

Specialists run independently, then Judge synthesizes, then Critic challenges.
Currently uses deterministic scoring so the app works with zero LLM keys.
Swap the score_* functions for real LLM calls later.
"""
from typing import Dict, Any

def fundamental_agent(fund: Dict[str, Any]) -> Dict[str, Any]:
    score = 50.0
    notes = []
    pe = fund.get("pe")
    if pe and 5 < pe < 25:
        score += 15
        notes.append(f"Reasonable PE of {pe:.1f}")
    elif pe and pe > 40:
        score -= 10
        notes.append(f"Elevated PE of {pe:.1f}")
    growth = fund.get("revenue_growth")
    if growth and growth > 0.1:
        score += 15
        notes.append(f"Revenue growing {growth*100:.1f}%")
    de = fund.get("debt_to_equity")
    if de and de < 50:
        score += 10
        notes.append("Conservative debt levels")
    elif de and de > 150:
        score -= 10
        notes.append("High leverage")
    return {"agent": "fundamental", "score": max(0, min(100, score)), "notes": notes}

def technical_agent(tech: Dict[str, Any]) -> Dict[str, Any]:
    score = 50.0
    notes = []
    rsi = tech.get("rsi")
    if rsi:
        if 30 < rsi < 70:
            score += 10
            notes.append(f"RSI {rsi:.1f} in neutral zone")
        elif rsi < 30:
            score += 20
            notes.append(f"RSI {rsi:.1f} oversold — potential bounce")
        elif rsi > 70:
            score -= 15
            notes.append(f"RSI {rsi:.1f} overbought")
    price = tech.get("price")
    sma20 = tech.get("sma_20")
    if price and sma20:
        if price > sma20:
            score += 15
            notes.append("Price above 20-day SMA (bullish bias)")
        else:
            score -= 10
            notes.append("Price below 20-day SMA")
    pct = tech.get("pct_1m")
    if pct and pct > 5:
        score += 10
        notes.append(f"+{pct:.1f}% over the last month")
    elif pct and pct < -10:
        score -= 10
        notes.append(f"{pct:.1f}% over the last month")
    return {"agent": "technical", "score": max(0, min(100, score)), "notes": notes}

def sentiment_agent(ticker: str, summary: str) -> Dict[str, Any]:
    # Placeholder — real version would pull news / social
    score = 55.0
    notes = ["No live news feed yet — neutral default"]
    if summary and len(summary) > 100:
        notes.append("Business summary available for context")
    return {"agent": "sentiment", "score": score, "notes": notes}

def judge_agent(reports: list) -> Dict[str, Any]:
    if not reports:
        return {"action": "HOLD", "confidence": 0, "horizon": "n/a", "reasoning": "No data"}
    avg = sum(r["score"] for r in reports) / len(reports)
    if avg >= 70:
        action, horizon = "BUY", "1-3 months"
    elif avg >= 55:
        action, horizon = "HOLD", "watch"
    elif avg <= 35:
        action, horizon = "SELL", "exit"
    else:
        action, horizon = "HOLD", "neutral"
    confidence = int(abs(avg - 50) * 1.5)
    reasoning = " | ".join(
        f"{r['agent'].title()}: {r['score']:.0f}" for r in reports
    )
    return {
        "action": action,
        "confidence": min(95, confidence),
        "horizon": horizon,
        "avg_score": round(avg, 1),
        "reasoning": reasoning,
        "reports": reports,
    }

def critic_agent(verdict: Dict[str, Any]) -> Dict[str, Any]:
    """Tries to find weaknesses in the judge's call."""
    critiques = []
    if verdict["confidence"] > 80 and verdict["avg_score"] < 75:
        critiques.append("High confidence on a mediocre score — possible overconfidence")
    if verdict["action"] == "BUY" and any(r["score"] < 40 for r in verdict.get("reports", [])):
        critiques.append("One specialist is strongly negative — dig deeper before buying")
    if not critiques:
        critiques.append("No major red flags detected in the reasoning chain")
    return {"critiques": critiques, "severity": "low" if len(critiques) <= 1 else "medium"}

def run_recon(ticker: str, tech: Dict, fund: Dict) -> Dict[str, Any]:
    reports = [
        fundamental_agent(fund),
        technical_agent(tech),
        sentiment_agent(ticker, fund.get("summary", "")),
    ]
    verdict = judge_agent(reports)
    critic = critic_agent(verdict)
    return {"ticker": ticker, "verdict": verdict, "critic": critic, "raw": {"tech": tech, "fund": fund}}
