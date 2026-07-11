# 更新日志

## 2026-07-12

### 新增

- **Kimi 直连模式会话管理**：支持在模式内通过关键词新建、切换、恢复 Kimi 历史会话
  - `新建会话` / `新会话` / `开始新的会话` / `新的会话`：调用 `kimi` 命令新建会话
  - `切换会话` / `查看历史会话` / `历史会话`：以「摘要 + 相对时间」形式列出历史会话
  - 回复数字序号即可切换到对应历史会话
  - 历史会话持久化到 `~/.call_my_kimi/kimi_history.json`
- `KimiCodeAdapter.execute_prompt()` 现在会从 `stream-json` 的 `session.resume_hint` 中提取 `session_id`
- `ExecutionResult` 新增 `session_id` 字段

### 修复

- **Kimi 直连模式无法真正进入**：Agent 调用 `enter_kimi_mode` 工具后会继续迭代，导致 Orchestrator 无法识别进入标记。改为工具直接设置待进入状态，Orchestrator 在 Agent.run 后统一处理。
- **上下文压缩失败**：`ContextCompactTool` / `AgentContextMonitor.compact()` 在 LLM 异步化后缺少 `await`，导致协程未执行。
- **上下文预警打断对话**：Kimi 模式下的上下文检查改为「先转发用户问题，再后台查询」，不再覆盖 Kimi 的回复。

### 调整

- Kimi 模式上下文检查阈值调整为生产环境值：
  - `kimi_first_check`: 25（首次检查交互数）
  - `kimi_repeat_check`: 10（后续检查间隔）
- 主 Agent 上下文窗口恢复为 `max_tokens: 128000`，预警阈值 `warning_threshold: 0.8`

### 文档

- 新增 `docs/design/kimi-session-management.md`
- 更新 `docs/design/context-management.md`
- 重写 `README.md`
- 更新 `AGENTS.md` 文档导航

---

## 2026-07-09

### 修复

- 飞书 SDK 属性名：`EventMessage.message_type`（接收）与 `CreateMessageRequestBody.msg_type`（发送）区分
- 支持飞书 `post` 富文本消息（文字+图片混合）

### 调整

- `litellm.completion` 改为 `asyncio.run_in_executor` 异步封装，避免阻塞事件循环
- 统一上下文管理器 `ContextManager`（AgentContextMonitor + KimiModeTracker）
- 架构简化：所有判断交给 Agent，Orchestrator 只保留 Kimi 模式转发

---

## 2026-06-24

### 新增

- Kimi 直连模式支持数字序号选择项目
- Kimi 直连模式支持图片/视频消息
- 退出 Kimi 直连模式时清理临时媒体文件

---

## 2026-06-21

### 新增

- 项目脚手架与核心架构
- 飞书机器人接入
- 主 Agent 模式：自然语言命令解析、工具调用、Git 操作
- 基础上下文管理
