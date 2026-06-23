# Call My Kimi 架构设计

## 总体架构

```
手机飞书私聊 → 飞书开放平台 → WebSocket 长连接 → 本地 Agent
                                                     ↓
                    解析命令 → LLM 判断复杂度 → 调用 Kimi Code → 飞书回复
```

采用本地常驻服务 + 飞书 WebSocket 长连接，无需公网 IP 或内网穿透。

## 核心组件

| 组件 | 文件 | 职责 |
|---|---|---|
| `PlatformAdapter` | `src/adapters/base.py` | 平台抽象接口 |
| `FeishuAdapter` | `src/adapters/feishu.py` | 飞书 WebSocket 接收/发送消息 |
| `CodeAssistantAdapter` | `src/adapters/base.py` | AI 工具抽象接口 |
| `KimiCodeAdapter` | `src/adapters/kimi_code.py` | 调用 `kimi` CLI |
| `LLMClient` | `src/llm/client.py` | 基于 LiteLLM 统一调用 LLM |
| `CommandParser` | `src/core/parser.py` | 从自然语言提取项目名与任务 |
| `TaskPlanner` | `src/core/planner.py` | 调用 LLM 判断任务复杂度 |
| `Executor` | `src/core/executor.py` | 执行编排与项目存在检查 |
| `GitOperator` | `src/core/git.py` | 执行 `git status` / `git diff` / `git push` |
| `MessageFormatter` | `src/core/formatter.py` | 格式化输出 |
| `StateManager` | `src/core/state.py` | 管理用户 pending 计划与最近项目 |

## 数据流

1. `FeishuAdapter` 接收私聊消息并校验 `open_id` 白名单。
2. `CommandParser` 解析项目名与任务。
3. `TaskPlanner` 调用 `LLMClient` 判断复杂度：简单则直接执行；复杂则生成计划，用户回复「执行」后再运行。
4. `KimiCodeAdapter` 在目标目录执行 `kimi` CLI。
5. `GitOperator` 收集 `git diff`、exit code、输出。
6. `MessageFormatter` 格式化结果并私聊回复。
7. 用户回复「推送」时，`GitOperator.push` 并通知结果。

## 执行策略

### 简单/复杂判断

`TaskPlanner` 调用 LLM，输出结构化结果：`{"complexity": "simple|complex", "reason": "..."}`。复杂任务进入 Plan Mode，先生成计划发用户确认。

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
