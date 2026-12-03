import sys
import urllib.request
for port in sys.argv[1:]:
    with urllib.request.urlopen(f"http://127.0.0.1:{int(port)}/.well-known/agent-card.json", timeout=2) as response:
        assert response.status == 200
