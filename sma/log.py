import json
import sys

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
from datetime import datetime, timezone

def event(kind: str, **data):
    print(json.dumps({"time": datetime.now(timezone.utc).isoformat(), "event": kind, **data},
                     ensure_ascii=False), flush=True)
