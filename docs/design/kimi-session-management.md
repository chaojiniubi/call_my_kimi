# Kimi 直连模式会话管理

> **定位**：记录 Call My Kimi 在 Kimi 直连模式下对 Kimi Code CLI 会话的切换与恢复能力。
>
> **更新日期**：2026-07-12

---

## 功能概述

Kimi Code CLI 每次通过 `kimi -p` 调用都会创建或恢复一个会话。用户在飞书中与 Kimi 交互时，需要能够：

1. **继续上一个会话**：进入 Kimi 直连模式时默认继续当前项目的上一个会话。
2. **新建会话**：在模式内随时创建新的 Kimi 会话。
3. **切换历史会话**：查看并恢复到该项目 earlier 的某个会话。

本功能由服务层识别关键词，并调用对应的 `kimi` 命令完成，不依赖 Kimi 自身的 `/sessions` 命令（命令行非交互模式不支持）。

---

## 用户指令

在 Kimi 直连模式下发送以下关键词即可触发：

| 指令 | 作用 |
|---|---|
| `新建会话` / `新会话` / `开始新的会话` / `新的会话` | 调用 `kimi -p "ok"` 创建新会话 |
| `切换会话` / `查看历史会话` / `历史会话` | 列出当前项目最近的历史会话 |
| `取消` / `不切换` / `暂不` | 取消切换，保持当前会话 |

退出模式仍使用 `退出kimi code`。

---

## 历史会话展示

为提升直观性，历史列表不展示原始的 `session_id`，而是展示：

- **摘要**：用户在该会话中发送的第一条消息（自动提取前 30 个字符）
- **相对时间**：刚刚 / X 分钟前 / X 小时前 / X 天前

示例：

```
项目「AgentGuard」最近的历史会话：

1. 我叫小明  ·  刚刚
2. 关于新功能的讨论  ·  7 天前

回复序号（如 1）切换；
回复「取消」保持当前会话。
```

新建会话但尚未发送真实消息时，摘要显示为「新会话」。

---

## 底层命令

| 操作 | 服务调用的 Kimi 命令 |
|---|---|
| 进入模式并继续上一个会话 | `kimi -C -p "..."` |
| 新建会话 | `kimi -p "ok"` |
| 切换到指定会话 | `kimi -r <session_id> -p "ok"` |
| 正常消息转发 | `kimi -C -p "..."` 或 `kimi -r <当前id> -p "..."` |

> 注：`kimi -p` 非交互模式每次必须携带一个 prompt，因此新建/切换时使用 `"ok"` 作为占位 prompt，用户不会看到 Kimi 对该占位 prompt 的回复。

---

## session_id 提取

Kimi Code CLI 在 `stream-json` 输出中通过 `role=meta`、`type=session.resume_hint` 返回当前会话 ID：

```json
{"role":"meta","type":"session.resume_hint","session_id":"session_xxx","command":"kimi -r session_xxx","content":"To resume this session: kimi -r session_xxx"}
```

`KimiCodeAdapter.execute_prompt()` 解析该字段并存入 `ExecutionResult.session_id`，由 `Orchestrator` 保存到历史记录。

---

## 持久化

历史会话保存在 `~/.call_my_kimi/kimi_history.json`，格式如下：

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
| `src/adapters/kimi_code.py` | `execute_prompt()` 解析 `session_id` |
| `src/models/message.py` | `ExecutionResult` 新增 `session_id` 字段 |
| `tests/test_orchestrator.py` | 模式切换与转发流程测试 |

---

## 注意事项

1. **命令行模式限制**：`kimi` 命令行的非交互模式不支持 `/sessions` 列表查询，因此历史只能由服务自己维护。
2. **历史记录按 `(user_id, project)` 维度隔离**：不同用户、不同项目互不干扰。
3. **占位 prompt 不进入摘要**：`ok`、`继续`、`你好` 等占位 prompt 不会作为会话摘要。
4. **切换会话失败会保持当前会话**：如果目标 session 已失效，服务会提示失败并继续当前会话。
