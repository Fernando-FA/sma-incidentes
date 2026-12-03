import json
import os
from google.protobuf.json_format import MessageToDict
from sma.config import ROOT
from sma.llm import run_agent
from sma.mcp_client import catalog_session, content_text
from sma.priority import PRIORITY_SCHEMA, calcular_prioridad
from sma.prompts import COORDINADOR, IMPACTO, RESPUESTA
from sma.transport import discover, send_task
from sma.log import event, progress

async def impacto(incident):
    async with catalog_session() as session:
        listing = await session.list_tools()
        resources = await session.list_resources()
        catalog = await session.read_resource("catalogo://servicios")
        catalog_text = "\n".join(c.text for c in catalog.contents if hasattr(c, "text"))
        event("MCP_DISCOVERY", tools=[t.name for t in listing.tools],
              resources=[str(r.uri) for r in resources.resources])
        declarations = [{"name": t.name, "description": t.description or t.name,
                         "parameters": t.input_schema} for t in listing.tools]
        async def dispatch(name, args):
            if name == "buscar_servicio":
                await progress("[2] Impacto: buscando el servicio en el catálogo MCP.")
            elif name == "consultar_dependencias":
                await progress("[3] Impacto: consultando dependencias del servicio.")
            result = await session.call_tool(name, args)
            if result.is_error:
                raise ValueError("La herramienta MCP rechazó la consulta")
            data = json.loads(content_text(result))
            return data
        return await run_agent("impacto", IMPACTO, incident + "\nCatálogo ficticio:\n" + catalog_text,
                               declarations, dispatch, required=("buscar_servicio", "consultar_dependencias"))

async def respuesta(incident):
    data = json.loads(incident)
    previous = data.get("artefactos_previos", [])
    if not previous:
        raise ValueError("La evaluación de respuesta requiere el artefacto previo de impacto")
    await progress("[4] Respuesta: evaluación de impacto recibida; preparando la atención.")
    async def dispatch(name, args):
        result = calcular_prioridad(**args)
        await progress(f"[5] Respuesta: prioridad calculada → {result['prioridad']} "
                       f"(impacto {result['impacto']}, urgencia {result['urgencia']}).")
        return result
    result = await run_agent("respuesta", RESPUESTA, incident, [PRIORITY_SCHEMA], dispatch,
                             required=("calcular_prioridad",))
    # Se conserva la salida determinista, además del texto del modelo.
    result["prioridad_calculada"] = result["herramientas"][-1]["resultado"]
    result["artefactos_recibidos"] = previous
    return result

async def coordinador(incident):
    await progress("[1] Coordinador: descubriendo especialistas por sus Agent Cards.")
    directory = ROOT / os.getenv("DIRECTORIO", "directorio.json")
    cards = await discover(json.loads(directory.read_text(encoding="utf-8")))
    previous, used = [], set()
    stages = [
        ("impacto", "Evalúa el impacto en procesos de negocio consultando el catálogo y dependencias."),
        ("respuesta", "Propón la respuesta operativa calculando prioridad a partir del impacto ya evaluado."),
    ]
    for stage, objective in stages:
        available = {name: card for name, card in cards.items() if name not in used}
        if not available:
            raise ValueError("Faltan especialistas distintos para las dos etapas")
        catalog = [MessageToDict(c) for c in available.values()]
        schema = {"name": "enviar_tarea", "description": "Envía una tarea A2A al agente elegido por sus capacidades.",
                  "parameters": {"type": "object",
                                 "properties": {"agente": {"type": "string", "enum": list(available)},
                                                "mensaje": {"type": "string", "minLength": 1}},
                                 "required": ["agente", "mensaje"], "additionalProperties": False}}
        dispatched = False
        async def dispatch(name, args):
            nonlocal dispatched
            if dispatched:
                raise ValueError("Esta etapa ya tiene un artefacto; finaliza la respuesta")
            # La selección viene del modelo; el host solo valida contra las fichas descubiertas.
            card = available[args["agente"]]
            payload = {"incidente": incident, "objetivo": args["mensaje"], "etapa": stage,
                       "artefactos_previos": list(previous)}
            event("A2A_DISPATCH", etapa=stage, agente=card.name,
                  destino=card.supported_interfaces[0].url,
                  artefactos_previos=len(previous))
            answer = await send_task(card, json.dumps(payload, ensure_ascii=False))
            record = {"etapa": stage, "agente": card.name, **answer}
            previous.append(record)
            used.add(card.name)
            dispatched = True
            return record
        prompt = json.dumps({"incidente": incident, "objetivo": objective, "etapa": stage,
                             "tarjetas": catalog, "artefactos_previos": list(previous)}, ensure_ascii=False)
        await run_agent("coordinador", COORDINADOR, prompt, [schema], dispatch, required=("enviar_tarea",))
    async def no_tools(name, args):
        raise ValueError("No hay herramientas en la síntesis")
    summary = await run_agent("sintesis", COORDINADOR +
                             "\nLa delegación terminó. Resume los artefactos, prioridad, acciones y pendientes sin llamar herramientas.",
                             json.dumps({"incidente": incident, "resultados": previous}, ensure_ascii=False),
                             [], no_tools)
    await progress("[6] Coordinador: evaluaciones completadas; entregando el plan final.")
    return {**summary, "colaboracion": previous}

RUNNERS = {"coordinador": coordinador, "impacto": impacto, "respuesta": respuesta}
