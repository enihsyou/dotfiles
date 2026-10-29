---
name: ai-commit
description: Create a scoped Git commit with the root agent's AI author identity and a privately resolved real-user co-author.
---

# AI Commit

The delegated agent owns inspection, message generation, staging, commit and
verification. Return the result to the main agent; do not delegate again.

## Author

Use the supplied root author name: `<Root Model Name> - <Root Harness Name>`.
For example, a `gpt-6.1-sol` Codex root uses `GPT-6.1 Sol - Codex`, including
when the executor is Claude Code + MiniMax. If constructing the name from root
fields, use the model's display name and remove `[1m]` / `(latest)` suffixes.
For a Codex root, pass `--root-rollout <path>` instead of `--author-name` to
read the model from the root rollout's final `turn_context.payload.model`.
The script formats it as `<Model Display Name> - Codex`. Use `Root/current
rollout` in the main agent or the supplied `Root rollout` in a child; never
pass the child's `Current rollout`. Obtain missing root identity fields before
committing; do not use the executor's identity as a substitute.

The script supplies the Arapacati email
`292837902+arapacati[bot]@users.noreply.github.com`, `--no-gpg-sign`, and the
repository-configured user's `Co-Authored-By` trailer.

## Execute

Use two Shell invocations for an ordinary commit:

1. Combine `git status --short` and relevant diffs. For staged-only requests,
   inspect `git diff --cached`; for explicit paths, also inspect their worktree
   diff. Derive the commit message unless supplied. Resolve any mismatch between
   the requested scope and staged content, preserving unrelated changes.
2. Stage only authorized paths when needed, then run the script from the target
   repository. Stop if staging fails. For staged-only requests, do not run
   `git add`. Run `git diff --cached --check` after staging or when whitespace
   risk is apparent.

Commit the current index:

```text
uv run --no-project <skill-dir>/scripts/git-commit.py --author-name "GPT-6.1 Sol - Codex" --message "Commit subject"
```

Replace `<skill-dir>` with this skill's absolute directory. Append `--dry-run`
to run without creating a commit or changing the index.

## Privacy and results

The script privately resolves the real user and verifies the recorded author,
committer and co-author. Use its sanitized JSON instead of separate metadata
queries.

- **Do not query `git config user.name` / `git config user.email` through
  ToolCall or Shell, or pass their values through agent messages.** Leave these
  lookups inside the script.
- **Do not expose raw commit messages/trailers, committer identities, full Git
  config or captured subprocess output during verification or diagnosis.**
- Report hash, subject, scope and failed verification flags. If a commit was
  created before verification failed, report its hash; do not retry the commit.
- Push only when explicitly requested, using `ai-push`, and include its result.
