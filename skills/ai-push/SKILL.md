---
name: ai-push
description: Push Git commits to a GitHub remote with the Arapacati installation token. Use only when the user explicitly asks an AI assistant to perform git push.
---

Only on explicit request, run from the repository:

```sh
git ai-push origin HEAD
```

See `git ai-push -h` for options. Use `--workflows` when updating GitHub Actions workflows. Use only authorized refs and flags. Never obtain, print or embed the token yourself. If the command fails, stop and report it. Do not retry with another identity.
