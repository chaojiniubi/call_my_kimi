# Call My Kimi 设计总览

本地 Agent 服务，让用户通过手机飞书私聊机器人发送自然语言命令，本地 Agent 调用 Kimi Code CLI 打开 `workspace/` 下指定项目并执行代码修改，最后将结果回传到飞书。用户确认后回复「推送」执行 `git push`。

## 需求摘要

| 项 | 决策 |
|---|---|
| AI 工具 | Kimi Code CLI（`kimi`） |
| 消息平台 | 飞书企业自建应用机器人，私聊 |
| 命令方式 | 自然语言 |
| 项目定位 | 本地 `workspace/` 目录，按项目名映射 |
| 反馈方式 | 执行完成后一次性总结回复 |
| 执行策略 | 简单任务直接执行，复杂任务先发计划 |
| 推送确认 | 回复「推送」或「push」后执行 `git push` |
| 权限控制 | 指定飞书 `open_id` 白名单 |
| Python 版本 | 3.12+ |
| LLM 框架 | LiteLLM |

## 核心能力

- 飞书私聊机器人接收命令
- 自然语言解析项目名与任务
- LLM 判断任务简单/复杂
- 调用 Kimi Code CLI 执行代码修改
- 执行结果回传飞书
- 用户确认后执行 `git push`

## 安全设计

- 白名单：仅配置中的 `open_id` 可触发
- 路径隔离：只能操作 `workspace/` 下项目
- 危险操作提示：对 `rm -rf`、`git push --force` 等拦截或二次确认
- 日志脱敏：不输出 `app_id`、`app_secret`、token、LLM API key

## 扩展性

新增平台实现 `PlatformAdapter`，新增 AI 工具实现 `CodeAssistantAdapter`，新增 LLM 修改配置即可，LiteLLM 自动适配。
