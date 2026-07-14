# Call My Kimi 架构设计

## 总体架构

```
手机飞书私聊 → 飞书开放平台 → WebSocket 长连接 → 本地 Agent
                                                     ↓
                    解析命令 → LLM 判断/选择工具 → 调用 Kimi Code → 飞书回复
```

采用本地常驻服务 + 飞书 WebSocket 长连接，无需公网 IP 或内网穿透。

支持 Kimi 直连模式：用户表达「直接跟 Kimi 说」意图后，Agent 进入挂机状态，消息直接转发给 Kimi Code Server。

## 核心组件

| 组件 | 文件 | 职责 |
|---|---|---|
| `PlatformAdapter` | `src/adapters/base.py` | 平台抽象接口 |
| `FeishuAdapter` | `src/adapters/feishu.py` | 飞书 WebSocket 接收/发送消息 |
| `CodeAssistantAdapter` | `src/adapters/base.py` | AI 工具抽象接口 |
| `KimiCodeAdapter` | `src/adapters/kimi_code.py` | 通过 Kimi Code Server REST API 执行代码任务 |
| `KimiServerClient` | `src/adapters/kimi_server_client.py` | Kimi Code Server REST API 客户端 |
| `KimiServerManager` | `src/adapters/kimi_server_manager.py` | 启动/停止本地 Kimi Code Server 进程 |
| `LLMClient` | `src/llm/client.py` | 基于 LiteLLM 统一调用 LLM |
| `CommandParser` | `src/core/parser.py` | 从自然语言提取项目名与任务 |
| `TaskPlanner` | `src/core/planner.py` | 调用 LLM 判断任务复杂度 |
| `Executor` | `src/core/executor.py` | 执行编排与项目存在检查 |
| `GitOperator` | `src/core/git.py` | 执行 `git status` / `git diff` / `git push` |
| `MessageFormatter` | `src/core/formatter.py` | 格式化输出 |
| `StateManager` | `src/core/state.py` | 管理用户 pending 计划、最近项目、Kimi 会话 |
| `Agent` | `src/agent/agent.py` | ReAct 工具调用循环 |
| `ToolRegistry` | `src/agent/registry.py` | 工具注册与执行 |
| `ConversationMemory` | `src/agent/memory.py` | 单用户 LLM 对话历史 |
| `UserConfirmation` | `src/agent/confirmation.py` | 危险操作确认管理 |
| `PromptCatalog` | `src/i18n/catalog.py` | 多语言提示词目录 |
| `ContextManager` | `src/agent/context_manager.py` | 上下文监控、预警与压缩 |

## 数据流

### 主流程

1. `FeishuAdapter` 接收私聊消息并校验 `open_id` 白名单。
2. `AgentOrchestrator.handle()` 按用户状态路由：
   - 已在 Kimi 直连模式 → 直接转发给 `KimiCodeAdapter`。
   - 等待项目选择 → 解析项目名并进入模式。
   - 其他 → 由 `Agent` 根据意图选择工具执行。
3. `KimiCodeAdapter` 通过本地 Kimi Code Server REST API 在目标目录执行代码任务。
4. `GitOperator` 收集 `git diff`、exit code、输出。
5. `MessageFormatter` 格式化结果并私聊回复。
6. 用户回复「推送」时，`GitOperator.push` 并通知结果。

### Kimi 直连模式数据流

1. `FeishuAdapter` 接收文本/图片/视频/文件消息，下载媒体到 `workspace/temp_file/<user_id>/`。
2. `AgentOrchestrator._handle_kimi_mode()` 拼接文字与 `@path` 媒体引用。
3. `KimiCodeAdapter.execute_prompt()` 调用 Kimi Code Server REST API。
4. 结果回传飞书；退出模式时清理临时媒体目录。

## 执行策略

### 主 Agent 执行

主 `Agent` 使用 ReAct 循环，根据用户意图选择工具：

- 列项目：`list_projects`
- 改代码：`execute_task`
- 查 Git 状态：`git_status`
- 推送：`git_push`（危险操作，需用户确认）
- 文件/目录读写：`file_read`、`file_write`、`file_delete`、`directory_create`、`directory_delete`、`list_directory`
- 搜索/命令：`grep_files`、`run_command`
- 上下文管理：`context_status`、`context_compact`、`context_clear`
- 进入 Kimi 直连模式：`enter_kimi_mode`
- 问候/帮助：`help_info`
- 查看版本：`kimi_version`

### Kimi 直连模式

- 不经过主 `Agent` 记忆。
- 文字与媒体路径直接作为 Kimi Code CLI 的 task 参数。
- 退出后用户上下文独立，不影响主 `Agent`。

### 简单/复杂判断（旧逻辑，已逐步迁移）

`TaskPlanner` 调用 LLM，输出结构化结果：`{"complexity": "simple|complex", "reason": "..."}`。复杂任务进入 Plan Mode，先生成计划发用户确认。当前主入口已由 Agent 框架接管，保留供兼容性参考。

### 推送流程

用户回复「推送」或「push」，Agent 执行 `git push`。若无待推送 commit，提示用户先提交。

## 错误处理

| 场景 | 处理 |
|---|---|
| 解析失败 | 回复格式示例 |
| 项目不存在 | 提示检查项目名 |
| 无权限 | 静默忽略或回复无权限 |
| Kimi Code 失败 | 返回 exit code、stderr |
| 飞书 API 失败 | 重试 3 次并记录日志 |
| 执行超时 | 默认 10 分钟中断 |
| 媒体下载失败 | 记录日志，继续发送文字 |
