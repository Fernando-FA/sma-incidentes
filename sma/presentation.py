"""Presentación derivada de los artefactos reales, sin inventar resultados."""
import json

def mode_label(mode):
    return "SIMULADO (sin llamadas a Gemini)" if mode == "mock" else "GEMINI"

def render_result(result):
    final = json.loads(result["artefacto"]) if "artefacto" in result else result
    records = {r["etapa"]: json.loads(r["artefacto"]) for r in final.get("colaboracion", [])}
    impact = records.get("impacto", {})
    response = records.get("respuesta", {})
    priority = response.get("prioridad_calculada", {})
    services, processes, owners = [], [], []
    for tool in impact.get("herramientas", []):
        if tool["nombre"] == "consultar_dependencias":
            facts = tool["resultado"]
            if facts.get("nombre"):
                services.append(facts["nombre"])
            processes.extend(facts.get("procesos_dependientes", []))
            if facts.get("responsable"):
                owners.append(facts["responsable"])
    def joined(items):
        return ", ".join(dict.fromkeys(items)) or "No disponible"
    lines = ["", "=" * 64, "RESULTADO FINAL", "=" * 64,
             "Modo: " + mode_label(final.get("modo")),
             "Prioridad: " + priority.get("prioridad", "No disponible")]
    if "objetivo_atencion_min" in priority:
        lines.append(f"Inicio de atención (objetivo): {priority['objetivo_atencion_min']} minutos (política ficticia)")
    lines.extend(["Servicio: " + joined(services), "Procesos afectados: " + joined(processes),
                  "Responsable del servicio: " + joined(owners)])
    if impact.get("texto"):
        lines.extend(["", "EVALUACIÓN DE IMPACTO", impact["texto"]])
    if response.get("texto"):
        lines.extend(["", "ACCIONES PROPUESTAS", response["texto"]])
    summary = final.get("texto", "")
    if summary and (not response.get("texto") or response["texto"] not in summary):
        lines.extend(["", "RESUMEN DEL COORDINADOR", summary])
    lines.extend(["", "Evaluación terminada. Las acciones son propuestas; no se ejecutaron cambios.", "=" * 64])
    return "\n".join(lines)
