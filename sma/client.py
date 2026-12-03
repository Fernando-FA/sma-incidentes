import argparse
import asyncio
import json
import os
from pathlib import Path
from sma.config import ROOT
from sma.transport import discover, send_task
from sma.log import event

async def main():
    parser = argparse.ArgumentParser(description="Cliente A2A de triaje TI")
    parser.add_argument("--url", default="http://127.0.0.1:9200")
    parser.add_argument("--file", type=Path, default=ROOT / "examples" / "incidente.txt")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--format", choices=["pretty", "json"], help="Salida legible o eventos JSON completos")
    parser.add_argument("--via", help="URL de transporte accesible; sustituye solo el endpoint de la ficha para acceso desde el host")
    args = parser.parse_args()
    if args.format:
        os.environ["LOG_FORMAT"] = args.format
    incident = args.file.read_text(encoding="utf-8")
    event("INCIDENT", texto=incident.strip())
    try:
        cards = await discover([args.url])
        card = next(iter(cards.values()))
        if args.via:
            card.supported_interfaces[0].url = args.via
        result = await send_task(card, incident)
    except Exception as exc:
        # No mostrar errores crudos de proveedores ni cabeceras.
        detail = str(exc) if isinstance(exc, (ValueError, RuntimeError)) else type(exc).__name__
        event("CLIENT_ERROR", detalle=detail)
        raise SystemExit(1) from None
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    event("FINAL_REPORT", resultado=result)

if __name__ == "__main__":
    asyncio.run(main())
