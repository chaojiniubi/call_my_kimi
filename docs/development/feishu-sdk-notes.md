# 飞书 SDK 开发注意事项

> **定位**：本项目与飞书开放平台 SDK（lark-oapi）交互时的踩坑记录与开发规范。
>
> **原则**：所有与飞书相关的功能，必须以**官方文档**或**官方 SDK 源码**为准，不能凭直觉假设属性名。

---

## 核心教训

### 教训 1：EventMessage 的属性名是 `message_type`，不是 `msg_type`

**背景**：2026-07-09 功能测试时，用户发送"你好"消息长时间无响应。

**排查过程**：
1. 日志显示服务收到事件但过滤掉了
2. 代码中使用了 `hasattr(msg, "msg_type")` 检查
3. 实际飞书 SDK 中 `EventMessage` 类的属性名是 `message_type`

**错误代码**：
```python
# ❌ 错误：凭直觉假设属性名
if msg.msg_type == "text":  # AttributeError!
```

**正确代码**：
```python
# ✅ 正确：以 SDK 源码为准
if msg.message_type == "text":
```

**SDK 源码依据**（`lark_oapi.api.im.v1.model.p2_im_message_receive_v1.EventMessage`）：
```python
class EventMessage(object):
    _types = {
        "message_id": str,
        "root_id": str,
        "parent_id": str,
        "create_time": int,
        "update_time": int,
        "chat_id": str,
        "thread_id": str,
        "chat_type": str,
        "message_type": str,  # <-- 官方属性名
        "content": str,
        "mentions": List[MentionEvent],
        "user_agent": str,
        "lark_agent_context": LarkAgentContext,
    }
```

**影响范围**：
- `src/adapters/feishu.py` 中的 `_on_event()` 方法
- 消息类型判断：`text`、`post`、`image`、`media`、`file`
- 注意：`CreateMessageRequestBody` 使用的是 `msg_type`（发送消息时），与 `EventMessage` 的 `message_type`（接收消息时）不同！

---

## 消息类型支持

### 已支持的飞书消息类型

| 飞书 message_type | 处理方式 | 说明 |
|---|---|---|
| `text` | 直接提取文字 | 纯文本消息 |
| `post` | 解析富文本内容 | **文字+图片混合消息**，提取所有文字和图片 |
| `image` | 下载图片 | 单张图片消息 |
| `media` | 下载视频 | 视频消息 |
| `file` | 下载文件 | 根据扩展名判断图片或视频 |

### post 消息（富文本）

**背景**：2026-07-09 功能测试时，用户发送"文字+图片"混合消息，被错误标记为不支持的 `post` 类型。

**飞书 post 消息格式**：
```json
{
  "zh_cn": {
    "title": "",
    "content": [
      [{"tag": "text", "text": "文字内容"}],
      [{"tag": "img", "image_key": "img_xxx"}],
      [{"tag": "text", "text": "更多文字"}]
    ]
  }
}
```

**解析逻辑**（`_parse_post_content()` 方法）：
1. 提取所有 `tag=text` 的文字内容，按顺序拼接
2. 下载所有 `tag=img` 的图片，保存到 `workspace/temp_file/<user_id>/`
3. 返回 `(text, image_paths)` 元组

**注意**：`post` 消息在手机端发送"文字+图片"时常见。

---

## 开发规范

### 规范 1：查阅 SDK 源码确认属性名

在操作飞书 SDK 对象前，先用以下方式确认属性名：

```python
from lark_oapi.api.im.v1.model.p2_im_message_receive_v1 import EventMessage
import inspect

# 查看类定义
print(inspect.getsource(EventMessage))

# 或查看 _types 字典
print(EventMessage._types)
```

### 规范 2：区分接收和发送的消息类型字段

| 场景 | 类 | 字段名 |
|---|---|---|
| 接收消息（WebSocket 事件） | `EventMessage` | `message_type` |
| 发送消息（API 请求） | `CreateMessageRequestBody` | `msg_type` |

### 规范 3：添加防御性检查

对不确定的属性，使用 `hasattr()` 或 `getattr()` 进行安全访问：

```python
# 安全获取消息类型
msg_type = getattr(msg, "message_type", None)
if msg_type is None:
    logger.debug("收到非消息事件，忽略")
    return
```

### 规范 4：测试覆盖真实事件结构

测试中使用 SDK 实际的事件结构，不要手动构造错误的属性：

```python
# ❌ 错误：假设属性名
msg.msg_type = "text"

# ✅ 正确：使用 SDK 实际属性名
msg.message_type = "text"
```

---

## 相关文件

- `src/adapters/feishu.py` — 飞书适配器实现
- `tests/test_feishu.py` — 飞书适配器测试
- 飞书 SDK 文档：https://open.feishu.cn/document/uAjLw4CM/ukTMukTMukTM/reference/im-v1/message/events

---

*记录日期：2026-07-09*
*记录人：Kimi Code CLI*
