"""Servidor MCP propio; stdout queda reservado al protocolo."""
import json
import re
import unicodedata
from mcp.server.mcpserver import MCPServer

mcp = MCPServer("Catálogo TI - Aseguradora Horizonte (ficticia)")
SERVICIOS = {
    "portal-emision": {
        "nombre": "Portal de emisión de pólizas",
        "criticidad": "alta",
        "procesos_dependientes": ["emisión de pólizas", "ventas por corredores"],
        "dependencias_tecnicas": ["api-polizas", "identidad", "base-polizas"],
        "responsable": "Equipo Emisión Digital",
        "alternativa_manual": False,
    },
    "portal-consultas": {
        "nombre": "Portal de consulta de pólizas",
        "criticidad": "media",
        "procesos_dependientes": ["consulta de documentos"],
        "dependencias_tecnicas": ["api-polizas", "identidad"],
        "responsable": "Equipo Canales Digitales",
        "alternativa_manual": True,
    },
}

def normalizar(texto):
    return "".join(c for c in unicodedata.normalize("NFD", texto.casefold())
                   if unicodedata.category(c) != "Mn")

@mcp.tool()
def buscar_servicio(consulta: str) -> str:
    """Busca servicios por nombre o identificador. Devuelve coincidencias del catálogo ficticio."""
    palabras = set(re.findall(r"[a-z0-9]+", normalizar(consulta))) - {"de", "el", "la", "los", "por"}
    encontrados = {k: v["nombre"] for k, v in SERVICIOS.items()
                  if palabras & set(re.findall(r"[a-z0-9]+", normalizar(k + " " + v["nombre"])))}
    return json.dumps({"servicios": encontrados}, ensure_ascii=False)

@mcp.tool()
def consultar_dependencias(servicio_id: str) -> str:
    """Consulta criticidad, procesos afectados, dependencias técnicas y responsable de un servicio."""
    return json.dumps({"servicio_id": servicio_id, **SERVICIOS[servicio_id]}
                      if servicio_id in SERVICIOS else {"error": "Servicio desconocido"},
                      ensure_ascii=False)

@mcp.resource("catalogo://servicios")
def catalogo() -> str:
    """Catálogo ficticio de servicios TI. No representa telemetría ni causas confirmadas."""
    return json.dumps(SERVICIOS, ensure_ascii=False)

if __name__ == "__main__":
    mcp.run()
