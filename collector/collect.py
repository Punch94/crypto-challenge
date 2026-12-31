"""Collecteur du challenge crypto.

Lancé toutes les 30 minutes par GitHub Actions. Récupère les prix et bougies
(Kraken, Coinbase en secours), calcule les indicateurs, les données de dérivés,
le sentiment, l'agenda macro et les actualités, vérifie les alertes de prix et
envoie les notifications ntfy. Écrit tout dans data/, dont data/brief.md, le
résumé que lit l'IA conseillère.

Chaque source est indépendante : une panne est notée dans "erreurs" sans bloquer
le reste.
"""
from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

sys.path.insert(0, str(Path(__file__).parent))
import indicators as ind  # noqa: E402
import news as nw  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CFG = ROOT / "config"
DATA = ROOT / "data"
BXL = ZoneInfo("Europe/Brussels")
UA = {"User-Agent": nw.UA}
ERRORS: list[str] = []
NOW = time.time()


# ---------------------------------------------------------------- HTTP

def http_get(url: str, params: dict | None = None, headers: dict | None = None, timeout: int = 20, as_json: bool = False):
    last = None
    for attempt in range(3):
        try:
            r = requests.get(url, params=params, headers=headers or UA, timeout=timeout)
            if r.status_code == 429:
                time.sleep(3 + attempt * 3)
                continue
            r.raise_for_status()
            return r.json() if as_json else r.content
        except Exception as exc:
            last = exc
            time.sleep(1 + attempt)
    raise RuntimeError(f"{url[:80]} -> {type(last).__name__}: {str(last)[:100]}")


def load(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def save(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def iso(ts: float | None) -> str | None:
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if ts else None


def bxl(ts: float) -> str:
    return datetime.fromtimestamp(ts, BXL).strftime("%d/%m %H:%M")


# ---------------------------------------------------------------- Kraken

KRAKEN = "https://api.kraken.com/0/public"


TOKENISE = {"asset_class": "tokenized_asset"}  # actions xStocks


def kraken_pairs(actions: bool = False) -> dict[str, str]:
    """base Kraken (XBT, ETH...) -> nom de paire USD utilisable dans l'API."""
    res = http_get(f"{KRAKEN}/AssetPairs", params={"aclass_base": "tokenized_asset"} if actions else None, as_json=True)
    if res.get("error"):
        raise RuntimeError(res["error"])
    out = {}
    for key, p in res["result"].items():
        ws = p.get("wsname", "")
        if ws.endswith("/USD") and ".d" not in key:
            out[ws.split("/")[0]] = key
    return out


def kraken_ohlc(pair: str, interval: int, extra: dict | None = None) -> list[dict]:
    res = http_get(f"{KRAKEN}/OHLC", params={"pair": pair, "interval": interval, **(extra or {})}, as_json=True)
    if res.get("error"):
        raise RuntimeError(res["error"])
    rows = next(v for k, v in res["result"].items() if k != "last")
    candles = [{"t": int(r[0]), "o": float(r[1]), "h": float(r[2]), "l": float(r[3]), "c": float(r[4]), "v": float(r[6])} for r in rows]
    # la dernière bougie est en cours : on la garde (prix courant) mais on le sait
    return candles


def kraken_tickers(pairs: list[str], extra: dict | None = None) -> dict:
    res = http_get(f"{KRAKEN}/Ticker", params={"pair": ",".join(pairs), **(extra or {})}, as_json=True)
    if res.get("error"):
        raise RuntimeError(res["error"])
    return res["result"]


# ---------------------------------------------------------------- Coinbase (secours)

def coinbase_ohlc(symbol: str, granularity: int) -> list[dict]:
    rows = http_get(
        f"https://api.exchange.coinbase.com/products/{symbol}-USD/candles",
        params={"granularity": granularity}, as_json=True,
    )
    candles = [{"t": int(r[0]), "l": float(r[1]), "h": float(r[2]), "o": float(r[3]), "c": float(r[4]), "v": float(r[5])} for r in rows]
    return sorted(candles, key=lambda c: c["t"])


# ---------------------------------------------------------------- Marché

def collect_market(universe: list[dict], alert_symbols: set[str]) -> tuple[dict, dict]:
    assets: dict[str, dict] = {}
    candles_out: dict[str, dict] = {}
    try:
        pairs = kraken_pairs()
    except Exception as exc:
        ERRORS.append(f"kraken AssetPairs: {exc}")
        pairs = {}

    actions = {a["symbole"] for a in universe if a.get("type") == "action"}
    pairs_x: dict[str, str] = {}
    if actions:
        try:
            pairs_x = kraken_pairs(actions=True)
        except Exception as exc:
            ERRORS.append(f"kraken AssetPairs actions: {exc}")
    wanted = {a["symbole"]: (pairs_x if a["symbole"] in actions else pairs).get(a.get("kraken", a["symbole"])) for a in universe}
    if pairs:
        save(DATA / "paires_kraken.json", {k: v for k, v in wanted.items() if v})
    tick = {}
    for groupe, extra in (([p for s, p in wanted.items() if p and s not in actions], None),
                          ([p for s, p in wanted.items() if p and s in actions], TOKENISE)):
        for i in range(0, len(groupe), 10):
            try:
                tick.update(kraken_tickers(groupe[i:i + 10], extra))
            except Exception as exc:
                ERRORS.append(f"kraken Ticker: {exc}")

    for a in universe:
        sym = a["symbole"]
        pair = wanted.get(sym)
        source = "Kraken"
        extra = TOKENISE if sym in actions else None
        if extra and not pair:  # pas de secours Coinbase pour une action (autre actif possible)
            ERRORS.append(f"action {sym}: absente de Kraken")
            assets[sym] = {"disponible": False, "source": source, "type": "action"}
            continue
        tf: dict[str, list[dict]] = {}
        try:
            if pair:
                tf["1h"] = kraken_ohlc(pair, 60, extra)
                time.sleep(1.1)
                tf["4h"] = kraken_ohlc(pair, 240, extra)
                time.sleep(1.1)
                tf["1j"] = kraken_ohlc(pair, 1440, extra)
                time.sleep(1.1)
                if sym in alert_symbols or sym in ("BTC", "ETH"):
                    tf["15m"] = kraken_ohlc(pair, 15, extra)
                    time.sleep(1.1)
            else:
                source = "Coinbase"
                h1 = coinbase_ohlc(sym, 3600)
                tf["1h"] = h1
                tf["4h"] = ind.aggregate(h1, 4)
                tf["1j"] = coinbase_ohlc(sym, 86400)
                if sym in alert_symbols:
                    tf["15m"] = coinbase_ohlc(sym, 900)
                time.sleep(0.5)
        except Exception as exc:
            ERRORS.append(f"bougies {sym} ({source}): {exc}")
            if not tf.get("1h"):
                assets[sym] = {"disponible": False, "source": source}
                continue

        h1 = tf.get("1h", [])
        last = h1[-1]["c"] if h1 else None
        t = tick.get(pair or "", {})
        bid = float(t["b"][0]) if t.get("b") else None
        ask = float(t["a"][0]) if t.get("a") else None
        if t.get("c"):
            last = float(t["c"][0])
        vol24_usd = None
        if t.get("v") and t.get("p"):
            vol24_usd = float(t["v"][1]) * float(t["p"][1])
        elif h1:
            vol24_usd = sum(c["v"] * c["c"] for c in h1[-24:])
        daily = tf.get("1j", [])
        vol30 = [c["v"] * c["c"] for c in daily[-31:-1]]
        assets[sym] = {
            "disponible": True,
            "source": source,
            "type": "action" if sym in actions else "crypto",
            "prix": last,
            "achat_vente": [bid, ask],
            "spread_pct": ((ask - bid) / last * 100) if bid and ask and last else None,
            "var_1h_pct": ind.pct_change(h1, 1),
            "var_4h_pct": ind.pct_change(h1, 4),
            "var_24h_pct": ind.pct_change(h1, 24),
            "var_7j_pct": ind.pct_change(h1, 168),
            "var_30j_pct": ind.pct_change(daily, 30),
            "volume_24h_usd": vol24_usd,
            "volume_24h_vs_moy30j": (vol24_usd / (sum(vol30) / len(vol30))) if vol24_usd and vol30 else None,
            "plus_haut_24h": max((c["h"] for c in h1[-24:]), default=None),
            "plus_bas_24h": min((c["l"] for c in h1[-24:]), default=None),
            "plus_haut_90j": max((c["h"] for c in daily[-90:]), default=None),
            "plus_bas_90j": min((c["l"] for c in daily[-90:]), default=None),
            "h1": ind.summarize(h1),
            "h4": ind.summarize(tf.get("4h", [])),
            "j1": ind.summarize(daily),
        }
        candles_out[sym] = {
            "source": source,
            "maj": iso(NOW),
            "15m": tf.get("15m", [])[-16:],
            "1h": h1[-72:],
            "4h": tf.get("4h", [])[-60:],
            "1j": daily[-120:],
        }
    return assets, candles_out


# ---------------------------------------------------------------- Dérivés

def collect_derivatives(symbols: list[str]) -> dict:
    out = {}
    try:
        res = http_get("https://futures.kraken.com/derivatives/api/v3/tickers", as_json=True)
        by = {t.get("symbol", ""): t for t in res.get("tickers", [])}
        for sym in symbols:
            k = "XBT" if sym == "BTC" else sym
            t = by.get(f"PF_{k}USD")
            if not t:
                continue
            mark = t.get("markPrice") or t.get("last")
            fr = t.get("fundingRate")
            out[sym] = {
                "prix_mark": mark,
                "funding_brut": fr,
                "funding_prevu_brut": t.get("fundingRatePrediction"),
                "funding_pct_heure_est": (fr / mark * 100) if fr is not None and mark else None,
                "open_interest": t.get("openInterest"),
                "volume_24h": t.get("vol24h"),
            }
    except Exception as exc:
        ERRORS.append(f"dérivés Kraken Futures: {exc}")

    hist = load(DATA / "derivs_history.json", {})
    for sym, d in out.items():
        series = hist.get(sym, [])
        series.append({"t": int(NOW), "oi": d["open_interest"], "f": d["funding_pct_heure_est"]})
        series = [p for p in series if p["t"] >= NOW - 8 * 86400][-400:]
        hist[sym] = series
        past = [p for p in series if p["t"] <= NOW - 23.5 * 3600 and p["oi"]]
        if past and d["open_interest"]:
            d["oi_var_24h_pct"] = (d["open_interest"] / past[-1]["oi"] - 1) * 100
    save(DATA / "derivs_history.json", hist)
    return out


# ---------------------------------------------------------------- Sentiment & macro

def collect_sentiment() -> dict:
    out: dict = {}
    try:
        res = http_get("https://api.alternative.me/fng/", params={"limit": 30}, as_json=True)
        data = res.get("data", [])
        if data:
            out["fear_greed"] = {
                "valeur": int(data[0]["value"]),
                "libelle": data[0]["value_classification"],
                "il_y_a_7j": int(data[7]["value"]) if len(data) > 7 else None,
                "il_y_a_30j": int(data[-1]["value"]),
                "serie_7j": [int(d["value"]) for d in data[:7]][::-1],
            }
    except Exception as exc:
        ERRORS.append(f"Fear & Greed: {exc}")
    try:
        g = http_get("https://api.coingecko.com/api/v3/global", as_json=True)["data"]
        out["global"] = {
            "dominance_btc_pct": g["market_cap_percentage"].get("btc"),
            "dominance_eth_pct": g["market_cap_percentage"].get("eth"),
            "capitalisation_totale_usd": g["total_market_cap"].get("usd"),
            "var_capitalisation_24h_pct": g.get("market_cap_change_percentage_24h_usd"),
        }
    except Exception as exc:
        ERRORS.append(f"CoinGecko global: {exc}")
    return out


def collect_calendar() -> list[dict]:
    events = []
    for url in ("https://nfs.faireconomy.media/ff_calendar_thisweek.json",
                "https://nfs.faireconomy.media/ff_calendar_nextweek.json"):
        try:
            for e in http_get(url, as_json=True):
                if e.get("country") not in ("USD", "EUR", "CNY", "JPY"):
                    continue
                if e.get("impact") not in ("High", "Medium"):
                    continue
                if e.get("country") != "USD" and e.get("impact") != "High":
                    continue
                ts = datetime.fromisoformat(e["date"]).timestamp()
                if ts < NOW - 12 * 3600:
                    continue
                events.append({
                    "quand_utc": iso(ts),
                    "quand_bruxelles": bxl(ts),
                    "dans_heures": round((ts - NOW) / 3600, 1),
                    "pays": e.get("country"),
                    "evenement": e.get("title"),
                    "impact": "élevé" if e.get("impact") == "High" else "moyen",
                    "prevision": e.get("forecast") or None,
                    "precedent": e.get("previous") or None,
                })
        except Exception as exc:
            if "nextweek" not in url:  # le fichier de la semaine suivante n'existe pas toujours
                ERRORS.append(f"agenda macro: {exc}")
    uniq = {(e["quand_utc"], e["evenement"]): e for e in events}
    return sorted(uniq.values(), key=lambda e: e["quand_utc"])


# ---------------------------------------------------------------- Notifications

def alert_text(a: dict, sym: str, lvl: float, last: float) -> tuple[str, str]:
    """Titre et message explicites : la crypto et l'action à faire en premier."""
    kind = a.get("type", "info")
    sens = "sous" if a.get("condition") == "sous" else "au-dessus de"
    extra = (" " + a["message"]) if a.get("message") else ""
    if a.get("sens") == "short" and kind in ("stop", "objectif"):
        titre = f"🚨 STOP {sym}" if kind == "stop" else f"🎯 OBJECTIF {sym} atteint"
        return (f"{titre} : clôture ton short",
                f"{sym} est passé {sens} {lvl:g} $ (prix actuel {last:g} $). Clôture ton short {sym} au marché maintenant (s'il n'est pas déjà fermé), puis clique « Fermée » dans le tableau de bord.{extra}")
    if kind == "stop":
        return (f"🚨 STOP {sym} : vends ton {sym}",
                f"{sym} est passé {sens} ton stop de {lvl:g} $ (prix actuel {last:g} $). Vends ton {sym} au marché maintenant, puis clique « Fermée » dans le tableau de bord.{extra}")
    if kind == "objectif":
        return (f"🎯 OBJECTIF {sym} atteint : vends ton {sym}",
                f"{sym} a atteint ton objectif de {lvl:g} $ (prix actuel {last:g} $). Vends ton {sym} au marché pour encaisser le gain, puis clique « Fermée ».{extra}")
    if kind == "entree":
        return (f"🟢 ENTRÉE {sym} : niveau {lvl:g} $ atteint",
                f"{sym} est {sens} {lvl:g} $ (prix actuel {last:g} $), le niveau d'entrée du conseil.{extra or ' Vérifie le conseil dans le tableau de bord avant d’acheter.'}")
    return (f"ℹ️ {sym} : niveau {lvl:g} $ franchi",
            f"{sym} est passé {sens} {lvl:g} $ (prix actuel {last:g} $).{extra}")


def notify(cfg: dict, title: str, message: str, priority: int = 4, tags: list[str] | None = None) -> None:
    topic = os.environ.get("NTFY_TOPIC")  # secret GitHub (dépôt public : le canal n'est jamais écrit dans le code)
    if not topic or os.environ.get("NO_NOTIFY"):
        print(f"[notif simulée] {title} | {message}")
        if not topic:
            ERRORS.append("ntfy: secret NTFY_TOPIC absent, notification non envoyée")
        return
    try:
        requests.post(cfg.get("serveur", "https://ntfy.sh"), json={
            "topic": topic, "title": title, "message": message,
            "priority": priority, "tags": tags or [],
        }, timeout=15).raise_for_status()
        print(f"[notif envoyée] {title}")
    except Exception as exc:
        ERRORS.append(f"ntfy: {exc}")


def check_alerts(cfg: dict, alerts: list[dict], assets: dict, candles: dict, state: dict) -> list[dict]:
    fired_now = []
    last_check = state.get("dernier_controle", NOW - 1800)
    for al in alerts:
        if not al.get("active", True):
            continue
        aid = al.get("id") or f"{al['symbole']}-{al['condition']}-{al['niveau']}"
        exp = al.get("expire_utc")
        if exp and datetime.fromisoformat(exp.replace("Z", "+00:00")).timestamp() < NOW:
            continue
        if aid in state["declenchees"]:
            continue
        sym = al["symbole"]
        a = assets.get(sym, {})
        if not a.get("disponible"):
            continue
        since = max(last_check, al.get("cree_ts", 0)) - 900
        recent = [c for c in candles.get(sym, {}).get("15m", []) if c["t"] >= since] or candles.get(sym, {}).get("1h", [])[-1:]
        lo = min([c["l"] for c in recent] + [a["prix"]])
        hi = max([c["h"] for c in recent] + [a["prix"]])
        lvl = float(al["niveau"])
        hit = lo <= lvl if al["condition"] == "sous" else hi >= lvl
        kind = al.get("type", "info")
        label = {"stop": "STOP", "objectif": "OBJECTIF", "entree": "ENTRÉE", "info": "NIVEAU"}.get(kind, "NIVEAU")
        if hit:
            t, msg = alert_text(al, sym, lvl, a["prix"])
            notify(cfg, t, msg, priority=5 if kind == "stop" else 4, tags=[])
            state["declenchees"][aid] = iso(NOW)
            fired_now.append({**al, "id": aid, "declenchee": iso(NOW), "prix": a["prix"]})
            continue
        dist = abs(a["prix"] / lvl - 1) * 100
        if dist <= cfg.get("proximite_pct", 1.0) and aid not in state["proximite"]:
            notify(cfg, f"⚠️ {sym} approche ton {label.lower()} ({lvl:g} $)",
                   f"Prix {a['prix']:g} $, à {dist:.1f} % du niveau. {al.get('message', '')}".strip(),
                   priority=3, tags=["eyes"])
            state["proximite"][aid] = iso(NOW)
    return fired_now


def check_big_moves(cfg: dict, assets: dict, watch: set[str], state: dict) -> list[str]:
    msgs = []
    hour_bucket = int(NOW // 3600)
    for sym in sorted(watch | {"BTC", "ETH"}):
        a = assets.get(sym, {})
        if not a.get("disponible"):
            continue
        for key, lim, label in (("var_1h_pct", cfg.get("mouvement_brusque_pct_1h", 4), "1h"),
                                ("var_4h_pct", cfg.get("mouvement_brusque_pct_4h", 7), "4h")):
            v = a.get(key)
            if v is not None and abs(v) >= lim:
                k = f"{sym}-{label}-{hour_bucket // (1 if label == '1h' else 4)}"
                if k not in state["mouvements"]:
                    sens = "hausse" if v > 0 else "chute"
                    notify(cfg, f"{sym} : {sens} brutale {v:+.1f} % en {label}", f"Prix {a['prix']:g} $.", priority=4, tags=["zap"])
                    state["mouvements"][k] = iso(NOW)
                    msgs.append(f"{sym} {v:+.1f} % en {label}")
    return msgs


# ---------------------------------------------------------------- Brief

def fmt(v, d=2, pct=False, sign=False):
    if v is None:
        return "—"
    if pct:
        return f"{v:+.{d}f} %" if sign else f"{v:.{d}f} %"
    if abs(v) >= 1000:
        return f"{v:,.0f}".replace(",", " ")
    if abs(v) >= 1:
        return f"{v:.{d}f}"
    return f"{v:.5g}"


def build_brief(snapshot: dict, news_items: list[dict]) -> str:
    s = snapshot
    L = [f"# Brief marché — {bxl(NOW)} (heure de Bruxelles)", ""]
    L.append(f"Généré le {s['genere_le']} UTC. Prix : Kraken (USD), Coinbase en secours. "
             "Le prix de l'app du challenge peut légèrement différer.")
    if s["erreurs"]:
        L.append(f"\n⚠️ Sources en erreur ({len(s['erreurs'])}) : " + " ; ".join(s["erreurs"][:8]))
    se = s.get("sentiment", {})
    L += ["", "## Sentiment"]
    fg = se.get("fear_greed")
    if fg:
        L.append(f"- Fear & Greed : **{fg['valeur']}** ({fg['libelle']}), il y a 7 j : {fg['il_y_a_7j']}, il y a 30 j : {fg['il_y_a_30j']}, série 7 j : {fg['serie_7j']}")
    g = se.get("global")
    if g:
        L.append(f"- Dominance BTC : {fmt(g['dominance_btc_pct'], 1, True)} · ETH : {fmt(g['dominance_eth_pct'], 1, True)} · "
                 f"capitalisation totale 24 h : {fmt(g['var_capitalisation_24h_pct'], 2, True, True)}")

    L += ["", "## Agenda macro (impact élevé/moyen, 14 jours max)"]
    cal = [e for e in s.get("agenda", []) if e["dans_heures"] <= 14 * 24][:15]
    L += [f"- {e['quand_bruxelles']} · {e['pays']} · {e['evenement']} · impact {e['impact']}"
          f"{' · prévision ' + str(e['prevision']) if e['prevision'] else ''}"
          f"{' · précédent ' + str(e['precedent']) if e['precedent'] else ''}"
          f" ({'dans ' + str(e['dans_heures']) + ' h' if e['dans_heures'] >= 0 else 'passé'})" for e in cal] or ["- (indisponible : vérifier par recherche web)"]

    L += ["", "## Cryptos (tri par volume 24 h)", "",
          "| Crypto | Prix $ | 1h | 24h | 7j | 30j | Vol 24h M$ | Vol/moy30j | Tend. 4h | Tend. 1j | RSI 4h | RSI 1j | ATR 4h | Spread |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    rows = sorted(((k, v) for k, v in s["cryptos"].items() if v.get("disponible")),
                  key=lambda kv: kv[1].get("volume_24h_usd") or 0, reverse=True)
    lignes_actions = []
    for sym, a in rows:
        h4, j1 = a.get("h4", {}), a.get("j1", {})
        (lignes_actions if a.get("type") == "action" else L).append(
            f"| {sym} | {fmt(a['prix'], 4)} | {fmt(a['var_1h_pct'], 1, True, True)} | {fmt(a['var_24h_pct'], 1, True, True)} | "
            f"{fmt(a['var_7j_pct'], 1, True, True)} | {fmt(a['var_30j_pct'], 1, True, True)} | "
            f"{fmt((a['volume_24h_usd'] or 0) / 1e6, 1)} | {fmt(a['volume_24h_vs_moy30j'], 2)} | "
            f"{h4.get('tendance') or '—'} | {j1.get('tendance') or '—'} | {fmt(h4.get('rsi14'), 0)} | {fmt(j1.get('rsi14'), 0)} | "
            f"{fmt(h4.get('atr_pct'), 2, True)} | {fmt(a['spread_pct'], 3, True)} |")
    missing = [k for k, v in s["cryptos"].items() if not v.get("disponible")]
    if missing:
        L.append(f"\nIndisponibles : {', '.join(missing)}")

    if lignes_actions:
        L += ["", "## Actions (tokenisées, Kraken xStocks)",
              "Prix proches de l'action réelle, à vérifier dans l'app. Volume = Kraken seulement. Bourse US : 15h30-22h (Bruxelles).", "",
              "| Action | Prix $ | 1h | 24h | 7j | 30j | Vol 24h M$ | Vol/moy30j | Tend. 4h | Tend. 1j | RSI 4h | RSI 1j | ATR 4h | Spread |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"] + lignes_actions

    L += ["", "## Détail des majeures"]
    for sym in ("BTC", "ETH", "SOL", "XRP"):
        a = s["cryptos"].get(sym, {})
        if not a.get("disponible"):
            continue
        L.append(f"\n**{sym}** — {fmt(a['prix'], 2)} $ · 24 h : {fmt(a['plus_bas_24h'], 2)}–{fmt(a['plus_haut_24h'], 2)} · "
                 f"90 j : {fmt(a['plus_bas_90j'], 2)}–{fmt(a['plus_haut_90j'], 2)}")
        for lab, k in (("1h", "h1"), ("4h", "h4"), ("1j", "j1")):
            t = a.get(k, {})
            if not t.get("disponible"):
                continue
            m = t.get("macd") or {}
            piv = t.get("pivots", {})
            L.append(f"- {lab} : tendance {t['tendance']}, EMA20 {fmt(t['ema20'])}, EMA50 {fmt(t['ema50'])}, EMA200 {fmt(t['ema200'])}, "
                     f"RSI {fmt(t['rsi14'], 0)}, MACD hist {fmt(m.get('hist'), 3)}{' (croisement ' + m['cross'] + ')' if m.get('cross') else ''}, "
                     f"ATR {fmt(t['atr14'])} ({fmt(t['atr_pct'], 2, True)}), vol. relatif {fmt(t['volume_relatif'], 2)} · "
                     f"pivots hauts {[round(p['prix'], 2) for p in piv.get('hauts', [])]} · bas {[round(p['prix'], 2) for p in piv.get('bas', [])]}")

    d = s.get("derives", {})
    if d:
        L += ["", "## Dérivés (Kraken Futures, perpétuels)", "", "| Crypto | Funding %/h (est.) | Open interest | OI 24h |", "|---|---|---|---|"]
        for sym, v in d.items():
            L.append(f"| {sym} | {fmt(v.get('funding_pct_heure_est'), 4, True, True)} | {fmt(v.get('open_interest'), 0)} | {fmt(v.get('oi_var_24h_pct'), 1, True, True)} |")
        L.append("Funding positif = les acheteurs à levier paient (excès d'optimisme possible) ; négatif = l'inverse. Variation d'OI calculée à partir de l'historique du collecteur.")

    al = s.get("alertes", {})
    L += ["", "## Alertes"]
    L.append(f"- Actives : {al.get('actives', 0)} · déclenchées à ce passage : {len(al.get('declenchees_maintenant', []))}")
    for f in al.get("declenchees_maintenant", []):
        L.append(f"  - ⚠️ {f['symbole']} {f.get('type')} {f['condition']} {f['niveau']} touché (prix {f['prix']})")
    for m in al.get("mouvements_brusques", []):
        L.append(f"  - ⚡ {m}")
    for b in s.get("news_urgentes", []):
        L.append(f"  - 📰 Info urgente : {b['titre']} ({', '.join(b['sources'][:3])})")

    L += ["", "## Actualités (72 h, triées par impact probable)",
          "Score = poids de la catégorie × couverture (nb de médias) × fraîcheur × source officielle.", ""]
    for n in news_items[:30]:
        cats = ", ".join(n["categories"]) or "général"
        cr = ", ".join(n["cryptos"]) or "—"
        sc = n.get("sentiment_communaute")
        vote = f" · votes CryptoPanic +{sc['haussier']}/-{sc['baissier']}/!{sc['important']}" if sc else ""
        L.append(f"- [{n['score']}] il y a {n['age_heures']} h · {cats} · {cr}{vote} · **{n['titre']}** "
                 f"({', '.join(n['sources'][:4])}{' +' + str(len(n['sources']) - 4) if len(n['sources']) > 4 else ''}) {n['lien']}")
    L.append("\nDétails complets : data/latest.json, data/news.json, data/candles/<CRYPTO>.json")
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- Main

def main() -> None:
    universe = load(CFG / "universe.json", {})["cryptos"]
    ntfy = load(CFG / "ntfy.json", {})
    alerts = load(CFG / "alerts.json", {}).get("alertes", [])
    sources = load(CFG / "news_sources.json", {}).get("sources", [])
    state = load(DATA / "alerts_state.json", {})
    for k in ("declenchees", "proximite", "mouvements", "news_notifiees"):
        state.setdefault(k, {})

    active_syms = {a["symbole"] for a in alerts if a.get("active", True)}
    assets, candles = collect_market(universe, active_syms)
    derivs = collect_derivatives([u["symbole"] for u in universe if u.get("type") != "action"])
    senti = collect_sentiment()
    cal = collect_calendar()

    getter = lambda url, headers, timeout: http_get(url, headers=headers, timeout=timeout)
    raw = nw.fetch_feeds(sources, getter, ERRORS)
    cp_token = os.environ.get("CRYPTOPANIC_TOKEN") or load(CFG / "cles.json", {}).get("cryptopanic")
    if cp_token:
        raw += nw.fetch_cryptopanic(cp_token, getter, ERRORS)
    news_items = nw.score_and_dedupe(raw, NOW)
    urgent = [n for n in nw.breaking(news_items) if n["id"] not in state["news_notifiees"]]
    for n in urgent[:3]:
        notify(ntfy, "Info importante : " + ", ".join(n["categories"]), f"{n['titre']} ({', '.join(n['sources'][:3])})", priority=4, tags=["newspaper"])
        state["news_notifiees"][n["id"]] = iso(NOW)

    fired = check_alerts(ntfy, alerts, assets, candles, state)
    moves = check_big_moves(ntfy, assets, active_syms, state)

    # Ménage de l'état (garder 10 jours)
    for k in ("proximite", "mouvements", "news_notifiees"):
        state[k] = {i: t for i, t in state[k].items() if t and datetime.fromisoformat(t.replace("Z", "+00:00")).timestamp() > NOW - 10 * 86400}
    state["dernier_controle"] = NOW

    snapshot = {
        "genere_le": iso(NOW),
        "genere_le_bruxelles": bxl(NOW),
        "erreurs": ERRORS,
        "sentiment": senti,
        "agenda": cal,
        "cryptos": assets,
        "derives": derivs,
        "alertes": {"actives": len([a for a in alerts if a.get("active", True)]),
                    "declenchees_maintenant": fired, "mouvements_brusques": moves},
        "news_urgentes": urgent[:5],
    }
    save(DATA / "latest.json", snapshot)
    save(DATA / "news.json", {"genere_le": iso(NOW), "articles": news_items[:150]})
    save(DATA / "calendar.json", {"genere_le": iso(NOW), "evenements": cal})
    save(DATA / "alerts_state.json", state)
    for sym, c in candles.items():
        save(DATA / "candles" / f"{sym}.json", c)
    (DATA / "brief.md").write_text(build_brief(snapshot, news_items), encoding="utf-8")
    print(f"OK {iso(NOW)} — {sum(1 for a in assets.values() if a.get('disponible'))}/{len(assets)} cryptos, "
          f"{len(news_items)} actualités, {len(cal)} événements, {len(ERRORS)} erreurs")
    for e in ERRORS:
        print("  ERREUR:", e)


if __name__ == "__main__":
    main()
