# Kimi Code CLI 操作指南

> **定位**：本项目运行时 skill 文件，供 Call My Kimi 本地 Agent 在需要调用 Kimi Code CLI 时读取。不是给 Claude Code 本身的 skill。
>
> **加载方式**：Agent 按需 `Read` 本文件，不常驻上下文。

## 何时读取

- 准备调用 `kimi` 命令前
- 需要选择交互/非交互模式时
- 需要设置权限模式（YOLO/Auto/Plan）时
- 排查 Kimi Code 执行失败原因时

## 检查是否能正常运行

执行以下命令验证 Kimi Code CLI 是否可用：

```bash
kimi --version
```

若返回版本号，说明 CLI 已正确安装并可运行。

## 核心启动命令

| 命令 | 作用 |
|---|---|
| `kimi` | 在当前目录启动交互式 TUI |
| `kimi --continue` / `-C` | 继续最近会话 |
| `kimi --prompt "..."` / `-p "..."` | **非交互执行单条指令，结果直接输出到终端** |
| `kimi --model <model>` / `-m <model>` | 指定模型别名 |
| `kimi --plan` | 以 Plan 模式启动 |
| `kimi --yolo` / `-y` | 自动批准普通工具调用 |
| `kimi --auto` | 完全自动模式，不再提问 |

## 非交互模式（Agent 首选）

Agent 调用 Kimi Code 应使用非交互模式，避免卡住终端：

```bash
kimi -p "Fix all ESLint errors in src/"
kimi -y -p "Refactor the auth module"
kimi --auto -p "Update README with new API examples"
```

## 权限模式

| 模式 | 说明 | 适用场景 |
|---|---|---|
| 默认 | 写操作、执行命令需确认 | 日常开发，安全优先 |
| YOLO (`--yolo`) | 自动批准普通工具调用 | 可信项目，减少打断 |
| Auto (`--auto`) | 所有审批自动处理 | CI、批处理、完全放手 |
| Plan (`--plan`) | 先只读探索，产出计划后等你确认 | 大范围重构 |

**注意**：YOLO 和 Auto 只在你信任的工作区使用。

## 常用 TUI 斜杠命令

Agent 通常不需要进入 TUI，但在交互场景下可用：

| 命令 | 作用 |
|---|---|
| `/new` / `/clear` | 新会话 |
| `/compact` | 压缩上下文，释放 token |
| `/yolo on` / `/auto on` / `/plan on` | 开启对应模式 |
| `/init` | 扫描代码库并生成 AGENTS.md |
| `/export` | 导出当前会话为 Markdown |
| `/status` | 显示版本、模型、工作目录、权限模式 |

## 数据存放

- Linux/macOS: `~/.kimi-code/`
- Windows: 用户目录下
- 可通过环境变量 `KIMI_CODE_HOME` 迁移

## 安全约束

- 不要在不信任的项目使用 `--auto`
- 不要通过 `-p` 传递敏感信息到不可信的 Kimi Code 实例
- 执行 `git push`、删除文件等危险操作前需用户二次确认
