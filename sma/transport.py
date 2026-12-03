import asyncio
import uuid
import httpx
from a2a.client import A2ACardResolver, ClientConfig, create_client
from a2a.helpers import get_artifact_text, get_message_text
from a2a.types import Message, Part, Role, SendMessageRequest, TaskState
from sma.config import TASK_TIMEOUT
from sma.log import event, relay_progress

async def discover(urls):
    cards = {}
    async with httpx.AsyncClient(timeout=15) as http:
        for url in urls:
            card = await A2ACardResolver(http, url).get_agent_card()
            if card.name in cards:
                raise ValueError("Nombres duplicados en el directorio")
            cards[card.name] = card
            event("CARD_DISCOVERED", nombre=card.name, url=url,
                  skills=[{"id": s.id, "descripcion": s.description} for s in card.skills])
    if not cards:
        raise ValueError("El directorio está vacío")
    return cards

async def send_task(card, text):
    http = httpx.AsyncClient(timeout=httpx.Timeout(TASK_TIMEOUT, connect=15))
    client = await create_client(card, client_config=ClientConfig(httpx_client=http))
    states, artifacts, task_id, advances = [], {}, None, []
    try:
        async with asyncio.timeout(TASK_TIMEOUT):
            message = Message(role=Role.ROLE_USER, message_id=str(uuid.uuid4()), parts=[Part(text=text)])
            async for response in client.send_message(SendMessageRequest(message=message)):
                status = None
                if response.HasField("task"):
                    task_id = response.task.id
                    status = response.task.status
                    for artifact in response.task.artifacts:
                        artifacts[artifact.artifact_id] = get_artifact_text(artifact)
                elif response.HasField("status_update"):
                    task_id = response.status_update.task_id
                    status = response.status_update.status
                elif response.HasField("artifact_update"):
                    update = response.artifact_update
                    task_id = update.task_id
                    artifact = update.artifact
                    previous = artifacts.get(artifact.artifact_id, "") if update.append else ""
                    artifacts[artifact.artifact_id] = previous + get_artifact_text(artifact)
                    event("A2A_ARTIFACT", agente=card.name, task_id=task_id,
                          nombre=artifact.name, texto=get_artifact_text(artifact))
                if status is not None:
                    state = TaskState.Name(status.state)
                    if not states or states[-1] != state:
                        states.append(state)
                    note = get_message_text(status.message) if status.HasField("message") else ""
                    has_progress = bool(note) and status.state == TaskState.TASK_STATE_WORKING
                    event("A2A_STATE", agente=card.name, task_id=task_id, estado=state,
                          remote=True, con_avance=has_progress)
                    if has_progress:
                        advances.append(note)
                        await relay_progress(note)
                    if status.state in (TaskState.TASK_STATE_FAILED, TaskState.TASK_STATE_CANCELED,
                                        TaskState.TASK_STATE_REJECTED):
                        note = get_message_text(status.message) if status.HasField("message") else state
                        raise RuntimeError(f"Tarea remota no completada: {note}")
        if not states or states[-1] != "TASK_STATE_COMPLETED" or not artifacts:
            raise RuntimeError("El agente no entregó una tarea COMPLETED con artefacto")
        return {"task_id": task_id, "estados": states, "avances": advances, "artefacto": "\n".join(artifacts.values())}
    finally:
        await client.close()
        await http.aclose()
