# Kimi 直连模式会话管理

> **定位**：记录 Call My Kimi 在 Kimi 直连模式下对 Kimi Code CLI 会话的切换与恢复能力。
>
> **更新日期**：2026-07-14

---

## 功能概述

Kimi 直连模式基于本地 Kimi Code Server REST API。用户在飞书中与 Kimi 交互时，需要能够：

1. **继续上一个会话**：进入 Kimi 直连模式时默认继续当前项目的上一个会话。
2. **新建会话**：在模式内随时创建新的 Kimi 会话。
3. **切换历史会话**：查看并恢复到该项目 earlier 的某个会话。

本功能由服务层识别关键词，并调用 Kimi Server API 完成。

---

## 用户指令

在 Kimi 直连模式下发送以下关键词即可触发：

| 指令 | 作用 |
|---|---|
| `新建会话` / `新会话` / `开始新的会话` / `新的会话` | 调用 API 创建新会话 |
| `切换会话` / `查看历史会话` / `历史会话` | 从 Kimi server 列出当前项目最近的历史会话 |
| `取消` / `不切换` / `暂不` | 取消切换，保持当前会话 |

退出模式仍使用 `退出kimi code`。

---

## 历史会话展示

为提升直观性，历史列表不展示原始的 `session_id`，而是展示：

- **摘要**：该会话最后一条用户 prompt 的前 30 个字符（来自 server 的 `last_prompt`）
- **相对时间**：刚刚 / X 分钟前 / X 小时前 / X 天前（来自 server 的 `updated_at` ISO 8601 时间）

示例：

```
项目「AgentGuard」最近的历史会话：

1. 我叫小明  ·  刚刚
2. 关于新功能的讨论  ·  7 天前

回复序号（如 1）切换；
回复「取消」保持当前会话。
```

---

## 底层 API

| 操作 | 服务调用的 API |
|---|---|
| 进入模式并继续上一个会话 | `POST /api/v1/sessions/{session_id}/prompts` |
| 新建会话 | `POST /api/v1/sessions` |
| 切换到指定会话 | `POST /api/v1/sessions/{session_id}/prompts` |
| 正常消息转发 | `POST /api/v1/sessions/{session_id}/prompts` |

> 注：新建/切换时使用 `"ok"` 作为占位 prompt，用户不会看到 Kimi 对该占位 prompt 的回复。

---

## session_id 来源

Kimi Server API 创建会话后直接在响应中返回 `id` 字段：

```json
{
  "id": "session_xxx",
  "metadata": { "cwd": "E:\\work\\py-workspace\\AgentGuard" }
}
```

`KimiServerClient.create_session()` 将其存入 `KimiSessionInfo.session_id`，由 `Orchestrator` 保存到历史记录。

---

## 历史会话查询

切换会话时，服务通过 `GET /api/v1/sessions` 从 Kimi server 拉取真实会话列表，并按 `metadata.cwd` 过滤出当前项目的会话。相比旧实现不再依赖本地 JSON 文件，能反映所有通过 server 创建的会话（包括在其他终端创建的）。

---

## 持久化

历史会话仍保存在 `~/.call_my_kimi/kimi_history.json`，格式如下：

```json
{
  "<user_id>|<project>": [
    {
      "session_id": "session_xxx",
      "preview": "我叫小明",
      "updated_at": 1752428800.0
    }
  ]
}
```

- 服务重启后历史不丢失。
- 每个项目最多保留最近 10 个会话。
- 保存使用临时文件 + 原子重命名，避免写入中断损坏。

---

## 实现文件

| 文件 | 职责 |
|---|---|
| `src/core/orchestrator.py` | 关键词识别、命令调用、切换流程、退出清理 |
| `src/core/state.py` | `KimiHistoryItem` 定义与持久化 |
| `src/adapters/kimi_server_client.py` | Server API 封装、会话查询 |
| `src/adapters/kimi_server_manager.py` | Server 进程管理 |
| `src/models/message.py` | `ExecutionResult` 的 `session_id` 字段 |
| `tests/test_orchestrator.py` | 模式切换与转发流程测试 |

---

## 注意事项

1. **Kimi server 只绑定 127.0.0.1**：虽然使用了 `--dangerous-bypass-auth` 关闭鉴权，但仅本机可访问。
2. **历史记录按 `(user_id, project)` 维度隔离**：不同用户、不同项目互不干扰。
3. **占位 prompt 不进入摘要**：`ok`、`继续`、`你好` 等占位 prompt 不会作为会话摘要。
4. **切换会话失败会保持当前会话**：如果目标 session 已失效，服务会提示失败并继续当前会话。
