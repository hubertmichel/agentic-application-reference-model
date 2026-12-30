# AARM — Autonomic Application Reference Model

**Planete IT — Michel Hubert**

*Design for Autonomy. Govern by Humans. Improve Continuously.*

A vendor-neutral reference model for autonomic applications, with a Microsoft accelerator under development. Agents propose; independent controls authorize; executors act; evidence verifies outcomes.

## Research

- [E01 · eShop delayed-approval experiment](research/eshop-bench/README.md) · [Banc expérimental et résultats en français](research/eshop-bench/README.fr.md)
- [E02 · Distributed payment integration](research/eshop-bench/distributed/README.md)
- [E03 · Cost and benefit of an extra observation](research/eshop-bench/e03/README.md)
- [E04 · Probe ordering and decision cost](research/eshop-bench/e04/README.md)
- [E05 · Decisions under unreliable queue telemetry](research/eshop-bench/e05/README.md)

### Reproduce E01 locally

Should a controller ask for approval again if the service revision changes while a request is pending? E01 simulates this decision using a virtual clock. It does not measure production latency or execute cloud actions.

Start at the root of a full checkout with Python 3.10+ and a POSIX shell. Record the commit and use a clean working tree so that the inputs and expected report match.

```sh
git rev-parse HEAD
git status --short
cd research/eshop-bench
python3 -m unittest -v &&
work=$(mktemp -d) &&
python3 experiment.py --out "$work/traces" > "$work/report.json" &&
diff -u e01.json "$work/report.json" &&
wc -l "$work/traces/"*.jsonl
```

A successful run produces no diff. The reference traces contain 3,572 event lines and 672 order lines (16 batches of 42). The report includes both trace digests. If the comparison fails, keep the temporary directory and compare the inputs with the recorded commit before interpreting the results.

### Cite AARM

[Hubert, M.](https://orcid.org/0009-0009-5529-9250) (2026). *AARM — Autonomic Application Reference Model* (v1.0) [Computer software]. Zenodo. [10.5281/zenodo.25807193](https://doi.org/10.5281/zenodo.25807193)

For reproducibility, cite the version you used and report the full commit hash and experiment ID. The [v1.0 source snapshot](https://github.com/hubertmichel/agentic-application-reference-model/tree/429a06169be62a6725833fa5cc4183928fa9194e) corresponds to the citation above.

To refer to AARM across all versions, use the [project DOI](https://doi.org/10.5281/zenodo.25807192).

GitHub reads [CITATION.cff](CITATION.cff). Zenodo uses [.zenodo.json](.zenodo.json) in preference to the CFF file.

## Licensing

- **Code** — [Apache License 2.0](LICENSE) (`Apache-2.0`) covers original AARM source code, scripts, tests, infrastructure templates and code examples, including those embedded in documents.
- **Scientific documentation** — [Creative Commons Attribution 4.0 International](LICENSES/CC-BY-4.0.txt) (`CC-BY-4.0`) covers original AARM research protocols, experiment guides, scientific explanations, figures and tables, including the scientific text in this README.

When adapting the documentation, credit Michel Hubert and any other named creators, link to the [source](https://github.com/hubertmichel/agentic-application-reference-model) and [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), retain applicable notices and indicate changes.

Third-party material retains its own terms. In particular, upstream eShop remains under MIT. The license fields in the citation and Zenodo metadata describe the software.

## Start here

- [English foundation](docs/en/foundation.md)
- [Fondements français](docs/fr/foundation.md)
- [Roadmap](ROADMAP.md)
- [AACS draft](specification/aacs/README.md)
- [M00 training kit v0.2 final](modules/M00-foundation/kit/v0.2-final/README.md)
- [M01 application deployment](modules/M01-application/README.md) · [Guide français](modules/M01-application/README.fr.md)

- [M02 observability baseline](modules/M02-observability/README.md) · [Guide français](modules/M02-observability/README.fr.md)

- [M03 awareness and application identity](modules/M03-awareness/README.md) · [Guide français](modules/M03-awareness/README.fr.md)


- [M04 diagnosis](modules/M04-diagnosis/README.md) · [Guide français](modules/M04-diagnosis/README.fr.md)

## Status

M00 training kit completed. M01 local and cloud business journeys passed ([cloud evidence](https://github.com/hubertmichel/agentic-application-reference-model/actions/runs/50492008292)); dashboard activation, cleanup and final costs remain open. M02 platform baseline recorded. Traces and catalog SLIs remain unmeasured. M03 covers declared application identity, lab business metrics, supervised investigation and offline decision proposals. M04.0–M04.1 adds an offline diagnostic evidence contract and hypothesis assessment. Neither module authenticates approval or authorizes execution; no runtime enforcement is provided yet.
