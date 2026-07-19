# Call My Kimi

本地 Agent 服务，让用户通过手机飞书私聊机器人发送自然语言命令，本地 Agent 调用 Kimi Code CLI 打开 `workspace/` 下指定项目并执行代码修改，最后将结果回传到飞书。用户确认后回复「推送」执行 `git push`。

## 环境约束

- Python 版本：3.12+
- Python 解释器：本项目所有 Python 命令必须使用 `E:\\conda-namespace\\envs\\langGraph\\python.exe`
- 包管理：pip + requirements.txt
- 测试：pytest

## 架构概览

```
手机飞书私聊 → 飞书开放平台 → WebSocket 长连接 → 本地 Agent
                                                     ↓
                    解析命令 → LLM 判断/选择工具 → 调用 Kimi Code Server → 飞书回复
```

核心组件：

| 组件 | 职责 |
|---|---|
| `FeishuAdapter` | 飞书 WebSocket 接收/发送消息，白名单校验，媒体下载 |
| `QQAdapter` | QQ Bot WebSocket 接收/发送消息，媒体下载；私有化个人使用，不限制白名单 |
| `KimiCodeAdapter` | 通过 Kimi Code Server REST API 执行代码任务 |
| `KimiServerClient` | Kimi Code Server REST API 客户端 |
| `KimiServerManager` | 启动/停止本地 Kimi Code Server 进程 |
| `AgentOrchestrator` | 编排 Agent、工具、状态、LLM，处理两种模式切换 |
| `LLMClient` | 基于 LiteLLM 统一调用 LLM（ask/chat/chat_with_tools） |
| `CommandParser` | 从自然语言提取项目名与任务 |
| `TaskPlanner` | 判断任务简单/复杂（旧逻辑，保留兼容） |
| `Executor` | 编排执行流程，收集 Git diff，格式化输出 |
| `GitOperator` | 执行 `git status` / `git diff` / `git push` |
| `StateManager` | 管理用户 pending 计划、最近项目、Kimi 会话 |
| `Agent` | 轻量 ReAct 工具调用循环 |
| `ToolRegistry` | 工具注册与执行 |
| `ConversationMemory` | 单用户 LLM 对话历史 |
| `UserConfirmation` | 危险操作确认管理 |
| `PromptCatalog` | 多语言提示词目录（`src/i18n/prompts/`），按语言维护 Markdown 文件 |
| `ContextManager` | 上下文监控、预警与压缩 |

## 文档目录

### 设计

- [设计总览](docs/design/overview.md) — 需求摘要、核心能力、安全设计、扩展性
- [架构设计](docs/design/architecture.md) — 组件职责、数据流、执行策略、错误处理
- [Kimi 直连模式功能说明](docs/design/kimi-direct-mode.md) — 数字序号选择、图片/视频支持、临时文件清理
- [Kimi 直连模式会话管理](docs/design/kimi-session-management.md) — 新建/切换/恢复 Kimi 会话，历史会话持久化
- [上下文管理功能](docs/design/context-management.md) — 上下文监控、预警、压缩功能说明

### 开发

- [开发计划](docs/development/plan.md) — 技术栈、全局约束、任务列表（初版已完成）

### 历史参考

- `docs/superpowers/specs/2026-06-21-call-my-kimi-design.md` — 初版设计文档
- `docs/superpowers/plans/2026-06-21-call-my-kimi.md` — 初版实现计划
- `docs/superpowers/specs/2026-06-23-kimi-direct-mode-design.md` — Kimi 直连模式设计

### 运行时技能与踩坑记录

- [kimi-code skill](skills/kimi-code.md) — 项目运行时调用 Kimi Code CLI 的参考指南，按需读取
- [os-commands skill](skills/os-commands.md) — 项目运行时调用 OS 级文件/命令工具的参考指南，按需读取
- [飞书 SDK 注意事项](docs/development/feishu-sdk-notes.md) — 与飞书 SDK 交互时的踩坑记录与开发规范，**必读**
- [上下文管理功能](docs/design/context-management.md) — 上下文监控、预警、压缩功能说明（含 2026-07-12 预警流程优化）

### 配置

- [config.yaml.example](config.yaml.example) — 配置文件示例

### 源码

- [src/main.py](src/main.py) — 服务入口
- [src/config.py](src/config.py) — 配置模型
- [src/adapters/](src/adapters/) — 平台/AI 工具适配器
- [src/core/](src/core/) — 解析、规划、执行、Git、状态管理
- [src/llm/](src/llm/) — LLM 客户端
- [src/models/](src/models/) — 数据模型
- [src/agent/](src/agent/) — ReAct Agent + 工具注册 + 记忆 + 确认
- [src/tools/](src/tools/) — 工具实现（含 OS 工具、上下文工具、Git 工具、Kimi 工具等约 18 个）
- [src/utils/](src/utils/) — 日志 + 安全工具
- [src/i18n/](src/i18n/) — 多语言提示词目录（`prompts/zh.md` / `prompts/en.md`）

## 快速导航

| 目标 | 位置 |
|---|---|
| 启动服务 | `E:\\conda-namespace\\envs\\langGraph\\python.exe -m src.main`（通过 `platform.active` 选择 feishu/qq） |
| 运行测试 | `E:\\conda-namespace\\envs\\langGraph\\python.exe -m pytest` |
| 安装依赖 | `E:\\conda-namespace\\envs\\langGraph\\python.exe -m pip install -r requirements.txt` |
| 需求来源 | [需求.md](需求.md) |

## 维护指南

1. 新增平台：实现 [`PlatformAdapter`](src/adapters/base.py) 接口，在 `src/config.py` 的 `PlatformConfig` 与 `SecurityConfig` 中增加对应子模型，并在 `src/main.py` 的工厂分支中按 `cfg.platform.active` 注册
2. 新增 AI 工具：实现 [`CodeAssistantAdapter`](src/adapters/base.py) 接口
3. 调用 Kimi Code CLI 前，按需读取 [kimi-code skill](skills/kimi-code.md)
4. 调用 OS 级工具前，按需读取 [os-commands skill](skills/os-commands.md)
5. 修改配置模型：同步更新 [config.yaml.example](config.yaml.example)
6. 新增或修改用户可见文案 / LLM 提示词 / 命令关键词时，同步更新 `src/i18n/prompts/zh.md` 与 `src/i18n/prompts/en.md` 中相同 key
7. 设计文档更新在 `docs/design/` 下维护，初版历史保留在 `docs/superpowers/`
8. 文档超过 150 行时按模块拆分，并更新本文档的导航链接
