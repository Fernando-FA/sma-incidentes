"""Fixture determinista EXCLUSIVA del caso de prueba. Nunca suplanta a Gemini silenciosamente."""
import json
from google.genai import types

class MockLLM:
    async def generate(self, system, messages, declarations, role):
        payload = messages[0].parts[0].text
        responses = [p.function_response for m in messages for p in (m.parts or []) if p.function_response]
        def call(name, **args):
            return types.Content(role="model", parts=[types.Part(function_call=types.FunctionCall(name=name, args=args))])
        def text(value):
            return types.Content(role="model", parts=[types.Part.from_text(text=value)])
        if role == "coordinador" and not responses:
            data = json.loads(payload)
            keyword = "catálogo MCP" if data["etapa"] == "impacto" else "calcula prioridad"
            selected = next(c for c in data["tarjetas"] if keyword in c["description"])
            return call("enviar_tarea", agente=selected["name"], mensaje=data["objetivo"])
        if role == "impacto":
            if not responses:
                return call("buscar_servicio", consulta="emisión")
            if len(responses) == 1:
                return call("consultar_dependencias", servicio_id="portal-emision")
            facts = responses[-1].response["resultado"]
            return text("SIMULADO: impacto alto (1). Procesos afectados: " +
                        ", ".join(facts["procesos_dependientes"]) + ". Responsable: " +
                        facts["responsable"] + ". Dependencias a revisar; causa raíz no confirmada.")
        if role == "respuesta" and not responses:
            data = json.loads(payload)
            assert data["artefactos_previos"], "Debe recibirse el impacto"
            return call("calcular_prioridad", impacto=1, urgencia=1,
                        justificacion="Emisión completamente interrumpida, todos los corredores afectados y sin alternativa.")
        if role == "respuesta":
            result = responses[-1].response["resultado"]
            return text(f"SIMULADO: {result['prioridad']}; atención en {result['objetivo_atencion_min']} minutos (política ficticia). "
                        "Activar equipo Emisión Digital; revisar API, identidad y base de pólizas; "
                        "comunicar indisponibilidad a corredores y actualizar cada 15 minutos; "
                        "evaluar reversión solo con evidencia y aprobación; validar emisión de prueba antes de cerrar.")
        if role == "sintesis":
            data = json.loads(payload)
            answer = json.loads(data["resultados"][-1]["artefacto"])
            return text("SIMULACIÓN SIN GEMINI. " + answer["texto"])
        return text("SIMULADO: artefacto recibido y etapa completada.")

    async def close(self):
        pass
