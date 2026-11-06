#!/usr/bin/env python3
"""Deploy the aria2 user LaunchAgent using certificates in ~/.local/share/aria2."""

import os
from pathlib import Path
import plistlib
import secrets
import shutil
import subprocess
import time


LABEL = "com.enihsyou.aria2"


def install_agent(label, arguments, state):
    agents = Path.home() / "Library/LaunchAgents"
    agents.mkdir(parents=True, exist_ok=True)
    path = agents / f"{label}.plist"
    domain = f"gui/{os.getuid()}"
    # SIGTERM lets aria2 save its session before replacing the service definition.
    loaded = subprocess.run(
        ["launchctl", "print", f"{domain}/{label}"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    ).returncode == 0
    if loaded:
        subprocess.run(["launchctl", "bootout", f"{domain}/{label}"], check=True)
        # bootout returns before launchd finishes removing the old service.
        while subprocess.run(
            ["launchctl", "print", f"{domain}/{label}"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        ).returncode == 0:
            time.sleep(0.1)
    definition = {
        "Label": label,
        "ProgramArguments": arguments,
        "WorkingDirectory": str(state),
        "RunAtLoad": True,
        "KeepAlive": True,
        "ThrottleInterval": 10,
        "EnvironmentVariables": {"HOME": str(Path.home())},
        "StandardOutPath": str(state / f"{label}.log"),
        "StandardErrorPath": str(state / f"{label}.log"),
    }
    path.touch(mode=0o600, exist_ok=True)
    path.chmod(0o600)
    path.write_bytes(plistlib.dumps(definition))
    subprocess.run(["launchctl", "bootstrap", domain, str(path)], check=True)


def main():
    os.umask(0o077)
    if not shutil.which("aria2c"):
        subprocess.run(["brew", "install", "aria2"], check=True)
    aria2 = shutil.which("aria2c")
    home = Path.home()
    state = home / ".local/share/aria2"
    state.mkdir(parents=True, exist_ok=True, mode=0o700)
    state.chmod(0o700)
    cert, key = state / "aria2.crt.pem", state / "aria2.key.pem"
    if not cert.is_file() or not key.is_file():
        raise SystemExit("Run system/macOS/request-aria2-certificate.py first.")
    # aria2 validates this config path before applying the CLI certificate override.
    config_cert = state / "aria2.pfx"
    if not config_cert.exists():
        config_cert.symlink_to(cert)
    secret = state / "rpc-secret"
    if not secret.exists():
        secret.write_text(secrets.token_urlsafe(32) + "\n")
    session = state / "aria2.session"
    session.touch(exist_ok=True)
    config = Path(__file__).resolve().parents[2] / "cli-app/aria2/aria2.conf"
    install_agent(LABEL, [
        aria2, f"--conf-path={config}", "--daemon=false",
        f"--dir={home / 'Downloads'}", f"--input-file={session}",
        f"--save-session={session}", f"--rpc-certificate={cert}",
        f"--rpc-private-key={key}", f"--rpc-secret={secret.read_text().strip()}",
    ], state)
    hostname = subprocess.check_output(["hostname"], text=True).strip()
    print(f"aria2: https://{hostname}:6800/jsonrpc")
    print(f"RPC secret: {secret} (not printed)")


if __name__ == "__main__":
    main()
