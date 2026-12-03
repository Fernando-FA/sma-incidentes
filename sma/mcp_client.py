import sys
from contextlib import asynccontextmanager
from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client
from sma.config import ROOT

@asynccontextmanager
async def catalog_session():
    params = StdioServerParameters(command=sys.executable, args=[str(ROOT / "sma" / "catalogo.py")])
    async with stdio_client(params) as (reader, writer):
        async with ClientSession(reader, writer) as session:
            await session.initialize()
            yield session

def content_text(result):
    return "\n".join(c.text for c in result.content if hasattr(c, "text"))
