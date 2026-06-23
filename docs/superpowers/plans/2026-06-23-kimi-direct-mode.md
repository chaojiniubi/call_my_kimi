# Kimi 直连模式实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在主 Agent 中增加 Kimi 直连模式：识别用户意图后进入挂机状态，将飞书消息直接作为 task 转发给 Kimi Code CLI，输出回传飞书；明确退出指令交还主 Agent；Kimi 对话不占用主 Agent 记忆。

**Architecture:** 在 `AgentOrchestrator` 层增加模式路由，由 `StateManager` 维护每个用户的 `KimiSession`，进入意图由 LLM 判断，退出由配置关键词匹配，Kimi 模式期间绕过 `Agent.run()` 与 `ConversationMemory`。

**Tech Stack:** Python 3.12+, pydantic, litellm, pytest, loguru

## Global Constraints

- Python 版本：3.12+
- Python 解释器：本项目所有 Python 命令必须使用 `E:\\conda-namespace\\envs\\langGraph\\python.exe`
- 所有文档、注释、提交信息使用中文
- 不引入新的第三方依赖
- 代码改动需保持现有测试通过
- 新功能必须附带单元测试
- 配置模型变更需同步更新 `config.yaml.example`

---

### Task 1: 配置模型 KimiModeConfig

**Files:**
- Modify: `src/config.py:46-53`
- Test: `tests/test_config.py`
- Modify: `config.yaml.example:33-37`

**Interfaces:**
- Consumes: pydantic `BaseModel`
- Produces: `class KimiModeConfig(BaseModel)` with fields `force_exit_phrases: list[str]`, `ambiguous_exit_phrases: list[str]`, `timeout_seconds: float`
- Produces: `AgentConfig` gains `kimi_mode: KimiModeConfig = KimiModeConfig()`

- [ ] **Step 1: 写失败测试**

```python
def test_kimi_mode_config_defaults():
    from src.config import KimiModeConfig

    cfg = KimiModeConfig()
    assert "退出kimi code" in cfg.force_exit_phrases
    assert "退出" in cfg.ambiguous_exit_phrases
    assert cfg.timeout_seconds == 1800


def test_agent_config_has_kimi_mode():
    from src.config import AgentConfig

    cfg = AgentConfig()
    assert cfg.kimi_mode.timeout_seconds == 1800
```

- [ ] **Step 2: 运行测试确认失败**

Run: `E:\\conda-namespace\\envs\\langGraph\\python.exe -m pytest tests/test_config.py -v`
Expected: FAIL with `KimiModeConfig` / `kimi_mode` not defined

- [ ] **Step 3: 实现最小配置模型**

在 `src/config.py` 的 `AgentConfig` 之前插入：

```python
class KimiModeConfig(BaseModel):
    """Kimi 直连模式配置"""

    force_exit_phrases: list[str] = [
        "退出kimi code",
        "关闭kimi code",
        "结束kimi code",
    ]
    ambiguous_exit_phrases: list[str] = [
        "退出",
        "结束",
        "关闭",
    ]
    timeout_seconds: float = 1800.0
```

修改 `AgentConfig`：

```python
class AgentConfig(BaseModel):
    """Agent 配置"""

    enabled: bool = False
    max_iterations: int = 5
    confirmation_timeout: float = 300.0
    system_prompt: str = ""
    kimi_mode: KimiModeConfig = KimiModeConfig()
```

- [ ] **Step 4: 运行测试确认通过**

Run: `E:\\conda-namespace\\envs\\langGraph\\python.exe -m pytest tests/test_config.py -v`
Expected: PASS

- [ ] **Step 5: 更新配置示例**

在 `config.yaml.example` 的 `agent` 块末尾追加：

```yaml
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

- [ ] **Step 6: 提交**

```bash
git add src/config.py tests/test_config.py config.yaml.example
git commit -m "feat: 增加 Kimi 直连模式配置模型"
```

---

### Task 2: StateManager 支持 KimiSession

**Files:**
- Modify: `src/core/state.py:1-65`
- Test: `tests/test_state.py`

**Interfaces:**
- Consumes: `time`, `dataclass`
- Produces: `KimiSession` dataclass with `project: str`, `project_path: str`, `started_at: float`
- Produces: `StateManager` methods: `set_kimi_session`, `get_kimi_session`, `clear_kimi_session`

- [ ] **Step 1: 写失败测试**

```python
def test_kimi_session_lifecycle():
    from src.core.state import StateManager, KimiSession

    state = StateManager()
    assert state.get_kimi_session("u1") is None

    state.set_kimi_session("u1", "call_my_kimi", "/workspace/call_my_kimi")
    session = state.get_kimi_session("u1")
    assert isinstance(session, KimiSession)
    assert session.project == "call_my_kimi"
    assert session.project_path == "/workspace/call_my_kimi"

    state.clear_kimi_session("u1")
    assert state.get_kimi_session("u1") is None
```

- [ ] **Step 2: 运行测试确认失败**

Run: `E:\\conda-namespace\\envs\\langGraph\\python.exe -m pytest tests/test_state.py::test_kimi_session_lifecycle -v`
Expected: FAIL with `KimiSession` / `set_kimi_session` not defined

- [ ] **Step 3: 实现 KimiSession 管理**

在 `src/core/state.py` 的 `PendingApproval` 之后、`StateManager` 之前插入：

```python
@dataclass
class KimiSession:
    """Kimi 直连会话状态"""

    project: str
    project_path: str
    started_at: float = field(default_factory=time)
```

在 `StateManager.__init__` 中增加：

```python
self._kimi_sessions = {}
```

在 `StateManager` 中新增方法：

```python
def set_kimi_session(self, user_id: str, project: str, project_path: str) -> None:
    """设置用户的 Kimi 直连会话"""
    self._kimi_sessions[user_id] = KimiSession(
        project=project,
        project_path=project_path,
    )

def get_kimi_session(self, user_id: str) -> KimiSession | None:
    """获取用户的 Kimi 直连会话"""
    return self._kimi_sessions.get(user_id)

def clear_kimi_session(self, user_id: str) -> None:
    """清除用户的 Kimi 直连会话"""
    self._kimi_sessions.pop(user_id, None)
```

- [ ] **Step 4: 运行测试确认通过**

Run: `E:\\conda-namespace\\envs\\langGraph\\python.exe -m pytest tests/test_state.py -v`
Expected: PASS

- [ ] **Step 5: 提交**

```bash
git add src/core/state.py tests/test_state.py
git commit -m "feat: StateManager 支持 Kimi 直连会话"
```

---

### Task 3: AgentOrchestrator 增加 Kimi 模式基础设施

**Files:**
- Modify: `src/core/orchestrator.py:1-125`
- Test: `tests/test_orchestrator.py`（新建）

**Interfaces:**
- Consumes: `KimiSession` from `src.core.state`
- Produces: `AgentOrchestrator._is_kimi_mode(user_id: str) -> bool`
- Produces: `AgentOrchestrator._enter_kimi_mode(user_id: str, project: str) -> None`
- Produces: `AgentOrchestrator._exit_kimi_mode(user_id: str) -> None`
- Produces: `AgentOrchestrator._handle_kimi_mode(user_id: str, text: str) -> OutgoingMessage`

- [ ] **Step 1: 写失败测试**

```python
import pytest
from unittest.mock import AsyncMock, MagicMock

from src.core.orchestrator import AgentOrchestrator
from src.models.message import IncomingMessage


@pytest.fixture
def orch():
    cfg = MagicMock()
    cfg.security.workspace = "/workspace"
    cfg.agent.kimi_mode.force_exit_phrases = ["退出kimi code"]
    cfg.agent.kimi_mode.ambiguous_exit_phrases = ["退出"]
    cfg.agent.kimi_mode.timeout_seconds = 1800
    adapter = MagicMock()
    return AgentOrchestrator(cfg, adapter)


@pytest.mark.anyio
async def test_kimi_mode_enter_and_exit(orch):
    orch._enter_kimi_mode("u1", "call_my_kimi")
    assert orch._is_kimi_mode("u1") is True

    out = await orch._handle_kimi_mode("u1", "退出kimi code")
    assert "已退出" in out.text
    assert orch._is_kimi_mode("u1") is False
```

- [ ] **Step 2: 运行测试确认失败**

Run: `E:\\conda-namespace\\envs\\langGraph\\python.exe -m pytest tests/test_orchestrator.py -v`
Expected: FAIL with `_enter_kimi_mode` not defined

- [ ] **Step 3: 实现基础设施**

在 `src/core/orchestrator.py` 的 `AgentOrchestrator.__init__` 末尾增加：

```python
self._kimi_pending_project: set[str] = set()
self._kimi_pending_exit: set[str] = set()
```

在类中新增方法：

```python
def _is_kimi_mode(self, user_id: str) -> bool:
    """用户是否处于 Kimi 直连模式"""
    return self.state.get_kimi_session(user_id) is not None

def _enter_kimi_mode(self, user_id: str, project: str) -> None:
    """进入 Kimi 直连模式"""
    project_path = str(Path(self.cfg.security.workspace) / project)
    self.state.set_kimi_session(user_id, project, project_path)

def _exit_kimi_mode(self, user_id: str) -> None:
    """退出 Kimi 直连模式"""
    self.state.clear_kimi_session(user_id)
    self._kimi_pending_project.discard(user_id)
    self._kimi_pending_exit.discard(user_id)

async def _handle_kimi_mode(self, user_id: str, text: str) -> OutgoingMessage:
    """处理 Kimi 直连模式下的用户消息"""
    force, immediate = self._detect_exit_intent(text)

    if force and immediate:
        self._exit_kimi_mode(user_id)
        return OutgoingMessage(
            user_id=user_id,
            text="已退出 Kimi 直连模式，主 Agent 接管。",
        )

    if force:
        self._kimi_pending_exit.add(user_id)
        return OutgoingMessage(
            user_id=user_id,
            text="当前正在 Kimi 直连模式，回复「确认」退出，回复「取消」继续。",
        )

    if user_id in self._kimi_pending_exit:
        if self.confirmation.is_approval(text):
            self._exit_kimi_mode(user_id)
            return OutgoingMessage(
                user_id=user_id,
                text="已退出 Kimi 直连模式，主 Agent 接管。",
            )
        if self.confirmation.is_denial(text):
            self._kimi_pending_exit.discard(user_id)
            return OutgoingMessage(
                user_id=user_id,
                text="继续 Kimi 直连模式。",
            )
        return OutgoingMessage(
            user_id=user_id,
            text="请回复「确认」退出，或「取消」继续。",
        )

    session = self.state.get_kimi_session(user_id)
    result = await self.ai.execute(session.project_path, text)
    output = result.stdout or ""
    if result.stderr:
        output += f"\n[stderr]\n{result.stderr}"
    return OutgoingMessage(
        user_id=user_id,
        text=output or "Kimi Code 未返回输出。",
    )

def _detect_exit_intent(self, text: str) -> tuple[bool, bool]:
    """检测退出意图

    Returns:
        (是否命中退出, 是否立即退出)
    """
    normalized = text.lower().replace(" ", "")
    cfg = self.cfg.agent.kimi_mode
    for phrase in cfg.force_exit_phrases:
        if normalized == phrase.lower().replace(" ", ""):
            return True, True
    for phrase in cfg.ambiguous_exit_phrases:
        if normalized == phrase.lower().replace(" ", ""):
            return True, False
    return False, False
```

- [ ] **Step 4: 运行测试确认通过**

Run: `E:\\conda-namespace\\envs\\langGraph\\python.exe -m pytest tests/test_orchestrator.py -v`
Expected: PASS

- [ ] **Step 5: 提交**

```bash
git add src/core/orchestrator.py tests/test_orchestrator.py
git commit -m "feat: AgentOrchestrator 增加 Kimi 模式基础设施"
```

---

### Task 4: 进入意图识别与项目询问

**Files:**
- Modify: `src/core/orchestrator.py:115-125` 及新增方法
- Test: `tests/test_orchestrator.py`

**Interfaces:**
- Consumes: `LLMClient.ask(prompt: str) -> str`
- Produces: `AgentOrchestrator._detect_enter_intent(text: str) -> bool`
- Produces: `AgentOrchestrator._ask_kimi_project(user_id: str) -> OutgoingMessage`
- Produces: `AgentOrchestrator.handle(msg: IncomingMessage) -> OutgoingMessage` 的新分支

- [ ] **Step 1: 写失败测试**

```python
@pytest.mark.anyio
async def test_handle_enters_kimi_mode_flow(orch):
    orch.llm.ask = MagicMock(return_value="true")

    out = await orch.handle(IncomingMessage(user_id="u1", text="我要直接跟 kimi 说"))
    assert "请告诉我你想操作" in out.text
    assert "u1" in orch._kimi_pending_project
```

- [ ] **Step 2: 运行测试确认失败**

Run: `E:\\conda-namespace\\envs\\langGraph\\python.exe -m pytest tests/test_orchestrator.py::test_handle_enters_kimi_mode_flow -v`
Expected: FAIL with new behavior not implemented

- [ ] **Step 3: 实现进入流程**

在 `AgentOrchestrator` 中新增：

```python
def _detect_enter_intent(self, text: str) -> bool:
    """用 LLM 判断用户是否想进入 Kimi 直连模式"""
    prompt = (
        "判断用户是否想要直接进入 Kimi Code 直连模式，"
        "即绕过主 Agent，把后续消息直接发给 Kimi Code CLI 执行代码修改。\n"
        "仅回答 true 或 false，不要解释。\n"
        f"用户消息：{text}"
    )
    try:
        return self.llm.ask(prompt).strip().lower() == "true"
    except Exception:
        return False

def _ask_kimi_project(self, user_id: str) -> OutgoingMessage:
    """询问用户要操作的项目"""
    self._kimi_pending_project.add(user_id)
    return OutgoingMessage(
        user_id=user_id,
        text="请告诉我你想操作 workspace 下的哪个项目？",
    )
```

修改 `AgentOrchestrator.handle`：

```python
async def handle(self, msg: IncomingMessage) -> OutgoingMessage:
    """处理用户消息"""
    user_id = msg.user_id
    text = msg.text.strip()

    # 1. Kimi 直连模式
    if self._is_kimi_mode(user_id):
        return await self._handle_kimi_mode(user_id, text)

    # 2. 等待用户回复项目名以进入 Kimi 模式
    if user_id in self._kimi_pending_project:
        project = text
        path = Path(self.cfg.security.workspace) / project
        if not path.exists() or not path.is_dir():
            return OutgoingMessage(
                user_id=user_id,
                text=f"项目未找到：{project}，请检查项目名后重新输入。",
            )
        self._kimi_pending_project.discard(user_id)
        self._enter_kimi_mode(user_id, project)
        return OutgoingMessage(
            user_id=user_id,
            text=f"已进入 Kimi 直连模式，项目：{project}。"
                 f"后续消息将直接转发给 Kimi Code。"
                 f"回复「退出kimi code」可立即退出。",
        )

    # 3. 检测进入 Kimi 模式意图
    if self._detect_enter_intent(text):
        return self._ask_kimi_project(user_id)

    # 4. 正常主 Agent 流程
    agent = self._get_or_create_agent(user_id)
    try:
        result = await agent.run(text, user_id)
    except Exception as exc:
        return OutgoingMessage(
            user_id=user_id,
            text=f"Agent 处理失败：{exc}",
        )
    return OutgoingMessage(user_id=user_id, text=result.text)
```

- [ ] **Step 4: 运行测试确认通过**

Run: `E:\\conda-namespace\\envs\\langGraph\\python.exe -m pytest tests/test_orchestrator.py -v`
Expected: PASS

- [ ] **Step 5: 提交**

```bash
git add src/core/orchestrator.py tests/test_orchestrator.py
git commit -m "feat: 实现 Kimi 模式进入意图识别与项目询问"
```

---

### Task 5: 集成测试与全量回归

**Files:**
- Modify: `tests/test_orchestrator.py`

**Interfaces:**
- 端到端验证：进入 → 转发 → 退出 → 记忆隔离

- [ ] **Step 1: 增加集成测试**

```python
@pytest.mark.anyio
async def test_kimi_mode_message_forwarding(orch):
    orch._enter_kimi_mode("u1", "call_my_kimi")
    orch.ai.execute = AsyncMock(return_value=MagicMock(
        stdout="已修改 README", stderr="", exit_code=0
    ))

    out = await orch._handle_kimi_mode("u1", "帮我改一下 README")
    assert "已修改 README" in out.text
    orch.ai.execute.assert_awaited_once()


@pytest.mark.anyio
async def test_kimi_mode_memory_isolation(orch):
    orch._enter_kimi_mode("u1", "call_my_kimi")
    orch.ai.execute = AsyncMock(return_value=MagicMock(
        stdout="ok", stderr="", exit_code=0
    ))

    agent = orch._get_or_create_agent("u1")
    before = len(agent.memory.messages)
    await orch._handle_kimi_mode("u1", "hello kimi")
    after = len(agent.memory.messages)
    assert before == after
```

- [ ] **Step 2: 运行 Orchestrator 测试**

Run: `E:\\conda-namespace\\envs\\langGraph\\python.exe -m pytest tests/test_orchestrator.py -v`
Expected: PASS

- [ ] **Step 3: 全量回归测试**

Run: `E:\\conda-namespace\\envs\\langGraph\\python.exe -m pytest`
Expected: 所有测试 PASS

- [ ] **Step 4: 提交**

```bash
git add tests/test_orchestrator.py
git commit -m "test: 增加 Kimi 模式集成测试与记忆隔离验证"
```

---

### Task 6: 文档与导航更新

**Files:**
- Modify: `CLAUDE.md`（更新架构/组件描述）
- Modify: `docs/development/plan.md`（如存在且需要）

**Interfaces:**
- 文档内容准确反映 Kimi 直连模式

- [ ] **Step 1: 更新 CLAUDE.md**

在 `CLAUDE.md` 的「架构概览」或「快速导航」中增加一句：

```markdown
- [Kimi 直连模式设计](docs/superpowers/specs/2026-06-23-kimi-direct-mode-design.md) — Agent 识别意图后进入挂机，消息直接转发 Kimi Code CLI
```

- [ ] **Step 2: 提交**

```bash
git add CLAUDE.md
git commit -m "docs: 更新 CLAUDE.md 导航，增加 Kimi 直连模式"
```

---

## Self-Review

1. **Spec coverage**: 配置模型、StateManager、Orchestrator 路由、进入/退出、消息转发、记忆隔离、测试、文档均有对应 task。
2. **Placeholder scan**: 无 TBD/TODO/实现 later。
3. **Type consistency**: `KimiSession` 字段与 `StateManager` 方法签名一致；`AgentConfig.kimi_mode` 类型一致；`handle()` 返回类型一致。

---

*Plan date: 2026-06-23*
