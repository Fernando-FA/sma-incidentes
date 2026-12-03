import argparse
import asyncio
import json
from pathlib import Path
from sma.config import ROOT
from sma.transport import discover, send_task

async def main():
    parser = argparse.ArgumentParser(description="Cliente A2A de triaje TI")
    parser.add_argument("--url", default="http://127.0.0.1:9200")
    parser.add_argument("--file", type=Path, default=ROOT / "examples" / "incidente.txt")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--via", help="URL de transporte accesible; sustituye solo el endpoint de la ficha para acceso desde el host")
    args = parser.parse_args()
    cards = await discover([args.url])
    card = next(iter(cards.values()))
    if args.via:
        card.supported_interfaces[0].url = args.via
    result = await send_task(card, args.file.read_text(encoding="utf-8"))
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.loads(result["artefacto"])["texto"])

if __name__ == "__main__":
    asyncio.run(main())
