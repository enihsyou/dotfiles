---
name: ai-push
description: Push Git commits with the GitHub App selected by ai-push.app (default arapacati). Use only when the user explicitly asks an AI assistant to perform git push.
---

Only on explicit request, run from the repository:

```sh
git ai-push origin HEAD
```

Arguments pass through to `git push`. Use only authorized refs and flags. Never obtain, print or embed the token yourself. If the command fails, stop and report it. Do not retry with another identity.
