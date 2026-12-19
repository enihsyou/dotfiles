"""Check the shared agent entry points without reading personal memory."""

from pathlib import Path

root = Path(__file__).resolve().parents[1]
targets = (
    ".codex/AGENTS.md",
    ".claude/CLAUDE.md",
    ".agents/AGENTS.md",
    ".gemini/GEMINI.md",
    ".config/opencode/AGENTS.md",
    ".minimax/AGENTS.md",
    ".dsh/AGENTS.md",
)
for name in ("macos", "windows", "wsl2"):
    path = root / "profile" / f"dotbot-{name}.yaml"
    links = {line.strip() for line in path.read_text().splitlines()}
    for target in targets:
        if f"~/{target}: AGENTS.md" not in links:
            raise SystemExit(f"{path.name}: link ~/{target} to AGENTS.md")

for soul in (root / "personas").glob("*/SOUL.md"):
    entry = soul.with_name("CLAUDE.md")
    if (
        not entry.is_symlink()
        or entry.readlink() != Path("AGENTS.md")
        or not entry.is_file()
    ):
        raise SystemExit(f"{entry}: expected a relative symlink to AGENTS.md")

for name in ("README.md", "README.zh-CN.md"):
    header = (root / name).read_text().split("</p>", 1)[0]
    for link in ("README.md", "README.zh-CN.md"):
        if f'href="{link}"' not in header:
            raise SystemExit(f"{name}: restore the language link to {link}")
