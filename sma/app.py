import asyncio
import json
import os
import uvicorn
from starlette.applications import Starlette
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.tasks import InMemoryTaskStore, TaskUpdater
from a2a.types import AgentCapabilities, AgentCard, AgentInterface, AgentSkill, Part, Task, TaskState, TaskStatus
from sma.config import MODE, TASK_TIMEOUT
from sma.agents import RUNNERS
from sma.log import event, progress_reporter, task_scope

OFFSET = int(os.getenv("PORT_OFFSET", "0"))
PROFILES = {
    "coordinador": (9200 + OFFSET, "Coordinador de triaje", "Descubre especialistas y coordina impacto y respuesta de incidentes TI."),
    "impacto": (9201 + OFFSET, "Especialista de impacto", "Evalúa impacto en procesos aseguradores, criticidad y dependencias usando catálogo MCP."),
    "respuesta": (9202 + OFFSET, "Especialista de respuesta", "Recibe el impacto, calcula prioridad y propone acciones operativas, responsables y comunicación."),
}

def card_for(role):
    port, name, description = PROFILES[role]
    base = os.getenv("URL_PUBLICA", "http://127.0.0.1").rstrip("/")
    return AgentCard(name=name, description=description, version="1.0.0",
                     capabilities=AgentCapabilities(streaming=True),
                     default_input_modes=["text"], default_output_modes=["text"],
                     skills=[AgentSkill(id=role, name=name, description=description,
                                        tags=["seguros", "incidentes", role],
                                        examples=["El portal de emisión falla y los corredores no pueden emitir pólizas"])],
                     supported_interfaces=[AgentInterface(protocol_binding="JSONRPC", protocol_version="1.0",
                                                           url=f"{base}:{port}/")])

class Executor(AgentExecutor):
    def __init__(self, role):
        self.role = role
        self.active = {}

    async def execute(self, context: RequestContext, event_queue: EventQueue):
        await event_queue.enqueue_event(Task(id=context.task_id, context_id=context.context_id,
                                            status=TaskStatus(state=TaskState.TASK_STATE_SUBMITTED),
                                            history=[context.message]))
        updater = TaskUpdater(event_queue=event_queue, task_id=context.task_id, context_id=context.context_id)
        event("A2A_STATE", agente=self.role, task_id=context.task_id, estado="SUBMITTED")
        await updater.start_work()
        event("A2A_STATE", agente=self.role, task_id=context.task_id, estado="WORKING")
        self.active[context.task_id] = asyncio.current_task()
        async def report(text):
            await updater.update_status(TaskState.TASK_STATE_WORKING,
                                        message=updater.new_agent_message(parts=[Part(text=text)]))
        reporter_token = progress_reporter.set(report)
        scope_token = task_scope.set(context.task_id)
        try:
            if self.role == "coordinador":
                event("INCIDENT", texto=context.get_user_input())
            async with asyncio.timeout(TASK_TIMEOUT):
                result = await RUNNERS[self.role](context.get_user_input())
            await updater.add_artifact(parts=[Part(text=json.dumps(result, ensure_ascii=False))],
                                       name=f"{self.role}_resultado")
            if self.role == "coordinador":
                event("FINAL_REPORT", resultado=result)
            await updater.complete()
            event("A2A_STATE", agente=self.role, task_id=context.task_id, estado="COMPLETED")
        except asyncio.CancelledError:
            event("A2A_STATE", agente=self.role, task_id=context.task_id, estado="CANCELED")
            raise
        except Exception as exc:
            while isinstance(exc, BaseExceptionGroup) and len(exc.exceptions) == 1:
                exc = exc.exceptions[0]  # anyio/MCP envuelve el error real
            # Mensajes controlados; nunca imprimir el error crudo del proveedor.
            safe = str(exc) if isinstance(exc, (ValueError, RuntimeError)) else f"Error {type(exc).__name__}"
            event("A2A_STATE", agente=self.role, task_id=context.task_id, estado="FAILED", detalle=safe)
            await updater.failed(updater.new_agent_message(parts=[Part(text=safe)]))
        finally:
            self.active.pop(context.task_id, None)
            event("WAITING")
            progress_reporter.reset(reporter_token)
            task_scope.reset(scope_token)

    async def cancel(self, context: RequestContext, event_queue: EventQueue):
        task = self.active.get(context.task_id)
        if task:
            task.cancel()
        await TaskUpdater(event_queue=event_queue, task_id=context.task_id, context_id=context.context_id).cancel()

def server_for(role):
    card = card_for(role)
    handler = DefaultRequestHandler(agent_executor=Executor(role), task_store=InMemoryTaskStore(), agent_card=card)
    app = Starlette(routes=[*create_agent_card_routes(agent_card=card),
                            *create_jsonrpc_routes(request_handler=handler, rpc_url="/")])
    return uvicorn.Server(uvicorn.Config(app, host="0.0.0.0", port=PROFILES[role][0], log_level="warning"))

async def main():
    roles = [r.strip() for r in os.getenv("AGENTES", "coordinador,impacto,respuesta").split(",")]
    for role in roles:
        if role not in PROFILES:
            raise ValueError(f"Perfil desconocido: {role}")
        event("STARTUP", agente=role, puerto=PROFILES[role][0], modo=MODE)
    await asyncio.gather(*(server_for(r).serve() for r in roles))

if __name__ == "__main__":
    asyncio.run(main())
