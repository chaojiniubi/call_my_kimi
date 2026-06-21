# Call My Kimi 设计文档

Call My Kimi 是本地 Agent 服务，让用户通过手机飞书私聊机器人发送自然语言命令，本地 Agent 调用 Kimi Code CLI 打开 `workspace/` 下指定项目并执行代码修改，最后将结果回传到飞书。用户确认后回复"推送"，Agent 执行 `git push`。目标是远程触发代码处理任务，人工只做最终推送决策，架构模块化以便后续接入 Claude Code、钉钉等平台。

## 需求摘要

| 项 | 决策 |
|---|---|
| AI 工具 | Kimi Code CLI（`kimi`） |
| 消息平台 | 飞书企业自建应用机器人，私聊 |
| 命令方式 | 自然语言 |
| 项目定位 | 本地 `workspace/` 目录，按项目名映射 |
| 反馈方式 | 执行完成后一次性总结回复 |
| 执行策略 | 简单任务直接执行，复杂任务先发计划 |
| 推送确认 | 回复"推送"或"push"后执行 `git push` |
| 权限控制 | 指定飞书 `open_id` 白名单 |
| Python 版本 | 3.12+ |
| LLM 框架 | LiteLLM |

## 架构设计

```
手机飞书私聊 → 飞书开放平台 → WebSocket 长连接 → 本地 Agent
                                                     ↓
                    解析命令 → LLM 判断复杂度 → 调用 Kimi Code → 飞书回复
```

采用本地常驻服务 + 飞书 WebSocket 长连接，无需公网 IP 或内网穿透。

## 核心组件

| 组件 | 职责 |
|---|---|
| `PlatformAdapter` | 平台抽象，首批实现 `FeishuAdapter` |
| `CodeAssistantAdapter` | AI 工具抽象，首批实现 `KimiCodeAdapter` |
| `LLMClient` | 基于 LiteLLM 统一调用各类 LLM |
| `CommandParser` | 从自然语言提取项目名与任务描述 |
| `TaskPlanner` | 调用 LLM 判断任务简单/复杂 |
| `KimiCodeAdapter` | 在目标目录执行 `kimi` CLI |
| `GitOperator` | 执行 `git status`、`git diff`、`git push` |
| `MessageFormatter` | 格式化输出，添加"Kimi Code："前缀 |

## 数据流

1. `FeishuAdapter` 接收私聊消息并校验 `open_id` 白名单。
2. `CommandParser` 解析项目名与任务。
3. `TaskPlanner` 调用 `LLMClient` 判断复杂度：简单则直接执行；复杂则生成计划，用户回复"执行"后再运行。
4. `GitOperator` 收集 `git diff`、exit code、输出。
5. `MessageFormatter` 格式化结果并私聊回复。
6. 用户回复"推送"时，`GitOperator.push` 并通知结果。

## 执行策略

### 简单/复杂判断

`TaskPlanner` 调用 LLM，输出结构化结果：`{"complexity": "simple|complex", "reason": "..."}`。复杂任务进入 Plan Mode，先生成计划发用户确认。

### 推送流程

用户回复"推送"或"push"，Agent 执行 `git push`。若无待推送 commit，提示用户先提交，或按配置自动 `git commit` 后推送。

## 错误处理

| 场景 | 处理 |
|---|---|
| 解析失败 | 回复格式示例 |
| 项目不存在 | 提示检查项目名 |
| 无权限 | 静默忽略或回复无权限 |
| Kimi Code 失败 | 返回 exit code、stderr |
| 飞书 API 失败 | 重试 3 次并记录日志 |
| 执行超时 | 默认 10 分钟中断 |

## 安全设计

- 白名单：仅配置中的 `open_id` 可触发。
- 路径隔离：只能操作 `workspace/` 下项目。
- 危险操作提示：对 `rm -rf`、`git push --force` 等拦截或二次确认。
- 日志脱敏：不输出 `app_id`、`app_secret`、token、LLM API key。

## 配置与部署

### 配置文件

```yaml
platform:
  type: feishu
  app_id: cli_xxxxxxxx
  app_secret: xxxxxxxxxxxxxxxx
  encrypt_key: xxxxxxxx

security:
  whitelist:
    - ou_xxxxxxxx
  workspace: "E:/workspace"

llm:
  provider: openai
  model: gpt-4o-mini
  api_key: xxxxxxxxxxxxxxxx
  base_url: https://api.openai.com/v1

tools:
  kimi_code:
    command: "kimi"
    default_timeout: 600

behavior:
  auto_push: false
  max_output_length: 3000
```

### 目录结构

```
call_my_kimi/
├── src/
│   ├── main.py
│   ├── config.py
│   ├── adapters/
│   │   ├── base.py
│   │   ├── feishu.py
│   │   └── kimi_code.py
│   ├── core/
│   │   ├── parser.py
│   │   ├── planner.py
│   │   ├── executor.py
│   │   ├── git.py
│   │   └── formatter.py
│   ├── llm/client.py
│   ├── models/message.py
│   └── utils/logger.py
├── config.yaml.example
├── requirements.txt
├── README.md
└── tests/
```

### 运行方式

| 方式 | 命令 |
|---|---|
| 前台调试 | `python -m src.main` |
| Windows 后台 | `pythonw` + 计划任务或 NSSM |

## 扩展性

新增平台实现 `PlatformAdapter`，新增 AI 工具实现 `CodeAssistantAdapter`，新增 LLM 修改配置即可，LiteLLM 自动适配。
