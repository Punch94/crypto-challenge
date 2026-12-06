"""Collecte et tri des actualités : flux RSS spécialisés, Google News, sources officielles.

Chaque article est normalisé, dédoublonné (même info reprise par plusieurs médias
= une seule entrée avec un compteur de couverture), étiqueté par crypto et par
catégorie, puis noté selon son impact probable.
"""
from __future__ import annotations

import calendar
import hashlib
import html
import re
import time
from typing import Any

import feedparser

UA = "Mozilla/5.0 (crypto-challenge collector; contact: github.com/Punch94)"

ASSET_PATTERNS = {
    "BTC": r"\b(bitcoin|btc)\b",
    "ETH": r"\b(ethereum|ether|eth)\b",
    "SOL": r"\b(solana|sol)\b",
    "XRP": r"\b(xrp|ripple)\b",
    "BNB": r"\b(bnb|binance coin|bnb chain)\b",
    "LINK": r"\b(chainlink|link token)\b",
    "AVAX": r"\b(avalanche|avax)\b",
    "ADA": r"\b(cardano|ada)\b",
    "DOT": r"\b(polkadot|dot)\b",
    "BCH": r"\b(bitcoin cash|bch)\b",
    "AAVE": r"\b(aave)\b",
    "LTC": r"\b(litecoin|ltc)\b",
    "INJ": r"\b(injective)\b",
    "ARB": r"\b(arbitrum)\b",
    "OP": r"\b(optimism)\b",
    "TAO": r"\b(bittensor|tao)\b",
    "HBAR": r"\b(hedera|hbar)\b",
    "XLM": r"\b(stellar|xlm)\b",
    "APT": r"\b(aptos)\b",
    "SUI": r"\b(sui)\b",
    "LDO": r"\b(lido)\b",
}

# Poids = impact potentiel sur les prix à court terme.
CATEGORIES = {
    "securite": (5, r"\b(hack(ed)?|exploit(ed)?|drain(ed)?|breach|stolen|attack(er)?|vulnerab\w*|quantum)\b"),
    "faillite": (5, r"\b(insolven\w*|bankrupt\w*|withdrawals? (halted|paused|suspended)|depeg\w*|de-peg\w*)\b"),
    "regulation": (4, r"\b(sec|cftc|lawsuit|sued|charges?|ban(ned|s)?|regulat\w*|mica|congress|senate|bill|executive order|treasury)\b"),
    "macro": (4, r"\b(fed|fomc|powell|rate (hike|cut)|interest rates?|inflation|cpi|pce|jobs report|payrolls|unemployment|tariffs?|recession|yields?|dollar|dxy)\b"),
    "etf": (3, r"\b(etfs?|inflows?|outflows?|blackrock|fidelity|grayscale|ibit)\b"),
    "flux_marche": (3, r"\b(liquidat\w*|short squeeze|crash\w*|plunge\w*|surge\w*|soar\w*|rall(y|ies)|sell-?off|capitulat\w*|all-time high|ath)\b"),
    "tresorerie": (2, r"\b(strategy|microstrategy|saylor|treasury compan\w*|reserve|whale\w*|miners?)\b"),
    "listing": (2, r"\b(list(s|ing|ed)|delist\w*|upgrade|hard fork|mainnet|unlock\w*)\b"),
    "stablecoin": (3, r"\b(tether|usdt|usdc|stablecoins?)\b"),
}

BREAKING_CATEGORIES = {"securite", "faillite", "regulation", "macro"}


def _clean(text: str, limit: int = 320) -> str:
    text = html.unescape(re.sub(r"<[^>]+>", " ", text or ""))
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit] + ("…" if len(text) > limit else "")


def _tokens(title: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", title.lower())
    stop = {"the", "a", "an", "to", "of", "in", "on", "for", "and", "as", "is", "at", "by", "with", "after", "its", "from"}
    return {w for w in words if w not in stop and len(w) > 2}


def _published(entry: Any) -> float | None:
    for key in ("published_parsed", "updated_parsed"):
        st = entry.get(key)
        if st:
            return float(calendar.timegm(st))
    return None


def fetch_feeds(sources: list[dict], http_get, errors: list[str]) -> list[dict]:
    items: list[dict] = []
    for src in sources:
        try:
            raw = http_get(src["url"], headers={"User-Agent": UA}, timeout=20)
            feed = feedparser.parse(raw)
            for e in feed.entries[: src.get("max", 40)]:
                title = _clean(e.get("title", ""), 220)
                if not title:
                    continue
                source = src["nom"]
                if src.get("agregateur") and " - " in title:
                    title, source = title.rsplit(" - ", 1)
                items.append({
                    "titre": title,
                    "resume": _clean(e.get("summary", "") or e.get("description", "")),
                    "lien": e.get("link", ""),
                    "source": source,
                    "flux": src["nom"],
                    "type_source": src.get("type", "media"),
                    "publie": _published(e),
                })
        except Exception as exc:  # une source en panne ne bloque pas les autres
            errors.append(f"news {src['nom']}: {type(exc).__name__}: {str(exc)[:120]}")
    return items


def score_and_dedupe(items: list[dict], now: float, window_h: int = 72) -> list[dict]:
    cutoff = now - window_h * 3600
    fresh = [i for i in items if i["publie"] is None or i["publie"] >= cutoff]
    fresh.sort(key=lambda i: i["publie"] or 0, reverse=True)

    clusters: list[dict] = []
    for it in fresh:
        toks = _tokens(it["titre"])
        match = None
        for cl in clusters:
            inter = len(toks & cl["_tok"])
            union = len(toks | cl["_tok"]) or 1
            close_in_time = (
                it["publie"] is None or cl["publie"] is None or abs(cl["publie"] - it["publie"]) < 36 * 3600
            )
            if close_in_time and inter / union >= 0.5:
                match = cl
                break
        if match:
            if it["source"] not in match["sources"]:
                match["sources"].append(it["source"])
            if not match["resume"] and it["resume"]:
                match["resume"] = it["resume"]
            if it["type_source"] == "officiel":
                match["type_source"] = "officiel"
            continue
        clusters.append({**it, "sources": [it["source"]], "_tok": toks})

    out = []
    for cl in clusters:
        text = f"{cl['titre']} {cl['resume']}".lower()
        assets = [a for a, p in ASSET_PATTERNS.items() if re.search(p, text)]
        cats = [c for c, (_, p) in CATEGORIES.items() if re.search(p, text)]
        weight = max([CATEGORIES[c][0] for c in cats], default=1)
        coverage = len(cl["sources"])
        age_h = (now - cl["publie"]) / 3600 if cl["publie"] else 24
        recency = 2.0 if age_h < 2 else 1.5 if age_h < 6 else 1.0 if age_h < 24 else 0.6
        official = 1.5 if cl["type_source"] == "officiel" else 1.0
        score = round(weight * (1 + 0.5 * (coverage - 1)) * recency * official, 2)
        cl.pop("_tok", None)
        cl.update({
            "id": hashlib.sha1(cl["titre"].lower().encode()).hexdigest()[:12],
            "cryptos": assets,
            "categories": cats,
            "couverture": coverage,
            "age_heures": round(age_h, 1),
            "score": score,
            "publie_iso": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(cl["publie"])) if cl["publie"] else None,
        })
        out.append(cl)
    out.sort(key=lambda i: i["score"], reverse=True)
    return out


def breaking(items: list[dict], max_age_h: float = 1.0, min_score: float = 10.0) -> list[dict]:
    """Infos récentes et à fort impact qui justifient une notification immédiate."""
    return [
        i for i in items
        if i["age_heures"] <= max_age_h
        and i["score"] >= min_score
        and set(i["categories"]) & BREAKING_CATEGORIES
    ]
