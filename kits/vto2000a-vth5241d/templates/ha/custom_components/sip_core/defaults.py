import json
from pathlib import Path
# Deployment-private file; never served by the static frontend.
sip_config = json.loads(Path("/config/jarvis-sip-pilot/browser-config.json").read_text())
