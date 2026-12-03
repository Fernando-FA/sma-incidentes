import json
import os
import sys
from contextvars import ContextVar
from datetime import datetime, timezone
from sma.presentation import mode_label, render_result

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Contexto independiente para cada solicitud concurrente.
task_scope = ContextVar("task_scope", default=None)
progress_reporter = ContextVar("progress_reporter", default=None)

def event(kind: str, **data):
    if task_scope.get():
        data.setdefault("task_id", task_scope.get())
    if os.getenv("LOG_FORMAT", "pretty").lower() == "json":
        print(json.dumps({"time": datetime.now(timezone.utc).isoformat(), "event": kind, **data},
                         ensure_ascii=False), flush=True)
        return
    prefix = f"[{data['task_id'][:8]}] " if data.get("task_id") else ""
    if kind == "STARTUP":
        message = (f"{data['agente'].capitalize()} listo en puerto {data['puerto']} | "
                   f"{mode_label(data['modo'])}\nEsperando incidentes. No se ejecutan evaluaciones automáticamente.")
    elif kind == "INCIDENT":
        message = "\nINCIDENTE RECIBIDO\n" + data["texto"]
    elif kind == "PROGRESS":
        message = data["texto"]
    elif kind == "A2A_STATE":
        if data.get("remote") and progress_reporter.get():
            return  # Evitar duplicar estados ya impresos por el servidor especialista.
        if data.get("con_avance"):
            return
        state = data["estado"].removeprefix("TASK_STATE_")
        message = f"A2A | {data['agente']} | {state}"
        if data.get("detalle"):
            message += " | " + data["detalle"]
    elif kind == "CARD_DISCOVERED":
        message = f"Ficha descubierta: {data['nombre']} ({data['url']})"
    elif kind == "A2A_DISPATCH":
        message = f"Delegación de {data['etapa']}: {data['agente']} → {data['destino']}"
    elif kind == "MCP_DISCOVERY":
        message = ("MCP disponible | herramientas: " + ", ".join(data["tools"]) +
                   " | recursos: " + ", ".join(data["resources"]))
    elif kind == "TOOL_REJECTED":
        message = f"Herramienta rechazada: {data['herramienta']} | {data['error']}"
    elif kind == "FINAL_REPORT":
        message = render_result(data["resultado"])
    elif kind == "WAITING":
        message = "Listo para recibir otro incidente."
    elif kind in ("MCP_TOOL", "MCP_RESOURCE"):
        message = f"{data.get('herramienta', 'Catálogo MCP')}: {data.get('resultado', data.get('texto', ''))}"
    elif kind == "CLIENT_ERROR":
        message = "No se completó la evaluación: " + data["detalle"]
    else:
        # LLM_STEP, TOOL_RESULT y A2A_ARTIFACT completos siguen disponibles en formato JSON.
        return
    print(prefix + message, flush=True)

async def progress(text):
    """Publica un avance real y lo transmite en el estado WORKING de A2A."""
    event("PROGRESS", texto=text)
    reporter = progress_reporter.get()
    if reporter:
        await reporter(text)

async def relay_progress(text):
    """El coordinador reenvía el avance remoto; el cliente lo muestra."""
    reporter = progress_reporter.get()
    if reporter:
        await reporter(text)
    else:
        event("PROGRESS", texto=text)
