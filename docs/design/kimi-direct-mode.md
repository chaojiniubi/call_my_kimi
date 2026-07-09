# Kimi 直连模式功能说明

> 定位：补充设计文档，记录 2026-06-24 上线的数字序号项目选择与图片/视频支持能力。

## 能力摘要

1. **进入模式**：用户自然语言表达「直接跟 Kimi 说」等意图，Agent 识别后询问项目。
2. **项目选择**：列出 `workspace/` 下目录并带数字序号，支持回复 `1`、`第一个`、`第2个` 或完整项目名。
3. **消息转发**：进入模式后，用户文字消息直接作为 task 转发给 Kimi Code CLI。
4. **媒体支持**：接收飞书图片/视频消息，下载到 `workspace/temp_file/<user_id>/`，与文字一起拼入 prompt。
5. **退出清理**：用户退出直连模式时，自动清理该用户的临时媒体目录。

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
- 模糊指令：`退出` 等 `ambiguous_exit_phrases` 需二次确认。
- 退出时调用 `_cleanup_kimi_temp_files(user_id)`，递归删除对应临时目录。

## 相关文件

- `src/core/orchestrator.py` — 进入/退出/选择/转发/清理逻辑
- `src/adapters/feishu.py` — 媒体下载与消息解析
- `src/adapters/kimi_code.py` — `execute_prompt()` 支持 stream-json 输出
- `src/models/message.py` — `IncomingMessage` 的 `image_paths` / `video_paths`
- `skills/kimi-code.md` — Kimi Code CLI 调用参考（含登录与模型配置）

---

*更新日期：2026-06-24*
