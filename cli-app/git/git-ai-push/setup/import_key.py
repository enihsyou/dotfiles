"""Import a GitHub App private key into the OS credential store."""

import json
import sys
from pathlib import Path

from git_ai_push import api, app_jwt, keyring

if len(sys.argv) != 3:
    sys.exit("usage: import_key.py <app-id> <private-key.pem>")

_, app_id, path = sys.argv
raw = json.dumps([app_id, Path(path).read_text(encoding="ascii")])
if sys.platform == "win32":
    raw = raw.ljust(len(raw) + len(raw) % 2).encode("ascii").decode("utf-16-le")

slug = api("/app", app_jwt(raw))["slug"]
service = f"git-ai-push/{slug}"
store = keyring()
if store.get_password(service, slug) is not None:
    sys.exit(f"{service} already exists")
store.set_password(service, slug, raw)
if store.get_password(service, slug) != raw:
    sys.exit("credential verification failed")
print(f"Stored {service}. Select with: git config --global ai-push.app {slug}")
