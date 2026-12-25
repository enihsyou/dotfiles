---
name: homelab-service-update
description: 更新 HomeLab 中部署在 Docker 上的服务（拉取新镜像并重建容器）时使用。部署文件都在 Homelab 仓库的 service/<服务名>/ 下；镜像必须通过服务 Taskfile 的 task pull 走镜像站代理拉取，禁止直接 docker pull 或 docker compose pull。
---

部署文件在 `~/GitHub/Homelab/service/<服务名>/`，包含 `docker-compose.yml`、`Taskfile.yml`、`README.md` 以及被 Git 忽略的 `.env`。Docker 指向远程引擎，`docker context show` 应为 `kokomi`。

## 更新流程

1. 先读服务目录的 `Taskfile.yml`、`docker-compose.yml`、`README.md`：确认 compose 用到的环境变量、镜像 tag、是否固定主版本，以及 README 里的升级前置要求（例如 fleet 要求先备份数据库和 `.env`）。如果本次更新依赖仓库里的 compose/Taskfile 改动，先确保本地 Homelab 已拿到这些改动并看过 diff。
2. 检查 `.env`。`Taskfile.yml` 有 `dotenv: [".env"]` 或 `docker-compose.yml` 有 `${VAR:?...}` 时必须准备好，见下文「.env 缺失时」。
3. 在服务目录执行：

   ```sh
   task pull
   ```

   服务的 `pull` 任务调用根 `service/Taskfile.yml` 的 `pull-image`：Docker Hub 镜像从 `docker.sparkcr.cn/<image>` 拉取，GHCR 镜像从 `ghcr.sparkcr.cn/<path>` 拉取，再 `docker tag` 回原名、删除代理 tag，最后执行 `docker compose up -d --pull never`（部分服务带 `--build`）。只会重建镜像或配置有变化的容器，外部卷保留。
4. **镜像必须走代理，不要直接执行 `docker pull`**，也不要 `docker compose pull`、不带 `--pull never` 的 `docker compose up`，或绕过 Taskfile 用 `docker-pull-mirror` 单独拉镜像——代理地址和重标记逻辑统一由 Taskfile 维护。只有服务自己的 `pull` 任务已经写明其他拉取方式时（例如 homeassistant 从阿里云镜像仓库拉取），才按该 Taskfile 原样执行。
5. 升级时不要执行 `task init`：它只用于首次部署，会覆盖卷里的配置或凭据。没有 `pull` 任务的服务按自身 Taskfile/README 操作（例如 kazu 用 `task reload` 推送配置并重启）。

## .env 缺失时

`.env` 被 Homelab 的 `.gitignore` 忽略，不随仓库同步；运行数据、配置和凭据在 Docker 命名卷里，`.env` 通常只提供 compose 插值用的密码和令牌。

1. 先找原文件：原文件一般在 Windows 设备上（例如 kazu 的 `%LOCALAPPDATA%\KokomiNetwork\kazu\.env`，其他服务在 Windows 的 Homelab 仓库 `service/<服务名>/.env`）。
2. 找不到时从 Docker 运行环境重建：对照 `docker-compose.yml` 收集所有 `${VAR:?...}` / `${VAR}` 变量名，对每个相关容器执行：

   ```sh
   docker inspect <container> --format '{{range .Config.Env}}{{println .}}{{end}}'
   ```

   注意同一个 compose 变量可能被映射成不同容器的不同环境变量名（如 cli-proxy-api 的 `MANAGEMENT_KEY` 同时出现在多个容器里），也可能只出现在已停止的容器里（如 legacy profile 的 cpa-usage-keeper 对应的 `KEEPER_LOGIN_PASSWORD`），必要时同样检查已停止容器。
3. 如果某个变量在运行环境里也找不到，不要自行生成新值（可能与已有数据卷里的密码或配置不一致）；只报告缺失的变量名，向用户确认取值。
4. 只把值写入 `.env`，不要把密钥打印到终端、日志或回复里。写完后 `chmod 600 .env`（非 Windows），并确认 `.env` 仍被 `.gitignore` 忽略。可用 `docker compose config --quiet` 校验插值是否齐全；不要省略 `--quiet`，否则会输出含密钥的完整配置。

## 验证

- `docker ps` 确认相关容器为 Up，有 healthcheck 的等到 healthy。
- 能取版本号的服务直接进容器核对（如 `docker exec <container> <二进制> --version` 或启动日志首行），不要只凭 `task pull` 的退出码判断更新成功。
- `docker logs --tail 50 <container>` 检查启动错误、配置和插件加载是否正常；需要时确认管理入口或 API 仍可访问。
