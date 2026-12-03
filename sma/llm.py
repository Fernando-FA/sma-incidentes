"""Bucle manual: modelo -> function_call -> herramienta -> function_response -> modelo."""
import asyncio
import os
import re
from google import genai
from google.genai import types
from jsonschema import validate, ValidationError
from sma.config import MODEL, MODE, MAX_STEPS
from sma.log import event

def gemini_error_message(exc):
    """Conservar el motivo del proveedor sin registrar credenciales ni URLs."""
    code = getattr(exc, "code", "sin_codigo")
    detail = str(getattr(exc, "message", "") or "Revise modelo, cuota o conexión.")
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if key:
        detail = detail.replace(key, "[CLAVE OCULTA]")
    detail = re.sub(r"AIza[0-9A-Za-z_-]{20,}", "[CLAVE OCULTA]", detail)
    detail = re.sub(r"https?://[^\s]+", "[URL OCULTA]", detail)
    detail = re.sub(r"(?i)((?:key|token|authorization)\s*[:=]\s*)[^\s,;]+",
                    r"\1[OCULTO]", detail)
    return f"Gemini no respondió (código {code}): {detail[:1500]}"

class Gemini:
    def __init__(self):
        key = os.getenv("GEMINI_API_KEY", "").strip()
        if not key:
            raise RuntimeError("Falta GEMINI_API_KEY en el .env local")
        self.client = genai.Client(api_key=key, http_options=types.HttpOptions(api_version="v1beta", timeout=60000))

    async def generate(self, system, messages, declarations, role):
        config = types.GenerateContentConfig(
            system_instruction=system, temperature=0.1, max_output_tokens=4096,
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
            tools=[types.Tool(function_declarations=[
                types.FunctionDeclaration(name=d["name"], description=d["description"],
                                          parameters_json_schema=d["parameters"])
                for d in declarations])] if declarations else None,
        )
        try:
            response = await self.client.aio.models.generate_content(model=MODEL, contents=messages, config=config)
        except Exception as exc:
            raise RuntimeError(gemini_error_message(exc)) from None
        if not response.candidates or not response.candidates[0].content:
            raise RuntimeError("Gemini devolvió una respuesta vacía o bloqueada")
        return response.candidates[0].content

    async def close(self):
        await self.client.aio.aclose()

async def run_agent(role, system, prompt, declarations, dispatch, required=(), backend=None):
    if backend is None:
        if MODE == "mock":
            from sma.mock_llm import MockLLM
            backend = MockLLM()
        elif MODE == "gemini":
            backend = Gemini()
        else:
            raise ValueError("LLM_MODE debe ser gemini o mock")
    messages = [types.Content(role="user", parts=[types.Part.from_text(text=prompt)])]
    schemas = {d["name"]: d["parameters"] for d in declarations}
    successes = set()
    trace = []
    try:
        for step in range(1, MAX_STEPS + 1):
            event("LLM_STEP", agente=role, paso=step, modo=MODE, modelo=MODEL if MODE == "gemini" else "fixture")
            content = await backend.generate(system, messages, declarations, role)
            messages.append(content)  # Conservar partes originales y thought signatures del SDK.
            calls = [p.function_call for p in (content.parts or []) if p.function_call]
            if not calls:
                text = "".join(p.text for p in (content.parts or []) if p.text and not p.thought)
                if not text.strip() or not set(required) <= successes:
                    missing = sorted(set(required) - successes)
                    messages.append(types.Content(role="user", parts=[types.Part.from_text(
                        text=f"Falta completar herramientas obligatorias {missing} o emitir una respuesta final. Continúa.")]))
                    continue
                return {"texto": text, "herramientas": trace, "modo": MODE}
            answers = []
            for call in calls:
                args = dict(call.args or {})
                try:
                    if call.name not in schemas:
                        raise ValueError("Herramienta no anunciada")
                    validate(args, schemas[call.name])
                    result = await dispatch(call.name, args)
                    if isinstance(result, dict) and "error" in result:
                        raise ValueError(result["error"])
                    successes.add(call.name)
                    trace.append({"nombre": call.name, "argumentos": args, "resultado": result})
                    event("TOOL_RESULT", agente=role, herramienta=call.name, argumentos=args, resultado=result)
                    output = {"resultado": result}
                except (ValueError, ValidationError) as exc:
                    output = {"error": str(exc).split("\n")[0][:250]}
                    event("TOOL_REJECTED", agente=role, herramienta=call.name, error=output["error"])
                answers.append(types.Part(function_response=types.FunctionResponse(
                    name=call.name, id=call.id, response=output)))
            messages.append(types.Content(role="user", parts=answers))
        raise RuntimeError("Límite de pasos del agente alcanzado sin resultado válido")
    finally:
        await backend.close()
