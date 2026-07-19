# Call My Kimi

[English README](README.en.md)

基于 Python 3.12+ 的本地 Agent 服务，集成 Lark（飞书）/ QQ 机器人与 Kimi Code CLI，让你在飞书私聊或 QQ 消息中直接指挥 Kimi 修改本地项目代码。

## 功能特性

### 🤖 主 Agent 模式

- 接收飞书私聊或 QQ 消息的自然语言指令
- 自动判断意图，调用工具完成文件读写、命令执行、Git 操作等
- 支持复杂任务规划与危险操作确认
- 上下文管理与预警

### 🚀 Kimi 直连模式

- 用户说「我要直接跟 kimi 说」即可进入
- 飞书消息通过本地 **Kimi Code Server REST API** 转发给 Kimi
- 支持图片/视频作为 prompt 附件
- **会话管理**：新建会话、切换历史会话、继续上一个会话
- **模式开关**：思考模式、计划模式、YOLO/Auto 权限模式可在对话中随时切换
- 进入模式时默认开启 YOLO（自动批准普通工具调用）

### 💬 上下文管理

| 指令 | 作用 |
|---|---|
| `上下文状态` / `status` | 查询当前 token 使用量、消息数 |
| `压缩上下文` / `compact` | 使用 LLM 将历史对话压缩为摘要 |
| `清空记忆` / `clear` | 重置对话历史，保留 system prompt |

### 📎 消息平台支持

| 平台 | 说明 |
|---|---|
| 飞书私聊 | 文字、post（富文本）、图片、视频/文件 |
| QQ | C2C 私聊、群 @ 消息；私有化个人使用，不限制白名单 |

---

## 快速开始

### 1. 环境准备

```bash
# 克隆仓库后安装依赖
pip install -r requirements.txt

# 或安装开发版本
pip install -e ".[dev]"
```

### 2. 配置

```bash
cp config.yaml.example config.yaml
# 编辑 config.yaml 填入你的配置
```

关键配置项：

```yaml
# 平台配置：active 选择 feishu 或 qq
platform:
  active: "feishu"
  feishu:
    app_id: "cli_xxx"
    app_secret: "xxx"
  qq:
    app_id: "你的AppID"
    app_secret: "你的AppSecret"
    is_sandbox: true

# LLM 配置
llm:
  provider: "deepseek"
  model: "deepseek-v4-flash"
  api_key: "sk-xxx"
  base_url: "https://api.deepseek.com"

# 本地 workspace
security:
  workspace: "E:\\work\\py-workspace"
  whitelist:
    - "ou_xxx"  # 飞书用户需要填 open_id；QQ 为私有化个人使用，不限制白名单

# 界面与提示词语言：zh / en
language: "zh"
```

### 3. 启动服务

```bash
python -m src.main
```

服务启动后会通过 WebSocket 连接飞书或 QQ，接收私聊消息。

---

## 使用示例

### 让主 Agent 修改代码

```
你：帮我给 call_my_kimi 添加一个 hello world 脚本
```

Agent 会判断意图、选择工具、执行修改并返回结果。

### 进入 Kimi 直连模式

```
你：我要直接跟 kimi 说 call_my_kimi

机器人：[系统] 已进入 Kimi 直连模式，项目：call_my_kimi
       服务会调用 kimi 命令转发你的消息。
       默认继续该项目上一个会话；发送「新建会话」可新建；
       发送「切换会话」可查看/切换历史会话；
       回复「退出kimi code」可退出。
```

进入后，你的消息会直接发给 `kimi` 命令行工具，Kimi 的回复会原样返回。

### 在 Kimi 直连模式下管理会话

```
你：新建会话
机器人：[系统] 已调用 kimi 命令新建会话。
       项目：call_my_kimi
       现在可以直接发送消息给 Kimi 了。

你：切换会话
机器人：项目「call_my_kimi」最近的历史会话：

       1. 帮我添加 hello world 脚本  ·  5 分钟前
       2. 我叫小明  ·  刚刚

       回复序号（如 1）切换；
       回复「取消」保持当前会话。

你：1
机器人：[系统] 已切换到历史会话：帮我添加 hello world 脚本
       现在可以继续发送消息了。
```

---

## 项目结构

```
├── src/
│   ├── adapters/      # 外部服务适配器（飞书、Kimi Code CLI / Server）
│   ├── agent/         # Agent 核心（记忆、工具注册表、上下文管理）
│   ├── core/          # 业务编排（Orchestrator、Executor、State 等）
│   ├── i18n/          # 多语言提示词目录（prompts/zh.md / prompts/en.md）
│   ├── llm/           # LLM 调用封装（LiteLLM）
│   ├── models/        # 数据模型
│   ├── tools/         # 工具实现
│   └── utils/         # 工具函数
├── tests/             # 测试用例
├── docs/              # 设计文档与开发笔记
│   ├── design/        # 功能设计文档
│   └── development/   # 开发踩坑记录
├── skills/            # 项目级 skill
├── pyproject.toml     # 项目配置
├── requirements.txt   # 依赖列表
└── config.yaml.example # 配置示例
```

---

## 开发

### 运行测试

```bash
pytest

# 跳过需要 trio 的测试（当前环境未安装 trio）
pytest -k "not trio"
```

当前测试覆盖：141 passed。

### 主要文档

| 文档 | 内容 |
|---|---|
| `docs/design/overview.md` | 项目整体架构 |
| `docs/design/kimi-direct-mode.md` | Kimi 直连模式设计 |
| `docs/design/kimi-session-management.md` | Kimi 会话管理设计 |
| `docs/design/context-management.md` | 上下文监控与管理 |
| `docs/development/feishu-sdk-notes.md` | 飞书 SDK 踩坑记录 |
| `docs/development/kimi-server-notes.md` | Kimi Code Server 接入踩坑记录 |

---

## 注意事项

1. **Kimi Code CLI 需要先登录并配置默认模型**：在运行本服务的终端执行 `kimi`，使用 `/login` 登录或配置 `default_model`。
2. **Kimi server 自动管理**：服务启动时会检测并拉起 `kimi server run --keep-alive --dangerous-bypass-auth`，退出时自动停止；默认只监听 `127.0.0.1:58627`。
3. **workspace 路径**：服务只能访问 `config.yaml` 中 `security.workspace` 指定的目录及其子目录。
4. **服务重启后平台连接会重建**：历史会话优先从 Kimi server 查询，本地 JSON（`~/.call_my_kimi/kimi_history.json`）作为持久化备份，不会丢失。
5. **QQ 为私有化个人使用**：不限制白名单，请确保机器人仅由你本人添加/访问。

---

## 许可证

MIT
