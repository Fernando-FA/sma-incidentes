import asyncio
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
import httpx
import pytest
from sma.config import ROOT
from sma.transport import discover, send_task

@pytest.fixture
async def running_agents():
    env = {**os.environ, "LLM_MODE":"mock", "GEMINI_API_KEY":"", "AGENTES":"coordinador,impacto,respuesta",
           "URL_PUBLICA":"http://127.0.0.1", "DIRECTORIO":str(ROOT / "directorio.json")}
    env["PORT_OFFSET"] = "10000"
    with tempfile.TemporaryDirectory() as temporary, tempfile.TemporaryFile(mode="w+", encoding="utf-8") as log:
        directory = Path(temporary) / "directorio.json"
        directory.write_text(json.dumps(["http://127.0.0.1:19201", "http://127.0.0.1:19202"]))
        env["DIRECTORIO"] = str(directory)
        process = subprocess.Popen([sys.executable, "-m", "sma.app"], cwd=ROOT, env=env,
                                   stdout=log, stderr=log)
        try:
            for _ in range(100):
                if process.poll() is not None:
                    log.seek(0)
                    pytest.fail(log.read())
                try:
                    async with httpx.AsyncClient() as http:
                        for port in (19200,19201,19202):
                            response = await http.get(f"http://127.0.0.1:{port}/.well-known/agent-card.json")
                            response.raise_for_status()
                    break
                except httpx.HTTPError:
                    await asyncio.sleep(0.1)
            else:
                pytest.fail("Los agentes no iniciaron")
            yield
        finally:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()

async def test_end_to_end_real_http_a2a_mcp(running_agents):
    cards = await discover(["http://127.0.0.1:19200","http://127.0.0.1:19201","http://127.0.0.1:19202"])
    assert len(cards) == 3
    for card in cards.values():
        assert card.skills and card.supported_interfaces[0].protocol_binding == "JSONRPC"
    card = next(c for c in cards.values() if c.skills[0].id == "coordinador")
    result = await send_task(card, (ROOT / "examples/incidente.txt").read_text(encoding="utf-8"))
    assert {"TASK_STATE_SUBMITTED","TASK_STATE_WORKING","TASK_STATE_COMPLETED"} <= set(result["estados"])
    artifact = json.loads(result["artefacto"])
    assert artifact["modo"] == "mock"
    # Los seis avances deben llegar por la conexión A2A, no ser una animación local.
    assert [message[1] for message in result["avances"]] == ["1", "2", "3", "4", "5", "6"]
    assert "P1" in result["avances"][4]
    impact, response = artifact["colaboracion"]
    assert impact["etapa"] == "impacto" and response["etapa"] == "respuesta"
    impact_data = json.loads(impact["artefacto"])
    assert {t["nombre"] for t in impact_data["herramientas"]} == {"buscar_servicio","consultar_dependencias"}
    response_data = json.loads(response["artefacto"])
    assert response_data["prioridad_calculada"]["prioridad"] == "P1"
    assert response_data["artefactos_recibidos"][0]["task_id"] == impact["task_id"]
    assert response_data["artefactos_recibidos"][0]["artefacto"] == impact["artefacto"]

async def test_response_without_impact_fails_a2a(running_agents):
    cards = await discover(["http://127.0.0.1:19202"])
    with pytest.raises(RuntimeError, match="artefacto previo"):
        await send_task(next(iter(cards.values())), json.dumps({"incidente":"falla"}))
