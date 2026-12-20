"""Run git commit with an Assisted-by trailer for the active T3 model and harness.

Examples:
    # Default: uses the configured Git user as Author and derives the root T3 thread's model/harness
    $ git ai-commit -m "feat: add retry logic"
    Author: 九条涼果 <enihsyou@gmail.com>

        feat: add retry logic

        Assisted-by: Gemini 4 Neon (Antigravity)

    # Use current subagent thread identity instead of walking up to the root thread
    $ git ai-commit --self -m "fix: handle empty payload"

    # Override model/harness or the full trailer value explicitly
    $ git ai-commit --model claude-opus-4-6 --harness claudeAgent -m "refactor: simplify parser"
    $ git ai-commit --assisted-by "GPT-6.2 Sol (Codex)" -m "docs: update usage"

    # Amend while preserving existing trailers and deduplicating Assisted-by
    $ git ai-commit --amend -m "feat: refine retry backoff"
"""

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

FAMILIES = {
    "gpt": "GPT", "gemini": "Gemini", "claude": "Claude", "minimax": "MiniMax",
    "deepseek": "DeepSeek", "mai": "MAI", "mimo": "MiMo", "subq": "SubQ",
}
HARNESSES = {
    "codex": "Codex", "claudeAgent": "Claude Code", "antigravity": "Antigravity",
    "opencode": "OpenCode", "cursor": "Cursor", "kiro": "Kiro", "muse": "Muse Code", "pi": "Pi",
    "acpRegistry_minimax_code": "MiniMax Code",
    "acpRegistry_dsh": "DeepSeek Harness",
}


def format_model(model):
    model = model.strip()
    if model.startswith("[") and model.endswith("]"):
        try:
            items = json.loads(model)
            if isinstance(items, list) and items and isinstance(items[-1], str):
                model = items[-1].strip()
        except json.JSONDecodeError:
            pass
    model = model.split("#", 1)[0].strip()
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


def t3_provider_display_name(instance):
    home = Path(os.getenv("T3CODE_HOME") or Path.home() / ".t3")
    settings = home / "userdata" / "settings.json"
    try:
        data = json.loads(settings.read_text(encoding="utf-8"))
        name = data.get("providerInstances", {}).get(instance, {}).get("displayName", "")
        return name.strip()
    except (OSError, json.JSONDecodeError, AttributeError):
        return ""


def format_harness(instance):
    if instance in HARNESSES:
        return HARNESSES[instance]
    base = instance.partition("_")[0]
    if base in ("codex", "claudeAgent", "antigravity"):
        return HARNESSES[base]
    if display := t3_provider_display_name(instance):
        return display
    if instance.startswith("acpRegistry_"):
        return " ".join(w.capitalize() for w in instance.removeprefix("acpRegistry_").split("_") if w)
    return instance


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
    raise RuntimeError("Cannot find t3. Pass --assisted-by or both --model and --harness.")


def thread_config(use_self):
    tid = os.getenv("T3CODE_THREAD_ID")
    if not tid:
        raise RuntimeError("Missing T3CODE_THREAD_ID. Pass --assisted-by or both --model and --harness.")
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
                    "Inspect the upstream thread with t3_thread_read and pass --assisted-by, or use --self."
                )
            break
        tid = thread["parentThreadId"]
    return read("configure")


def assisted_by(args):
    if args.assisted_by is not None:
        return args.assisted_by
    if not (args.model and args.harness):
        config = thread_config(args.self)
        args.model = args.model or config["model"]
        args.harness = args.harness or config["instanceId"]
    return f"{format_model(args.model)} ({format_harness(args.harness)})"


def git_output(*args):
    result = subprocess.run(["git", *args], capture_output=True, encoding="utf-8")
    if result.returncode:
        raise RuntimeError(f"git {args[0]} failed (exit {result.returncode}), output withheld")
    return result.stdout.rstrip("\r\n")


def commit(assistant, args):
    command = [
        "git", "-c", "trailer.ifExists=addIfDifferent",
        "-c", "trailer.assisted-by.ifExists=addIfDifferent",
        "commit",
    ]
    # Replacing the message on amend would discard the original trailers.
    flags = args[:args.index("--")] if "--" in args else args
    if "--amend" in flags and any(
        arg.startswith(("-m", "--message=")) or arg == "--message" for arg in flags
    ):
        trailers = git_output("show", "-s", "--format=%(trailers:only,unfold)", "HEAD")
        command.extend(f"--trailer={line}" for line in trailers.splitlines())
    command.append(f"--trailer=Assisted-by: {assistant}")
    return subprocess.run([*command, *args]).returncode


def main():
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    parser.add_argument("--assisted-by")
    parser.add_argument("--model")
    parser.add_argument("--harness")
    parser.add_argument("--self", action="store_true")
    args, passthrough = parser.parse_known_args()
    try:
        assistant = assisted_by(args)
        if not assistant.strip() or any(c in assistant for c in "\r\n"):
            parser.error("Assisted-by value must be nonempty and single-line")
        return commit(assistant, passthrough)
    except (RuntimeError, OSError, subprocess.CalledProcessError, json.JSONDecodeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    raise SystemExit(main())
