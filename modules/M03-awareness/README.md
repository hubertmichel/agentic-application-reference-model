# M03.0 and M03.1 — Contoso Commerce identity

[Guide français](README.fr.md) · [Architecture](architecture.mmd) · [Journal](journal.md)

## M03.0 — Evidence boundary

Which build is serving traffic? The [M01 source pin](../M01-application/upstream.sha) identifies the intended eShop revision. The [M02 map](../M02-observability/dependency-map.json) describes declared components. The [historical snapshot](../M02-observability/evidence/2026-12-19-baseline.json) supplies region, time window and inventory count. Matching counts do not establish individual runtime identities. No current image digest or live health evidence is available. This prepares A2 awareness without claiming it for the whole application.

## M03.1 — Identity contract

The [manifest](application.manifest.json) uses the curated application key contoso-commerce and environment key lab01. References resolve from modules/. The [JSON Schema](application.schema.json) defines a closed lab profile. The Python check additionally binds the example to source files and rejects duplicate component IDs. No data-plane permissions or runtime enforcement are implied.

From the repository root with Python 3.10+ and its standard library, run:

    python3 modules/M03-awareness/identity.py
    python3 -m unittest discover -s modules/M03-awareness -p 'test_*.py' -v

Accept only if both commands pass, with ten application and three infrastructure components, unknown health, null deployed revision and an empty action list. Tests cover mismatches, missing evidence fields, duplicates and unauthorized additions. The workflow checks both generated files against the offline builder. Independent Draft 2020-12 validation is optional.

Investigate drift before regenerating. Append --write to the first command to overwrite both local JSON files after reviewing source changes. Review the diff and rerun checks. Changing the historical window, region or inventory profile requires explicit code and test review.

No Azure resources, secrets or network calls are required by the scripts. Runner usage depends on the GitHub plan. Test fixtures are automatically removed. M01/M02 cloud cleanup is separate. M03.2 will map edges and M03.3 will address freshness and health.
