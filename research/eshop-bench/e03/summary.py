"""Make results readable in GitHub Actions without trusting a supplied verdict."""
import json
from pathlib import Path
import sys


def seconds(ms):
    return "—" if ms is None else f"{ms/1000:.3f}"


def show(report):
    print("### E03 · Performances observées")
    print("Les temps sont exprimés en secondes. Le calcul du premier cycle est en microsecondes.")
    print()
    print("|Essai|Politique|Décision à|Calcul (µs)|Coût des lectures|Demandes|Renforts|"
          "Lot initial payé à|Témoin le plus lent|Témoins hors délai|Stabilité acquise à|")
    print("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for mode in ("S3", "S3-hold", "S4"):
        for p in ("D1", "C", "Ce"):
            m = report["trials"][mode][p]
            print(f"|{mode}|{p}|{seconds(m['decision_ms'])}|{m['compute_ns']/1000:.1f}|"
                  f"{m['read_cost']}|{m['requests']}|{m['scale_outs']}|"
                  f"{seconds(m['last_initial_paid_ms'])}|{seconds(m['max_witness_ms'])}|"
                  f"{m['late_witnesses']}/6|{seconds(m['stable_ms'])}|")
    print()
    print("Un tiret indique une reprise non démontrée. S3-hold retient la demande après décision. "
          "Une exécution par condition, mesures SQL et AMQP. H3 reste à tester.")


if __name__ == "__main__":
    show(json.loads(Path(sys.argv[1]).read_text()))
