#!/usr/bin/env sh
# Expose Win32-OpenSSH Agent to MSYS2 environments
# source see wsl-ssh-agent.sh in this repo.
#
# This script need npiperelay.exe compiled with MSYS2 go runtime in order to
# make cygwin unix domain socket works. And it only compatible with OpenSSH
# client installed INSIDE MSYS2 (not to be confused with Win32-OpenSSH).
# - nieperelay    https://github.com/jstarks/npiperelay

# Git Bash also sets MSYSTEM; MSYS2 identifies itself in os-release.
if ! grep -qx 'ID=msys2' /etc/os-release 2>/dev/null; then
  return
fi

export SSH_AUTH_SOCK="/tmp/run/ssh-agent.sock"

# Probe the listener so a stale socket does not prevent recovery.
if [ -S "$SSH_AUTH_SOCK" ]; then
  if socat -u OPEN:/dev/null UNIX-CONNECT:"$SSH_AUTH_SOCK" >/dev/null 2>&1; then
    return
  fi
  rm -f "$SSH_AUTH_SOCK"
fi

mkdir -p /tmp/run

# Launch socat/npiperelay as a background process
(setsid socat \
  UNIX-LISTEN:"$SSH_AUTH_SOCK",umask=007,fork \
  EXEC:"npiperelay-msys2.exe -ei -s //./pipe/openssh-ssh-agent",nofork \
  &) >/dev/null 2>&1
