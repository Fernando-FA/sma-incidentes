import pytest
from google.genai import types
from sma.catalogo import buscar_servicio, consultar_dependencias
from sma.priority import calcular_prioridad
from sma.llm import run_agent, Gemini
from sma.mcp_client import catalog_session, content_text
import json

@pytest.mark.parametrize("i,u,expected", [(1,1,"P1"),(1,2,"P2"),(1,3,"P3"),(2,1,"P2"),
                                          (2,2,"P3"),(2,3,"P4"),(3,1,"P3"),(3,2,"P4"),(3,3,"P4")])
def test_priority_matrix(i,u,expected):
    assert calcular_prioridad(i,u,"caso de prueba")["prioridad"] == expected

@pytest.mark.parametrize("invalid", [0,4,True,1.5,"1"])
def test_invalid_priority(invalid):
    with pytest.raises(ValueError):
        calcular_prioridad(invalid,1,"prueba")

def test_catalog_search_and_unknown():
    assert "portal-emision" in json.loads(buscar_servicio("EMISION"))["servicios"]
    assert not json.loads(buscar_servicio(""))["servicios"]
    assert "error" in json.loads(consultar_dependencias("inexistente"))

async def test_real_mcp_stdio():
    async with catalog_session() as session:
        listing = await session.list_tools()
        assert {t.name for t in listing.tools} == {"buscar_servicio","consultar_dependencias"}
        resources = await session.list_resources()
        assert "catalogo://servicios" in [str(r.uri) for r in resources.resources]
        catalog = await session.read_resource("catalogo://servicios")
        assert "portal-emision" in catalog.contents[0].text
        result = await session.call_tool("buscar_servicio", {"consulta":"emisión"})
        assert "portal-emision" in content_text(result)
        result = await session.call_tool("consultar_dependencias", {"servicio_id":"portal-emision"})
        assert json.loads(content_text(result))["criticidad"] == "alta"

class Scripted:
    def __init__(self, turns):
        self.turns = iter(turns)
        self.messages = []
        self.closed = False
    async def generate(self, system, messages, declarations, role):
        self.messages = list(messages)
        return next(self.turns)
    async def close(self):
        self.closed = True

def call(name, **args):
    return types.Content(role="model", parts=[types.Part(function_call=types.FunctionCall(name=name,args=args))])

def answer(text):
    return types.Content(role="model", parts=[types.Part.from_text(text=text)])

async def test_manual_loop_rejects_unknown_and_uses_observation():
    backend = Scripted([call("intruso"), call("sumar", valor=2), answer("resultado observado: 3")])
    calls = []
    async def dispatch(name, args):
        calls.append(name)
        return args["valor"] + 1
    schema = {"name":"sumar","description":"sumar uno","parameters":{"type":"object",
              "properties":{"valor":{"type":"integer"}},"required":["valor"],"additionalProperties":False}}
    result = await run_agent("prueba","sistema","pedido",[schema],dispatch,required=("sumar",),backend=backend)
    assert calls == ["sumar"]
    assert result["herramientas"][0]["resultado"] == 3
    observations = [p.function_response for m in backend.messages for p in m.parts if p.function_response]
    assert "error" in observations[0].response
    assert observations[1].response["resultado"] == 3
    assert backend.closed

async def test_loop_does_not_accept_final_without_required_tool(monkeypatch):
    import sma.llm as module
    monkeypatch.setattr(module, "MAX_STEPS", 2)
    backend = Scripted([answer("no usé herramientas"), answer("sigo sin usar")])
    async def dispatch(name, args):
        raise AssertionError("No debe ejecutarse")
    with pytest.raises(RuntimeError, match="Límite"):
        await run_agent("prueba","sistema","pedido",[],dispatch,required=("obligatoria",),backend=backend)
    assert backend.closed

def test_missing_gemini_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
        Gemini()

async def test_gemini_adapter_without_network(monkeypatch):
    from unittest.mock import AsyncMock
    from sma.priority import PRIORITY_SCHEMA
    monkeypatch.setenv("GEMINI_API_KEY", "test-placeholder-never-sent")
    backend = Gemini()
    content = answer("ok")
    generated = types.GenerateContentResponse(candidates=[types.Candidate(content=content)])
    mocked = AsyncMock(return_value=generated)
    monkeypatch.setattr(backend.client.aio.models, "generate_content", mocked)
    try:
        result = await backend.generate("sistema", [answer("entrada")], [PRIORITY_SCHEMA], "prueba")
        assert result.parts[0].text == "ok"
        config = mocked.call_args.kwargs["config"]
        assert config.automatic_function_calling.disable is True
        assert config.tools[0].function_declarations[0].parameters_json_schema["type"] == "object"
    finally:
        await backend.close()


def test_gemini_function_calling_uses_beta_api(monkeypatch):
    from unittest.mock import patch
    from google import genai
    monkeypatch.setenv("GEMINI_API_KEY", "test-placeholder-never-sent")
    with patch("sma.llm.genai.Client", wraps=genai.Client) as factory:
        backend = Gemini()
        try:
            assert factory.call_args.kwargs["http_options"].api_version == "v1beta"
        finally:
            backend.client.close()

def test_gemini_error_preserves_reason_and_redacts_key(monkeypatch):
    from types import SimpleNamespace
    from sma.llm import gemini_error_message
    key = "test-secret-only-for-regression"
    monkeypatch.setenv("GEMINI_API_KEY", key)
    error = SimpleNamespace(code=400, message=(
        "Function calling requires v1beta. key=" + key +
        " https://example.invalid/request?key=" + key))
    message = gemini_error_message(error)
    assert "400" in message and "v1beta" in message
    assert key not in message and "https://" not in message
