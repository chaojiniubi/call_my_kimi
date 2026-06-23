# Kimi 直连模式设计

> **定位**：让主 Agent 识别用户「想直接跟 Kimi Code 对话」的意图，进入挂机模式；期间飞书消息直接作为 task 转发给 Kimi Code CLI，输出同步回传飞书；用户输入明确退出指令后交还主 Agent。

---

## 目标

1. 用户用自然语言表达「我要直接跟 kimi 说」时，主 Agent 自动识别并进入 Kimi 直连模式。
2. 进入前由主 Agent 询问并确认要操作的项目。
3. 挂机期间：
   - 用户消息不经主 Agent 记忆，不占用 `ConversationMemory`。
   - 消息直接作为 Kimi Code 的 task 参数执行。
   - Kimi Code 的 stdout/stderr 直接回传飞书。
4. 退出指令通过配置关键词匹配，快速响应，无需 LLM 判断。
5. 主 Agent 重新接管后，之前的 Kimi 对话不影响主 Agent 上下文。

---

## 架构

```
手机飞书 → FeishuAdapter → AgentOrchestrator.handle()
                                      │
                    ┌─────────────────┴─────────────────┐
                    ▼                                   ▼
            不在 Kimi 模式                        已在 Kimi 模式
                    │                                   │
                    ▼                                   ▼
            Agent.run() 判断进入意图              退出指令匹配
                    │                                   │
            意图为「进入」?                           是 → 退出处理
                    │                                   │
            是 → 询问项目名                         否 → KimiCodeAdapter.execute()
                    │                                   │
            用户回复项目名 ←────────────────────────────┘
                    │
                    ▼
            校验项目存在 → 创建 KimiSession
```

---

## 关键组件

### 1. KimiSession

```python
from dataclasses import dataclass
from time import time


@dataclass
class KimiSession:
    """Kimi 直连会话状态"""

    project: str
    project_path: str
    started_at: float
```

存储：由 `AgentOrchestrator` 内部维护 `dict[str, KimiSession]`，或者扩展 `StateManager`。

### 2. AgentOrchestrator 扩展

新增方法：

- `_is_kimi_mode(user_id: str) -> bool`
- `_enter_kimi_mode(user_id: str, project: str) -> None`
- `_exit_kimi_mode(user_id: str) -> None`
- `_handle_kimi_mode(user_id: str, text: str) -> OutgoingMessage`
- `_detect_enter_intent(text: str) -> bool`
- `_detect_exit_intent(text: str) -> tuple[bool, bool]`  # (是否退出, 是否立即退出)
- `_ask_project(user_id: str) -> OutgoingMessage`

`handle()` 流程：

1. 若用户在 Kimi 模式 → 走 `_handle_kimi_mode()`。
2. 若用户有 pending 项目询问 → 用回复作为项目名，校验后进入模式。
3. 否则 → 主 Agent 判断进入意图；若命中，发起项目询问；否则正常 `Agent.run()`。

### 3. 进入意图识别

由 LLM 判断，使用独立的小提示：

```python
def _detect_enter_intent(self, text: str) -> bool:
    prompt = (
        "判断用户是否想要直接进入 Kimi Code 直连模式，即绕过主 Agent，"
        "把后续消息直接发给 Kimi Code CLI 执行代码修改。\n"
        "仅回答 true 或 false，不要解释。\n"
        f"用户消息：{text}"
    )
    return self.llm.ask(prompt).strip().lower() == "true"
```

说明：不依赖配置关键词，靠语义判断。

### 4. 退出机制

配置项（可配置，默认如下）：

```yaml
agent:
  kimi_mode:
    force_exit_phrases:
      - "退出kimi code"
      - "关闭kimi code"
      - "结束kimi code"
    ambiguous_exit_phrases:
      - "退出"
      - "结束"
      - "关闭"
    timeout_seconds: 1800
```

匹配规则：

- 去除输入中的空格，转小写后匹配。
- 若命中 `force_exit_phrases` → 立即退出 Kimi 模式，主 Agent 接管。
- 若命中 `ambiguous_exit_phrases` → 回复确认：「当前正在 Kimi 直连模式，回复「确认」退出。」
- 其他消息 → 作为 task 转发给 Kimi Code。

### 5. 消息转发

```python
async def _handle_kimi_mode(self, user_id: str, text: str) -> OutgoingMessage:
    session = self._kimi_sessions[user_id]

    force_exit, immediate = self._detect_exit_intent(text)
    if force_exit and immediate:
        self._exit_kimi_mode(user_id)
        return OutgoingMessage(user_id=user_id, text="已退出 Kimi 直连模式，主 Agent 接管。")

    if force_exit:
        self._pending_exit_confirm.add(user_id)
        return OutgoingMessage(user_id=user_id, text="当前正在 Kimi 直连模式，回复「确认」退出，回复「取消」继续。")

    if user_id in self._pending_exit_confirm:
        if self.confirmation.is_approval(text):
            self._pending_exit_confirm.discard(user_id)
            self._exit_kimi_mode(user_id)
            return OutgoingMessage(user_id=user_id, text="已退出 Kimi 直连模式。")
        if self.confirmation.is_denial(text):
            self._pending_exit_confirm.discard(user_id)
            return OutgoingMessage(user_id=user_id, text="继续 Kimi 直连模式。")
        return OutgoingMessage(user_id=user_id, text="请回复「确认」退出，或「取消」继续。")

    result = await self.ai.execute(session.project_path, text)
    output = result.stdout
    if result.stderr:
        output += f"\n[stderr]\n{result.stderr}"
    return OutgoingMessage(user_id=user_id, text=output or "Kimi Code 未返回输出。")
```

### 6. 记忆隔离

- Kimi 模式期间的所有用户输入、Kimi 输出都不写入 `ConversationMemory`。
- 进入/退出流程中的系统提示（如「要操作哪个项目？」）也不写入记忆，避免污染主 Agent 上下文。
- 退出后，主 Agent 从空上下文（仅 system prompt）开始处理下一条消息。

### 7. 项目确认流程

```
用户：我要直接跟 kimi 说
Agent：好，请告诉我你想操作 workspace 下的哪个项目？
用户：call_my_kimi
Agent：已进入 Kimi 直连模式，项目：call_my_kimi。后续消息将直接转发给 Kimi Code。回复「退出kimi code」可立即退出。
```

如果项目不存在，回复错误并继续询问。

---

## 配置变更

### config.yaml.example

```yaml
agent:
  enabled: true
  max_iterations: 10
  confirmation_timeout: 300.0
  system_prompt: ""
  kimi_mode:
    force_exit_phrases:
      - "退出kimi code"
      - "关闭kimi code"
      - "结束kimi code"
    ambiguous_exit_phrases:
      - "退出"
      - "结束"
      - "关闭"
    timeout_seconds: 1800
```

### src/config.py

新增 `KimiModeConfig` 配置模型，并嵌入 `AgentConfig`。

---

## 错误处理

| 场景 | 处理 |
|---|---|
| 进入意图识别失败/超时 | 回退到主 Agent 正常处理 |
| 项目不存在 | 提示用户重新输入 |
| Kimi Code 执行失败 | 返回 exit_code 和 stderr |
| Kimi Code 长时间运行 | 使用 `default_timeout` 超时 |
| 用户长时间未操作 | 超时后自动退出并提示 |

---

## 测试要点

1. 进入意图识别：mock LLM 返回 true/false，验证是否发起项目询问。
2. 项目校验：输入不存在的项目，验证持续询问；输入存在的项目，验证进入模式。
3. 消息转发：验证用户消息直接作为 task 传给 `KimiCodeAdapter.execute()`。
4. 退出匹配：验证 force exit 立即退出，ambiguous exit 二次确认。
5. 记忆隔离：验证 Kimi 模式期间 `ConversationMemory.messages` 不增加。
6. 超时：验证超时后自动清理 Kimi 模式。

---

## 待观察事项

Kimi Code CLI 在某些场景下会输出交互式提示，例如让用户选择路线或方案。当前设计是把 stdout/stderr 直接回传飞书。若 Kimi Code 进入交互式等待，飞书端可能只看到问题而收不到后续输出，也无法回复选择。

**建议**：先按「不截断、直接转发 stdout/stderr」实现，观察实际表现后再决定是否增加交互适配。

---

## 关键文件变更

- **新增**：无（本次不新增模块）
- **修改**：
  - `src/config.py` — 增加 `KimiModeConfig`
  - `config.yaml.example` — 增加 `agent.kimi_mode` 配置示例
  - `src/core/orchestrator.py` — 增加 Kimi 模式路由、进入/退出、消息转发
  - `src/core/state.py` — 可选：增加 `KimiSession` 持久化辅助
  - `tests/test_orchestrator.py` — 新增测试（若无该文件则创建）

---

*设计日期：2026-06-23*
