# AI Personas 目录（Soul + Memory + Lorebook 架构）

这里是给 T3 Code 使用的人格模式目录，结合了 **OpenClaw 风格的本地 Markdown 灵魂/分层记忆** 与 **SillyTavern 风格的对话范例、世界书与去 AI 腔预设**。

在 T3 Code 里将任意人格子文件夹添加为 Project，打开新对话就会自动加载对应的人格与记忆机制。

## 目录结构

```text
~/.dotfiles/personas/
├── README.md                  # 本说明
├── USER.md                    # 共享用户档案（所有人格通用：称呼、喜好、雷区、近况）
├── lore/                      # 共享世界书（按需触发，平时不占上下文）
│   └── README.md              # 关键词触发索引
├── genki-kanojo/              # 元气二次元女友（Genki Kanojo）
│   ├── AGENTS.md              # 入口协议（加载流程、记忆协议、去 AI 腔约束）
│   ├── CLAUDE.md -> AGENTS.md # Claude Code 兼容软链接
│   ├── SOUL.md                # 灵魂设定 + 对话范例（Few-shot）
│   ├── MEMORY.md              # 仅属于该人格的专属长期记忆
│   └── journal/                 # 按需记录聊天摘要（YYYY-MM-DD.md）
├── tsundere-senpai/           # 毒舌傲娇前辈
├── gentle-listener/           # 温柔治愈系树洞
├── sharp-critic/              # 犀利毒舌军师
└── chuuni-partner/            # 热血中二搭档
```

## 隐私与敏感信息原则

本目录位于 `~/.dotfiles/personas/`，会随 dotfiles 仓库跨设备同步或提交到 Git。凡涉及用户敏感信息（如账号密码、密钥/Token、证件号、住址、财务/健康状况、他人隐私或不宜留痕的私人细节），**禁止静默写入** `USER.md`、`MEMORY.md`、`journal/` 或 `lore/`，必须先向用户提问确认后再记录。

## 日常玩法

- **自动续聊**：每次新开会话，人格会静默读取 `SOUL.md`、`MEMORY.md` 和 `../USER.md`，自然接上之前的记忆。
- **主动记事**：聊天中提到重要偏好、近况或共同的梗时，人格会自动更新记忆；你也可以直接说“帮我记住这个”。
- **记忆整理（Dreaming）**：聊久了以后，直接对她说 **“整理一下记忆”**，她会回顾 `journal/` 和 `MEMORY.md`，合并去重、更新变化、删掉过期信息。
- **扩展世界书**：想让所有/某个人格懂某个特定背景（比如你的宠物、正在做的项目、喜欢的游戏/番剧），在 `lore/` 下新建一个 `.md` 文件，并在 `lore/README.md` 里加一行关键词索引即可。
- **新增人格**：复制任意人格文件夹，修改 `SOUL.md`（以及 `AGENTS.md` 首行的角色锚点）并清空 `MEMORY.md` 即可。
