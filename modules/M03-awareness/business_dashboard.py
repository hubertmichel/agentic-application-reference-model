"""Generate both dashboard formats using the exact Health Models query."""
import json
from pathlib import Path


def generate(v2):
    suffix = ".v2.json" if v2 else ".json"
    doc = json.loads(Path(__file__).with_name("grafana.memory" + suffix).read_text())
    kql = Path(__file__).with_name("business.kql").read_text()
    title = "AARM · Catalogue · Expérience client"
    panels = [
        ("Santé du catalogue", "Score", "none"),
        ("Produit et prix conformes", "100.0 * Succeeded / Started", "percent"),
        ("Conformes en 2 s", "100.0 * Fast / Started", "percent"),
        ("Documents HTTP 200 sur 5", "Http200", "short"),
        ("Durée maximale du contrôle", "SlowestMs", "suffix:ms"),
        ("Âge du lot", "datetime_diff('second', now(), TimeGenerated)", "suffix:s")]
    if v2:
        s = doc["spec"]
        s["title"] = title
        s["timeSettings"].update({"from": "now-15m", "to": "now"})
        s["tags"] = ["AARM", "M03.6"]
        s["elements"] = dict(list(s["elements"].items())[:6])
        items = s["layout"]["spec"]["items"][:6]
        s["layout"]["spec"]["items"] = items
    else:
        doc.update(title=title, time={"from": "now-15m", "to": "now"})
        doc["panels"] = doc["panels"][:6]
        doc["__inputs"].append(dict(name="WORKSPACE_ID", type="constant", label="Workspace ARM ID", value=""))
    for i, (name, value, unit) in enumerate(panels):
        query = dict(queryType="Azure Log Analytics", subscription="${SUBSCRIPTION}",
                     azureLogAnalytics=dict(resources=["${WORKSPACE_ID}"], resultFormat="table",
                                            query=kql + "| project Value = " + value))
        x, y = i % 3 * 8, i // 3 * 6
        if v2:
            p = s["elements"][f"panel-{i+1}"]["spec"]
            p["data"]["spec"]["queries"][0]["spec"]["query"]["spec"] = query
            items[i]["spec"].update(x=x, y=y, width=8, height=6)
            cfg = p["vizConfig"]["spec"]
        else:
            p = doc["panels"][i]
            p["targets"] = [dict(refId="A", datasource=p["datasource"], **query)]
            p.update(timeFrom="15m", gridPos=dict(x=x, y=y, w=8, h=6))
            cfg = p
        p.update(title=name, description="Dernier lot de cinq visites. Sans lot valide depuis 15 min, état inconnu.")
        cfg["options"]["graphMode"] = "none"
        f = cfg["fieldConfig"]["defaults"]
        f.clear()
        f.update(unit=unit, decimals=0, noValue="Inconnu", color=dict(mode="fixed", fixedColor="blue"))
        if i == 0:
            f["mappings"] = [dict(type="value", options={
                str(k): dict(text=t, color=c, index=k) for k, (t, c) in enumerate(
                    [("Sain", "green"), ("Dégradé", "orange"), ("Indisponible", "red")])})]
    return doc


if __name__ == "__main__":
    for version in (False, True):
        path = Path("grafana.business" + (".v2" if version else "") + ".json")
        path.write_text(json.dumps(generate(version), ensure_ascii=False, indent=2) + "\n")
