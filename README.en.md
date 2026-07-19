# Call My Kimi

A local agent service based on Python 3.12+, integrating Lark (Feishu) / QQ bot and Kimi Code CLI, allowing you to command Kimi to modify local project code directly via Feishu private messages or QQ messages.

## Features

### 🤖 Main Agent Mode

- Receive natural-language instructions via Feishu private messages or QQ messages
- Automatically judge intent and call tools to complete file read/write, command execution, Git operations, etc.
- Support complex task planning and dangerous operation confirmation
- Context management and warnings

### 🚀 Kimi Direct Mode

- User says "I want to talk to Kimi directly" to enter
- Feishu messages are forwarded to Kimi via the local **Kimi Code Server REST API**
- Support images/videos as prompt attachments
- **Session management**: new session, switch historical session, continue previous session
- **Mode toggles**: thinking mode, plan mode, YOLO/Auto permission mode can be switched anytime during conversation
- YOLO is enabled by default when entering the mode

### 💬 Context Management

| Command | Action |
|---|---|
| `context status` / `status` | Query current token usage and message count |
| `compact context` / `compact` | Use LLM to compress history into a summary |
| `clear memory` / `clear` | Reset conversation history, keep system prompt |

### 📎 Messaging Platform Support

| Platform | Description |
|---|---|
| Feishu private chat | Text, post (rich text), image, video/file |
| QQ | C2C private chat, group @ messages; for private personal use without whitelist restriction |

---

## Quick Start

### 1. Environment Setup

```bash
# After cloning the repo, install dependencies
pip install -r requirements.txt

# Or install the dev version
pip install -e ".[dev]"
```

### 2. Configuration

```bash
cp config.yaml.example config.yaml
# Edit config.yaml with your credentials
```

Key configuration items:

```yaml
# Platform config: active selects feishu or qq
platform:
  active: "feishu"
  feishu:
    app_id: "cli_xxx"
    app_secret: "xxx"
  qq:
    app_id: "your_app_id"
    app_secret: "your_app_secret"
    is_sandbox: true

# LLM configuration
llm:
  provider: "deepseek"
  model: "deepseek-v4-flash"
  api_key: "sk-xxx"
  base_url: "https://api.deepseek.com"

# Local workspace
security:
  workspace: "E:\\work\\py-workspace"
  whitelist:
    - "ou_xxx"  # Required for Feishu open_id; QQ is for private personal use without whitelist

# Interface and prompt language: zh / en
language: "zh"
```

### 3. Start Service

```bash
python -m src.main
```

After startup, the service connects to Feishu or QQ via WebSocket and listens for private messages.

---

## Usage Examples

### Let the Main Agent Modify Code

```
You: Help me add a hello world script to call_my_kimi
```

The Agent will judge intent, choose tools, execute modifications, and return results.

### Enter Kimi Direct Mode

```
You: I want to talk to Kimi directly about call_my_kimi

Bot: [System] Entered Kimi direct mode, project: call_my_kimi
     The service will forward your messages to the kimi command.
     By default it continues the previous session for this project;
     send "new session" to create one;
     send "switch session" to view/switch historical sessions;
     reply "exit kimi code" to exit.
```

After entering, your messages are sent directly to the `kimi` command-line tool, and Kimi's replies are returned as-is.

### Manage Sessions in Kimi Direct Mode

```
You: new session
Bot: [System] New Kimi session created.
     Project: call_my_kimi
     You can now send messages directly to Kimi.

You: switch session
Bot: Recent historical sessions for project "call_my_kimi":

     1. Help me add a hello world script  ·  5 minutes ago
     2. My name is Xiao Ming  ·  just now

     Reply with the number (e.g. 1) to switch;
     reply "cancel" to keep the current session.

You: 1
Bot: [System] Switched to historical session: Help me add a hello world script
     You can continue sending messages now.
```

---

## Project Structure

```
├── src/
│   ├── adapters/      # External service adapters (Feishu, Kimi Code CLI / Server)
│   ├── agent/         # Agent core (memory, tool registry, context management)
│   ├── core/          # Business orchestration (Orchestrator, Executor, State, etc.)
│   ├── i18n/          # Multi-language prompt catalog (prompts/zh.md / prompts/en.md)
│   ├── llm/           # LLM call wrapper (LiteLLM)
│   ├── models/        # Data models
│   ├── tools/         # Tool implementations
│   └── utils/         # Utility functions
├── tests/             # Test cases
├── docs/              # Design docs and dev notes
│   ├── design/        # Feature design documents
│   └── development/   # Development pitfall notes
├── skills/            # Project-level skills
├── pyproject.toml     # Project configuration
├── requirements.txt   # Dependencies
├── config.yaml.example # Configuration example
└── README.en.md       # English README
```

---

## Development

### Run Tests

```bash
pytest

# Skip tests requiring trio (trio not installed in current environment)
pytest -k "not trio"
```

Current test coverage: 141 passed.

### Main Documents

| Document | Content |
|---|---|
| `docs/design/overview.md` | Overall project architecture |
| `docs/design/kimi-direct-mode.md` | Kimi direct mode design |
| `docs/design/kimi-session-management.md` | Kimi session management design |
| `docs/design/context-management.md` | Context monitoring and management |
| `docs/development/feishu-sdk-notes.md` | Feishu SDK pitfalls |
| `docs/development/kimi-server-notes.md` | Kimi Code Server integration pitfalls |

---

## Notes

1. **Kimi Code CLI needs to be logged in and configured with a default model first**: run `kimi` in the terminal where this service runs, use `/login` to log in or configure `default_model`.
2. **Kimi server auto-management**: The service detects and starts `kimi server run --keep-alive --dangerous-bypass-auth` on startup, and stops it on exit; by default it only listens on `127.0.0.1:58627`.
3. **workspace path**: The service can only access the directory and subdirectories specified by `security.workspace` in `config.yaml`.
4. **Service restart rebuilds platform connection**: Historical sessions are queried from the Kimi server first; the local JSON file (`~/.call_my_kimi/kimi_history.json`) serves as a persistent backup and will not be lost.
5. **QQ is for private personal use**: No whitelist restriction; make sure the bot is only added/accessed by yourself.

---

## License

MIT
