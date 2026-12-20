"""Show the paired results in the job summary without pooling the orders."""
import json
from pathlib import Path
import sys


def show(data):
    print("### E04 · Fraîcheur des observations")
    print("Coûts en unités E01. L’ordre de lecture concerne le premier cycle. Le total inclut q₅.")
    for mode in ("S3", "S4"):
        print(f"\n#### {mode}\n")
        print("|État|Politique|Lectures|Coût initial|Coût total|Décision à (s)|Demandes|"
              "Dernier paiement initial (s)|Témoin max. (s)|Reprise|")
        print("|---|---|---|---:|---:|---:|---:|---:|---:|---|")
        for age in ("Fresh", "Q1", "Q2", "Both"):
            for p in ("D1", "C", "Ce"):
                r = data["trials"][mode][age][p]
                reads = " → ".join(r["reads"]) or "—"
                print(f"|{age}|{p}|{reads}|{r['first_cost']}|{r['read_cost']}|{r['decision_ms']/1000:.3f}|"
                      f"{r['requests']}|{r['last_initial_paid_ms']/1000:.3f}|{r['max_witness_ms']/1000:.3f}|"
                      f"{'Oui' if r['recovered'] else 'Non'}|")
    print("\nUne observation par cellule. Les paiements et les accords sont simulés. H3 reste à tester.")


if __name__ == "__main__":
    show(json.loads(Path(sys.argv[1]).read_text()))
