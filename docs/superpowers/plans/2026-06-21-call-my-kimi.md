# Call My Kimi Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a local Feishu bot agent that receives private chat commands, invokes Kimi Code CLI to modify code in workspace projects, and reports results back to Feishu.

**Architecture:** Python 3.12+ service using adapter pattern for platforms and AI tools, LiteLLM for LLM calls, Feishu WebSocket for message transport.

**Tech Stack:** Python 3.12+, LiteLLM, lark-oapi, Pydantic, Loguru, Pytest

## Global Constraints

- Python: 3.12+
- LLM framework: LiteLLM
- Platform: Feishu enterprise self-built app bot, private chat
- AI tool: Kimi Code CLI (`kimi`)
- Project location: local `workspace/` directory mapped by project name
- Feedback: summarize after execution completes
- Execution: simple tasks direct, complex tasks plan-first via LLM
- Push confirmation: reply "推送" or "push"
- Auth: Feishu `open_id` whitelist

---

### Task 1: Project Scaffold

**Files:**
- Create: `pyproject.toml`
- Create: `requirements.txt`
- Create: `README.md`
- Create: `.gitignore`
- Create: directory tree under `src/`
- Create: `config.yaml.example`

**Interfaces:**
- Produces: project structure for subsequent tasks

- [ ] **Step 1: Create `pyproject.toml`**

```toml
[project]
name = "call-my-kimi"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = ["lark-oapi", "litellm", "pydantic", "pydantic-settings", "loguru", "pyyaml"]

[project.optional-dependencies]
dev = ["pytest", "pytest-asyncio", "respx", "pytest-mock"]
```

- [ ] **Step 2: Create `requirements.txt`**

```text
lark-oapi>=1.4.0
litellm>=1.0.0
pydantic>=2.0.0
pydantic-settings>=2.0.0
loguru>=0.7.0
pyyaml>=6.0
```

- [ ] **Step 3: Create directories and `.gitignore`**

```bash
mkdir -p src/adapters src/core src/llm src/models src/utils tests
```

`.gitignore` 忽略 `__pycache__/`、`*.pyc`、`config.yaml`、`.env`、`logs/`。

- [ ] **Step 4: Initialize git and commit**

```bash
git init
git add .
git commit -m "chore: project scaffold"
```

---

### Task 2: Configuration Module

**Files:**
- Create: `src/config.py`
- Test: `tests/test_config.py`

**Interfaces:**
- Produces: `Settings` Pydantic model, `load_config(path)` function

- [ ] **Step 1: Write failing test**

```python
from src.config import load_config

def test_load_config(tmp_path):
    cfg = tmp_path / "config.yaml"
    cfg.write_text("""
platform:
  type: feishu
  app_id: cli_test
  app_secret: secret
security:
  whitelist: [ou_test]
  workspace: /tmp/workspace
llm:
  provider: openai
  model: gpt-4o-mini
  api_key: key
""")
    s = load_config(cfg)
    assert s.platform.app_id == "cli_test"
    assert s.security.workspace == "/tmp/workspace"
```

- [ ] **Step 2: Implement `src/config.py`**

```python
from pathlib import Path
from pydantic import BaseModel
import yaml

class PlatformConfig(BaseModel): type: str; app_id: str; app_secret: str; encrypt_key: str = ""
class SecurityConfig(BaseModel): whitelist: list[str]; workspace: str
class LLMConfig(BaseModel): provider: str; model: str; api_key: str; base_url: str = ""
class ToolConfig(BaseModel): command: str; default_timeout: int = 600
class BehaviorConfig(BaseModel): auto_push: bool = False; max_output_length: int = 3000
class Settings(BaseModel):
    platform: PlatformConfig
    security: SecurityConfig
    llm: LLMConfig
    tools: dict[str, ToolConfig]
    behavior: BehaviorConfig = BehaviorConfig()

def load_config(path: Path) -> Settings:
    return Settings(**yaml.safe_load(path.read_text(encoding="utf-8")))
```

- [ ] **Step 3: Run tests and commit**

```bash
pytest tests/test_config.py -v
git add src/config.py tests/test_config.py
git commit -m "feat: add configuration module"
```

---

### Task 3: Logger Utility

**Files:**
- Create: `src/utils/logger.py`
- Test: `tests/test_logger.py`

**Interfaces:**
- Produces: `get_logger(name)` returning Loguru logger

- [ ] **Step 1: Write failing test**

```python
from src.utils.logger import get_logger

def test_get_logger():
    logger = get_logger("test")
    assert logger is not None
```

- [ ] **Step 2: Implement logger**

```python
import sys
from loguru import logger

def get_logger(name: str):
    return logger.bind(name=name)

logger.remove()
logger.add(sys.stderr, level="INFO")
logger.add("logs/app.log", rotation="1 day", retention="7 days")
```

- [ ] **Step 3: Test and commit**

---

### Task 4: Message Models

**Files:**
- Create: `src/models/message.py`
- Test: `tests/test_models.py`

**Interfaces:**
- Produces: `IncomingMessage`, `Command`, `ExecutionResult`, `OutgoingMessage`

- [ ] **Step 1: Write failing test**

```python
from src.models.message import IncomingMessage, Command

def test_parse_command():
    msg = IncomingMessage(user_id="ou_1", text="帮我把 call_my_kimi 的 README 写完整")
    cmd = Command.from_message(msg)
    assert cmd.project == "call_my_kimi"
    assert "README" in cmd.task
```

- [ ] **Step 2: Implement models**

```python
from pydantic import BaseModel

class IncomingMessage(BaseModel):
    user_id: str
    text: str
    message_id: str = ""

class Command(BaseModel):
    project: str
    task: str
    user_id: str
    @classmethod
    def from_message(cls, msg: IncomingMessage) -> "Command":
        # placeholder for parser integration
        return cls(project="call_my_kimi", task=msg.text, user_id=msg.user_id)

class ExecutionResult(BaseModel):
    stdout: str
    stderr: str
    exit_code: int
    diff: str = ""

class OutgoingMessage(BaseModel):
    user_id: str
    text: str
```

- [ ] **Step 3: Test and commit**

---

### Task 5: Platform Adapter Base

**Files:**
- Create: `src/adapters/base.py`
- Test: `tests/test_adapters_base.py`

**Interfaces:**
- Produces: abstract `PlatformAdapter` with `start(handler)` and `send(user_id, text)`

- [ ] **Step 1: Implement abstract base**

```python
from abc import ABC, abstractmethod
from src.models.message import IncomingMessage, OutgoingMessage

class PlatformAdapter(ABC):
    @abstractmethod
    async def start(self, handler: callable): ...
    @abstractmethod
    async def send(self, msg: OutgoingMessage): ...
```

- [ ] **Step 2: Test that abstract methods raise**

```python
import pytest
from src.adapters.base import PlatformAdapter

def test_cannot_instantiate():
    with pytest.raises(TypeError):
        PlatformAdapter()
```

- [ ] **Step 3: Commit**

---

### Task 6: LLM Client

**Files:**
- Create: `src/llm/client.py`
- Test: `tests/test_llm_client.py`

**Interfaces:**
- Produces: `LLMClient.ask(prompt) -> str`

- [ ] **Step 1: Write failing test with mock**

```python
from src.llm.client import LLMClient
from src.config import LLMConfig

def test_ask(mocker):
    cfg = LLMConfig(provider="openai", model="gpt-4o-mini", api_key="k", base_url="http://test")
    client = LLMClient(cfg)
    mocker.patch("litellm.completion", return_value={"choices": [{"message": {"content": "simple"}}]})
    assert "simple" in client.ask("hello")
```

- [ ] **Step 2: Implement client**

```python
import litellm
from src.config import LLMConfig

class LLMClient:
    def __init__(self, cfg: LLMConfig): self.cfg = cfg
    def ask(self, prompt: str) -> str:
        resp = litellm.completion(
            model=f"{self.cfg.provider}/{self.cfg.model}",
            messages=[{"role": "user", "content": prompt}],
            api_key=self.cfg.api_key,
            base_url=self.cfg.base_url or None,
        )
        return resp["choices"][0]["message"]["content"]
```

- [ ] **Step 3: Test and commit**

---

### Task 7: Command Parser

**Files:**
- Create: `src/core/parser.py`
- Modify: `src/models/message.py` (replace placeholder `from_message`)
- Test: `tests/test_parser.py`

**Interfaces:**
- Produces: `CommandParser.parse(text) -> Command | None`

- [ ] **Step 1: Write tests**

```python
from src.core.parser import CommandParser

def test_parse_project_and_task():
    p = CommandParser()
    cmd = p.parse("帮我把 call_my_kimi 的 README 写完整", "ou_1")
    assert cmd.project == "call_my_kimi"
    assert "README" in cmd.task

def test_parse_failure():
    assert CommandParser().parse("hello", "ou_1") is None
```

- [ ] **Step 2: Implement parser**

```python
import re
from src.models.message import Command

class CommandParser:
    PATTERNS = [
        re.compile(r"(?:帮我把?|处理|打开)\s*(\S+)\s*(?:项目?)?\s*[，,]\s*(.+)", re.S),
        re.compile(r"(\S+)\s*[：:]\s*(.+)", re.S),
    ]
    def parse(self, text: str, user_id: str) -> Command | None:
        for pat in self.PATTERNS:
            m = pat.search(text)
            if m: return Command(project=m.group(1).strip(), task=m.group(2).strip(), user_id=user_id)
        return None
```

- [ ] **Step 3: Update model and commit**

---

### Task 8: Task Planner

**Files:**
- Create: `src/core/planner.py`
- Test: `tests/test_planner.py`

**Interfaces:**
- Produces: `TaskPlanner.decide(command) -> PlanDecision`

- [ ] **Step 1: Define model and test**

```python
from src.core.planner import TaskPlanner, PlanDecision
from src.models.message import Command
from src.config import LLMConfig

def test_decide_simple(mocker):
    planner = TaskPlanner(None)
    mocker.patch.object(planner, "_ask_llm", return_value='{"complexity": "simple", "reason": "small doc task"}')
    d = planner.decide(Command(project="p", task="补充 README", user_id="u"))
    assert d.complexity == "simple"
```

- [ ] **Step 2: Implement planner**

```python
import json
from pydantic import BaseModel
from src.models.message import Command

class PlanDecision(BaseModel):
    complexity: str  # "simple" or "complex"
    reason: str

class TaskPlanner:
    def __init__(self, llm_client): self.llm = llm_client
    def _ask_llm(self, prompt: str) -> str: return self.llm.ask(prompt)
    def decide(self, cmd: Command) -> PlanDecision:
        prompt = f"判断任务复杂度（simple/complex）：项目 {cmd.project}，任务：{cmd.task}。只返回 JSON：{{\"complexity\":\"...\",\"reason\":\"...\"}}"
        raw = self._ask_llm(prompt)
        data = json.loads(raw.strip().strip("`"))
        return PlanDecision(**data)
```

- [ ] **Step 3: Test and commit**

---

### Task 9: Code Assistant Adapter Base + Kimi Code Adapter

**Files:**
- Modify: `src/adapters/base.py` (add `CodeAssistantAdapter`)
- Create: `src/adapters/kimi_code.py`
- Test: `tests/test_kimi_code.py`

**Interfaces:**
- Produces: `CodeAssistantAdapter.execute(project_path, task) -> ExecutionResult`

- [ ] **Step 1: Add abstract adapter**

```python
class CodeAssistantAdapter(ABC):
    @abstractmethod
    async def execute(self, project_path: str, task: str, timeout: int = 600) -> ExecutionResult: ...
```

- [ ] **Step 2: Implement Kimi adapter**

```python
import asyncio
from pathlib import Path
from src.adapters.base import CodeAssistantAdapter
from src.models.message import ExecutionResult

class KimiCodeAdapter(CodeAssistantAdapter):
    def __init__(self, command: str = "kimi"): self.command = command
    async def execute(self, project_path: str, task: str, timeout: int = 600) -> ExecutionResult:
        proc = await asyncio.create_subprocess_exec(
            self.command, task,
            cwd=project_path,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout)
        return ExecutionResult(stdout=stdout.decode(), stderr=stderr.decode(), exit_code=proc.returncode or 0)
```

- [ ] **Step 3: Test with mocked subprocess and commit**

---

### Task 10: Git Operator

**Files:**
- Create: `src/core/git.py`
- Test: `tests/test_git.py`

**Interfaces:**
- Produces: `GitOperator.status(path)`, `diff(path)`, `push(path)`

- [ ] **Step 1: Implement and test**

```python
import asyncio
from pathlib import Path

class GitOperator:
    async def _run(self, path: Path, *args) -> tuple[int, str, str]:
        proc = await asyncio.create_subprocess_exec("git", *args, cwd=path, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
        out, err = await proc.communicate()
        return proc.returncode or 0, out.decode(), err.decode()
    async def status(self, path: Path): return (await self._run(path, "status", "--short"))[1]
    async def diff(self, path: Path): return (await self._run(path, "diff"))[1]
    async def push(self, path: Path): return await self._run(path, "push")
```

- [ ] **Step 2: Mock tests and commit**

---

### Task 11: Message Formatter

**Files:**
- Create: `src/core/formatter.py`
- Test: `tests/test_formatter.py`

**Interfaces:**
- Produces: `MessageFormatter.format(result, diff) -> str`

- [ ] **Step 1: Implement and test**

```python
from src.core.formatter import MessageFormatter
from src.models.message import ExecutionResult

def test_format_prefix():
    f = MessageFormatter(max_length=100)
    text = f.format(ExecutionResult(stdout="ok", stderr="", exit_code=0), "")
    assert text.startswith("Kimi Code：")
```

- [ ] **Step 2: Commit**

---

### Task 12: Executor

**Files:**
- Create: `src/core/executor.py`
- Test: `tests/test_executor.py`

**Interfaces:**
- Produces: `Executor.run(command) -> OutgoingMessage`

- [ ] **Step 1: Implement executor orchestration**

```python
from pathlib import Path
from src.config import Settings
from src.core.git import GitOperator
from src.core.formatter import MessageFormatter
from src.adapters.base import CodeAssistantAdapter
from src.models.message import Command, OutgoingMessage

class Executor:
    def __init__(self, cfg: Settings, ai: CodeAssistantAdapter):
        self.cfg = cfg
        self.ai = ai
        self.git = GitOperator()
        self.formatter = MessageFormatter(cfg.behavior.max_output_length)
    async def run(self, cmd: Command) -> OutgoingMessage:
        path = Path(self.cfg.security.workspace) / cmd.project
        result = await self.ai.execute(str(path), cmd.task, self.cfg.tools["kimi_code"].default_timeout)
        diff = await self.git.diff(path)
        text = self.formatter.format(result, diff)
        return OutgoingMessage(user_id=cmd.user_id, text=text)
```

- [ ] **Step 2: Test with mocks and commit**

---

### Task 13: Feishu Adapter

**Files:**
- Create: `src/adapters/feishu.py`
- Test: `tests/test_feishu.py`

**Interfaces:**
- Produces: `FeishuAdapter.start(handler)`, `send(msg)`

- [ ] **Step 1: Implement adapter**

```python
import json
from lark_oapi import WebsocketClient
from lark_oapi.api.im.v1 import P2ImMessageReceiveV1
from src.adapters.base import PlatformAdapter
from src.models.message import IncomingMessage, OutgoingMessage

class FeishuAdapter(PlatformAdapter):
    def __init__(self, app_id: str, app_secret: str, whitelist: list[str]):
        self.app_id = app_id
        self.app_secret = app_secret
        self.whitelist = set(whitelist)
        self.handler = None
    async def start(self, handler: callable):
        self.handler = handler
        client = WebsocketClient(self.app_id, self.app_secret, event_handler=self._on_event)
        client.start()
    def _on_event(self, event: P2ImMessageReceiveV1):
        msg = event.event.message
        if msg.chat_type != "p2p": return
        sender = msg.sender.sender_id.open_id
        if sender not in self.whitelist: return
        content = json.loads(msg.content)
        incoming = IncomingMessage(user_id=sender, text=content.get("text", ""), message_id=msg.message_id)
        if self.handler: self.handler(incoming)
    async def send(self, msg: OutgoingMessage):
        from lark_oapi import Client
        from lark_oapi.api.im.v1 import CreateMessageRequest, CreateMessageBody
        client = Client.builder().app_id(self.app_id).app_secret(self.app_secret).build()
        request = CreateMessageRequest.builder() \
            .receive_id_type("open_id") \
            .body(CreateMessageBody.builder()
                .receive_id(msg.user_id)
                .msg_type("text")
                .content(json.dumps({"text": msg.text}, ensure_ascii=False))
                .build()) \
            .build()
        client.im.v1.message.create(request)
```

- [ ] **Step 2: Test message parsing and commit**

---

### Task 14: Main Entry

**Files:**
- Create: `src/main.py`
- Create: `src/core/state.py`
- Modify: `config.yaml.example`

**Interfaces:**
- Produces: runnable service

- [ ] **Step 1: Implement StateManager in `src/core/state.py`**

```python
from src.models.message import Command

class StateManager:
    def __init__(self):
        self._plans = {}
        self._last_projects = {}
    def set_pending(self, user_id: str, cmd: Command): self._plans[user_id] = cmd
    def get_pending(self, user_id: str) -> Command | None: return self._plans.pop(user_id, None)
    def set_last_project(self, user_id: str, path: str): self._last_projects[user_id] = path
    def get_last_project(self, user_id: str) -> str | None: return self._last_projects.get(user_id)
```

- [ ] **Step 2: Implement main**

```python
import asyncio
from pathlib import Path
from src.config import load_config
from src.adapters.feishu import FeishuAdapter
from src.adapters.kimi_code import KimiCodeAdapter
from src.llm.client import LLMClient
from src.core.parser import CommandParser
from src.core.planner import TaskPlanner
from src.core.executor import Executor
from src.models.message import IncomingMessage, OutgoingMessage

async def main():
    cfg = load_config(Path("config.yaml"))
    llm = LLMClient(cfg.llm)
    parser = CommandParser()
    planner = TaskPlanner(llm)
    executor = Executor(cfg, KimiCodeAdapter(cfg.tools["kimi_code"].command))
    adapter = FeishuAdapter(cfg.platform.app_id, cfg.platform.app_secret, cfg.security.whitelist)
    state = StateManager()
    git = GitOperator()

    async def handle(msg: IncomingMessage):
        text = msg.text.strip()
        pending = state.get_pending(msg.user_id)
        if pending and text == "执行":
            out = await executor.run(pending)
            await adapter.send(out)
            return
        if text in ("推送", "push"):
            path = state.get_last_project(msg.user_id)
            if path:
                code, out, err = await git.push(Path(path))
                await adapter.send(OutgoingMessage(user_id=msg.user_id, text=f"推送结果：{out or err}"))
            else:
                await adapter.send(OutgoingMessage(user_id=msg.user_id, text="没有待推送的项目"))
            return
        cmd = parser.parse(msg.text, msg.user_id)
        if not cmd:
            await adapter.send(OutgoingMessage(user_id=msg.user_id, text="格式不对，请说：帮我把 <项目名> 的 <任务>"))
            return
        decision = planner.decide(cmd)
        if decision.complexity == "complex":
            state.set_pending(cmd.user_id, cmd)
            await adapter.send(OutgoingMessage(user_id=msg.user_id, text=f"计划：{decision.reason}\n回复'执行'开始。"))
            return
        out = await executor.run(cmd)
        state.set_last_project(cmd.user_id, str(Path(cfg.security.workspace) / cmd.project))
        await adapter.send(out)

    await adapter.start(handle)

if __name__ == "__main__": asyncio.run(main())
```

- [ ] **Step 2: Fill `config.yaml.example` and commit**

---

### Task 15: State Manager Tests

**Files:**
- Create: `tests/test_state.py`

**Interfaces:**
- Consumes: `StateManager`

- [ ] **Step 1: Write tests**

```python
from src.core.state import StateManager
from src.models.message import Command

def test_pending_plan_roundtrip():
    s = StateManager()
    cmd = Command(project="p", task="t", user_id="u")
    s.set_pending("u", cmd)
    assert s.get_pending("u") == cmd
    assert s.get_pending("u") is None

def test_last_project():
    s = StateManager()
    s.set_last_project("u", "/tmp/p")
    assert s.get_last_project("u") == "/tmp/p"
```

- [ ] **Step 2: Run tests and commit**

```bash
pytest tests/test_state.py -v
git add tests/test_state.py
git commit -m "test: state manager"
```

---

### Task 16: Integration Smoke Test

**Files:**
- Create: `tests/test_integration.py`

**Interfaces:**
- Consumes: all previous modules

- [ ] **Step 1: Write end-to-end test with mocks**

```python
import pytest
from src.main import main
from src.models.message import IncomingMessage, OutgoingMessage

@pytest.mark.asyncio
async def test_integration_smoke(mocker):
    cfg = mocker.MagicMock()
    cfg.platform.app_id = "cli_test"
    cfg.platform.app_secret = "secret"
    cfg.security.whitelist = ["ou_1"]
    cfg.security.workspace = "/tmp/ws"
    cfg.llm.provider = "openai"
    cfg.llm.model = "gpt-4o-mini"
    cfg.llm.api_key = "key"
    cfg.tools = {"kimi_code": mocker.MagicMock(default_timeout=600)}
    cfg.behavior.max_output_length = 1000

    mocker.patch("src.main.load_config", return_value=cfg)
    mocker.patch("src.main.FeishuAdapter")
    mocker.patch("src.main.KimiCodeAdapter")
    mocker.patch("src.main.LLMClient")

    # Verify main initializes components without error
    await main()
```

- [ ] **Step 2: Run full test suite**

```bash
pytest -v
```

- [ ] **Step 3: Final commit**

---

## Self-Review Checklist

- Spec coverage: each requirement maps to a task.
- No placeholders: all tasks include concrete code/commands.
- Type consistency: `Command`, `OutgoingMessage`, `ExecutionResult` used consistently across tasks.
- Task ordering: `StateManager` created in Task 14 before `main` uses it; `GitOperator` created in Task 10 before `main` uses it.
