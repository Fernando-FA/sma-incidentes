"""Comprueba evidencias estructurales del caso; no certifica calidad de una respuesta LLM."""
import argparse
import json
from pathlib import Path

def verify(result, mode):
    expected = {"TASK_STATE_SUBMITTED", "TASK_STATE_WORKING", "TASK_STATE_COMPLETED"}
    assert expected <= set(result["estados"]), "Faltan estados A2A del coordinador"
    final = json.loads(result["artefacto"])
    assert final["modo"] == mode, "Modo distinto al solicitado"
    impact, response = final["colaboracion"]
    assert impact["etapa"] == "impacto" and response["etapa"] == "respuesta"
    assert impact["agente"] != response["agente"]
    for record in (impact, response):
        assert expected <= set(record["estados"]), "Faltan estados del especialista"
    impact_data = json.loads(impact["artefacto"])
    response_data = json.loads(response["artefacto"])
    assert {"buscar_servicio", "consultar_dependencias"} <= {t["nombre"] for t in impact_data["herramientas"]}
    received = response_data["artefactos_recibidos"][0]
    assert received["task_id"] == impact["task_id"]
    assert received["artefacto"] == impact["artefacto"], "Se alteró el artefacto entre agentes"
    priority = response_data["prioridad_calculada"]
    assert priority["prioridad"] == "P1", "Para el caso de interrupción total se esperaba P1; revisar clasificación"
    assert any(t["nombre"] == "calcular_prioridad" and t["resultado"] == priority
               for t in response_data["herramientas"])
    assert priority["prioridad"] in response_data["texto"], "El plan no menciona la prioridad calculada"
    return {"verificacion": "OK", "modo": mode, "prioridad": priority["prioridad"],
            "agentes": 3, "artefacto_impacto_reutilizado": True}

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("file", type=Path)
    parser.add_argument("--mode", choices=["mock", "gemini"], required=True)
    args = parser.parse_args()
    print(json.dumps(verify(json.loads(args.file.read_text(encoding="utf-8")), args.mode), ensure_ascii=False))
