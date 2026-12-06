"""Indicateurs techniques en Python pur (pas de dépendance lourde).

Chaque bougie est un dict : {"t": epoch_s, "o", "h", "l", "c", "v"}.
"""
from __future__ import annotations

import math


def ema(values: list[float], period: int) -> list[float | None]:
    out: list[float | None] = [None] * len(values)
    if len(values) < period:
        return out
    k = 2 / (period + 1)
    prev = sum(values[:period]) / period
    out[period - 1] = prev
    for i in range(period, len(values)):
        prev = values[i] * k + prev * (1 - k)
        out[i] = prev
    return out


def rsi(closes: list[float], period: int = 14) -> float | None:
    if len(closes) <= period:
        return None
    gains, losses = 0.0, 0.0
    for i in range(1, period + 1):
        d = closes[i] - closes[i - 1]
        gains += max(d, 0)
        losses += max(-d, 0)
    avg_g, avg_l = gains / period, losses / period
    for i in range(period + 1, len(closes)):
        d = closes[i] - closes[i - 1]
        avg_g = (avg_g * (period - 1) + max(d, 0)) / period
        avg_l = (avg_l * (period - 1) + max(-d, 0)) / period
    if avg_l == 0:
        return 100.0
    rs = avg_g / avg_l
    return 100 - 100 / (1 + rs)


def macd(closes: list[float]) -> dict | None:
    if len(closes) < 35:
        return None
    e12, e26 = ema(closes, 12), ema(closes, 26)
    line = [a - b for a, b in zip(e12, e26) if a is not None and b is not None]
    sig = ema(line, 9)
    if sig[-1] is None:
        return None
    hist = line[-1] - sig[-1]
    prev_hist = line[-2] - sig[-2] if len(line) > 1 and sig[-2] is not None else None
    return {
        "macd": line[-1],
        "signal": sig[-1],
        "hist": hist,
        "hist_prev": prev_hist,
        "cross": (
            "haussier" if prev_hist is not None and prev_hist <= 0 < hist
            else "baissier" if prev_hist is not None and prev_hist >= 0 > hist
            else None
        ),
    }


def atr(candles: list[dict], period: int = 14) -> float | None:
    if len(candles) <= period:
        return None
    trs = []
    for i in range(1, len(candles)):
        h, l, pc = candles[i]["h"], candles[i]["l"], candles[i - 1]["c"]
        trs.append(max(h - l, abs(h - pc), abs(l - pc)))
    a = sum(trs[:period]) / period
    for tr in trs[period:]:
        a = (a * (period - 1) + tr) / period
    return a


def bollinger_width(closes: list[float], period: int = 20) -> float | None:
    if len(closes) < period:
        return None
    w = closes[-period:]
    m = sum(w) / period
    sd = math.sqrt(sum((x - m) ** 2 for x in w) / period)
    return (4 * sd / m * 100) if m else None


def swings(candles: list[dict], left: int = 3, right: int = 3, keep: int = 4) -> dict:
    """Points hauts/bas locaux confirmés (pivots), les plus récents d'abord."""
    highs, lows = [], []
    for i in range(left, len(candles) - right):
        h = candles[i]["h"]
        l = candles[i]["l"]
        if all(h >= candles[j]["h"] for j in range(i - left, i + right + 1)) and (not highs or highs[-1]["prix"] != h):
            highs.append({"t": candles[i]["t"], "prix": h})
        if all(l <= candles[j]["l"] for j in range(i - left, i + right + 1)) and (not lows or lows[-1]["prix"] != l):
            lows.append({"t": candles[i]["t"], "prix": l})
    return {"hauts": highs[-keep:][::-1], "bas": lows[-keep:][::-1]}


def summarize(candles: list[dict]) -> dict:
    """Résumé d'une unité de temps : tendance, momentum, volatilité, volume."""
    if len(candles) < 30:
        return {"disponible": False, "nb_bougies": len(candles)}
    closes = [c["c"] for c in candles]
    last = closes[-1]
    e20, e50, e200 = ema(closes, 20)[-1], ema(closes, 50)[-1], ema(closes, 200)[-1]
    a = atr(candles)
    vols = [c["v"] for c in candles]
    vol_avg = sum(vols[-21:-1]) / 20 if len(vols) > 21 else None
    trend = None
    if e20 and e50:
        if last > e20 > e50:
            trend = "haussière"
        elif last < e20 < e50:
            trend = "baissière"
        else:
            trend = "neutre"
    recent = candles[-20:]
    return {
        "disponible": True,
        "nb_bougies": len(candles),
        "dernier": last,
        "ema20": e20,
        "ema50": e50,
        "ema200": e200,
        "prix_vs_ema200_pct": ((last / e200 - 1) * 100) if e200 else None,
        "tendance": trend,
        "rsi14": rsi(closes),
        "macd": macd(closes),
        "atr14": a,
        "atr_pct": (a / last * 100) if a and last else None,
        "bollinger_largeur_pct": bollinger_width(closes),
        "volume_relatif": (vols[-1] / vol_avg) if vol_avg else None,
        "plus_haut_20": max(c["h"] for c in recent),
        "plus_bas_20": min(c["l"] for c in recent),
        "pivots": swings(candles),
    }


def pct_change(candles: list[dict], bars_back: int) -> float | None:
    if len(candles) <= bars_back:
        return None
    old = candles[-1 - bars_back]["c"]
    return (candles[-1]["c"] / old - 1) * 100 if old else None


def aggregate(candles: list[dict], factor: int) -> list[dict]:
    """Regroupe des bougies (ex. 1h -> 4h) alignées sur l'heure UTC."""
    out: list[dict] = []
    span = factor * 3600
    bucket: list[dict] = []
    for c in candles:
        start = c["t"] - (c["t"] % span)
        if bucket and bucket[0]["_s"] != start:
            out.append(_merge(bucket))
            bucket = []
        bucket.append({**c, "_s": start})
    if bucket:
        out.append(_merge(bucket))
    return out


def _merge(b: list[dict]) -> dict:
    return {
        "t": b[0]["_s"],
        "o": b[0]["o"],
        "h": max(x["h"] for x in b),
        "l": min(x["l"] for x in b),
        "c": b[-1]["c"],
        "v": sum(x["v"] for x in b),
    }
