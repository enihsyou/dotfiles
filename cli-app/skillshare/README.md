## 如何在另一个设备上使用 skillshare

skillshare-hub 仓库同时包含 `skills/`（第三方 vendored skills 与 `.metadata.json`）和 `extras/`，直接克隆到 skillshare 存储目录：

```bash
git clone https://github.com/enihsyou/skillshare-hub.git ~/.config/skillshare
skillshare init --no-git --no-copy --no-skill --targets universal --mode merge --source ~/.config/skillshare/skills --subdir '.'
```

在生成的 `~/.config/skillshare/config.yaml` 中加入 `git_root: root`，然后部署：

```bash
skillshare sync --all -g
```

个人 skills 和全局 `AGENTS.md` 由 dotfiles 的 dotbot 链接，不在 skillshare-hub 中。

更新第三方 vendored skills 在 hub 仓库中执行：

```bash
task vendor-update
```
