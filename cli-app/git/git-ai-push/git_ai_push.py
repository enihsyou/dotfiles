"""Push to GitHub as Arapacati. Defaults to origin HEAD."""

import argparse
import base64
import json
import os
import re
import subprocess
import sys
import time
from http.client import HTTPSConnection, HTTPException
from pathlib import Path

import jwt
from keyring.errors import KeyringError

SERVICE = "git-ai-push/arapacati"


def credential(value=None):
    if sys.platform == "win32":
        from keyring.backends.Windows import WinVaultKeyring as Keyring
    elif sys.platform == "darwin":
        from keyring.backends.macOS import Keyring
    else:
        from keyring.backends.SecretService import Keyring

    store = Keyring()
    if value is not None:
        if sys.platform == "win32":
            # Pack two ASCII bytes per UTF-16 unit to fit the 2560-byte credential limit.
            value = (value + " " * (len(value) % 2)).encode("ascii").decode("utf-16-le")
        store.set_password(SERVICE, "arapacati", value)
    stored = store.get_password(SERVICE, "arapacati")
    if stored and sys.platform == "win32":
        return stored.encode("utf-16-le").decode("ascii").rstrip()
    return stored


def api(path, token, data=None):
    conn = HTTPSConnection("api.github.com", timeout=20)
    try:
        conn.request("POST" if data else "GET", path, json.dumps(data) if data else None, {
            "Authorization": f"Bearer {token}", "User-Agent": "git-ai-push",
            "Content-Type": "application/json",
        })
        response = conn.getresponse()
        if response.status not in (200, 201):
            raise ValueError(f"GitHub {path} returned HTTP {response.status}")
        return json.load(response)
    finally:
        conn.close()


def authenticate(raw):
    app_id, pem = json.loads(raw)
    now = int(time.time())
    token = jwt.encode({"iat": now - 60, "exp": now + 540, "iss": app_id}, pem, algorithm="RS256")
    if api("/app", token)["slug"] != "arapacati":
        raise ValueError("expected the Arapacati GitHub App")
    return token


def push(args):
    if not re.fullmatch(r"[\w.][\w.-]*", args.remote, re.ASCII):
        raise ValueError("provide a configured remote name")
    remote = ["remote", "get-url", "--push", "--all", args.remote]
    urls = subprocess.check_output(["git", *remote], text=True).splitlines()
    match = len(urls) == 1 and re.fullmatch(
        r"(?:https://github\.com/|ssh://git@github\.com/|git@github\.com:)"
        r"([\w-]+)/([\w.-]+?)(?:\.git)?/?", urls[0], re.ASCII)
    if not match or match[2] in (".", ".."):
        raise ValueError("expected exactly one GitHub HTTPS or SSH push URL")
    owner, repo = match.groups()
    url = f"https://github.com/{owner}/{repo}.git"
    git = ["git", "-c", f"url.{url}.insteadOf={urls[0]}"]
    if subprocess.check_output([*git, *remote], text=True).splitlines() != [url]:
        raise ValueError("Git URL rewriting prevented direct GitHub HTTPS access")

    raw = credential()
    if not raw:
        raise ValueError("run git ai-push --import-key first")
    app = authenticate(raw)
    installation = api(f"/repos/{owner}/{repo}/installation", app)
    permissions = {"contents": "write"}
    if args.workflows:
        permissions["workflows"] = "write"
    result = api(f"/app/installations/{installation['id']}/access_tokens", app,
                 {"repositories": [repo], "permissions": permissions})
    token = result["token"]
    if args.check:
        repos = api("/installation/repositories", token)
        name = f"{owner}/{repo}"
        if repos["total_count"] != 1 or repos["repositories"][0]["full_name"].lower() != name.lower():
            raise ValueError("unexpected repository access")
        print(f"arapacati[bot] -> {name} ({', '.join(permissions)}: write)")
        return 0

    encoded = base64.b64encode(f"x-access-token:{token}".encode()).decode()
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_TRACE")}
    env.pop("GIT_CURL_VERBOSE", None)
    env.update(GIT_TERMINAL_PROMPT="0", AI_PUSH_AUTH=f"Authorization: Basic {encoded}")
    command = [
        *git, "-c", "credential.helper=", "-c", "http.extraHeader=",
        "-c", f"http.{url}.extraHeader=", "-c", "http.followRedirects=false",
        f"--config-env=http.{url}.extraHeader=AI_PUSH_AUTH",
        "push", "--no-recurse-submodules",
    ]
    if args.dry_run:
        command.extend(["--dry-run", "--no-verify"])
    if args.set_upstream:
        command.append("--set-upstream")
    if args.force_with_lease:
        command.append("--force-with-lease")
    command.extend(["--", args.remote, *(args.refspecs or ["HEAD"])])
    return subprocess.run(command, env=env).returncode


def main():
    parser = argparse.ArgumentParser(prog="git ai-push", description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--import-key", action="store_true", help="copy app-id and app.pem from ~/.config/gh-apps/arapacati into the OS credential store")
    mode.add_argument("--check", action="store_true", help="verify repository token scope without pushing")
    mode.add_argument("--dry-run", action="store_true", help="test Git push without hooks or ref updates")
    parser.add_argument("--workflows", action="store_true", help="also request workflows:write")
    parser.add_argument("--set-upstream", "-u", action="store_true")
    parser.add_argument("--force-with-lease", action="store_true")
    parser.add_argument("remote", nargs="?", default="origin")
    parser.add_argument("refspecs", nargs="*")
    args = parser.parse_args()
    try:
        if args.import_key:
            if credential() is not None:
                raise ValueError(f"{SERVICE} already exists")
            folder = Path.home() / ".config/gh-apps/arapacati"
            raw = json.dumps([(folder / "app-id").read_text().strip(), (folder / "app.pem").read_text()])
            authenticate(raw)
            if credential(raw) != raw:
                raise ValueError("credential verification failed")
            print(f"Stored {SERVICE}. Original files unchanged.")
            return 0
        return push(args)
    except (KeyringError, jwt.PyJWTError, OSError, HTTPException, ValueError, subprocess.CalledProcessError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
