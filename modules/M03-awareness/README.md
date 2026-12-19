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

## M03.2 — Potential impact and two views

Run from the repository root. Use the same test command as above. The default check verifies four generated JSON files. Use --write only after reviewing source changes.

    python3 modules/M03-awareness/graph.py --impact postgres

The [graph](application.graph.json) retains 13 declared components and 25 consumer-to-dependency links. Reverse breadth-first traversal returns one shortest path per upstream consumer. The [PostgreSQL scenario](impact.postgres.json) identifies five direct and four indirect consumers. An identity URL alone does not demonstrate a failed request.

- [Azure Monitor Bicep entry point](azure.eshop.bicep) with [lab parameters](azure.eshop.lab01.bicepparam) targets an existing isolated health model. Supply modelName and rootEntityName only after regional, permission, cost and collision checks. Review incremental what-if for 10 additional entities and 27 additional relationships over the catalog baseline. See the [full eShop runbook](health.fr.md) for all 13 components and 25 dependencies. The catalog journey suppresses propagation to the root. No live signals or alerts. Remove only created links, then entities, after authorization.
- [Grafana dashboard](grafana.dashboard.json) uses the TestData source. Import as a new dashboard, select TestData, check 13 nodes and 25 edges in the first panel and 10 nodes and 9 edges in the second. Static CSV data cannot indicate health. Delete only the imported copy after review.

CI compiles Bicep and checks parity with the generated ARM reference without deploying. Run what-if before an incremental deployment. The original ARM deployment was verified on 2026-12-19. Grafana API tests passed on a disposable instance. Live health remains unknown. [French instructions and references](views.fr.md).

## M03.2d — Azure Monitor Health Models and Grafana

[Four screenshots and a worked example in French](comparison.catalog.fr.md). Use Azure Designer to inspect health propagation along the catalog path. The catalog's Suppressed setting isolates the root. Use Grafana to identify five direct and four indirect PostgreSQL consumers. CI now renders both panels on a temporary instance and checks label bounds. The CSVs describe dependencies. No outage or live service health was measured.

## M03.2e — Full eShop verification

[Updated comparison](comparison.fr.md) · [Deployment evidence](deployment.eshop.json). All 37 additions succeeded. The 13 components and 25 dependencies match Grafana exactly. Azure also includes a root, a catalog journey and six structural links. The portal validated the incremental ARM subset without a separate ARM what-if. Service health remains unmeasured.

## M03.3 — Live memory pressure

[Runbook and evidence](dynamic.fr.md) · [Portal dashboard](grafana.memory.v2.json) · [Portable dashboard](grafana.memory.json). All 13 Azure Container Apps have a memory metric signal. Do not redeploy the topology-only template over instrumented entities. Memory health alone does not establish journey availability.

## M03.13 — Offline incident investigation

[French runbook](incident.fr.md) · [Payment evidence packet](incident.payment.json) · [Offline correlation](incident.py). Run python3 incident.py from this directory. No agent connection or remediation.

## M03.14 — Supervised Azure SRE Agent investigation

[French pilot evidence and limitations](sre.observed.fr.md) · [Review prompt](sre.review.fr.txt) · [Pilot Bicep](health.sre.bicep). Review / Low, lab-only scope. A manual investigation retrieved the alert rule definition and 30 one-minute memory averages. Log Analytics access was denied and respected. No customer impact or root cause established; no remediation.

## M03.15 — Governed recommendation

[French workshop and proposed response plan](decision.fr.md) · [Offline decision contract](decision.py) · [Payment example](decision.payment.json). Human disposition is evidence only, not an authenticated approval or execution grant.
