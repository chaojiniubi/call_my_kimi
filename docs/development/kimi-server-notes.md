# Kimi Code Server 接入踩坑记录

> 记录 2026-07-14 将 Kimi 直连模式从 `kimi -p` 子进程迁移到 `kimi server` REST API 过程中遇到的问题与解决方案。

---

## 1. 为什么弃用 `kimi -p` 子进程模式

旧实现通过 `kimi -p "..." --output-format stream-json` 转发消息。该方式在 Kimi Code CLI 0.19.0 / 0.23.6 中存在明确限制：

```bash
kimi -p "..." --plan
# error: Cannot combine --prompt with --plan.

kimi -p "..." --yolo
# error: Cannot combine --prompt with --yolo.
```

因此无法支持计划模式、YOLO/Auto 权限模式。网络上流传的 `--print -p` 参数在当前稳定版（0.23.6）中也不存在：

```bash
kimi --print -p "..."
# error: unknown option '--print'
```

最终选择启动本地 `kimi server`，通过 REST API 完成所有操作。

---

## 2. `kimi server` 启动参数

```bash
kimi server run --keep-alive --dangerous-bypass-auth
```

- `--keep-alive`：防止没有客户端连接 60 秒后 server 自动退出。
- `--dangerous-bypass-auth`：关闭 bearer token 鉴权，方便程序化调用。

server 默认只监听 `127.0.0.1:58627`，关闭鉴权后仍只有本机能访问，风险可控。

---

## 3. 会话列表查询：Windows 路径比较坑

### 现象

调用 `GET /api/v1/sessions` 能拿到所有会话，但按 `metadata.cwd` 过滤当前项目时结果为空。

### 原因

server 中存储的 cwd 可能是 `E:\work\py-workspace\AgentGuard`（反斜杠），而代码里用 `Path.resolve()` 比较。单独测试时 `Path()` 比较为 `True`，但放到类方法中却始终为 `False`。

### 解决

改用 `os.path.normcase(os.path.abspath(...))` 进行大小写不敏感、格式统一的路径比较：

```python
import os

target = os.path.normcase(os.path.abspath(project_path))
item_path = os.path.normcase(os.path.abspath(cwd))
if item_path == target:
    result.append(item)
```

---

## 4. 消息去重：`list_messages` 倒序 + `after_id`

### 现象

每轮对话返回的内容都包含全部历史记录，出现：

```
回复1：你好。
回复2：你好。我是 Kimi。
回复3：你好。我是 Kimi。有什么可以帮你的吗？
```

### 原因

`GET /api/v1/sessions/{id}/messages` 返回的消息列表是**按时间倒序**的（最新在最前）。代码原本取 `before_messages[-1]["id"]` 作为 `after_id`，拿到的却是最早一条消息 ID，导致把整段历史都拉回来了。

### 解决

提交 prompt 前取最新一条消息 ID（`before_messages[0]["id"]`），再调用：

```python
messages = await client.list_messages(session_id, role="assistant", after_id=last_before_id)
```

这样只返回本轮新增回复。

---

## 5. 思考模式输出过滤

### 现象

开启思考模式后，Kimi 返回大量 `[thinking]` 中间过程，干扰用户阅读最终计划/建议。

### 解决

将"思考模式"重新定义为：控制模型是否进行深度思考（`thinking=detailed`），而**不**把思考过程展示给用户。`_render_messages()` 只保留 `role=assistant`、`type=text` 的内容。

---

## 6. 中文字符在本地终端显示乱码

### 现象

本地测试时 Kimi 返回的中文显示为乱码（如 `���`）。

### 原因

Windows 终端默认编码为 GBK，而 Python stdout 未强制 UTF-8。实际 HTTP 响应中的 JSON 字符串是正确 UTF-8 编码的，服务向飞书发送时也不会有问题。

### 结论

这是本地调试显示问题，不影响服务正常运行。不需要修改代码。

---

## 7. 飞书 `im.message.message_read_v1` 事件报错

### 现象

日志中大量出现：

```
[Lark] [ERROR] handle message failed ... err: processor not found, type: im.message.message_read_v1
```

### 原因

飞书 SDK 没有为"消息已读"事件注册处理器。该事件不影响消息收发，只是日志噪音。

### 结论

可以忽略，后续如需要可注册一个空处理器来消除日志。
