"""Screen all indexed approved CRPs against OpenFEMA PA. Leads only, no funding attribution."""
import csv
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import crp_publication as gate

API = "https://www.fema.gov/api/open/v2/PublicAssistanceFundedProjectsDetails"
FIELDS = ("gmProjectId,disasterNumber,pwNumber,applicationTitle,county,countyCode,"
          "damageCategoryCode,federalShareObligated,projectProcessStep,lastObligationDate")
# A project title must mention a specific asset or subject. A keyword alone never proves funding.
THEMES = [
    ("Cancha", r"\bcanchas?\b", r"\bbasketball courts?\b"),
    ("Faro", r"\bfaro\b", r"\blighthouse\b"),
    ("Alcantarilla", r"\b(alcantarillas?|drenajes?|pluviales?)\b", r"\bculverts?\b"),
    ("Muelle", r"\bmuelle\b", r"\b(pier|muelle)\b"),
    ("Puente", r"\bpuentes?\b", r"\b(bridge|puente)\b"),
    ("Drenaje", r"\b(inundaciones|drenajes|pluvial)\b", r"\b(outfalls?|stormwater|drenajes?)\b"),
    ("Edificios históricos", r"\bedificios historicos\b", r"\bhistoric buildings\b"),
]


def normalize(text):
    return " ".join(unicodedata.normalize("NFKD",text or "").encode("ascii","ignore").decode().lower().split())


def screen(doc, entries, projects):
    gate.check_catalog(doc, entries)
    eligible = {p["community"]:p for p in entries.values() if p["mode"] == "indexed"}
    dates = {p["id"]:p["date"] for p in doc["plans"]}
    results, summary = [], []
    normalized = [(q,normalize(q["applicationTitle"])) for q in projects]
    for community in sorted(eligible):
        plan = eligible[community]
        actions = [r for r in doc["items"] if r["plan"] == plan["id"]]
        location = normalize(community)
        if community == "4ta Sección de Levittown":
            location = "levittown"
        place = re.compile(r"\b"+re.escape(location)+r"\b")
        relevant = set()
        for project,title in normalized:
            same = (normalize(project["county"]) not in ("", "statewide") and
                    str(project["countyCode"]).zfill(3) == plan["municipio"][2:])
            named = bool(place.search(title))
            if not same and not (named and normalize(project["county"])=="statewide"):
                continue
            if not named and community != "Centro Urbano de Yauco":
                continue
            # Levittown alone cannot identify the 4th section. Similarly for Yauco municipality.
            exact = same and named and (location!="levittown" or bool(re.search(r"\b(4ta seccion|4th section)\b",title)))
            for topic, crp, fema in THEMES:
                if not named and topic != "Edificios históricos":
                    continue
                if not re.search(fema,title):
                    continue
                for r in actions:
                    if topic == "Puente" and not re.search(crp,normalize(r["title_es"])):
                        continue
                    if not re.search(crp,normalize(r["text"])):
                        continue
                    method = ("Municipio, comunidad y tema" if exact else
                              "FEMA indica Statewide" if not same else "Verificar sector dentro del municipio")
                    key = (r["id"],project["disasterNumber"],project["pwNumber"])
                    if key in relevant:
                        continue
                    relevant.add(key)
                    results.append(dict(comunidad=community,accion=r["id"],resumen=r["title_es"],
                        pagina=r["page"],fuente_crp=r["source"],fecha_plan=dates[r["plan"]],
                        tema=topic,criterio=method,estado="Revisar alcance" if exact else "Verificar ubicación",
                        proyecto=project["applicationTitle"],municipio_fema=project["county"],
                        desastre=project["disasterNumber"],pw=project["pwNumber"],id_fema=project["gmProjectId"],
                        ultima_obligacion=(project.get("lastObligationDate") or "")[:10],
                        obligacion_federal_proyecto_usd=project["federalShareObligated"],
                        fuente_fema=API+"?"+urlencode({"$filter":f"disasterNumber eq {key[1]} and pwNumber eq {key[2]} and stateNumberCode eq '72'"}),
                        fondos_crp_confirmados="Desconocidos",evidencia="",entidad_validadora="",fecha_validacion=""))
        summary.append(dict(comunidad=community,acciones=len(actions),referencias=len(relevant),
                            proyectos=len({(d,p) for _,d,p in relevant})))
    return summary, results


def fetch():
    import requests
    items=[]
    for page in range(100):
        res=requests.get(API,params={"$filter":"stateNumberCode eq '72'","$select":FIELDS,
                         "$top":10000,"$skip":page*10000,"$orderby":"gmProjectId"},timeout=120)
        res.raise_for_status()
        data=res.json()
        part=data["PublicAssistanceFundedProjectsDetails"]
        items.extend(part)
        if len(part)<10000:
            break
    else:
        raise ValueError("Incomplete OpenFEMA results")
    if not items or len({(p["disasterNumber"],p["pwNumber"]) for p in items})!=len(items):
        raise ValueError("Missing or duplicate OpenFEMA worksheets")
    return dict(read=data["metadata"]["rundate"],rows=items)


def export(doc,entries,source):
    summary,results=screen(doc,entries,source["rows"])
    out=ROOT/"cache"/"investment"
    out.mkdir(parents=True,exist_ok=True)
    projects={}
    for row in results:
        k = (row["desastre"], row["pw"])
        amount = row.pop("obligacion_federal_proyecto_usd")
        if k not in projects:
            projects[k]={field:row[field] for field in ("id_fema","desastre","pw","proyecto","municipio_fema","ultima_obligacion","fuente_fema")}
            projects[k].update(obligacion_federal_proyecto_usd=amount,acciones_referenciadas=0,
                               atribucion_al_crp="Sin confirmar")
        projects[k]["acciones_referenciadas"] += 1
    names = {p["id"]:p["community"] for p in entries.values() if p["mode"] == "indexed"}
    actions = []
    for r in doc["items"]:
        if r["plan"] not in names:
            continue
        ids = [str(x["id_fema"]) for x in results if x["accion"] == r["id"]]
        actions.append(dict(comunidad=names[r["plan"]], accion=r["id"], resumen=r["title_es"],
                            pagina=r["page"], fuente_crp=r["source"],
                            costo_segun_plan=r["cost_as_stated"], fuentes_mencionadas=r["funding_as_stated"],
                            proyectos_por_verificar=" | ".join(ids), referencias=len(ids),
                            brecha_usd="Sin determinar", evidencia="", responsable="", fecha_revision=""))
    for name,rows in [("actions",actions),("pilot",summary),("leads",results),("projects",list(projects.values()))]:
        with (out/(name+".csv")).open("w",encoding="utf-8-sig",newline="") as file:
            writer=csv.writer(file)
            if rows:
                writer.writerow([*rows[0],"consulta_openfema_utc"])
                for row in rows:
                    writer.writerow(["'"+v if isinstance(v,str) and re.match(r"^\s*[=+@-]",v) else v
                                     for v in row.values()]+[source["read"]])
    print(source["read"],len(source["rows"]),summary,Counter(r["estado"] for r in results))


if __name__=="__main__":
    doc,entries=gate.audit(gate.live())
    export(doc,entries,fetch())
