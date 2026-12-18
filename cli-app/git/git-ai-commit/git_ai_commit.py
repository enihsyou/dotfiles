"""Run git commit with a T3 author and the configured Git user as co-author."""

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

AUTHOR_EMAIL = "292837902+arapacati[bot]@users.noreply.github.com"
FAMILIES = {
    "gpt": "GPT", "gemini": "Gemini", "claude": "Claude", "minimax": "MiniMax",
    "deepseek": "DeepSeek", "mai": "MAI", "mimo": "MiMo", "subq": "SubQ",
}
HARNESSES = {
    "codex": "Codex", "claudeAgent": "Claude Code", "antigravity": "Antigravity",
    "opencode": "OpenCode", "cursor": "Cursor", "kiro": "Kiro", "muse": "Muse Code", "pi": "Pi",
}


def format_model(model):
    model = model.rsplit("/", 1)[-1].strip()
    model = re.sub(r"^m:[^:]+:|:v:.*$", "", model)
    model = re.sub(r"(\s*(?:\[1m\]|\(latest\)|-(?:free|low|medium|high|xhigh|thinking)))+$",
                   "", model, flags=re.I)
    words = model.replace("-", " ").split()
    if not words:
        raise RuntimeError("Missing model name")
    family = FAMILIES.get(words[0].lower())
    words = [word.capitalize() if word.islower() else word for word in words]
    if family:
        words[0] = family
    if family == "Claude" and len(words) >= 4 and words[2].isdigit() and words[3].isdigit():
        words[2:4] = [".".join(words[2:4])]
    if family == "GPT" and len(words) > 1:
        end = 3 if words[2:3] == ["Codex"] else 2
        words[:end] = ["-".join(words[:end])]
    if family == "MiMo":
        return "-".join(words)
    return " ".join(words)


def format_harness(instance):
    base = instance.partition("_")[0]
    if base in ("codex", "claudeAgent", "antigravity"):
        return HARNESSES[base]
    return HARNESSES.get(instance, instance)


def find_t3():
    cli = os.getenv("T3CODE_CLI_PATH") or shutil.which("t3")
    if cli:
        return cli
    home = os.getenv("T3CODE_HOME")
    if home:
        for name in (("t3.exe", "t3.cmd") if os.name == "nt" else ("t3",)):
            path = Path(home, "bin", name)
            if path.is_file():
                return str(path)
    raise RuntimeError("Cannot find t3. Pass --author-name or both --model and --harness.")


def thread_config(use_self):
    tid = os.getenv("T3CODE_THREAD_ID")
    if not tid:
        raise RuntimeError("Missing T3CODE_THREAD_ID. Pass --author-name or both --model and --harness.")
    cli = find_t3()

    def read(action, *flags):
        output = subprocess.check_output([cli, "thread", action, tid, *flags, "--json"])
        return json.loads(output)

    while not use_self:
        thread = read("show", "--messages", "0")["thread"]
        if thread.get("relationshipToParent") != "subagent":
            if upstream := thread.get("delegatedFrom"):
                raise RuntimeError(
                    f"delegatedFrom: {json.dumps(upstream, ensure_ascii=False)}. "
                    "Inspect the upstream thread with t3_thread_read and pass --author-name, or use --self."
                )
            break
        tid = thread["parentThreadId"]
    return read("configure")


def author_name(args):
    if args.author_name is not None:
        return args.author_name
    if not (args.model and args.harness):
        config = thread_config(args.self)
        args.model = args.model or config["model"]
        args.harness = args.harness or config["instanceId"]
    return f"{format_model(args.model)} - {format_harness(args.harness)}"


def git_output(*args):
    result = subprocess.run(["git", *args], capture_output=True, encoding="utf-8")
    if result.returncode:
        raise RuntimeError(f"git {args[0]} failed (exit {result.returncode}), output withheld")
    return result.stdout.rstrip("\r\n")


def commit(author, args):
    name = git_output("config", "--get", "user.name")
    email = git_output("config", "--get", "user.email")
    if not name.strip() or not email.strip() or any(c in name + email for c in "\r\n"):
        raise RuntimeError("Configure a nonempty, single-line Git user name and email")
    command = [
        "git", "-c", "trailer.ifExists=addIfDifferent",
        "-c", "trailer.co-authored-by.ifExists=addIfDifferent",
        "commit", f"--author={author} <{AUTHOR_EMAIL}>", "--no-gpg-sign",
    ]
    # Replacing the message on amend would discard the original trailers.
    flags = args[:args.index("--")] if "--" in args else args
    if "--amend" in flags and any(
        arg.startswith(("-m", "--message=")) or arg == "--message" for arg in flags
    ):
        trailers = git_output("show", "-s", "--format=%(trailers:only,unfold)", "HEAD")
        command.extend(f"--trailer={line}" for line in trailers.splitlines())
    command.append(f"--trailer=Co-Authored-By: {name} <{email}>")
    return subprocess.run([*command, *args]).returncode


def main():
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    parser.add_argument("--author-name")
    parser.add_argument("--model")
    parser.add_argument("--harness")
    parser.add_argument("--self", action="store_true")
    args, passthrough = parser.parse_known_args()
    try:
        author = author_name(args)
        if not author.strip() or any(c in author for c in "\r\n<>"):
            parser.error("Author must be nonempty and contain no newline or angle bracket")
        return commit(author, passthrough)
    except (RuntimeError, OSError, subprocess.CalledProcessError, json.JSONDecodeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    raise SystemExit(main())
