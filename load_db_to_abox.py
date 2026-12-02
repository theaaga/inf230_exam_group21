import json
import sqlite3

db_file = "energy.db"
out_file = "ABOX_from_db.jsonld"

# Context (copied from ABOX-file in C.3 to ensure accuracy)
context = {
    "abox": "http://example.org/building-energy/data#",
    "tbox": "http://example.org/building-energy/ontology#",
    "xsd": "http://www.w3.org/2001/XMLSchema#",
    
    "entityID": { "@id": "tbox:entityID", "@type": "xsd:string" },
    "researcherName": { "@id": "tbox:researcherName", "@type": "xsd:string" },
    "executionTime": { "@id": "tbox:executionTime", "@type": "xsd:dateTime" },
    "modelVersion": { "@id": "tbox:modelVersion", "@type": "xsd:string" },
    "weatherLocation": { "@id": "tbox:weatherLocation", "@type": "xsd:string" },
    "parameterSetName": { "@id": "tbox:parameterSetName", "@type": "xsd:string" },
    "parameterName": { "@id": "tbox:parameterName", "@type": "xsd:string" },
    "parameterValue": { "@id": "tbox:parameterValue", "@type": "xsd:decimal" },
    "parameterUnit": { "@id": "tbox:parameterUnit", "@type": "xsd:string" },
    "softwareName": { "@id": "tbox:softwareName", "@type": "xsd:string" },
    "softwareVersion": { "@id": "tbox:softwareVersion", "@type": "xsd:string" },
    "energyValue": { "@id": "tbox:energyValue", "@type": "xsd:decimal" },
    "energyUnit": { "@id": "tbox:energyUnit", "@type": "xsd:string" },

    "performedBy": { "@id": "tbox:performedBy", "@type": "@id" },
    "usesSoftware": { "@id": "tbox:usesSoftware", "@type": "@id" },
    "usesWeatherData": { "@id": "tbox:usesWeatherData", "@type": "@id" },
    "usesBuildingModel": { "@id": "tbox:usesBuildingModel", "@type": "@id" },
    "usesParameterSet": { "@id": "tbox:usesParameterSet", "@type": "@id" },
    "producesResult": { "@id": "tbox:producesResult", "@type": "@id" },
    "resultOf": { "@id": "tbox:resultOf", "@type": "@id" },
    "hasParameter": { "@id": "tbox:hasParameter", "@type": "@id" },
    "parameterOf": { "@id": "tbox:parameterOf", "@type": "@id" },
    "reproduces": { "@id": "tbox:reproduces", "@type": "@id" }
}

# Define function to build ABox IRI in format 'abox:Researcher_RES-001'
def iri(cls, entity_id):
    return f"abox:{cls}_{entity_id}"

# Define function to convert sqlite timestamp to xsd:dateTime string
def to_iso(timestamp):
    # From format '2024-03-15 10:00:00' to '2024-03-15T10:00:00Z'
    ts = timestamp.replace(" ", "T")
    return ts if ts.endswith("Z") else ts + "Z"

# Define function to run select queries, and return the rows as a list of dictionaries
def select(query):
    # Returns a dictionary in format: {"researcher_id": "RES_001", ...}
    return [dict(r) for r in conn.execute(query).fetchall()]

# Initialize graph, add nodes here using SELECT queries
graph = []

# Connect to database
conn = sqlite3.connect(db_file)

# Access columns by name
conn.row_factory = sqlite3.Row

# SELECT queries: one block per table, each row becomes one node in the ABOX graph

# Researcher -> tbox:Researcher
for r in select("SELECT researcher_id, researcher_name FROM Researcher"):
    graph.append({
        "@id": iri("Researcher", r["researcher_id"]),
        "@type": "tbox:Researcher",
        "entityID": r["researcher_id"],
        "researcherName": r["researcher_name"]
    })

# SimulationSoftware -> tbox:SimulationSoftware
for r in select("SELECT software_id, software_name, software_version FROM SimulationSoftware"):
    graph.append({
        "@id": iri("Software", r["software_id"]),
        "@type": "tbox:SimulationSoftware",
        "entityID": r["software_id"],
        "softwareName": r["software_name"],
        "softwareVersion": r["software_version"]
    })

# WeatherData -> tbox:WeatherData
for r in select("SELECT weather_id, weather_location FROM WeatherData"):
    graph.append({
        "@id": iri("Weather", r["weather_id"]),
        "@type": "tbox:WeatherData",
        "entityID": r["weather_id"],
        "weatherLocation": r["weather_location"]
    })

# BuildingModel -> tbox:BuildingModel
for r in select("SELECT model_id, model_version FROM BuildingModel"):
    graph.append({
        "@id": iri("BuildingModel", r["model_id"]),
        "@type": "tbox:BuildingModel",
        "entityID": r["model_id"],
        "modelVersion": r["model_version"]
    })

# Fetch all parameters once, used for both ParameterSet and SimulationParameter
parameters = select("SELECT parameter_id, parameter_set_id, parameter_name, parameter_value, parameter_unit FROM SimulationParameter")

# ParameterSet -> tbox:ParameterSet
# hasParameter is the inverse of parameterOf, found by looking for parameters with this set's id
for r in select("SELECT parameter_set_id, parameter_set_name FROM ParameterSet"):
    params_in_set = []
    for p in parameters:
        if p["parameter_set_id"] == r["parameter_set_id"]:
            params_in_set.append(iri("Param", p["parameter_id"]))
    graph.append({
        "@id": iri("ParamSet", r["parameter_set_id"]),
        "@type": "tbox:ParameterSet",
        "entityID": r["parameter_set_id"],
        "parameterSetName": r["parameter_set_name"],
        "hasParameter": params_in_set
    })

# SimulationParameter -> tbox:SimulationParameter
for p in parameters:
    graph.append({
        "@id": iri("Param", p["parameter_id"]),
        "@type": "tbox:SimulationParameter",
        "entityID": p["parameter_id"],
        "parameterName": p["parameter_name"],
        "parameterValue": float(p["parameter_value"]),
        "parameterUnit": p["parameter_unit"],
        "parameterOf": iri("ParamSet", p["parameter_set_id"])
    })

# SimulationRun (+ ReproductionRun subclass) -> tbox:SimulationRun / tbox:ReproductionRun
runs = select("""
    SELECT s.run_id, s.execution_time, s.researcher_id, s.software_id,
           s.weather_id, s.model_id, s.parameter_set_id,
           rr.reproduces_run_id, e.result_id
    FROM SimulationRun s
    LEFT JOIN ReproductionRun rr ON rr.run_id = s.run_id
    LEFT JOIN EnergyResult e ON e.run_id = s.run_id
""")

for r in runs:
    node = {
        "@id": iri("Run", r["run_id"]),
        "@type": "tbox:SimulationRun",
        "entityID": r["run_id"],
        "executionTime": to_iso(r["execution_time"]),
        "performedBy": iri("Researcher", r["researcher_id"]),
        "usesSoftware": iri("Software", r["software_id"]),
        "usesWeatherData": iri("Weather", r["weather_id"]),
        "usesBuildingModel": iri("BuildingModel", r["model_id"]),
        "usesParameterSet": iri("ParamSet", r["parameter_set_id"]),
        "producesResult": iri("Result", r["result_id"])
    }
    # if the run is in the ReproductionRun table, it gets the subclass type and the reproduces link
    if r["reproduces_run_id"] is not None:
        node["@type"] = "tbox:ReproductionRun"
        node["reproduces"] = iri("Run", r["reproduces_run_id"])
    graph.append(node)

# EnergyResult -> tbox:EnergyResult
for r in select("SELECT result_id, run_id, energy_value, energy_unit FROM EnergyResult"):
    graph.append({
        "@id": iri("Result", r["result_id"]),
        "@type": "tbox:EnergyResult",
        "entityID": r["result_id"],
        "energyValue": r["energy_value"],
        "energyUnit": r["energy_unit"],
        "resultOf": iri("Run", r["run_id"])
    })

# Close database connection
conn.close()

# Create JSON-LD file using the context and graph
with open(out_file, 'w', encoding='utf-8') as f:
    json.dump({'@context': context, '@graph': graph}, f, indent=2, ensure_ascii=False)
