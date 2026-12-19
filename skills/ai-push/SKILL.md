---
name: ai-push
description: Push Git commits to a GitHub remote with the Arapacati installation token. Use only when the user explicitly asks an AI assistant to perform git push.
---

Only on explicit request, run the bundled script from the repository:

```sh
python <skill_base_dir>/scripts/git-push.py origin HEAD
```

See `--help` for options. Use only authorized refs and flags. Never obtain, print or embed the token yourself. If the script fails, stop and report it. Do not retry with another identity.
