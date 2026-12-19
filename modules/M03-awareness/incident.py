"""Offline investigation only. Input is a normalized, trusted lab export."""
import argparse
import json
import math
import re
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).parent


def read(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))


GRAPH = read("application.graph.json")
POLICY = read("slo.policy.json")
START = {"catalog": ["catalog-api"], "identity": ["identity-api"],
         "basket": ["basket-api"], "order": ["ordering-api", "order-processor"],
         "payment": ["payment-processor", "ordering-api", "order-processor"]}
CHECKS = {
    "catalog": "Comparer la fiche affichée, le prix attendu et la lecture du catalogue.",
    "identity": "Vérifier la redirection et le retour effectif de la session.",
    "basket": "Comparer la quantité affichée et la lecture du panier après ajout.",
    "order": "Vérifier la confirmation puis la visibilité de la commande dans l’historique.",
    "payment": "Comparer confirmation, délai de grâce, consommation des événements et première lecture de Paid. Ne jamais rejouer le paiement."
}


def utc(s):
    if not isinstance(s, str) or not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d(:\d\d)?Z", s):
        raise ValueError("UTC required")
    return datetime.fromisoformat(s[:-1] + "+00:00")


def replay():
    evidence = read("burn.observed.json")
    event = evidence["alertExercise"]
    day = evidence["date"] + "T"
    return dict(environment=evidence["environment"], mode="SIMULATION",
                trial="m0312-fast-offset", journey=event["journey"],
                objective=event["objective"], rule=event["rule"],
                fired=day + event["fired"], resolved=day + event["resolved"], samples=[])


def build(data):
    if set(data) != set(replay()) or not isinstance(data["samples"], list):
        raise ValueError("unexpected input")
    context = ("environment", "mode", "trial")
    if (data["environment"] != GRAPH["environment_id"] or data["mode"] not in ("LIVE", "SIMULATION")
            or not re.fullmatch("[a-z0-9-]{1,48}", data["trial"])):
        raise ValueError("scope")
    journey = data["journey"]
    rules = {"aarm-m03-burn-fast-lab01": (1, 5, 60, 13.44),
             "aarm-m03-burn-slow-lab01": (2, 30, 360, 5.60)}
    if (journey not in START or data["objective"] not in ("completion", "timely")
            or data["rule"] not in rules):
        raise ValueError("unknown dimension")
    severity, short, long, threshold = rules[data["rule"]]
    fired = utc(data["fired"])
    if data["resolved"] is not None and utc(data["resolved"]) < fired:
        raise ValueError("invalid timeline")
    seeds = START[journey]
    links = sorted([e["source"], e["target"]] for e in GRAPH["edges"] if e["source"] in seeds)
    scope = set(seeds) | {b for a, b in links}
    latest, excluded, seen = {}, 0, set()
    for row in data["samples"]:
        if set(row) != {*context, "component", "at", "memoryPct"}:
            raise ValueError("unexpected sample")
        if any(row[k] != data[k] for k in context) or row["component"] not in scope:
            excluded += 1
            continue
        stamp = utc(row["at"])
        if not fired - timedelta(minutes=5) <= stamp <= fired:
            excluded += 1
            continue
        key = row["component"]
        if (key, stamp) in seen:
            raise ValueError("duplicate minute sample")
        seen.add((key, stamp))
        value = row["memoryPct"]
        if type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value <= 100:
            raise ValueError("invalid memory")
        if key not in latest or stamp > latest[key][0]:
            latest[key] = (stamp, value)
    candidates = []
    for key in sorted(scope):
        t, v = latest.get(key, (None, None))
        state = ("Unknown" if v is None else "Unhealthy" if v >= 90 else
                 "Degraded" if v >= 80 else "Healthy")
        candidates.append(dict(component=key, memoryPct=v, at=t.isoformat() if t else None,
                               state=state, role="entry" if key in seeds else "dependency"))
    suspects = [c["component"] for c in candidates if c["state"] in ("Unhealthy", "Degraded")]
    target = POLICY["journeys"][journey]
    return dict(schema="aarm.incident.v1", alert={k: data[k] for k in sorted(data) if k != "samples"},
                severity=severity, windowsMinutes=[short, long], threshold=threshold,
                policy=POLICY["version"], target=target,
                objectiveBps=POLICY["profiles"][target["priority"]][data["objective"]+"Bps"],
                topology=GRAPH["classification"], revision=GRAPH["revision"], links=links,
                components=candidates, excluded=excluded, coincidentPressure=suspects,
                coverage=[len(latest), len(scope)], rootCause=None, customerImpact=None,
                nextChecks=[CHECKS[journey], "Vérifier les traces horodatées et les erreurs avant toute attribution.",
                            "Contrôler la fraîcheur des deux fenêtres et du signal après résolution."],
                decision="human_review", allowedActions=[])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("export", nargs="?", type=Path)
    args = parser.parse_args()
    print(json.dumps(build(read(args.export.resolve()) if args.export else replay()),
                     ensure_ascii=False, indent=2))
