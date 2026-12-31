"""Veille rapide des alarmes de prix (toutes les ~5 min via GitHub Actions).

Sans dépendance externe (bibliothèque standard uniquement) pour démarrer en
quelques secondes. Ne fait qu'une chose : vérifier les niveaux de
config/alerts.json avec les bougies 1 min de Kraken depuis le dernier contrôle,
et notifier via ntfy. L'état est partagé avec le collecteur complet
(data/alerts_state.json) pour ne jamais notifier deux fois la même alarme.
"""
from __future__ import annotations

import json
import os
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NOW = time.time()
UA = {"User-Agent": "crypto-challenge veille (github.com/Punch94)"}
KRAKEN = "https://api.kraken.com/0/public"


def iso(ts: float) -> str:
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load(p: Path, default):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return default


def get_json(url: str, params: dict | None = None):
    if params:
        url += "?" + urllib.parse.urlencode(params)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=15) as r:
                return json.loads(r.read())
        except Exception:
            if attempt == 2:
                raise
            time.sleep(2)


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


def notify(title: str, message: str, priority: int, tags: list[str]) -> None:
    topic = os.environ.get("NTFY_TOPIC")
    if not topic:
        print(f"[pas de canal NTFY_TOPIC] {title} | {message}")
        return
    body = json.dumps({"topic": topic, "title": title, "message": message, "priority": priority, "tags": tags}).encode()
    req = urllib.request.Request("https://ntfy.sh", data=body, headers={**UA, "Content-Type": "application/json"})
    urllib.request.urlopen(req, timeout=15).read()
    print(f"[notif envoyée] {title}")


def main() -> None:
    alerts = [a for a in load(ROOT / "config/alerts.json", {}).get("alertes", []) if a.get("active", True)]
    state = load(ROOT / "data/alerts_state.json", {})
    for k in ("declenchees", "proximite", "mouvements", "news_notifiees"):
        state.setdefault(k, {})
    alive = []
    for a in alerts:
        exp = a.get("expire_utc")
        if exp and datetime.fromisoformat(exp.replace("Z", "+00:00")).timestamp() < NOW:
            continue
        aid = a.get("id") or f"{a['symbole']}-{a['condition']}-{a['niveau']}"
        if aid not in state["declenchees"]:
            alive.append({**a, "id": aid})
    if not alive:
        print("Aucune alarme active.")
        return

    pairs = load(ROOT / "data/paires_kraken.json", {})
    actions = {u["symbole"] for u in load(ROOT / "config/universe.json", {}).get("cryptos", []) if u.get("type") == "action"}
    prox = load(ROOT / "config/ntfy.json", {}).get("proximite_pct", 1.0)
    since = state.get("veille_dernier_controle") or state.get("dernier_controle") or NOW - 900
    # GitHub lance souvent la veille toutes les 3 à 6 h : on relit jusqu'à 12 h de bougies 1 min
    # (720 bougies, le maximum renvoyé par Kraken) pour ne manquer aucun niveau touché entre deux passages.
    since = max(since, NOW - 43200) - 60
    changed = False
    cache: dict[str, list] = {}

    for a in alive:
        sym = a["symbole"]
        if sym not in cache:
            pair = pairs.get(sym)
            if not pair:
                print(f"{sym} : paire Kraken inconnue, vérifiée par le collecteur complet seulement.")
                continue
            try:
                res = get_json(f"{KRAKEN}/OHLC", {"pair": pair, "interval": 1, "since": int(since),
                                                    **({"asset_class": "tokenized_asset"} if sym in actions else {})})
                rows = next(v for k, v in res["result"].items() if k != "last")
                if not rows:
                    continue
                cache[sym] = rows
            except Exception as exc:
                print(f"{sym} : erreur Kraken {exc}")
                continue
            time.sleep(1)
        if sym not in cache:
            continue
        # Ne relire que les bougies postérieures à la création de l'alarme (moins 1 min) :
        # sinon une alarme réarmée se redéclenche sur un mouvement déjà passé.
        rows = cache[sym]
        last = float(rows[-1][4])
        recent = [r for r in rows if float(r[0]) >= a.get("cree_ts", 0) - 60] or rows[-1:]
        lo = min(float(r[3]) for r in recent)
        hi = max(float(r[2]) for r in recent)
        lvl = float(a["niveau"])
        hit = lo <= lvl if a["condition"] == "sous" else hi >= lvl
        kind = a.get("type", "info")
        label = {"stop": "STOP", "objectif": "OBJECTIF", "entree": "ENTRÉE", "info": "NIVEAU"}.get(kind, "NIVEAU")
        if hit:
            t, msg = alert_text(a, sym, lvl, last)
            notify(t, msg, 5 if kind == "stop" else 4, [])
            state["declenchees"][a["id"]] = iso(NOW)
            changed = True
            print(f"ALARME {a['id']} déclenchée ({last})")
            continue
        dist = abs(last / lvl - 1) * 100
        if dist <= prox and a["id"] not in state["proximite"]:
            notify(f"⚠️ {sym} approche ton {label.lower()} ({lvl:g} $)",
                   f"Prix {last:g} $, à {dist:.1f} % du niveau. {a.get('message', '')}".strip(), 3, ["eyes"])
            state["proximite"][a["id"]] = iso(NOW)
            changed = True

    state["veille_dernier_controle"] = NOW
    (ROOT / "data/alerts_state.json").write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Veille OK — {len(alive)} alarme(s) vérifiée(s), {'changement' if changed else 'rien de nouveau'}.")
    # Signale au workflow s'il faut enregistrer l'état (seulement en cas de notification)
    gh_out = os.environ.get("GITHUB_OUTPUT")
    if gh_out:
        with open(gh_out, "a") as f:
            f.write(f"changed={'true' if changed else 'false'}\n")


if __name__ == "__main__":
    main()
