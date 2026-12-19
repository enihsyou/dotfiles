---
name: translate-readme
description: Sync changed Chinese README passages to English.
disable-model-invocation: true
---

Translate only the additions and edits from `git diff HEAD -- README.zh-CN.md` into the adjacent README.md. Mirror deletions.
