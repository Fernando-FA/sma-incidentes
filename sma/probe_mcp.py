import asyncio
from sma.mcp_client import catalog_session, content_text
from sma.log import event

async def main():
    async with catalog_session() as session:
        tools = await session.list_tools()
        resources = await session.list_resources()
        event("MCP_DISCOVERY", tools=[t.name for t in tools.tools],
              resources=[str(r.uri) for r in resources.resources])
        resource = await session.read_resource("catalogo://servicios")
        event("MCP_RESOURCE", texto="\n".join(c.text for c in resource.contents if hasattr(c, "text")))
        for name, args in [("buscar_servicio", {"consulta": "emisión"}),
                           ("consultar_dependencias", {"servicio_id": "portal-emision"})]:
            result = await session.call_tool(name, args)
            if result.is_error:
                raise RuntimeError("Falló la herramienta MCP")
            event("MCP_TOOL", herramienta=name, resultado=content_text(result))

if __name__ == "__main__":
    asyncio.run(main())
