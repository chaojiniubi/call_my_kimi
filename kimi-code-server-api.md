# Kimi Code Server API 文档

> **版本：** 0.23.6  
> **协议：** OpenAPI 3.0.3  
> **说明：** 所有 JSON 响应均包裹在统一信封 `{ code, msg, data, request_id }` 中

---

## 目录

### 元数据

- [获取服务器元数据：`GET /api/v1/meta`](#get-api-v1-meta)
- [优雅关闭服务器：`POST /api/v1/shutdown`](#post-api-v1-shutdown)

### 认证

- [获取认证状态快照：`GET /api/v1/auth`](#get-api-v1-auth)
- [发起 OAuth 设备码登录：`POST /api/v1/oauth/login`](#post-api-v1-oauth-login)
- [轮询 OAuth 登录状态：`GET /api/v1/oauth/login`](#get-api-v1-oauth-login)
- [取消 OAuth 登录流程：`DELETE /api/v1/oauth/login`](#delete-api-v1-oauth-login)
- [退出 OAuth 登录：`POST /api/v1/oauth/logout`](#post-api-v1-oauth-logout)

### 配置

- [获取全局配置：`GET /api/v1/config`](#get-api-v1-config)
- [更新全局配置：`POST /api/v1/config`](#post-api-v1-config)

### 连接

- [列出 WebSocket 连接：`GET /api/v1/connections`](#get-api-v1-connections)

### 模型

- [列出模型别名：`GET /api/v1/models`](#get-api-v1-models)
- [设置默认模型：`POST /api/v1/models/{tail}`](#post-api-v1-models-tail)

### Provider

- [列出已配置的 Provider：`GET /api/v1/providers`](#get-api-v1-providers)
- [刷新 Provider 元数据：`POST /api/v1/providers{action}`](#post-api-v1-providersaction)
- [刷新单个 Provider：`POST /api/v1/providers/{tail}`](#post-api-v1-providers-tail)
- [获取单个 Provider：`GET /api/v1/providers/{provider_id}`](#get-api-v1-providers-provider_id)

### 会话

- [创建会话：`POST /api/v1/sessions`](#post-api-v1-sessions)
- [列出会话：`GET /api/v1/sessions`](#get-api-v1-sessions)
- [获取会话详情：`GET /api/v1/sessions/{session_id}`](#get-api-v1-sessions-session_id)
- [获取会话资料：`GET /api/v1/sessions/{session_id}/profile`](#get-api-v1-sessions-session_id-profile)
- [更新会话资料：`POST /api/v1/sessions/{session_id}/profile`](#post-api-v1-sessions-session_id-profile)
- [列出子会话：`GET /api/v1/sessions/{session_id}/children`](#get-api-v1-sessions-session_id-children)
- [创建子会话：`POST /api/v1/sessions/{session_id}/children`](#post-api-v1-sessions-session_id-children)
- [获取实时会话状态：`GET /api/v1/sessions/{session_id}/status`](#get-api-v1-sessions-session_id-status)
- [获取会话警告：`GET /api/v1/sessions/{session_id}/warnings`](#get-api-v1-sessions-session_id-warnings)
- [获取会话快照：`GET /api/v1/sessions/{session_id}/snapshot`](#get-api-v1-sessions-session_id-snapshot)
- [Fork 会话：`POST /api/v1/sessions/{session_id}:fork`](#post-api-v1-sessions-session_id-fork)
- [压缩会话：`POST /api/v1/sessions/{session_id}:compact`](#post-api-v1-sessions-session_id-compact)
- [撤销会话操作：`POST /api/v1/sessions/{session_id}:undo`](#post-api-v1-sessions-session_id-undo)

### 消息

- [列出会话消息：`GET /api/v1/sessions/{session_id}/messages`](#get-api-v1-sessions-session_id-messages)
- [获取单条消息：`GET /api/v1/sessions/{session_id}/messages/{message_id}`](#get-api-v1-sessions-session_id-messages-message_id)

### Prompt

- [列出 Prompt 队列：`GET /api/v1/sessions/{session_id}/prompts`](#get-api-v1-sessions-session_id-prompts)
- [提交 Prompt：`POST /api/v1/sessions/{session_id}/prompts`](#post-api-v1-sessions-session_id-prompts)
- [引导 Prompt 队列：`POST /api/v1/sessions/{session_id}/prompts:steer`](#post-api-v1-sessions-session_id-prompts-steer)
- [Prompt 操作（中止/引导）：`POST /api/v1/sessions/{session_id}/prompts/{tail}`](#post-api-v1-sessions-session_id-prompts-tail)

### 审批

- [列出待审批请求：`GET /api/v1/sessions/{session_id}/approvals`](#get-api-v1-sessions-session_id-approvals)
- [处理审批请求：`POST /api/v1/sessions/{session_id}/approvals/{approval_id}`](#post-api-v1-sessions-session_id-approvals-approval_id)

### 问题

- [列出待回答问题：`GET /api/v1/sessions/{session_id}/questions`](#get-api-v1-sessions-session_id-questions)
- [处理问题（回答/忽略）：`POST /api/v1/sessions/{session_id}/questions/{tail}`](#post-api-v1-sessions-session_id-questions-tail)

### 工具

- [列出可用工具：`GET /api/v1/tools`](#get-api-v1-tools)
- [列出 MCP 服务器：`GET /api/v1/mcp/servers`](#get-api-v1-mcp-servers)
- [重启 MCP 服务器：`POST /api/v1/mcp/servers/{tail}`](#post-api-v1-mcp-servers-tail)

### Skills

- [列出会话可用 Skills：`GET /api/v1/sessions/{session_id}/skills`](#get-api-v1-sessions-session_id-skills)
- [列出工作区可用 Skills：`GET /api/v1/workspaces/{workspace_id}/skills`](#get-api-v1-workspaces-workspace_id-skills)
- [激活 Skill：`POST /api/v1/sessions/{session_id}/skills/{tail}`](#post-api-v1-sessions-session_id-skills-tail)

### 任务

- [列出后台任务：`GET /api/v1/sessions/{session_id}/tasks`](#get-api-v1-sessions-session_id-tasks)
- [获取后台任务详情：`GET /api/v1/sessions/{session_id}/tasks/{task_id}`](#get-api-v1-sessions-session_id-tasks-task_id)
- [取消后台任务：`POST /api/v1/sessions/{session_id}/tasks/{tail}`](#post-api-v1-sessions-session_id-tasks-tail)

### 终端

- [列出终端：`GET /api/v1/sessions/{session_id}/terminals`](#get-api-v1-sessions-session_id-terminals)
- [创建终端：`POST /api/v1/sessions/{session_id}/terminals`](#post-api-v1-sessions-session_id-terminals)
- [获取终端详情：`GET /api/v1/sessions/{session_id}/terminals/{terminal_id}`](#get-api-v1-sessions-session_id-terminals-terminal_id)
- [关闭终端：`POST /api/v1/sessions/{session_id}/terminals/{tail}`](#post-api-v1-sessions-session_id-terminals-tail)

### 文件系统

- [文件系统操作调度：`POST /api/v1/sessions/{session_id}/{tail}`](#post-api-v1-sessions-session_id-tail)
- [下载工作区文件：`GET /api/v1/sessions/{session_id}/fs/{*}`](#get-api-v1-sessions-session_id-fs-star)

### GUI 存储

- [读取 GUI 存储项：`GET /api/v1/gui/store/getItem`](#get-api-v1-gui-store-getItem)
- [写入 GUI 存储项：`POST /api/v1/gui/store/setItem`](#post-api-v1-gui-store-setItem)
- [删除 GUI 存储项：`POST /api/v1/gui/store/removeItem`](#post-api-v1-gui-store-removeItem)
- [清空 GUI 存储：`POST /api/v1/gui/store/clear`](#post-api-v1-gui-store-clear)
- [获取 GUI 存储长度：`GET /api/v1/gui/store/length`](#get-api-v1-gui-store-length)

### 文件

- [上传文件：`POST /api/v1/files`](#post-api-v1-files)
- [下载文件：`GET /api/v1/files/{file_id}`](#get-api-v1-files-file_id)
- [删除文件：`DELETE /api/v1/files/{file_id}`](#delete-api-v1-files-file_id)

### 工作区

- [列出工作区：`GET /api/v1/workspaces`](#get-api-v1-workspaces)
- [注册工作区：`POST /api/v1/workspaces`](#post-api-v1-workspaces)
- [重命名工作区：`PATCH /api/v1/workspaces/{workspace_id}`](#patch-api-v1-workspaces-workspace_id)
- [注销工作区：`DELETE /api/v1/workspaces/{workspace_id}`](#delete-api-v1-workspaces-workspace_id)
- [浏览本地目录：`GET /api/v1/fs:browse`](#get-api-v1-fs-browse)
- [获取主目录与最近工作区：`GET /api/v1/fs:home`](#get-api-v1-fs-home)

### 其他

- [心跳检查：`GET /api/v1/healthz`](#get-api-v1-healthz)
- [AsyncAPI 定义：`GET /asyncapi.json`](#get-asyncapi.json)
- [OpenAPI 定义：`GET /openapi.json`](#get-openapi.json)
- [根路径：`GET /`](#get-)
- [通配路径：`GET /{*}`](#get-star)

---

## 元数据

### 获取服务器元数据

**接口路径：** `GET /api/v1/meta` {#get-api-v1-meta}

**描述：** Get server metadata

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

- `code`* `number` 枚举[0]
- `msg`* `string`
- `data`* `object`
    - `server_version`* `string`
    - `capabilities`* `object`
        - `websocket`* `boolean` 枚举[True]
        - `file_upload`* `boolean` 枚举[True]
        - `fs_query`* `boolean` 枚举[True]
        - `mcp`* `boolean` 枚举[True]
        - `background_tasks`* `boolean` 枚举[True]
        - `terminal`* `boolean` 枚举[True]
    - `server_id`* `string`
    - `started_at`* `object`

    - `open_in_apps`* `array`
        `string`  (枚举: ['finder', 'cursor', 'vscode', 'iterm', 'terminal'])
    - `dangerous_bypass_auth`* `boolean`
- `request_id`* `string`
- `details` `object`



[↑ 返回目录](#目录)

### 优雅关闭服务器

**接口路径：** `POST /api/v1/shutdown` {#post-api-v1-shutdown}

**描述：** Gracefully shut down the server and terminate its process

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

- `code`* `number` 枚举[0]
- `msg`* `string`
- `data`* `object`
    - `ok`* `boolean` 枚举[True]
- `request_id`* `string`
- `details` `object`



[↑ 返回目录](#目录)

## 认证

### 获取认证状态快照

**接口路径：** `GET /api/v1/auth` {#get-api-v1-auth}

**描述：** Get server auth readiness snapshot

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

- `code`* `number` 枚举[0]
- `msg`* `string`
- `data`* `object`
    - `ready`* `boolean`
    - `providers_count`* `integer`
    - `default_model`* `string`
    - `managed_provider`* `object`
        - `name`* `string`
        - `status`* `string` 枚举['authenticated', 'expired', 'revoked', 'unauthenticated']
- `request_id`* `string`
- `details` `object`



[↑ 返回目录](#目录)

### 发起 OAuth 设备码登录

**接口路径：** `POST /api/v1/oauth/login` {#post-api-v1-oauth-login}

**描述：** Start an OAuth device-code flow

#### 请求体

**必填：** 是

**Content-Type：** `application/json`

- `provider` `string`

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

- `code`* `number` 枚举[0]
- `msg`* `string`
- `data`* `object`
    - `flow_id`* `string`
    - `provider`* `string`
    - `verification_uri`* `string`
    - `verification_uri_complete`* `string`
    - `user_code`* `string`
    - `expires_in`* `integer`
    - `interval`* `integer`
    - `status`* `string` 枚举['pending']
    - `expires_at`* `object`

- `request_id`* `string`
- `details` `object`



[↑ 返回目录](#目录)

### 轮询 OAuth 登录状态

**接口路径：** `GET /api/v1/oauth/login` {#get-api-v1-oauth-login}

**描述：** Poll the current OAuth device-code flow

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `provider` | query | `string` | 否 |  |

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

- `code`* `number` 枚举[0]
- `msg`* `string`
- `data`* `object`
    **以下之一：**
      分支 1:
        - `flow_id`* `string`
        - `provider`* `string`
        - `status`* `string` 枚举['pending', 'authenticated', 'denied', 'expired', 'cancelled']
        - `verification_uri`* `string`
        - `verification_uri_complete`* `string`
        - `user_code`* `string`
        - `expires_in`* `integer`
        - `expires_at`* `object`

        - `interval`* `integer`
        - `resolved_at` `object`

        - `error_message` `string`
      分支 2:
        `string` (nullable)  (枚举: [None])
- `request_id`* `string`
- `details` `object`



[↑ 返回目录](#目录)

### 取消 OAuth 登录流程

**接口路径：** `DELETE /api/v1/oauth/login` {#delete-api-v1-oauth-login}

**描述：** Cancel the current OAuth device-code flow

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `provider` | query | `string` | 否 |  |

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

- `code`* `number` 枚举[0]
- `msg`* `string`
- `data`* `object`
    - `cancelled`* `boolean`
    - `status`* `string` 枚举['pending', 'authenticated', 'denied', 'expired', 'cancelled']
- `request_id`* `string`
- `details` `object`



[↑ 返回目录](#目录)

### 退出 OAuth 登录

**接口路径：** `POST /api/v1/oauth/logout` {#post-api-v1-oauth-logout}

**描述：** Logout the managed OAuth provider

#### 请求体

**必填：** 是

**Content-Type：** `application/json`

- `provider` `string`

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

- `code`* `number` 枚举[0]
- `msg`* `string`
- `data`* `object`
    - `logged_out`* `boolean` 枚举[True]
    - `provider`* `string`
- `request_id`* `string`
- `details` `object`



[↑ 返回目录](#目录)

## 配置

### 获取全局配置

**接口路径：** `GET /api/v1/config` {#get-api-v1-config}

**描述：** Get the global Kimi configuration (secrets redacted)

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

- `code`* `number` 枚举[0]
- `msg`* `string`
- `data`* `object`
    - `providers`* `object`
        - `...` (additionalProperties)
            - `type`* `string`
            - `base_url` `string`
            - `default_model` `string`
            - `has_api_key`* `boolean`
    - `default_provider` `string`
    - `default_model` `string`
    - `models` `object`
        **类型：** `object`
    - `thinking` `object`

    - `plan_mode` `boolean`
    - `yolo` `boolean`
    - `default_permission_mode` `string`
    - `default_plan_mode` `boolean`
    - `permission` `object`

    - `hooks` `array`
    - `services` `object`

    - `merge_all_available_skills` `boolean`
    - `extra_skill_dirs` `array`
        `string`
    - `loop_control` `object`

    - `background` `object`

    - `experimental` `object`
        - `...` (additionalProperties)
            `boolean`
    - `telemetry` `boolean`
    - `raw` `object`
        **类型：** `object`
- `request_id`* `string`
- `details` `object`



[↑ 返回目录](#目录)

### 更新全局配置

**接口路径：** `POST /api/v1/config` {#post-api-v1-config}

**描述：** Update the global Kimi configuration (merge semantics)

#### 请求体

**必填：** 是

**Content-Type：** `application/json`

- `providers` `object`
    **类型：** `object`
- `default_provider` `string`
- `default_model` `string`
- `models` `object`
    **类型：** `object`
- `thinking` `object`

- `plan_mode` `boolean`
- `yolo` `boolean`
- `default_permission_mode` `string`
- `default_plan_mode` `boolean`
- `permission` `object`

- `hooks` `array`
- `services` `object`

- `merge_all_available_skills` `boolean`
- `extra_skill_dirs` `array`
    `string`
- `loop_control` `object`

- `background` `object`

- `experimental` `object`
    - `...` (additionalProperties)
        `boolean`
- `telemetry` `boolean`

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

**以下之一：**
  分支 1:
    - `code`* `number` 枚举[0]
    - `msg`* `string`
    - `data`* `object`
        - `providers`* `object`
            - `...` (additionalProperties)
                - `type`* `string`
                - `base_url` `string`
                - `default_model` `string`
                - `has_api_key`* `boolean`
        - `default_provider` `string`
        - `default_model` `string`
        - `models` `object`
            **类型：** `object`
        - `thinking` `object`

        - `plan_mode` `boolean`
        - `yolo` `boolean`
        - `default_permission_mode` `string`
        - `default_plan_mode` `boolean`
        - `permission` `object`

        - `hooks` `array`
        - `services` `object`

        - `merge_all_available_skills` `boolean`
        - `extra_skill_dirs` `array`
            `string`
        - `loop_control` `object`

        - `background` `object`

        - `experimental` `object`
            - `...` (additionalProperties)
                `boolean`
        - `telemetry` `boolean`
        - `raw` `object`
            **类型：** `object`
    - `request_id`* `string`
    - `details` `object`

  分支 2:
    - `code`* `number` 枚举[40001]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`



[↑ 返回目录](#目录)

## 连接

### 列出 WebSocket 连接

**接口路径：** `GET /api/v1/connections` {#get-api-v1-connections}

**描述：** List active WebSocket clients connected to the server

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

- `code`* `number` 枚举[0]
- `msg`* `string`
- `data`* `object`
    - `connections`* `array`
        - `id`* `string`
        - `connected_at`* `object`

        - `remote_address`* `string`
        - `user_agent`* `string`
        - `has_client_hello`* `boolean`
        - `subscriptions`* `array`
            `string`
- `request_id`* `string`
- `details` `object`



[↑ 返回目录](#目录)

## 模型

### 列出模型别名

**接口路径：** `GET /api/v1/models` {#get-api-v1-models}

**描述：** List configured model aliases

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

- `code`* `number` 枚举[0]
- `msg`* `string`
- `data`* `object`
    - `items`* `array`
        - `provider`* `string`
        - `model`* `string`
        - `display_name` `string`
        - `max_context_size`* `integer`
        - `capabilities` `array`
            `string`
        - `support_efforts` `array`
            `string`
        - `default_effort` `string`
- `request_id`* `string`
- `details` `object`



[↑ 返回目录](#目录)

### 设置默认模型

**接口路径：** `POST /api/v1/models/{tail}` {#post-api-v1-models-tail}

**描述：** Set the global default model alias

**Operation ID：** `setDefaultModel`

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `tail` | path | `string` | 是 |  |

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

**以下之一：**
  分支 1:
    - `code`* `number` 枚举[0]
    - `msg`* `string`
    - `data`* `object`
        - `default_model`* `string`
        - `model`* `object`
            - `provider`* `string`
            - `model`* `string`
            - `display_name` `string`
            - `max_context_size`* `integer`
            - `capabilities` `array`
                `string`
            - `support_efforts` `array`
                `string`
            - `default_effort` `string`
    - `request_id`* `string`
    - `details` `object`

  分支 2:
    - `code`* `number` 枚举[40001]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`

  分支 3:
    - `code`* `number` 枚举[40413]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`



[↑ 返回目录](#目录)

## Provider

### 列出已配置的 Provider

**接口路径：** `GET /api/v1/providers` {#get-api-v1-providers}

**描述：** List configured providers

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

- `code`* `number` 枚举[0]
- `msg`* `string`
- `data`* `object`
    - `items`* `array`
        - `id`* `string`
        - `type`* `string`
        - `base_url` `string`
        - `default_model` `string`
        - `has_api_key`* `boolean`
        - `status`* `string` 枚举['connected', 'error', 'unconfigured']
        - `models` `array`
            `string`  (最小长度: 1)
- `request_id`* `string`
- `details` `object`



[↑ 返回目录](#目录)

### 刷新 Provider 元数据

**接口路径：** `POST /api/v1/providers{action}` {#post-api-v1-providersaction}

**描述：** Refresh provider model metadata. Use `:refresh` for all providers or `:refresh_oauth` for OAuth-backed providers only.

**Operation ID：** `refreshProviders`

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `action` | path | `string` | 是 |  |

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

**以下之一：**
  分支 1:
    - `code`* `number` 枚举[0]
    - `msg`* `string`
    - `data`* `object`
        - `changed`* `array`
            - `provider_id`* `string`
            - `provider_name`* `string`
            - `added`* `integer`
            - `removed`* `integer`
        - `unchanged`* `array`
            `string`  (最小长度: 1)
        - `failed`* `array`
            - `provider`* `string`
            - `reason`* `string`
    - `request_id`* `string`
    - `details` `object`

  分支 2:
    - `code`* `number` 枚举[40001]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`



[↑ 返回目录](#目录)

### 刷新单个 Provider

**接口路径：** `POST /api/v1/providers/{tail}` {#post-api-v1-providers-tail}

**描述：** Refresh model metadata for a single provider

**Operation ID：** `refreshProvider`

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `tail` | path | `string` | 是 |  |

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

**以下之一：**
  分支 1:
    - `code`* `number` 枚举[0]
    - `msg`* `string`
    - `data`* `object`
        - `changed`* `array`
            - `provider_id`* `string`
            - `provider_name`* `string`
            - `added`* `integer`
            - `removed`* `integer`
        - `unchanged`* `array`
            `string`  (最小长度: 1)
        - `failed`* `array`
            - `provider`* `string`
            - `reason`* `string`
    - `request_id`* `string`
    - `details` `object`

  分支 2:
    - `code`* `number` 枚举[40001]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`

  分支 3:
    - `code`* `number` 枚举[40412]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`



[↑ 返回目录](#目录)

### 获取单个 Provider

**接口路径：** `GET /api/v1/providers/{provider_id}` {#get-api-v1-providers-provider_id}

**描述：** Get a configured provider by ID

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `provider_id` | path | `string` | 是 |  |

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

**以下之一：**
  分支 1:
    - `code`* `number` 枚举[0]
    - `msg`* `string`
    - `data`* `object`
        - `id`* `string`
        - `type`* `string`
        - `base_url` `string`
        - `default_model` `string`
        - `has_api_key`* `boolean`
        - `status`* `string` 枚举['connected', 'error', 'unconfigured']
        - `models` `array`
            `string`  (最小长度: 1)
    - `request_id`* `string`
    - `details` `object`

  分支 2:
    - `code`* `number` 枚举[40001]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`

  分支 3:
    - `code`* `number` 枚举[40412]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`



[↑ 返回目录](#目录)

## 会话

### 创建会话

**接口路径：** `POST /api/v1/sessions` {#post-api-v1-sessions}

**描述：** Create a new session

#### 请求体

**必填：** 是

**Content-Type：** `application/json`

- `title` `string`
- `metadata` `object`
    - `cwd`* `string`
- `agent_config` `object`
    - `model` `string`
    - `system_prompt` `string`
    - `tools` `array`
        `string`
    - `mcp_servers` `array`
        `string`
    - `thinking` `string`
    - `permission_mode` `string` 枚举['manual', 'yolo', 'auto']
    - `plan_mode` `boolean`
    - `swarm_mode` `boolean`
    - `goal_objective` `string`
    - `goal_control` `string` 枚举['pause', 'resume', 'cancel']
- `workspace_id` `string`

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

**以下之一：**
  分支 1:
    - `code`* `number` 枚举[0]
    - `msg`* `string`
    - `data`* `object`
        - `id`* `string`
        - `workspace_id`* `string`
        - `title`* `string`
        - `created_at`* `object`

        - `updated_at`* `object`

        - `status`* `string` 枚举['idle', 'running', 'awaiting_approval', 'awaiting_question', 'aborted']
        - `archived` `boolean`
        - `current_prompt_id` `string`
        - `last_prompt` `string`
        - `metadata`* `object`
            - `cwd`* `string`
        - `agent_config`* `object`
            - `model`* `string`
            - `system_prompt` `string`
            - `tools` `array`
                `string`
            - `mcp_servers` `array`
                `string`
            - `thinking` `string`
            - `permission_mode` `string` 枚举['manual', 'yolo', 'auto']
            - `plan_mode` `boolean`
            - `swarm_mode` `boolean`
            - `goal_objective` `string`
            - `goal_control` `string` 枚举['pause', 'resume', 'cancel']
        - `usage`* `object`
            - `input_tokens`* `integer`
            - `output_tokens`* `integer`
            - `cache_read_tokens`* `integer`
            - `cache_creation_tokens`* `integer`
            - `total_cost_usd`* `number`
            - `context_tokens`* `integer`
            - `context_limit`* `integer`
            - `turn_count`* `integer`
        - `permission_rules`* `array`
            - `id`* `string`
            - `tool_name`* `string`
            - `matcher` `object`
                - `kind`* `string` 枚举['command_prefix', 'path_glob', 'exact_input', 'always']
                - `value` `string`
            - `decision`* `string` 枚举['approved']
            - `created_at`* `object`

            - `created_by`* `string` 枚举['user', 'agent']
        - `message_count`* `integer`
        - `last_seq`* `integer`
    - `request_id`* `string`
    - `details` `object`

  分支 2:
    - `code`* `number` 枚举[40001]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `array`
        - `path`* `string`
        - `message`* `string`
  分支 3:
    - `code`* `number` 枚举[40410]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`



[↑ 返回目录](#目录)

### 列出会话

**接口路径：** `GET /api/v1/sessions` {#get-api-v1-sessions}

**描述：** List sessions

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `before_id` | query | `string` | 否 |  |
| `after_id` | query | `string` | 否 |  |
| `page_size` | query | `integer` | 否 |  |
| `status` | query | `string` | 否 |  枚举: `['idle', 'running', 'awaiting_approval', 'awaiting_question', 'aborted']` |
| `include_archive` | query | `boolean` | 是 |  |
| `exclude_empty` | query | `boolean` | 是 |  |
| `archived_only` | query | `boolean` | 是 |  |
| `workspace_id` | query | `string` | 否 |  |

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

**以下之一：**
  分支 1:
    - `code`* `number` 枚举[0]
    - `msg`* `string`
    - `data`* `object`
        - `items`* `array`
            - `id`* `string`
            - `workspace_id`* `string`
            - `title`* `string`
            - `created_at`* `object`

            - `updated_at`* `object`

            - `status`* `string` 枚举['idle', 'running', 'awaiting_approval', 'awaiting_question', 'aborted']
            - `archived` `boolean`
            - `current_prompt_id` `string`
            - `last_prompt` `string`
            - `metadata`* `object`
                - `cwd`* `string`
            - `agent_config`* `object`
                - `model`* `string`
                - `system_prompt` `string`
                - `tools` `array`
                    ... (嵌套过深，省略)
                - `mcp_servers` `array`
                    ... (嵌套过深，省略)
                - `thinking` `string`
                - `permission_mode` `string` 枚举['manual', 'yolo', 'auto']
                - `plan_mode` `boolean`
                - `swarm_mode` `boolean`
                - `goal_objective` `string`
                - `goal_control` `string` 枚举['pause', 'resume', 'cancel']
            - `usage`* `object`
                - `input_tokens`* `integer`
                - `output_tokens`* `integer`
                - `cache_read_tokens`* `integer`
                - `cache_creation_tokens`* `integer`
                - `total_cost_usd`* `number`
                - `context_tokens`* `integer`
                - `context_limit`* `integer`
                - `turn_count`* `integer`
            - `permission_rules`* `array`
                - `id`* `string`
                - `tool_name`* `string`
                - `matcher` `object`
                    ... (嵌套过深，省略)
                - `decision`* `string` 枚举['approved']
                - `created_at`* `object`
                    ... (嵌套过深，省略)
                - `created_by`* `string` 枚举['user', 'agent']
            - `message_count`* `integer`
            - `last_seq`* `integer`
        - `has_more`* `boolean`
    - `request_id`* `string`
    - `details` `object`

  分支 2:
    - `code`* `number` 枚举[40001]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `array`
        - `path`* `string`
        - `message`* `string`
  分支 3:
    - `code`* `number` 枚举[40410]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`



[↑ 返回目录](#目录)

### 获取会话详情

**接口路径：** `GET /api/v1/sessions/{session_id}` {#get-api-v1-sessions-session_id}

**描述：** Get a session by ID

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `session_id` | path | `string` | 是 |  |

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

**以下之一：**
  分支 1:
    - `code`* `number` 枚举[0]
    - `msg`* `string`
    - `data`* `object`
        - `id`* `string`
        - `workspace_id`* `string`
        - `title`* `string`
        - `created_at`* `object`

        - `updated_at`* `object`

        - `status`* `string` 枚举['idle', 'running', 'awaiting_approval', 'awaiting_question', 'aborted']
        - `archived` `boolean`
        - `current_prompt_id` `string`
        - `last_prompt` `string`
        - `metadata`* `object`
            - `cwd`* `string`
        - `agent_config`* `object`
            - `model`* `string`
            - `system_prompt` `string`
            - `tools` `array`
                `string`
            - `mcp_servers` `array`
                `string`
            - `thinking` `string`
            - `permission_mode` `string` 枚举['manual', 'yolo', 'auto']
            - `plan_mode` `boolean`
            - `swarm_mode` `boolean`
            - `goal_objective` `string`
            - `goal_control` `string` 枚举['pause', 'resume', 'cancel']
        - `usage`* `object`
            - `input_tokens`* `integer`
            - `output_tokens`* `integer`
            - `cache_read_tokens`* `integer`
            - `cache_creation_tokens`* `integer`
            - `total_cost_usd`* `number`
            - `context_tokens`* `integer`
            - `context_limit`* `integer`
            - `turn_count`* `integer`
        - `permission_rules`* `array`
            - `id`* `string`
            - `tool_name`* `string`
            - `matcher` `object`
                - `kind`* `string` 枚举['command_prefix', 'path_glob', 'exact_input', 'always']
                - `value` `string`
            - `decision`* `string` 枚举['approved']
            - `created_at`* `object`

            - `created_by`* `string` 枚举['user', 'agent']
        - `message_count`* `integer`
        - `last_seq`* `integer`
    - `request_id`* `string`
    - `details` `object`

  分支 2:
    - `code`* `number` 枚举[40001]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `array`
        - `path`* `string`
        - `message`* `string`
  分支 3:
    - `code`* `number` 枚举[40401]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`



[↑ 返回目录](#目录)

### 获取会话资料

**接口路径：** `GET /api/v1/sessions/{session_id}/profile` {#get-api-v1-sessions-session_id-profile}

**描述：** Get session profile

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `session_id` | path | `string` | 是 |  |

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

**以下之一：**
  分支 1:
    - `code`* `number` 枚举[0]
    - `msg`* `string`
    - `data`* `object`
        - `id`* `string`
        - `workspace_id`* `string`
        - `title`* `string`
        - `created_at`* `object`

        - `updated_at`* `object`

        - `status`* `string` 枚举['idle', 'running', 'awaiting_approval', 'awaiting_question', 'aborted']
        - `archived` `boolean`
        - `current_prompt_id` `string`
        - `last_prompt` `string`
        - `metadata`* `object`
            - `cwd`* `string`
        - `agent_config`* `object`
            - `model`* `string`
            - `system_prompt` `string`
            - `tools` `array`
                `string`
            - `mcp_servers` `array`
                `string`
            - `thinking` `string`
            - `permission_mode` `string` 枚举['manual', 'yolo', 'auto']
            - `plan_mode` `boolean`
            - `swarm_mode` `boolean`
            - `goal_objective` `string`
            - `goal_control` `string` 枚举['pause', 'resume', 'cancel']
        - `usage`* `object`
            - `input_tokens`* `integer`
            - `output_tokens`* `integer`
            - `cache_read_tokens`* `integer`
            - `cache_creation_tokens`* `integer`
            - `total_cost_usd`* `number`
            - `context_tokens`* `integer`
            - `context_limit`* `integer`
            - `turn_count`* `integer`
        - `permission_rules`* `array`
            - `id`* `string`
            - `tool_name`* `string`
            - `matcher` `object`
                - `kind`* `string` 枚举['command_prefix', 'path_glob', 'exact_input', 'always']
                - `value` `string`
            - `decision`* `string` 枚举['approved']
            - `created_at`* `object`

            - `created_by`* `string` 枚举['user', 'agent']
        - `message_count`* `integer`
        - `last_seq`* `integer`
    - `request_id`* `string`
    - `details` `object`

  分支 2:
    - `code`* `number` 枚举[40001]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `array`
        - `path`* `string`
        - `message`* `string`
  分支 3:
    - `code`* `number` 枚举[40401]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`



[↑ 返回目录](#目录)

### 更新会话资料

**接口路径：** `POST /api/v1/sessions/{session_id}/profile` {#post-api-v1-sessions-session_id-profile}

**描述：** Update session profile (title, metadata, agent_config)

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `session_id` | path | `string` | 是 |  |

#### 请求体

**必填：** 是

**Content-Type：** `application/json`

- `title` `string`
- `metadata` `object`
    - `cwd` `string`
- `agent_config` `object`
    - `model` `string`
    - `system_prompt` `string`
    - `tools` `array`
        `string`
    - `mcp_servers` `array`
        `string`
    - `thinking` `string`
    - `permission_mode` `string` 枚举['manual', 'yolo', 'auto']
    - `plan_mode` `boolean`
    - `swarm_mode` `boolean`
    - `goal_objective` `string`
    - `goal_control` `string` 枚举['pause', 'resume', 'cancel']
- `permission_rules` `array`
    - `id`* `string`
    - `tool_name`* `string`
    - `matcher` `object`
        - `kind`* `string` 枚举['command_prefix', 'path_glob', 'exact_input', 'always']
        - `value` `string`
    - `decision`* `string` 枚举['approved']
    - `created_at`* `string`
    - `created_by`* `string` 枚举['user', 'agent']

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

**以下之一：**
  分支 1:
    - `code`* `number` 枚举[0]
    - `msg`* `string`
    - `data`* `object`
        - `id`* `string`
        - `workspace_id`* `string`
        - `title`* `string`
        - `created_at`* `object`

        - `updated_at`* `object`

        - `status`* `string` 枚举['idle', 'running', 'awaiting_approval', 'awaiting_question', 'aborted']
        - `archived` `boolean`
        - `current_prompt_id` `string`
        - `last_prompt` `string`
        - `metadata`* `object`
            - `cwd`* `string`
        - `agent_config`* `object`
            - `model`* `string`
            - `system_prompt` `string`
            - `tools` `array`
                `string`
            - `mcp_servers` `array`
                `string`
            - `thinking` `string`
            - `permission_mode` `string` 枚举['manual', 'yolo', 'auto']
            - `plan_mode` `boolean`
            - `swarm_mode` `boolean`
            - `goal_objective` `string`
            - `goal_control` `string` 枚举['pause', 'resume', 'cancel']
        - `usage`* `object`
            - `input_tokens`* `integer`
            - `output_tokens`* `integer`
            - `cache_read_tokens`* `integer`
            - `cache_creation_tokens`* `integer`
            - `total_cost_usd`* `number`
            - `context_tokens`* `integer`
            - `context_limit`* `integer`
            - `turn_count`* `integer`
        - `permission_rules`* `array`
            - `id`* `string`
            - `tool_name`* `string`
            - `matcher` `object`
                - `kind`* `string` 枚举['command_prefix', 'path_glob', 'exact_input', 'always']
                - `value` `string`
            - `decision`* `string` 枚举['approved']
            - `created_at`* `object`

            - `created_by`* `string` 枚举['user', 'agent']
        - `message_count`* `integer`
        - `last_seq`* `integer`
    - `request_id`* `string`
    - `details` `object`

  分支 2:
    - `code`* `number` 枚举[40001]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `array`
        - `path`* `string`
        - `message`* `string`
  分支 3:
    - `code`* `number` 枚举[40401]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`



[↑ 返回目录](#目录)

### 列出子会话

**接口路径：** `GET /api/v1/sessions/{session_id}/children` {#get-api-v1-sessions-session_id-children}

**描述：** List child sessions

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `before_id` | query | `string` | 否 |  |
| `after_id` | query | `string` | 否 |  |
| `page_size` | query | `integer` | 否 |  |
| `status` | query | `string` | 否 |  枚举: `['idle', 'running', 'awaiting_approval', 'awaiting_question', 'aborted']` |
| `session_id` | path | `string` | 是 |  |

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

**以下之一：**
  分支 1:
    - `code`* `number` 枚举[0]
    - `msg`* `string`
    - `data`* `object`
        - `items`* `array`
            - `id`* `string`
            - `workspace_id`* `string`
            - `title`* `string`
            - `created_at`* `object`

            - `updated_at`* `object`

            - `status`* `string` 枚举['idle', 'running', 'awaiting_approval', 'awaiting_question', 'aborted']
            - `archived` `boolean`
            - `current_prompt_id` `string`
            - `last_prompt` `string`
            - `metadata`* `object`
                - `cwd`* `string`
            - `agent_config`* `object`
                - `model`* `string`
                - `system_prompt` `string`
                - `tools` `array`
                    ... (嵌套过深，省略)
                - `mcp_servers` `array`
                    ... (嵌套过深，省略)
                - `thinking` `string`
                - `permission_mode` `string` 枚举['manual', 'yolo', 'auto']
                - `plan_mode` `boolean`
                - `swarm_mode` `boolean`
                - `goal_objective` `string`
                - `goal_control` `string` 枚举['pause', 'resume', 'cancel']
            - `usage`* `object`
                - `input_tokens`* `integer`
                - `output_tokens`* `integer`
                - `cache_read_tokens`* `integer`
                - `cache_creation_tokens`* `integer`
                - `total_cost_usd`* `number`
                - `context_tokens`* `integer`
                - `context_limit`* `integer`
                - `turn_count`* `integer`
            - `permission_rules`* `array`
                - `id`* `string`
                - `tool_name`* `string`
                - `matcher` `object`
                    ... (嵌套过深，省略)
                - `decision`* `string` 枚举['approved']
                - `created_at`* `object`
                    ... (嵌套过深，省略)
                - `created_by`* `string` 枚举['user', 'agent']
            - `message_count`* `integer`
            - `last_seq`* `integer`
        - `has_more`* `boolean`
    - `request_id`* `string`
    - `details` `object`

  分支 2:
    - `code`* `number` 枚举[40001]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `array`
        - `path`* `string`
        - `message`* `string`
  分支 3:
    - `code`* `number` 枚举[40401]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`



[↑ 返回目录](#目录)

### 创建子会话

**接口路径：** `POST /api/v1/sessions/{session_id}/children` {#post-api-v1-sessions-session_id-children}

**描述：** Create a child session

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `session_id` | path | `string` | 是 |  |

#### 请求体

**必填：** 是

**Content-Type：** `application/json`

- `title` `string`
- `metadata` `object`
    **类型：** `object`

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

**以下之一：**
  分支 1:
    - `code`* `number` 枚举[0]
    - `msg`* `string`
    - `data`* `object`
        - `id`* `string`
        - `workspace_id`* `string`
        - `title`* `string`
        - `created_at`* `object`

        - `updated_at`* `object`

        - `status`* `string` 枚举['idle', 'running', 'awaiting_approval', 'awaiting_question', 'aborted']
        - `archived` `boolean`
        - `current_prompt_id` `string`
        - `last_prompt` `string`
        - `metadata`* `object`
            - `cwd`* `string`
        - `agent_config`* `object`
            - `model`* `string`
            - `system_prompt` `string`
            - `tools` `array`
                `string`
            - `mcp_servers` `array`
                `string`
            - `thinking` `string`
            - `permission_mode` `string` 枚举['manual', 'yolo', 'auto']
            - `plan_mode` `boolean`
            - `swarm_mode` `boolean`
            - `goal_objective` `string`
            - `goal_control` `string` 枚举['pause', 'resume', 'cancel']
        - `usage`* `object`
            - `input_tokens`* `integer`
            - `output_tokens`* `integer`
            - `cache_read_tokens`* `integer`
            - `cache_creation_tokens`* `integer`
            - `total_cost_usd`* `number`
            - `context_tokens`* `integer`
            - `context_limit`* `integer`
            - `turn_count`* `integer`
        - `permission_rules`* `array`
            - `id`* `string`
            - `tool_name`* `string`
            - `matcher` `object`
                - `kind`* `string` 枚举['command_prefix', 'path_glob', 'exact_input', 'always']
                - `value` `string`
            - `decision`* `string` 枚举['approved']
            - `created_at`* `object`

            - `created_by`* `string` 枚举['user', 'agent']
        - `message_count`* `integer`
        - `last_seq`* `integer`
    - `request_id`* `string`
    - `details` `object`

  分支 2:
    - `code`* `number` 枚举[40001]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `array`
        - `path`* `string`
        - `message`* `string`
  分支 3:
    - `code`* `number` 枚举[40401]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`

  分支 4:
    - `code`* `number` 枚举[40901]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`



[↑ 返回目录](#目录)

### 获取实时会话状态

**接口路径：** `GET /api/v1/sessions/{session_id}/status` {#get-api-v1-sessions-session_id-status}

**描述：** Get realtime session status

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `session_id` | path | `string` | 是 |  |

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

**以下之一：**
  分支 1:
    - `code`* `number` 枚举[0]
    - `msg`* `string`
    - `data`* `object`
        - `status`* `string` 枚举['idle', 'running', 'awaiting_approval', 'awaiting_question', 'aborted']
        - `model` `string`
        - `thinking_level`* `string`
        - `permission`* `string`
        - `plan_mode`* `boolean`
        - `swarm_mode`* `boolean`
        - `context_tokens`* `integer`
        - `max_context_tokens`* `integer`
        - `context_usage`* `number`
    - `request_id`* `string`
    - `details` `object`

  分支 2:
    - `code`* `number` 枚举[40001]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `array`
        - `path`* `string`
        - `message`* `string`
  分支 3:
    - `code`* `number` 枚举[40401]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`



[↑ 返回目录](#目录)

### 获取会话警告

**接口路径：** `GET /api/v1/sessions/{session_id}/warnings` {#get-api-v1-sessions-session_id-warnings}

**描述：** Get session-level warnings (e.g. oversized AGENTS.md)

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `session_id` | path | `string` | 是 |  |

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

**以下之一：**
  分支 1:
    - `code`* `number` 枚举[0]
    - `msg`* `string`
    - `data`* `object`
        - `warnings`* `array`
            - `code`* `string`
            - `message`* `string`
            - `severity`* `string` 枚举['info', 'warning', 'error']
    - `request_id`* `string`
    - `details` `object`

  分支 2:
    - `code`* `number` 枚举[40001]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `array`
        - `path`* `string`
        - `message`* `string`
  分支 3:
    - `code`* `number` 枚举[40401]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`



[↑ 返回目录](#目录)

### 获取会话快照

**接口路径：** `GET /api/v1/sessions/{session_id}/snapshot` {#get-api-v1-sessions-session_id-snapshot}

**描述：** Atomic session snapshot for client rebuild: state + as_of_seq watermark + epoch

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `session_id` | path | `string` | 是 |  |

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

- `code`* `number` 枚举[0]
- `msg`* `string`
- `data`* `object`
    - `as_of_seq`* `integer`
    - `epoch`* `string`
    - `session`* `object`
        - `id`* `string`
        - `workspace_id`* `string`
        - `title`* `string`
        - `created_at`* `object`

        - `updated_at`* `object`

        - `status`* `string` 枚举['idle', 'running', 'awaiting_approval', 'awaiting_question', 'aborted']
        - `archived` `boolean`
        - `current_prompt_id` `string`
        - `last_prompt` `string`
        - `metadata`* `object`
            - `cwd`* `string`
        - `agent_config`* `object`
            - `model`* `string`
            - `system_prompt` `string`
            - `tools` `array`
                `string`
            - `mcp_servers` `array`
                `string`
            - `thinking` `string`
            - `permission_mode` `string` 枚举['manual', 'yolo', 'auto']
            - `plan_mode` `boolean`
            - `swarm_mode` `boolean`
            - `goal_objective` `string`
            - `goal_control` `string` 枚举['pause', 'resume', 'cancel']
        - `usage`* `object`
            - `input_tokens`* `integer`
            - `output_tokens`* `integer`
            - `cache_read_tokens`* `integer`
            - `cache_creation_tokens`* `integer`
            - `total_cost_usd`* `number`
            - `context_tokens`* `integer`
            - `context_limit`* `integer`
            - `turn_count`* `integer`
        - `permission_rules`* `array`
            - `id`* `string`
            - `tool_name`* `string`
            - `matcher` `object`
                - `kind`* `string` 枚举['command_prefix', 'path_glob', 'exact_input', 'always']
                - `value` `string`
            - `decision`* `string` 枚举['approved']
            - `created_at`* `object`

            - `created_by`* `string` 枚举['user', 'agent']
        - `message_count`* `integer`
        - `last_seq`* `integer`
    - `messages`* `object`
        - `items`* `array`
            - `id`* `string`
            - `session_id`* `string`
            - `role`* `string` 枚举['user', 'assistant', 'tool', 'system']
            - `content`* `array`
                **以下之一：**
                  分支 1:
                    ... (嵌套过深，省略)
                  分支 2:
                    ... (嵌套过深，省略)
                  分支 3:
                    ... (嵌套过深，省略)
                  分支 4:
                    ... (嵌套过深，省略)
                  分支 5:
                    ... (嵌套过深，省略)
                  分支 6:
                    ... (嵌套过深，省略)
                  分支 7:
                    ... (嵌套过深，省略)
            - `created_at`* `object`

            - `prompt_id` `string`
            - `parent_message_id` `string`
            - `metadata` `object`
                **类型：** `object`
        - `has_more`* `boolean`
    - `in_flight_turn`* `object`
        - `turn_id`* `integer`
        - `assistant_text`* `string`
        - `thinking_text`* `string`
        - `running_tools`* `array`
            - `tool_call_id`* `string`
            - `name`* `string`
            - `args` `object`

            - `description` `string`
            - `display` `object`

            - `last_progress` `object`
                - `kind`* `string` 枚举['stdout', 'stderr', 'progress', 'status', 'custom']
                - `text` `string`
                - `percent` `number`
        - `current_prompt_id` `string`
    - `pending_approvals`* `array`
        - `approval_id`* `string`
        - `session_id`* `string`
        - `turn_id` `integer`
        - `tool_call_id`* `string`
        - `tool_name`* `string`
        - `action`* `string`
        - `tool_input_display`* `object`

        - `created_at`* `object`

        - `expires_at`* `object`

    - `pending_questions`* `array`
        - `question_id`* `string`
        - `session_id`* `string`
        - `turn_id` `integer`
        - `tool_call_id` `string`
        - `questions`* `array`
            - `id`* `string`
            - `question`* `string`
            - `header` `string`
            - `body` `string`
            - `options`* `array`
                - `id`* `string`
                - `label`* `string`
                - `description` `string`
            - `multi_select` `boolean`
            - `allow_other` `boolean`
            - `other_label` `string`
            - `other_description` `string`
        - `created_at`* `object`

- `request_id`* `string`
- `details` `object`



[↑ 返回目录](#目录)

### Fork 会话

**接口路径：** `POST /api/v1/sessions/{session_id}:fork` {#post-api-v1-sessions-session_id-fork}

**描述：** Run a session action

**Operation ID：** `runSessionForkAction`

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `session_id` | path | `string` | 是 |  |

#### 请求体

**必填：** 是

**Content-Type：** `application/json`

- `title` `string`
- `metadata` `object`
    **类型：** `object`
- `instruction` `string`
- `count` `integer`
- `page_size` `integer`

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

**以下之一：**
  分支 1:
    - `code`* `number` 枚举[0]
    - `msg`* `string`
    - `data`* `object`
        **以下之一：**
          分支 1:
            - `id`* `string`
            - `workspace_id`* `string`
            - `title`* `string`
            - `created_at`* `object`

            - `updated_at`* `object`

            - `status`* `string` 枚举['idle', 'running', 'awaiting_approval', 'awaiting_question', 'aborted']
            - `archived` `boolean`
            - `current_prompt_id` `string`
            - `last_prompt` `string`
            - `metadata`* `object`
                - `cwd`* `string`
            - `agent_config`* `object`
                - `model`* `string`
                - `system_prompt` `string`
                - `tools` `array`
                    ... (嵌套过深，省略)
                - `mcp_servers` `array`
                    ... (嵌套过深，省略)
                - `thinking` `string`
                - `permission_mode` `string` 枚举['manual', 'yolo', 'auto']
                - `plan_mode` `boolean`
                - `swarm_mode` `boolean`
                - `goal_objective` `string`
                - `goal_control` `string` 枚举['pause', 'resume', 'cancel']
            - `usage`* `object`
                - `input_tokens`* `integer`
                - `output_tokens`* `integer`
                - `cache_read_tokens`* `integer`
                - `cache_creation_tokens`* `integer`
                - `total_cost_usd`* `number`
                - `context_tokens`* `integer`
                - `context_limit`* `integer`
                - `turn_count`* `integer`
            - `permission_rules`* `array`
                - `id`* `string`
                - `tool_name`* `string`
                - `matcher` `object`
                    ... (嵌套过深，省略)
                - `decision`* `string` 枚举['approved']
                - `created_at`* `object`
                    ... (嵌套过深，省略)
                - `created_by`* `string` 枚举['user', 'agent']
            - `message_count`* `integer`
            - `last_seq`* `integer`
          分支 2:
            **类型：** `object`
          分支 3:
            - `messages`* `object`
                - `items`* `array`
                    ... (嵌套过深，省略)
                - `has_more`* `boolean`
            - `status`* `object`
                - `status`* `string` 枚举['idle', 'running', 'awaiting_approval', 'awaiting_question', 'aborted']
                - `model` `string`
                - `thinking_level`* `string`
                - `permission`* `string`
                - `plan_mode`* `boolean`
                - `swarm_mode`* `boolean`
                - `context_tokens`* `integer`
                - `max_context_tokens`* `integer`
                - `context_usage`* `number`
          分支 4:
            - `aborted`* `boolean`
          分支 5:
            - `agent_id`* `string`
          分支 6:
            - `archived`* `boolean` 枚举[True]
    - `request_id`* `string`
    - `details` `object`

  分支 2:
    - `code`* `number` 枚举[40001]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `array`
        - `path`* `string`
        - `message`* `string`
  分支 3:
    - `code`* `number` 枚举[40401]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`

  分支 4:
    - `code`* `number` 枚举[40901]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`

  分支 5:
    - `code`* `number` 枚举[40910]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`

  分支 6:
    - `code`* `number` 枚举[40911]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`



[↑ 返回目录](#目录)

### 压缩会话

**接口路径：** `POST /api/v1/sessions/{session_id}:compact` {#post-api-v1-sessions-session_id-compact}

**描述：** Run a session action

**Operation ID：** `runSessionCompactAction`

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `session_id` | path | `string` | 是 |  |

#### 请求体

**必填：** 是

**Content-Type：** `application/json`

- `title` `string`
- `metadata` `object`
    **类型：** `object`
- `instruction` `string`
- `count` `integer`
- `page_size` `integer`

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

**以下之一：**
  分支 1:
    - `code`* `number` 枚举[0]
    - `msg`* `string`
    - `data`* `object`
        **以下之一：**
          分支 1:
            - `id`* `string`
            - `workspace_id`* `string`
            - `title`* `string`
            - `created_at`* `object`

            - `updated_at`* `object`

            - `status`* `string` 枚举['idle', 'running', 'awaiting_approval', 'awaiting_question', 'aborted']
            - `archived` `boolean`
            - `current_prompt_id` `string`
            - `last_prompt` `string`
            - `metadata`* `object`
                - `cwd`* `string`
            - `agent_config`* `object`
                - `model`* `string`
                - `system_prompt` `string`
                - `tools` `array`
                    ... (嵌套过深，省略)
                - `mcp_servers` `array`
                    ... (嵌套过深，省略)
                - `thinking` `string`
                - `permission_mode` `string` 枚举['manual', 'yolo', 'auto']
                - `plan_mode` `boolean`
                - `swarm_mode` `boolean`
                - `goal_objective` `string`
                - `goal_control` `string` 枚举['pause', 'resume', 'cancel']
            - `usage`* `object`
                - `input_tokens`* `integer`
                - `output_tokens`* `integer`
                - `cache_read_tokens`* `integer`
                - `cache_creation_tokens`* `integer`
                - `total_cost_usd`* `number`
                - `context_tokens`* `integer`
                - `context_limit`* `integer`
                - `turn_count`* `integer`
            - `permission_rules`* `array`
                - `id`* `string`
                - `tool_name`* `string`
                - `matcher` `object`
                    ... (嵌套过深，省略)
                - `decision`* `string` 枚举['approved']
                - `created_at`* `object`
                    ... (嵌套过深，省略)
                - `created_by`* `string` 枚举['user', 'agent']
            - `message_count`* `integer`
            - `last_seq`* `integer`
          分支 2:
            **类型：** `object`
          分支 3:
            - `messages`* `object`
                - `items`* `array`
                    ... (嵌套过深，省略)
                - `has_more`* `boolean`
            - `status`* `object`
                - `status`* `string` 枚举['idle', 'running', 'awaiting_approval', 'awaiting_question', 'aborted']
                - `model` `string`
                - `thinking_level`* `string`
                - `permission`* `string`
                - `plan_mode`* `boolean`
                - `swarm_mode`* `boolean`
                - `context_tokens`* `integer`
                - `max_context_tokens`* `integer`
                - `context_usage`* `number`
          分支 4:
            - `aborted`* `boolean`
          分支 5:
            - `agent_id`* `string`
          分支 6:
            - `archived`* `boolean` 枚举[True]
    - `request_id`* `string`
    - `details` `object`

  分支 2:
    - `code`* `number` 枚举[40001]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `array`
        - `path`* `string`
        - `message`* `string`
  分支 3:
    - `code`* `number` 枚举[40401]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`

  分支 4:
    - `code`* `number` 枚举[40901]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`

  分支 5:
    - `code`* `number` 枚举[40910]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`

  分支 6:
    - `code`* `number` 枚举[40911]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`



[↑ 返回目录](#目录)

### 撤销会话操作

**接口路径：** `POST /api/v1/sessions/{session_id}:undo` {#post-api-v1-sessions-session_id-undo}

**描述：** Run a session action

**Operation ID：** `runSessionUndoAction`

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `session_id` | path | `string` | 是 |  |

#### 请求体

**必填：** 否

**Content-Type：** `application/json`

- `count` `integer`
- `page_size` `integer`

#### 响应体

#### 状态码 `200` — Session undo response

**Content-Type：** `application/json`

- `code`* `integer`
- `msg`* `string`
- `data`* `object`
    - `messages`* `object`
        - `items`* `array`
            - `id`* `string`
            - `session_id`* `string`
            - `role`* `string` 枚举['user', 'assistant', 'tool', 'system']
            - `content`* `array`
                **以下之一：**
                  分支 1:
                    ... (嵌套过深，省略)
                  分支 2:
                    ... (嵌套过深，省略)
                  分支 3:
                    ... (嵌套过深，省略)
                  分支 4:
                    ... (嵌套过深，省略)
                  分支 5:
                    ... (嵌套过深，省略)
                  分支 6:
                    ... (嵌套过深，省略)
                  分支 7:
                    ... (嵌套过深，省略)
            - `created_at`* `object`

            - `prompt_id` `string`
            - `parent_message_id` `string`
            - `metadata` `object`
                **类型：** `object`
        - `has_more`* `boolean`
    - `status`* `object`
        - `status`* `string` 枚举['idle', 'running', 'awaiting_approval', 'awaiting_question', 'aborted']
        - `model` `string`
        - `thinking_level`* `string`
        - `permission`* `string`
        - `plan_mode`* `boolean`
        - `swarm_mode`* `boolean`
        - `context_tokens`* `integer`
        - `max_context_tokens`* `integer`
        - `context_usage`* `number`
- `request_id`* `string`
- `details` `object`



[↑ 返回目录](#目录)

## 消息

### 列出会话消息

**接口路径：** `GET /api/v1/sessions/{session_id}/messages` {#get-api-v1-sessions-session_id-messages}

**描述：** List messages for a session

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `before_id` | query | `string` | 否 |  |
| `after_id` | query | `string` | 否 |  |
| `page_size` | query | `integer` | 否 |  |
| `role` | query | `string` | 否 |  枚举: `['user', 'assistant', 'tool', 'system']` |
| `session_id` | path | `string` | 是 |  |

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

- `code`* `number` 枚举[0]
- `msg`* `string`
- `data`* `object`
    - `items`* `array`
        - `id`* `string`
        - `session_id`* `string`
        - `role`* `string` 枚举['user', 'assistant', 'tool', 'system']
        - `content`* `array`
            **以下之一：**
              分支 1:
                - `type`* `string` 枚举['text']
                - `text`* `string`
              分支 2:
                - `type`* `string` 枚举['tool_use']
                - `tool_call_id`* `string`
                - `tool_name`* `string`
                - `input`* `object`
                    ... (嵌套过深，省略)
              分支 3:
                - `type`* `string` 枚举['tool_result']
                - `tool_call_id`* `string`
                - `output`* `object`
                    ... (嵌套过深，省略)
                - `is_error` `boolean`
              分支 4:
                - `type`* `string` 枚举['image']
                - `source`* `object`
                    ... (嵌套过深，省略)
              分支 5:
                - `type`* `string` 枚举['video']
                - `source`* `object`
                    ... (嵌套过深，省略)
              分支 6:
                - `type`* `string` 枚举['file']
                - `file_id`* `string`
                - `name`* `string`
                - `media_type`* `string`
                - `size`* `integer`
              分支 7:
                - `type`* `string` 枚举['thinking']
                - `thinking`* `string`
                - `signature` `string`
        - `created_at`* `object`

        - `prompt_id` `string`
        - `parent_message_id` `string`
        - `metadata` `object`
            **类型：** `object`
    - `has_more`* `boolean`
- `request_id`* `string`
- `details` `object`



[↑ 返回目录](#目录)

### 获取单条消息

**接口路径：** `GET /api/v1/sessions/{session_id}/messages/{message_id}` {#get-api-v1-sessions-session_id-messages-message_id}

**描述：** Get a message by ID

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `session_id` | path | `string` | 是 |  |
| `message_id` | path | `string` | 是 |  |

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

- `code`* `number` 枚举[0]
- `msg`* `string`
- `data`* `object`
    - `id`* `string`
    - `session_id`* `string`
    - `role`* `string` 枚举['user', 'assistant', 'tool', 'system']
    - `content`* `array`
        **以下之一：**
          分支 1:
            - `type`* `string` 枚举['text']
            - `text`* `string`
          分支 2:
            - `type`* `string` 枚举['tool_use']
            - `tool_call_id`* `string`
            - `tool_name`* `string`
            - `input`* `object`

          分支 3:
            - `type`* `string` 枚举['tool_result']
            - `tool_call_id`* `string`
            - `output`* `object`

            - `is_error` `boolean`
          分支 4:
            - `type`* `string` 枚举['image']
            - `source`* `object`
                **以下之一：**
                  分支 1:
                    ... (嵌套过深，省略)
                  分支 2:
                    ... (嵌套过深，省略)
                  分支 3:
                    ... (嵌套过深，省略)
          分支 5:
            - `type`* `string` 枚举['video']
            - `source`* `object`
                **以下之一：**
                  分支 1:
                    ... (嵌套过深，省略)
                  分支 2:
                    ... (嵌套过深，省略)
                  分支 3:
                    ... (嵌套过深，省略)
          分支 6:
            - `type`* `string` 枚举['file']
            - `file_id`* `string`
            - `name`* `string`
            - `media_type`* `string`
            - `size`* `integer`
          分支 7:
            - `type`* `string` 枚举['thinking']
            - `thinking`* `string`
            - `signature` `string`
    - `created_at`* `object`

    - `prompt_id` `string`
    - `parent_message_id` `string`
    - `metadata` `object`
        **类型：** `object`
- `request_id`* `string`
- `details` `object`



[↑ 返回目录](#目录)

## Prompt

### 列出 Prompt 队列

**接口路径：** `GET /api/v1/sessions/{session_id}/prompts` {#get-api-v1-sessions-session_id-prompts}

**描述：** List the active prompt and queued prompts for a session

**Operation ID：** `listPrompts`

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `session_id` | path | `string` | 是 |  |

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

**以下之一：**
  分支 1:
    - `code`* `number` 枚举[0]
    - `msg`* `string`
    - `data`* `object`
        - `active`* `object`
            - `prompt_id`* `string`
            - `user_message_id`* `string`
            - `status`* `string` 枚举['running', 'queued']
            - `content`* `array`
                **以下之一：**
                  分支 1:
                    ... (嵌套过深，省略)
                  分支 2:
                    ... (嵌套过深，省略)
                  分支 3:
                    ... (嵌套过深，省略)
                  分支 4:
                    ... (嵌套过深，省略)
                  分支 5:
                    ... (嵌套过深，省略)
                  分支 6:
                    ... (嵌套过深，省略)
                  分支 7:
                    ... (嵌套过深，省略)
            - `created_at`* `object`

        - `queued`* `array`
            - `prompt_id`* `string`
            - `user_message_id`* `string`
            - `status`* `string` 枚举['running', 'queued']
            - `content`* `array`
                **以下之一：**
                  分支 1:
                    ... (嵌套过深，省略)
                  分支 2:
                    ... (嵌套过深，省略)
                  分支 3:
                    ... (嵌套过深，省略)
                  分支 4:
                    ... (嵌套过深，省略)
                  分支 5:
                    ... (嵌套过深，省略)
                  分支 6:
                    ... (嵌套过深，省略)
                  分支 7:
                    ... (嵌套过深，省略)
            - `created_at`* `object`

    - `request_id`* `string`
    - `details` `object`

  分支 2:
    - `code`* `number` 枚举[40401]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`



[↑ 返回目录](#目录)

### 提交 Prompt

**接口路径：** `POST /api/v1/sessions/{session_id}/prompts` {#post-api-v1-sessions-session_id-prompts}

**描述：** Submit a prompt to a session

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `session_id` | path | `string` | 是 |  |

#### 请求体

**必填：** 是

**Content-Type：** `application/json`

- `content`* `array`
    **以下之一：**
      分支 1:
        - `type`* `string` 枚举['text']
        - `text`* `string`
      分支 2:
        - `type`* `string` 枚举['tool_use']
        - `tool_call_id`* `string`
        - `tool_name`* `string`
        - `input`* `object`

      分支 3:
        - `type`* `string` 枚举['tool_result']
        - `tool_call_id`* `string`
        - `output`* `object`

        - `is_error` `boolean`
      分支 4:
        - `type`* `string` 枚举['image']
        - `source`* `object`
            **以下之一：**
              分支 1:
                - `kind`* `string` 枚举['url']
                - `url`* `string`
              分支 2:
                - `kind`* `string` 枚举['base64']
                - `media_type`* `string`
                - `data`* `string`
              分支 3:
                - `kind`* `string` 枚举['file']
                - `file_id`* `string`
      分支 5:
        - `type`* `string` 枚举['video']
        - `source`* `object`
            **以下之一：**
              分支 1:
                - `kind`* `string` 枚举['url']
                - `url`* `string`
              分支 2:
                - `kind`* `string` 枚举['base64']
                - `media_type`* `string`
                - `data`* `string`
              分支 3:
                - `kind`* `string` 枚举['file']
                - `file_id`* `string`
      分支 6:
        - `type`* `string` 枚举['file']
        - `file_id`* `string`
        - `name`* `string`
        - `media_type`* `string`
        - `size`* `integer`
      分支 7:
        - `type`* `string` 枚举['thinking']
        - `thinking`* `string`
        - `signature` `string`
- `metadata` `object`
    **类型：** `object`
- `agent_id` `string`
- `model` `string`
- `thinking` `string`
- `permission_mode` `string` 枚举['manual', 'yolo', 'auto']
- `plan_mode` `boolean`
- `swarm_mode` `boolean`
- `goal_objective` `string`
- `goal_control` `string` 枚举['pause', 'resume', 'cancel']

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

**以下之一：**
  分支 1:
    - `code`* `number` 枚举[0]
    - `msg`* `string`
    - `data`* `object`
        - `prompt_id`* `string`
        - `user_message_id`* `string`
        - `status`* `string` 枚举['running', 'queued']
        - `content`* `array`
            **以下之一：**
              分支 1:
                - `type`* `string` 枚举['text']
                - `text`* `string`
              分支 2:
                - `type`* `string` 枚举['tool_use']
                - `tool_call_id`* `string`
                - `tool_name`* `string`
                - `input`* `object`
                    ... (嵌套过深，省略)
              分支 3:
                - `type`* `string` 枚举['tool_result']
                - `tool_call_id`* `string`
                - `output`* `object`
                    ... (嵌套过深，省略)
                - `is_error` `boolean`
              分支 4:
                - `type`* `string` 枚举['image']
                - `source`* `object`
                    ... (嵌套过深，省略)
              分支 5:
                - `type`* `string` 枚举['video']
                - `source`* `object`
                    ... (嵌套过深，省略)
              分支 6:
                - `type`* `string` 枚举['file']
                - `file_id`* `string`
                - `name`* `string`
                - `media_type`* `string`
                - `size`* `integer`
              分支 7:
                - `type`* `string` 枚举['thinking']
                - `thinking`* `string`
                - `signature` `string`
        - `created_at`* `object`

    - `request_id`* `string`
    - `details` `object`

  分支 2:
    - `code`* `number` 枚举[40001]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `array`
        - `path`* `string`
        - `message`* `string`
  分支 3:
    - `code`* `number` 枚举[40110]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`

  分支 4:
    - `code`* `number` 枚举[40111]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`
        - `provider_id`* `string`
  分支 5:
    - `code`* `number` 枚举[40112]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`
        - `provider_id`* `string`
  分支 6:
    - `code`* `number` 枚举[40113]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`
        - `model_id` `string`
        - `provider_id` `string`
  分支 7:
    - `code`* `number` 枚举[40401]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`

  分支 8:
    - `code`* `number` 枚举[40407]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`

  分支 9:
    - `code`* `number` 枚举[40901]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`
        - `active_prompt_id`* `string`
  分支 10:
    - `code`* `number` 枚举[40903]
    - `msg`* `string`
    - `data`* `object`
        - `aborted`* `boolean` 枚举[False]
    - `request_id`* `string`
    - `details` `object`



[↑ 返回目录](#目录)

### 引导 Prompt 队列

**接口路径：** `POST /api/v1/sessions/{session_id}/prompts:steer` {#post-api-v1-sessions-session_id-prompts-steer}

**描述：** Steer queued prompts into the active turn

**Operation ID：** `steerPrompts`

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `session_id` | path | `string` | 是 |  |

#### 请求体

**必填：** 是

**Content-Type：** `application/json`

- `prompt_ids`* `array`
    `string`  (最小长度: 1)

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

**以下之一：**
  分支 1:
    - `code`* `number` 枚举[0]
    - `msg`* `string`
    - `data`* `object`
        - `steered`* `boolean` 枚举[True]
        - `prompt_ids`* `array`
            `string`  (最小长度: 1)
    - `request_id`* `string`
    - `details` `object`

  分支 2:
    - `code`* `number` 枚举[40001]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`

  分支 3:
    - `code`* `number` 枚举[40401]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`

  分支 4:
    - `code`* `number` 枚举[40402]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`



[↑ 返回目录](#目录)

### Prompt 操作（中止/引导）

**接口路径：** `POST /api/v1/sessions/{session_id}/prompts/{tail}` {#post-api-v1-sessions-session_id-prompts-tail}

**描述：** Abort a running prompt or steer a queued prompt

**Operation ID：** `promptAction`

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `session_id` | path | `string` | 是 |  |
| `tail` | path | `string` | 是 |  |

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

**以下之一：**
  分支 1:
    - `code`* `number` 枚举[0]
    - `msg`* `string`
    - `data`* `object`
        **以下之一：**
          分支 1:
            - `aborted`* `boolean`
            - `at_seq` `integer`
          分支 2:
            - `steered`* `boolean` 枚举[True]
            - `prompt_ids`* `array`
                `string`  (最小长度: 1)
    - `request_id`* `string`
    - `details` `object`

  分支 2:
    - `code`* `number` 枚举[40001]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`

  分支 3:
    - `code`* `number` 枚举[40401]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`

  分支 4:
    - `code`* `number` 枚举[40402]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`

  分支 5:
    - `code`* `number` 枚举[40903]
    - `msg`* `string`
    - `data`* `object`
        - `aborted`* `boolean` 枚举[False]
    - `request_id`* `string`
    - `details` `object`



[↑ 返回目录](#目录)

## 审批

### 列出待审批请求

**接口路径：** `GET /api/v1/sessions/{session_id}/approvals` {#get-api-v1-sessions-session_id-approvals}

**描述：** List pending approval requests for a session

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `status` | query | `string` | 是 |  枚举: `['pending']` |
| `session_id` | path | `string` | 是 |  |

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

**以下之一：**
  分支 1:
    - `code`* `number` 枚举[0]
    - `msg`* `string`
    - `data`* `object`
        - `items`* `array`
            - `approval_id`* `string`
            - `session_id`* `string`
            - `turn_id` `integer`
            - `tool_call_id`* `string`
            - `tool_name`* `string`
            - `action`* `string`
            - `tool_input_display`* `object`

            - `created_at`* `object`

            - `expires_at`* `object`

    - `request_id`* `string`
    - `details` `object`

  分支 2:
    - `code`* `number` 枚举[40001]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `array`
        - `path`* `string`
        - `message`* `string`


[↑ 返回目录](#目录)

### 处理审批请求

**接口路径：** `POST /api/v1/sessions/{session_id}/approvals/{approval_id}` {#post-api-v1-sessions-session_id-approvals-approval_id}

**描述：** Resolve an approval request

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `session_id` | path | `string` | 是 |  |
| `approval_id` | path | `string` | 是 |  |

#### 请求体

**必填：** 是

**Content-Type：** `application/json`

- `decision`* `string` 枚举['approved', 'rejected', 'cancelled']
- `scope` `string` 枚举['session']
- `feedback` `string`
- `selected_label` `string`

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

- `code`* `number` 枚举[0]
- `msg`* `string`
- `data`* `object`
    - `resolved`* `boolean` 枚举[True]
    - `resolved_at`* `object`

- `request_id`* `string`
- `details` `object`



[↑ 返回目录](#目录)

## 问题

### 列出待回答问题

**接口路径：** `GET /api/v1/sessions/{session_id}/questions` {#get-api-v1-sessions-session_id-questions}

**描述：** List pending questions for a session

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `status` | query | `string` | 是 |  枚举: `['pending']` |
| `session_id` | path | `string` | 是 |  |

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

**以下之一：**
  分支 1:
    - `code`* `number` 枚举[0]
    - `msg`* `string`
    - `data`* `object`
        - `items`* `array`
            - `question_id`* `string`
            - `session_id`* `string`
            - `turn_id` `integer`
            - `tool_call_id` `string`
            - `questions`* `array`
                - `id`* `string`
                - `question`* `string`
                - `header` `string`
                - `body` `string`
                - `options`* `array`
                    ... (嵌套过深，省略)
                - `multi_select` `boolean`
                - `allow_other` `boolean`
                - `other_label` `string`
                - `other_description` `string`
            - `created_at`* `object`

    - `request_id`* `string`
    - `details` `object`

  分支 2:
    - `code`* `number` 枚举[40001]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `array`
        - `path`* `string`
        - `message`* `string`


[↑ 返回目录](#目录)

### 处理问题（回答/忽略）

**接口路径：** `POST /api/v1/sessions/{session_id}/questions/{tail}` {#post-api-v1-sessions-session_id-questions-tail}

**描述：** Resolve or dismiss a question Resolve uses the question response body; `:dismiss` sends an empty body.

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `session_id` | path | `string` | 是 |  |
| `tail` | path | `string` | 是 |  |

#### 请求体

**必填：** 否

**Content-Type：** `application/json`

- `answers`* `object`
    - `...` (additionalProperties)
        **以下之一：**
          分支 1:
            - `kind`* `string` 枚举['single']
            - `option_id`* `string`
          分支 2:
            - `kind`* `string` 枚举['multi']
            - `option_ids`* `array`
                `string`  (最小长度: 1)
          分支 3:
            - `kind`* `string` 枚举['other']
            - `text`* `string`
          分支 4:
            - `kind`* `string` 枚举['multi_with_other']
            - `option_ids`* `array`
                `string`  (最小长度: 1)
            - `other_text`* `string`
          分支 5:
            - `kind`* `string` 枚举['skipped']
- `method` `string` 枚举['enter', 'space', 'number_key', 'click']
- `note` `string`

#### 响应体

#### 状态码 `200` — Question resolved or dismissed

**Content-Type：** `application/json`

**以下之一：**
  分支 1:
    - `code`* `integer`
    - `msg`* `string`
    - `data`* `object`
        - `resolved`* `boolean` 枚举[True]
        - `resolved_at`* `object`

    - `request_id`* `string`
    - `details` `object`

  分支 2:
    - `code`* `integer`
    - `msg`* `string`
    - `data`* `object`
        - `dismissed`* `boolean` 枚举[True]
        - `dismissed_at`* `object`

    - `request_id`* `string`
    - `details` `object`



[↑ 返回目录](#目录)

## 工具

### 列出可用工具

**接口路径：** `GET /api/v1/tools` {#get-api-v1-tools}

**描述：** List available tools

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `session_id` | query | `string` | 否 |  |

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

- `code`* `number` 枚举[0]
- `msg`* `string`
- `data`* `object`
    - `tools`* `array`
        - `name`* `string`
        - `description`* `string`
        - `input_schema`* `object`

        - `source`* `string` 枚举['builtin', 'skill', 'mcp']
        - `mcp_server_id` `string`
- `request_id`* `string`
- `details` `object`



[↑ 返回目录](#目录)

### 列出 MCP 服务器

**接口路径：** `GET /api/v1/mcp/servers` {#get-api-v1-mcp-servers}

**描述：** List configured MCP servers

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

- `code`* `number` 枚举[0]
- `msg`* `string`
- `data`* `object`
    - `servers`* `array`
        - `id`* `string`
        - `name`* `string`
        - `transport`* `string` 枚举['stdio', 'http', 'sse']
        - `status`* `string` 枚举['connected', 'connecting', 'disconnected', 'error']
        - `last_error` `string`
        - `tool_count`* `integer`
- `request_id`* `string`
- `details` `object`



[↑ 返回目录](#目录)

### 重启 MCP 服务器

**接口路径：** `POST /api/v1/mcp/servers/{tail}` {#post-api-v1-mcp-servers-tail}

**描述：** Restart an MCP server by ID

**Operation ID：** `restartMcpServer`

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `tail` | path | `string` | 是 |  |

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

**以下之一：**
  分支 1:
    - `code`* `number` 枚举[0]
    - `msg`* `string`
    - `data`* `object`
        - `restarting`* `boolean` 枚举[True]
    - `request_id`* `string`
    - `details` `object`

  分支 2:
    - `code`* `number` 枚举[40408]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`



[↑ 返回目录](#目录)

## Skills

### 列出会话可用 Skills

**接口路径：** `GET /api/v1/sessions/{session_id}/skills` {#get-api-v1-sessions-session_id-skills}

**描述：** List the skills available to a session

**Operation ID：** `listSkills`

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `session_id` | path | `string` | 是 |  |

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

**以下之一：**
  分支 1:
    - `code`* `number` 枚举[0]
    - `msg`* `string`
    - `data`* `object`
        - `skills`* `array`
            - `name`* `string`
            - `description`* `string`
            - `path`* `string`
            - `source`* `string` 枚举['project', 'user', 'extra', 'builtin']
            - `type` `string`
            - `disable_model_invocation` `boolean`
    - `request_id`* `string`
    - `details` `object`

  分支 2:
    - `code`* `number` 枚举[40401]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`



[↑ 返回目录](#目录)

### 列出工作区可用 Skills

**接口路径：** `GET /api/v1/workspaces/{workspace_id}/skills` {#get-api-v1-workspaces-workspace_id-skills}

**描述：** List the skills available to a workspace (no session required)

**Operation ID：** `listWorkspaceSkills`

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `workspace_id` | path | `string` | 是 |  |

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

**以下之一：**
  分支 1:
    - `code`* `number` 枚举[0]
    - `msg`* `string`
    - `data`* `object`
        - `skills`* `array`
            - `name`* `string`
            - `description`* `string`
            - `path`* `string`
            - `source`* `string` 枚举['project', 'user', 'extra', 'builtin']
            - `type` `string`
            - `disable_model_invocation` `boolean`
    - `request_id`* `string`
    - `details` `object`

  分支 2:
    - `code`* `number` 枚举[40410]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`



[↑ 返回目录](#目录)

### 激活 Skill

**接口路径：** `POST /api/v1/sessions/{session_id}/skills/{tail}` {#post-api-v1-sessions-session_id-skills-tail}

**描述：** Activate a skill in a session (REST analogue of the /<skill> slash command)

**Operation ID：** `activateSkill`

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `session_id` | path | `string` | 是 |  |
| `tail` | path | `string` | 是 |  |

#### 请求体

**必填：** 是

**Content-Type：** `application/json`

- `args` `string`

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

**以下之一：**
  分支 1:
    - `code`* `number` 枚举[0]
    - `msg`* `string`
    - `data`* `object`
        - `activated`* `boolean` 枚举[True]
        - `skill_name`* `string`
    - `request_id`* `string`
    - `details` `object`

  分支 2:
    - `code`* `number` 枚举[40001]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`

  分支 3:
    - `code`* `number` 枚举[40401]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`

  分支 4:
    - `code`* `number` 枚举[40415]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`

  分支 5:
    - `code`* `number` 枚举[40912]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`



[↑ 返回目录](#目录)

## 任务

### 列出后台任务

**接口路径：** `GET /api/v1/sessions/{session_id}/tasks` {#get-api-v1-sessions-session_id-tasks}

**描述：** List background tasks for a session

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `status` | query | `string` | 否 |  枚举: `['running', 'completed', 'failed', 'cancelled']` |
| `session_id` | path | `string` | 是 |  |

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

**以下之一：**
  分支 1:
    - `code`* `number` 枚举[0]
    - `msg`* `string`
    - `data`* `object`
        - `items`* `array`
            - `id`* `string`
            - `session_id`* `string`
            - `kind`* `string` 枚举['subagent', 'bash', 'tool']
            - `description`* `string`
            - `status`* `string` 枚举['running', 'completed', 'failed', 'cancelled']
            - `command` `string`
            - `created_at`* `object`

            - `started_at` `object`

            - `completed_at` `object`

            - `output_preview` `string`
            - `output_bytes` `integer`
    - `request_id`* `string`
    - `details` `object`

  分支 2:
    - `code`* `number` 枚举[40001]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `array`
        - `path`* `string`
        - `message`* `string`
  分支 3:
    - `code`* `number` 枚举[40401]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`



[↑ 返回目录](#目录)

### 获取后台任务详情

**接口路径：** `GET /api/v1/sessions/{session_id}/tasks/{task_id}` {#get-api-v1-sessions-session_id-tasks-task_id}

**描述：** Get a background task by ID

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `with_output` | query | `boolean` | 否 |  |
| `output_bytes` | query | `integer` | 否 |  |
| `session_id` | path | `string` | 是 |  |
| `task_id` | path | `string` | 是 |  |

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

**以下之一：**
  分支 1:
    - `code`* `number` 枚举[0]
    - `msg`* `string`
    - `data`* `object`
        - `id`* `string`
        - `session_id`* `string`
        - `kind`* `string` 枚举['subagent', 'bash', 'tool']
        - `description`* `string`
        - `status`* `string` 枚举['running', 'completed', 'failed', 'cancelled']
        - `command` `string`
        - `created_at`* `object`

        - `started_at` `object`

        - `completed_at` `object`

        - `output_preview` `string`
        - `output_bytes` `integer`
    - `request_id`* `string`
    - `details` `object`

  分支 2:
    - `code`* `number` 枚举[40001]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `array`
        - `path`* `string`
        - `message`* `string`
  分支 3:
    - `code`* `number` 枚举[40401]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`

  分支 4:
    - `code`* `number` 枚举[40406]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`



[↑ 返回目录](#目录)

### 取消后台任务

**接口路径：** `POST /api/v1/sessions/{session_id}/tasks/{tail}` {#post-api-v1-sessions-session_id-tasks-tail}

**描述：** Cancel a background task

**Operation ID：** `cancelTask`

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `session_id` | path | `string` | 是 |  |
| `tail` | path | `string` | 是 |  |

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

**以下之一：**
  分支 1:
    - `code`* `number` 枚举[0]
    - `msg`* `string`
    - `data`* `object`
        - `cancelled`* `boolean` 枚举[True]
    - `request_id`* `string`
    - `details` `object`

  分支 2:
    - `code`* `number` 枚举[40001]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `array`
        - `path`* `string`
        - `message`* `string`
  分支 3:
    - `code`* `number` 枚举[40401]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`

  分支 4:
    - `code`* `number` 枚举[40406]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`

  分支 5:
    - `code`* `number` 枚举[40904]
    - `msg`* `string`
    - `data`* `object`
        - `cancelled`* `boolean` 枚举[False]
    - `request_id`* `string`
    - `details` `object`
        - `current_status`* `string`


[↑ 返回目录](#目录)

## 终端

### 列出终端

**接口路径：** `GET /api/v1/sessions/{session_id}/terminals` {#get-api-v1-sessions-session_id-terminals}

**描述：** List terminals for a session

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `session_id` | path | `string` | 是 |  |

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

**以下之一：**
  分支 1:
    - `code`* `number` 枚举[0]
    - `msg`* `string`
    - `data`* `object`
        - `items`* `array`
            - `id`* `string`
            - `session_id`* `string`
            - `cwd`* `string`
            - `shell`* `string`
            - `cols`* `integer`
            - `rows`* `integer`
            - `status`* `string` 枚举['running', 'exited']
            - `created_at`* `object`

            - `exited_at` `object`

            - `exit_code` `integer`
    - `request_id`* `string`
    - `details` `object`

  分支 2:
    - `code`* `number` 枚举[40001]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `array`
        - `path`* `string`
        - `message`* `string`
  分支 3:
    - `code`* `number` 枚举[40401]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`



[↑ 返回目录](#目录)

### 创建终端

**接口路径：** `POST /api/v1/sessions/{session_id}/terminals` {#post-api-v1-sessions-session_id-terminals}

**描述：** Create a terminal for a session

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `session_id` | path | `string` | 是 |  |

#### 请求体

**必填：** 是

**Content-Type：** `application/json`

- `cwd` `string`
- `shell` `string`
- `cols` `integer`
- `rows` `integer`

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

**以下之一：**
  分支 1:
    - `code`* `number` 枚举[0]
    - `msg`* `string`
    - `data`* `object`
        - `id`* `string`
        - `session_id`* `string`
        - `cwd`* `string`
        - `shell`* `string`
        - `cols`* `integer`
        - `rows`* `integer`
        - `status`* `string` 枚举['running', 'exited']
        - `created_at`* `object`

        - `exited_at` `object`

        - `exit_code` `integer`
    - `request_id`* `string`
    - `details` `object`

  分支 2:
    - `code`* `number` 枚举[40001]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `array`
        - `path`* `string`
        - `message`* `string`
  分支 3:
    - `code`* `number` 枚举[40401]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`

  分支 4:
    - `code`* `number` 枚举[41304]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`



[↑ 返回目录](#目录)

### 获取终端详情

**接口路径：** `GET /api/v1/sessions/{session_id}/terminals/{terminal_id}` {#get-api-v1-sessions-session_id-terminals-terminal_id}

**描述：** Get a terminal by ID

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `session_id` | path | `string` | 是 |  |
| `terminal_id` | path | `string` | 是 |  |

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

**以下之一：**
  分支 1:
    - `code`* `number` 枚举[0]
    - `msg`* `string`
    - `data`* `object`
        - `id`* `string`
        - `session_id`* `string`
        - `cwd`* `string`
        - `shell`* `string`
        - `cols`* `integer`
        - `rows`* `integer`
        - `status`* `string` 枚举['running', 'exited']
        - `created_at`* `object`

        - `exited_at` `object`

        - `exit_code` `integer`
    - `request_id`* `string`
    - `details` `object`

  分支 2:
    - `code`* `number` 枚举[40001]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `array`
        - `path`* `string`
        - `message`* `string`
  分支 3:
    - `code`* `number` 枚举[40401]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`

  分支 4:
    - `code`* `number` 枚举[40414]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`



[↑ 返回目录](#目录)

### 关闭终端

**接口路径：** `POST /api/v1/sessions/{session_id}/terminals/{tail}` {#post-api-v1-sessions-session_id-terminals-tail}

**描述：** Close a terminal

**Operation ID：** `closeTerminal`

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `session_id` | path | `string` | 是 |  |
| `tail` | path | `string` | 是 |  |

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

**以下之一：**
  分支 1:
    - `code`* `number` 枚举[0]
    - `msg`* `string`
    - `data`* `object`
        - `closed`* `boolean` 枚举[True]
    - `request_id`* `string`
    - `details` `object`

  分支 2:
    - `code`* `number` 枚举[40001]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `array`
        - `path`* `string`
        - `message`* `string`
  分支 3:
    - `code`* `number` 枚举[40401]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`

  分支 4:
    - `code`* `number` 枚举[40414]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`



[↑ 返回目录](#目录)

## 文件系统

### 文件系统操作调度

**接口路径：** `POST /api/v1/sessions/{session_id}/{tail}` {#post-api-v1-sessions-session_id-tail}

**描述：** Filesystem action dispatcher. Supported actions: list, read, list_many, stat, stat_many, mkdir, search, grep, git_status, diff, open, reveal. The request and response schemas depend on the `fs:<action>` path tail and are represented as OpenAPI `oneOf` unions.

**Operation ID：** `fsAction`

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `session_id` | path | `string` | 是 |  |
| `tail` | path | `string` | 是 |  |

#### 请求体

**必填：** 是

**Content-Type：** `application/json`

**以下之一：**
  分支 1:
    - `path` `string`
    - `depth` `integer`
    - `limit` `integer`
    - `show_hidden` `boolean`
    - `follow_gitignore` `boolean`
    - `exclude_globs` `array`
        `string`
    - `sort` `string` 枚举['type_first', 'name_asc', 'name_desc', 'mtime_desc', 'size_desc']
    - `include_git_status` `boolean`
  分支 2:
    - `path`* `string`
    - `offset` `integer`
    - `length` `integer`
    - `encoding` `string` 枚举['auto', 'utf-8', 'base64']
  分支 3:
    - `paths`* `array`
        `string`  (最小长度: 1)
    - `depth` `integer`
    - `limit` `integer`
    - `show_hidden` `boolean`
    - `follow_gitignore` `boolean`
    - `exclude_globs` `array`
        `string`
    - `sort` `string` 枚举['type_first', 'name_asc', 'name_desc', 'mtime_desc', 'size_desc']
    - `include_git_status` `boolean`
  分支 4:
    - `path`* `string`
  分支 5:
    - `paths`* `array`
        `string`  (最小长度: 1)
  分支 6:
    - `query`* `string`
    - `limit` `integer`
    - `include_globs` `array`
        `string`
    - `exclude_globs` `array`
        `string`
    - `follow_gitignore` `boolean`
  分支 7:
    - `pattern`* `string`
    - `regex` `boolean`
    - `case_sensitive` `boolean`
    - `include_globs` `array`
        `string`
    - `exclude_globs` `array`
        `string`
    - `follow_gitignore` `boolean`
    - `max_files` `integer`
    - `max_matches_per_file` `integer`
    - `max_total_matches` `integer`
    - `context_lines` `integer`
  分支 8:
    - `paths` `array`
        `string`  (最小长度: 1)

#### 响应体

#### 状态码 `200` — Filesystem action response

**Content-Type：** `application/json`

**以下之一：**
  分支 1:
    - `code`* `integer`
    - `msg`* `string`
    - `data`* `object`
        - `items`* `array`
            - `path`* `string`
            - `name`* `string`
            - `kind`* `string` 枚举['file', 'directory', 'symlink']
            - `size` `integer`
            - `modified_at`* `object`

            - `etag` `string`
            - `mime` `string`
            - `language_id` `string`
            - `is_binary` `boolean`
            - `is_symlink_to` `string`
            - `git_status` `string` 枚举['clean', 'modified', 'added', 'deleted', 'renamed', 'untracked', 'ignored', 'conflicted']
            - `child_count` `integer`
        - `children_by_path` `object`
            - `...` (additionalProperties)
                **类型：** `array`
                **元素：**
                  ... (嵌套过深，省略)
        - `truncated`* `boolean`
    - `request_id`* `string`
    - `details` `object`

  分支 2:
    - `code`* `integer`
    - `msg`* `string`
    - `data`* `object`
        - `path`* `string`
        - `content`* `string`
        - `encoding`* `string` 枚举['utf-8', 'base64']
        - `size`* `integer`
        - `truncated`* `boolean`
        - `etag`* `string`
        - `mime`* `string`
        - `language_id` `string`
        - `line_count` `integer`
        - `is_binary`* `boolean`
    - `request_id`* `string`
    - `details` `object`

  分支 3:
    - `code`* `integer`
    - `msg`* `string`
    - `data`* `object`
        - `results`* `object`
            - `...` (additionalProperties)
                **类型：** `array`
                **元素：**
                  ... (嵌套过深，省略)
        - `truncated_paths` `array`
            `string`
        - `partial_errors` `object`
            - `...` (additionalProperties)
                - `code`* `integer`
                - `msg`* `string`
    - `request_id`* `string`
    - `details` `object`

  分支 4:
    - `code`* `integer`
    - `msg`* `string`
    - `data`* `object`
        - `path`* `string`
        - `name`* `string`
        - `kind`* `string` 枚举['file', 'directory', 'symlink']
        - `size` `integer`
        - `modified_at`* `object`

        - `etag` `string`
        - `mime` `string`
        - `language_id` `string`
        - `is_binary` `boolean`
        - `is_symlink_to` `string`
        - `git_status` `string` 枚举['clean', 'modified', 'added', 'deleted', 'renamed', 'untracked', 'ignored', 'conflicted']
        - `child_count` `integer`
    - `request_id`* `string`
    - `details` `object`

  分支 5:
    - `code`* `integer`
    - `msg`* `string`
    - `data`* `object`
        - `entries`* `object`
            - `...` (additionalProperties)
                - `path`* `string`
                - `name`* `string`
                - `kind`* `string` 枚举['file', 'directory', 'symlink']
                - `size` `integer`
                - `modified_at`* `object`
                    ... (嵌套过深，省略)
                - `etag` `string`
                - `mime` `string`
                - `language_id` `string`
                - `is_binary` `boolean`
                - `is_symlink_to` `string`
                - `git_status` `string` 枚举['clean', 'modified', 'added', 'deleted', 'renamed', 'untracked', 'ignored', 'conflicted']
                - `child_count` `integer`
    - `request_id`* `string`
    - `details` `object`

  分支 6:
    - `code`* `integer`
    - `msg`* `string`
    - `data`* `object`
        - `items`* `array`
            - `path`* `string`
            - `name`* `string`
            - `kind`* `string` 枚举['file', 'directory', 'symlink']
            - `score`* `number`
            - `match_positions`* `array`
                `integer`  (最小值: 0; 最大值: 9007199254740991)
        - `truncated`* `boolean`
    - `request_id`* `string`
    - `details` `object`

  分支 7:
    - `code`* `integer`
    - `msg`* `string`
    - `data`* `object`
        - `files`* `array`
            - `path`* `string`
            - `matches`* `array`
                - `line`* `integer`
                - `col`* `integer`
                - `text`* `string`
                - `before`* `array`
                    ... (嵌套过深，省略)
                - `after`* `array`
                    ... (嵌套过深，省略)
        - `files_scanned`* `integer`
        - `truncated`* `boolean`
        - `elapsed_ms`* `integer`
    - `request_id`* `string`
    - `details` `object`

  分支 8:
    - `code`* `integer`
    - `msg`* `string`
    - `data`* `object`
        - `branch`* `string`
        - `ahead`* `integer`
        - `behind`* `integer`
        - `entries`* `object`
            - `...` (additionalProperties)
                `string`  (枚举: ['clean', 'modified', 'added', 'deleted', 'renamed', 'untracked', 'ignored', 'conflicted'])
        - `additions`* `integer`
        - `deletions`* `integer`
        - `pullRequest`* `object`
            - `number`* `integer`
            - `state`* `string` 枚举['open', 'merged', 'closed', 'draft']
            - `url`* `string`
    - `request_id`* `string`
    - `details` `object`



[↑ 返回目录](#目录)

### 下载工作区文件

**接口路径：** `GET /api/v1/sessions/{session_id}/fs/{*}` {#get-api-v1-sessions-session_id-fs-star}

**描述：** Download a file from the session workspace

**Operation ID：** `downloadFile`

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `session_id` | path | `string` | 是 |  |
| `*` | path | `string` | 是 |  |

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Binary workspace file download

**响应 Header：**
- `content-disposition`: `string`
- `content-length`: `integer`
- `etag`: `string`
- `last-modified`: `string`

**Content-Type：** `application/octet-stream`

`string`  (格式: `binary`)

#### 状态码 `206` — Partial binary workspace file download

**响应 Header：**
- `content-disposition`: `string`
- `content-length`: `integer`
- `content-range`: `string`
- `etag`: `string`
- `last-modified`: `string`

**Content-Type：** `application/octet-stream`

`string`  (格式: `binary`)

#### 状态码 `304` — Not modified

**响应 Header：**
- `etag`: `string`


[↑ 返回目录](#目录)

## GUI 存储

### 读取 GUI 存储项

**接口路径：** `GET /api/v1/gui/store/getItem` {#get-api-v1-gui-store-getItem}

**描述：** Read a value by key (mirrors localStorage.getItem).

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `key` | query | `string` | 是 |  |

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

**以下之一：**
  分支 1:
    - `code`* `number` 枚举[0]
    - `msg`* `string`
    - `data`* `object`
        - `value`* `string`
    - `request_id`* `string`
    - `details` `object`

  分支 2:
    - `code`* `number` 枚举[40001]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`



[↑ 返回目录](#目录)

### 写入 GUI 存储项

**接口路径：** `POST /api/v1/gui/store/setItem` {#post-api-v1-gui-store-setItem}

**描述：** Write a value by key (mirrors localStorage.setItem).

#### 请求体

**必填：** 是

**Content-Type：** `application/json`

- `key`* `string`
- `value`* `string`

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

**以下之一：**
  分支 1:
    - `code`* `number` 枚举[0]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`

  分支 2:
    - `code`* `number` 枚举[40001]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`



[↑ 返回目录](#目录)

### 删除 GUI 存储项

**接口路径：** `POST /api/v1/gui/store/removeItem` {#post-api-v1-gui-store-removeItem}

**描述：** Delete a value by key (mirrors localStorage.removeItem).

#### 请求体

**必填：** 是

**Content-Type：** `application/json`

- `key`* `string`

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

**以下之一：**
  分支 1:
    - `code`* `number` 枚举[0]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`

  分支 2:
    - `code`* `number` 枚举[40001]
    - `msg`* `string`
    - `data`* `string` 枚举[None]
    - `request_id`* `string`
    - `details` `object`



[↑ 返回目录](#目录)

### 清空 GUI 存储

**接口路径：** `POST /api/v1/gui/store/clear` {#post-api-v1-gui-store-clear}

**描述：** Delete all values (mirrors localStorage.clear).

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

- `code`* `number` 枚举[0]
- `msg`* `string`
- `data`* `string` 枚举[None]
- `request_id`* `string`
- `details` `object`



[↑ 返回目录](#目录)

### 获取 GUI 存储长度

**接口路径：** `GET /api/v1/gui/store/length` {#get-api-v1-gui-store-length}

**描述：** Number of stored keys (mirrors localStorage.length).

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

- `code`* `number` 枚举[0]
- `msg`* `string`
- `data`* `object`
    - `length`* `number`
- `request_id`* `string`
- `details` `object`



[↑ 返回目录](#目录)

## 文件

### 上传文件

**接口路径：** `POST /api/v1/files` {#post-api-v1-files}

**描述：** Upload a file

#### 请求体

**必填：** 是

**Content-Type：** `multipart/form-data`

- `file`* `string`
- `name` `string`
- `expires_in_sec` `number`

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

- `code`* `number` 枚举[0]
- `msg`* `string`
- `data`* `object`
    - `id`* `string`
    - `name`* `string`
    - `media_type`* `string`
    - `size`* `integer`
    - `created_at`* `object`

    - `expires_at` `object`

- `request_id`* `string`
- `details` `object`



[↑ 返回目录](#目录)

### 下载文件

**接口路径：** `GET /api/v1/files/{file_id}` {#get-api-v1-files-file_id}

**描述：** Download a file by ID

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `file_id` | path | `string` | 是 |  |

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Binary file download

**响应 Header：**
- `content-disposition`: `string`
- `content-length`: `integer`
- `etag`: `string`

**Content-Type：** `application/octet-stream`

`string`  (格式: `binary`)

#### 状态码 `404` — File not found

**Content-Type：** `application/json`

- `code`* `integer`
- `msg`* `string`
- `data`* `string` 枚举[None]
- `request_id`* `string`
- `details` `object`



[↑ 返回目录](#目录)

### 删除文件

**接口路径：** `DELETE /api/v1/files/{file_id}` {#delete-api-v1-files-file_id}

**描述：** Delete a file by ID

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `file_id` | path | `string` | 是 |  |

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

- `code`* `number` 枚举[0]
- `msg`* `string`
- `data`* `object`
    - `deleted`* `boolean` 枚举[True]
- `request_id`* `string`
- `details` `object`



[↑ 返回目录](#目录)

## 工作区

### 列出工作区

**接口路径：** `GET /api/v1/workspaces` {#get-api-v1-workspaces}

**描述：** List registered workspaces

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

- `code`* `number` 枚举[0]
- `msg`* `string`
- `data`* `object`
    - `items`* `array`
        - `id`* `string`
        - `root`* `string`
        - `name`* `string`
        - `is_git_repo`* `boolean`
        - `branch`* `string`
        - `created_at`* `object`

        - `last_opened_at`* `object`

        - `session_count`* `integer`
- `request_id`* `string`
- `details` `object`



[↑ 返回目录](#目录)

### 注册工作区

**接口路径：** `POST /api/v1/workspaces` {#post-api-v1-workspaces}

**描述：** Register a workspace (idempotent on root)

#### 请求体

**必填：** 是

**Content-Type：** `application/json`

- `root`* `string`
- `name` `string`

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

- `code`* `number` 枚举[0]
- `msg`* `string`
- `data`* `object`
    - `id`* `string`
    - `root`* `string`
    - `name`* `string`
    - `is_git_repo`* `boolean`
    - `branch`* `string`
    - `created_at`* `object`

    - `last_opened_at`* `object`

    - `session_count`* `integer`
- `request_id`* `string`
- `details` `object`



[↑ 返回目录](#目录)

### 重命名工作区

**接口路径：** `PATCH /api/v1/workspaces/{workspace_id}` {#patch-api-v1-workspaces-workspace_id}

**描述：** Rename a workspace (display name only)

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `workspace_id` | path | `string` | 是 |  |

#### 请求体

**必填：** 是

**Content-Type：** `application/json`

- `name`* `string`

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

- `code`* `number` 枚举[0]
- `msg`* `string`
- `data`* `object`
    - `id`* `string`
    - `root`* `string`
    - `name`* `string`
    - `is_git_repo`* `boolean`
    - `branch`* `string`
    - `created_at`* `object`

    - `last_opened_at`* `object`

    - `session_count`* `integer`
- `request_id`* `string`
- `details` `object`



[↑ 返回目录](#目录)

### 注销工作区

**接口路径：** `DELETE /api/v1/workspaces/{workspace_id}` {#delete-api-v1-workspaces-workspace_id}

**描述：** Unregister a workspace (does not remove on-disk content)

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `workspace_id` | path | `string` | 是 |  |

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

- `code`* `number` 枚举[0]
- `msg`* `string`
- `data`* `object`
    - `deleted`* `boolean` 枚举[True]
- `request_id`* `string`
- `details` `object`



[↑ 返回目录](#目录)

### 浏览本地目录

**接口路径：** `GET /api/v1/fs:browse` {#get-api-v1-fs-browse}

**描述：** Browse local directories (server folder picker backend)

**Operation ID：** `fsBrowse`

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `path` | query | `string` | 否 |  |

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

- `code`* `number` 枚举[0]
- `msg`* `string`
- `data`* `object`
    - `path`* `string`
    - `parent`* `string`
    - `entries`* `array`
        - `name`* `string`
        - `path`* `string`
        - `is_dir`* `boolean` 枚举[True]
        - `is_git_repo`* `boolean`
        - `branch` `string`
- `request_id`* `string`
- `details` `object`



[↑ 返回目录](#目录)

### 获取主目录与最近工作区

**接口路径：** `GET /api/v1/fs:home` {#get-api-v1-fs-home}

**描述：** Folder picker landing payload: $HOME + recent workspace roots

**Operation ID：** `fsHome`

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

- `code`* `number` 枚举[0]
- `msg`* `string`
- `data`* `object`
    - `home`* `string`
    - `recent_roots`* `array`
        `string`  (最小长度: 1)
- `request_id`* `string`
- `details` `object`



[↑ 返回目录](#目录)

## 其他

### 心跳检查

**接口路径：** `GET /api/v1/healthz` {#get-api-v1-healthz}

**描述：** Health check

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response

**Content-Type：** `application/json`

- `code` `number`
- `msg` `string`
- `data` `object`
    - `ok` `boolean`
- `request_id` `string`


[↑ 返回目录](#目录)

### AsyncAPI 定义

**接口路径：** `GET /asyncapi.json` {#get-asyncapi.json}

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response


[↑ 返回目录](#目录)

### OpenAPI 定义

**接口路径：** `GET /openapi.json` {#get-openapi.json}

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response


[↑ 返回目录](#目录)

### 根路径

**接口路径：** `GET /` {#get-}

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response


[↑ 返回目录](#目录)

### 通配路径

**接口路径：** `GET /{*}` {#get-star}

#### 请求参数

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| `*` | path | `string` | 是 |  |

#### 请求体

无请求体（此接口无需 Body）

#### 响应体

#### 状态码 `200` — Default Response


[↑ 返回目录](#目录)
