#!/usr/bin/env python3
"""Request a one-year aria2 certificate from the private Smallstep CA."""

import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


CA_URL = "https://pki.lan.kokomi.site"
FINGERPRINT = "de5208c0239ca4092eb5463cab189e323aef5e1480da06b04e789e614c5fa44c"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provisioner-password-file")
    args = parser.parse_args()
    os.umask(0o077)
    if not shutil.which("step"):
        subprocess.run(["brew", "install", "step"], check=True)
    step = shutil.which("step")
    root = Path(subprocess.check_output([step, "path"], text=True).strip()) / "certs/root_ca.crt"
    if not root.exists():
        subprocess.run([
            step, "ca", "bootstrap", "--ca-url", CA_URL,
            "--fingerprint", FINGERPRINT,
        ], check=True)
    hostname = subprocess.check_output(["hostname"], text=True).strip()
    local_name = subprocess.check_output(["scutil", "--get", "LocalHostName"], text=True).strip()
    interfaces = subprocess.check_output(["ifconfig"], text=True)
    # IPv6 interface zones belong in connection URLs, not certificate IP SANs.
    addresses = {ip.split("%", 1)[0] for ip in re.findall(r"^\s+inet6? (\S+)", interfaces, re.MULTILINE)}
    names = addresses | {hostname, local_name, f"{local_name}.local", "localhost"}
    state = Path.home() / ".local/share/aria2"
    state.mkdir(parents=True, exist_ok=True, mode=0o700)
    # Leave the current certificate and key intact if enrollment fails.
    with tempfile.TemporaryDirectory(dir=state) as directory:
        cert = Path(directory) / "aria2.crt.pem"
        key = Path(directory) / "aria2.key.pem"
        command = [
            step, "ca", "certificate", hostname, str(cert), str(key),
            "--ca-url", CA_URL, "--root", str(root),
            "--provisioner", "enihsyou@gmail.com", "--kty", "RSA", "--size", "2048",
            "--not-after", "8760h",
        ]
        for name in sorted(names):
            command.extend(["--san", name])
        if args.provisioner_password_file:
            command.extend(["--provisioner-password-file", args.provisioner_password_file])
        subprocess.run(command, check=True)
        cert.replace(state / cert.name)
        key.replace(state / key.name)
    print(f"Certificate and key saved to {state}")


if __name__ == "__main__":
    main()
