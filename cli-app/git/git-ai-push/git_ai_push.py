"""Run git push as the GitHub App selected by ai-push.app (default: arapacati).

Examples:
    # Use the same remote and refspec defaults as git push
    $ git ai-push
    $ git ai-push --dry-run origin HEAD
    $ git ai-push -u origin feature
    $ git ai-push --force-with-lease origin HEAD

    # One-time setup from this directory with a GitHub App private key
    $ uv run --no-project --with-editable . python setup/import_key.py 123456 /path/to/app.pem
    $ git config --global ai-push.app my-bot

    # Override for one repository or one push
    $ git config --local ai-push.app company-bot
    $ git -c ai-push.app=my-bot ai-push --dry-run
"""

import json
import os
import re
import subprocess
import sys
import time
from http.client import HTTPSConnection

import jwt


def main():
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_TRACE")}
    env.pop("GIT_CURL_VERBOSE", None)
    env.update(GIT_TERMINAL_PROMPT="0", GIT_ALLOW_PROTOCOL="https", GIT_ASKPASS="", SSH_ASKPASS="")
    return subprocess.call([
        "git",
        "-c", "url.https://github.com/.insteadOf=git@github.com:",
        "-c", "url.https://github.com/.insteadOf=ssh://git@github.com/",
        "-c", "credential.helper=",
        "-c", "credential.helper=ai-push",
        "-c", "core.askPass=",
        "-c", "credential.useHttpPath=true",
        "-c", "http.extraHeader=",
        "-c", "http.https://github.com/.extraHeader=",
        "-c", "http.followRedirects=false",
        "push", *sys.argv[1:],
    ], env=env)


def keyring():
    if sys.platform == "win32":
        from keyring.backends.Windows import WinVaultKeyring as Keyring
    elif sys.platform == "darwin":
        from keyring.backends.macOS import Keyring
    else:
        from keyring.backends.SecretService import Keyring
    return Keyring()


def app_jwt(raw):
    if sys.platform == "win32":
        # Windows stores two ASCII bytes per UTF-16 unit to fit the 2560-byte limit.
        raw = raw.encode("utf-16-le").decode("ascii")
    app_id, pem = json.loads(raw)
    now = int(time.time())
    return jwt.encode({"iat": now - 60, "exp": now + 540, "iss": app_id}, pem, algorithm="RS256")


def api(path, token, data=None):
    conn = HTTPSConnection("api.github.com", timeout=20)
    try:
        conn.request("POST" if data else "GET", path, json.dumps(data) if data else None, {
            "Authorization": f"Bearer {token}", "User-Agent": "git-ai-push",
            "Content-Type": "application/json",
        })
        response = conn.getresponse()
        if response.status not in (200, 201):
            sys.exit(f"GitHub {path} returned HTTP {response.status}")
        return json.load(response)
    finally:
        conn.close()


def credential():
    if sys.argv[1:] != ["get"]:
        return
    fields = dict(line.rstrip("\n").split("=", 1) for line in sys.stdin if "=" in line)
    if fields.get("protocol") != "https" or fields.get("host") != "github.com":
        sys.exit("git ai-push requires github.com")
    match = re.fullmatch(r"([\w-]+)/([\w.-]+?)(?:\.git)?/?", fields.get("path", ""), re.ASCII)
    if not match or match[2] in (".", ".."):
        sys.exit("expected a GitHub owner/repository")
    owner, repo = match.groups()
    slug = subprocess.check_output(
        ["git", "config", "--default", "arapacati", "--get", "ai-push.app"], text=True
    ).strip()
    raw = keyring().get_password(f"git-ai-push/{slug}", slug)
    if not raw:
        sys.exit(f"No key for {slug}. Run setup/import_key.py first")
    app = app_jwt(raw)
    installation = api(f"/repos/{owner}/{repo}/installation", app)
    permissions = {"contents": "write"}
    if installation["permissions"].get("workflows") == "write":
        permissions["workflows"] = "write"
    result = api(f"/app/installations/{installation['id']}/access_tokens", app,
                 {"repositories": [repo], "permissions": permissions})
    print("username=x-access-token")
    print("password=" + result["token"])
