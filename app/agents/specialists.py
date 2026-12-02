"""Multi-agent recon layer with mode support.

Modes:
- long_term: heavier weight on fundamentals, stability, 2+ month horizon
- short_term: heavier weight on momentum, volume, volatility (day/swing)
- balanced: original even weighting
"""
from typing import Dict, Any

def fundamental_agent(fund: Dict[str, Any], mode: str = "balanced") -> Dict[str, Any]:
    score = 50.0
    notes = []
    pe = fund.get("pe")
    if pe and 5 < pe < 25:
        score += 15 if mode != "short_term" else 5
        notes.append(f"Reasonable PE of {pe:.1f}")
    elif pe and pe > 40:
        score -= 10 if mode != "short_term" else 5
        notes.append(f"Elevated PE of {pe:.1f}")
    growth = fund.get("revenue_growth")
    if growth and growth > 0.1:
        boost = 20 if mode == "long_term" else 10
        score += boost
        notes.append(f"Revenue growing {growth*100:.1f}%")
    de = fund.get("debt_to_equity")
    if de and de < 50:
        score += 15 if mode == "long_term" else 5
        notes.append("Conservative debt levels")
    elif de and de > 150:
        score -= 15 if mode == "long_term" else 5
        notes.append("High leverage")
    return {"agent": "fundamental", "score": max(0, min(100, score)), "notes": notes}

def technical_agent(tech: Dict[str, Any], mode: str = "balanced") -> Dict[str, Any]:
    score = 50.0
    notes = []
    rsi = tech.get("rsi")
    if rsi:
        if mode == "short_term":
            if rsi < 30:
                score += 25
                notes.append(f"RSI {rsi:.1f} oversold — short-term bounce candidate")
            elif rsi > 70:
                score -= 20
                notes.append(f"RSI {rsi:.1f} overbought — avoid for short-term")
            elif 40 < rsi < 60:
                score += 5
                notes.append(f"RSI {rsi:.1f} neutral")
        else:
            if 30 < rsi < 70:
                score += 10
                notes.append(f"RSI {rsi:.1f} in neutral zone")
            elif rsi < 30:
                score += 15
                notes.append(f"RSI {rsi:.1f} oversold")
            elif rsi > 70:
                score -= 10
                notes.append(f"RSI {rsi:.1f} overbought")
    price = tech.get("price")
    sma20 = tech.get("sma_20")
    if price and sma20:
        if price > sma20:
            boost = 20 if mode == "short_term" else 12
            score += boost
            notes.append("Price above 20-day SMA")
        else:
            score -= 8 if mode == "long_term" else 15
            notes.append("Price below 20-day SMA")
    pct = tech.get("pct_1m")
    if pct is not None:
        if mode == "short_term":
            if pct > 8:
                score += 15
                notes.append(f"Strong recent momentum (+{pct:.1f}%)")
            elif pct < -8:
                score -= 10
                notes.append(f"Weak recent momentum ({pct:.1f}%)")
        else:
            if pct > 5:
                score += 8
                notes.append(f"+{pct:.1f}% over the last month")
            elif pct < -10:
                score -= 12
                notes.append(f"{pct:.1f}% over the last month")
    vol = tech.get("volume_avg")
    if mode == "short_term" and vol and vol > 1_000_000:
        score += 10
        notes.append("High average volume (good for short-term entries/exits)")
    return {"agent": "technical", "score": max(0, min(100, score)), "notes": notes}

def sentiment_agent(ticker: str, summary: str, mode: str = "balanced") -> Dict[str, Any]:
    score = 55.0
    notes = ["No live news feed yet — neutral default"]
    if summary and len(summary) > 100:
        notes.append("Business summary available for context")
    return {"agent": "sentiment", "score": score, "notes": notes}

def judge_agent(reports: list, mode: str = "balanced") -> Dict[str, Any]:
    if not reports:
        return {"action": "HOLD", "confidence": 0, "horizon": "n/a", "reasoning": "No data"}
    avg = sum(r["score"] for r in reports) / len(reports)
    if mode == "long_term":
        if avg >= 68:
            action, horizon = "BUY", "2-6 months"
        elif avg >= 52:
            action, horizon = "HOLD", "watch for better entry"
        elif avg <= 35:
            action, horizon = "SELL", "exit"
        else:
            action, horizon = "HOLD", "neutral"
    elif mode == "short_term":
        if avg >= 72:
            action, horizon = "BUY", "1-10 days"
        elif avg >= 55:
            action, horizon = "HOLD", "wait for clearer setup"
        elif avg <= 40:
            action, horizon = "SELL", "exit"
        else:
            action, horizon = "HOLD", "no edge"
    else:
        if avg >= 70:
            action, horizon = "BUY", "1-3 months"
        elif avg >= 55:
            action, horizon = "HOLD", "watch"
        elif avg <= 35:
            action, horizon = "SELL", "exit"
        else:
            action, horizon = "HOLD", "neutral"
    confidence = int(abs(avg - 50) * 1.6)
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
        "mode": mode,
    }

def critic_agent(verdict: Dict[str, Any]) -> Dict[str, Any]:
    critiques = []
    if verdict["confidence"] > 80 and verdict["avg_score"] < 75:
        critiques.append("High confidence on a mediocre score — possible overconfidence")
    if verdict["action"] == "BUY" and any(r["score"] < 40 for r in verdict.get("reports", [])):
        critiques.append("One specialist is strongly negative — dig deeper before buying")
    if not critiques:
        critiques.append("No major red flags detected in the reasoning chain")
    return {"critiques": critiques, "severity": "low" if len(critiques) <= 1 else "medium"}

def run_recon(ticker: str, tech: Dict, fund: Dict, mode: str = "balanced") -> Dict[str, Any]:
    reports = [
        fundamental_agent(fund, mode),
        technical_agent(tech, mode),
        sentiment_agent(ticker, fund.get("summary", ""), mode),
    ]
    verdict = judge_agent(reports, mode)
    critic = critic_agent(verdict)
    return {"ticker": ticker, "verdict": verdict, "critic": critic, "raw": {"tech": tech, "fund": fund}, "mode": mode}
