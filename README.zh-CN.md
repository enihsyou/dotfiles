# enihsyou's dotfiles

<p align="center">
  <a href="README.md">English</a> •
  <a href="README.zh-CN.md">简体中文 (Simplified Chinese)</a>
</p>

这是一个用来管理个人 dotfiles 的项目，适配了过去和现在用于开发的 Linux, Container, macOS, iPad 和 Windows 系统，也包含一些个人使用经验和魔法操作的记录。除了传统的系统与工具配置文件外，现在也作为 AI 时代个人上下文与工作流资产的统一仓库（如共享的 `AGENTS.md`、`skills/` 和 `personas/`）。

## 如何使用

> 前置需求，安装了 Git 和 Python

`dotbot` 让一切变得更简单，我的意思是只需要三条命令。

```shell
git clone https://github.com/enihsyou/dotfiles.git ~/.dotfiles
cd ~/.dotfiles
./install
```

如果在 Windows 上，需要使用 PowerShell 脚本。

```powershell
git clone https://github.com/enihsyou/dotfiles.git ~/.dotfiles
cd ~\.dotfiles
powershell -ExecutionPolicy Bypass -File install.ps1
```

## 如何开发

- 多数配置假设本项目放在 `~/.dotfiles` 目录下，纯文本的配置文件不一定能访问环境变量，所以最好遵守这个约定
- 一些文件由 `Taskfile.yml` 生成, 请勿手动编辑
- AI 相关资产统一放在仓库根目录下：
  - `AGENTS.md`：所有 AI Agent 共享的全局指令，由 dotbot 链接到各工具配置目录
  - `skills/`：个人自定义 Agent Skills
  - `personas/`：人格设定、记忆与世界书目录（跨平台随 dotfiles 同步）

## 背景信息

对 dotfiles 管理工具我有一些要求：

- 能够在不同的系统上使用，主要是 Linux, macOS 和 Windows
- 能在编辑器里快速编辑并通过 Git 分享，目录布局清晰
- 不止管理 HOME 下的文件，还包括 CLI、GUI 程序以及一些经验配置
- 不要求 DRY，可读性胜过简洁性，文件内容所见即所得

最初的版本是 fork 自 [holman/dotfiles][4]，在比较了[多种][1]开源社区的实现方案后，
目前选择了 [dotbot][2] 作为 dotfiles 管理工具。

> 还了解到有 [chezmoi][3] 这个工具，但它的目录布局我很不喜欢，
> 它提供的额外功能如加密、动态模板、安装钩子我用不上；
> 反而功能清单里模板、终端补全、文件初始化完全是它软件设计带来的复杂性。
> 尽管它带来了灵活性和可重用性，但牺牲了可读性和可维护性

[1]: https://dotfiles.github.io/utilities/
[2]: https://github.com/anishathalye/dotbot
[3]: https://github.com/twpayne/chezmoi
[4]: https://github.com/holman/dotfiles

## 关于 Git 子模块

很容易注意到仓库里的 `dotbot` 目录其实是个 Git 子模块，这是使用该工具必须的前置条件。
这里列出一些对子模块常见的操作命令，其实都是 `install` 脚本里的内容。

```shell
# 在 Git status 提示子模块存在变化时执行
git -C dotbot submodule sync --quiet --recursive
git submodule update --init --remote --recursive dotbot
```
