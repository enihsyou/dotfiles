"""Import an Arapacati PEM from any location into the OS credential store."""

import json
import sys
from pathlib import Path

from git_ai_push import SERVICE, api, app_jwt, keyring

APP_ID = "4029389"

if len(sys.argv) != 2:
    sys.exit("usage: import_key.py <private-key.pem>")

store = keyring()
if store.get_password(SERVICE, "arapacati") is not None:
    sys.exit(f"{SERVICE} already exists")

raw = json.dumps([APP_ID, Path(sys.argv[1]).read_text(encoding="ascii")])
if sys.platform == "win32":
    raw = raw.ljust(len(raw) + len(raw) % 2).encode("ascii").decode("utf-16-le")
if api("/app", app_jwt(raw))["slug"] != "arapacati":
    sys.exit("expected the Arapacati GitHub App")
store.set_password(SERVICE, "arapacati", raw)
if store.get_password(SERVICE, "arapacati") != raw:
    sys.exit("credential verification failed")
print(f"Stored {SERVICE}. Original file unchanged.")
