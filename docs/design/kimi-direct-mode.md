# Kimi 直连模式功能说明

> 定位：补充设计文档，记录 2026-06-24 上线的数字序号项目选择与图片/视频支持能力；2026-07-14 升级为基于 Kimi Code Server API 的实现。

## 能力摘要

1. **进入模式**：用户自然语言表达「直接跟 Kimi 说」等意图，Agent 识别后询问项目。
2. **项目选择**：列出 `workspace/` 下目录并带数字序号，支持回复 `1`、`第一个`、`第2个` 或完整项目名。
3. **消息转发**：进入模式后，用户文字消息通过本地 Kimi Code Server REST API 转发给 Kimi。
4. **模式开关**：支持在对话中随时切换思考模式、计划模式、YOLO/Auto 权限模式。
5. **媒体支持**：接收飞书图片/视频消息，下载到 `workspace/temp_file/<user_id>/`，与文字一起拼入 prompt。
6. **退出清理**：用户退出直连模式时，自动清理该用户的临时媒体目录。

## 架构变化（2026-07-14）

旧实现通过子进程调用 `kimi -p ... --output-format stream-json` 转发消息，存在以下限制：

- `kimi -p` 非交互模式无法与 `--plan` / `--auto` / `--yolo` 组合。
- 无法查询 Kimi 的真实会话列表，历史记录只能由服务自己维护。

新实现改为启动本地 `kimi server`，通过 REST API 创建/恢复会话、提交 prompt、查询状态：

```bash
kimi server run --keep-alive --dangerous-bypass-auth
```

服务启动时会自动检测并拉起 Kimi server（默认监听 `127.0.0.1:58627`），退出时自动停止。

### 新增/变更文件

| 文件 | 职责 |
|---|---|
| `src/adapters/kimi_server_client.py` | Kimi Server REST API 客户端 |
| `src/adapters/kimi_server_manager.py` | `kimi server` 进程生命周期管理 |
| `src/adapters/kimi_code.py` | 适配器入口，将模式标志转换为 API 参数 |
| `src/core/kimi_commands.py` | 新增计划/YOLO/Auto 模式切换指令 |
| `src/core/orchestrator.py` | 从 server API 查询历史会话列表 |

## 模式开关

进入 Kimi 直连模式后，发送以下指令可切换当前会话的执行模式：

| 指令 | 作用 |
|---|---|
| `开启思考模式` / `关闭思考模式` | 控制 Kimi 是否进行深度思考（服务端仍只返回最终 text） |
| `开启计划模式` / `关闭计划模式` | 只读探索代码并生成实现方案 |
| `开启YOLO` / `关闭YOLO` | 自动批准普通工具调用 |
| `开启Auto` / `关闭Auto` | 完全自动，自动忽略用户提问 |
| `kimi指令` | 查看所有可用指令 |

> 进入直连模式时默认开启 YOLO 模式。

## 项目选择

`AgentOrchestrator._ask_kimi_project()` 列出目录并编号：

```
1. call_my_kimi
2. another_project
```

`AgentOrchestrator._resolve_project_choice()` 解析规则：

| 输入示例 | 解析结果 |
|---|---|
| `1` | 第 1 个项目 |
| `第一个` / `第1个` / `第一` | 第 1 个项目 |
| `call_my_kimi` | 匹配项目名 |

## 媒体处理

### 消息类型

| 飞书 msg_type | 处理方式 |
|---|---|
| `text` | 作为文字 |
| `image` | 下载为图片，拼入 `@path` |
| `media` | 下载为视频，拼入 `@path` |
| `file` | 视频扩展名归入视频，其他按图片处理 |

### 文件存放

- 目录：`workspace/temp_file/<user_id>/`
- 命名：`<原始文件名>_<安全化 file_key><扩展名>`
- 去重：使用 `message_id` + `file_key` 保证唯一

### Prompt 拼接

`AgentOrchestrator._build_kimi_prompt()` 生成：

```
分析这张图
@C:/.../workspace/temp_file/ou_xxx/img_msgid_key.png
```

仅媒体无文字时，默认前缀为 `请分析以下媒体：`。

## 退出与清理

- 退出指令：`退出kimi code` 等 `force_exit_phrases` 立即退出。
