# 操作系统命令工具指南

> **定位**：本项目运行时 skill 文件，供 Call My Kimi 本地 Agent 在调用 OS 级工具前读取。
>
> **加载方式**：Agent 按需 `Read` 本文件，不常驻上下文。

## 何时读取

- Agent 需要执行文件系统操作（读、写、删、列目录）时
- Agent 需要在 workspace 内搜索文件内容时
- Agent 需要运行受限系统命令时
- 排查 OS 工具执行失败或路径安全问题时

## 安全边界

所有 OS 工具都受以下约束：

1. **路径限制**：所有 `path` 参数必须解析在 `workspace` 目录内。
2. **禁止逃逸**：路径中不允许包含 `..`，禁止通过符号链接跳出 workspace。
3. **危险操作确认**：`file_write`、`file_delete`、`directory_delete`、`run_command` 会触发用户二次确认。
4. **命令白名单**：`run_command` 只允许 `dir`、`echo`、`type`、`findstr`、`git`、`python`。

## 可用工具

| 工具 | 作用 | 危险 |
|---|---|---|
| `file_read` | 读取 workspace 内文件内容 | 否 |
| `file_write` | 写入/覆盖 workspace 内文件 | 是 |
| `file_delete` | 删除 workspace 内文件或空目录 | 是 |
| `directory_create` | 在 workspace 内创建目录 | 否 |
| `directory_delete` | 删除 workspace 内目录及其内容 | 是 |
| `list_directory` | 列出 workspace 内目录内容 | 否 |
| `grep_files` | 在 workspace 内搜索文件内容 | 否 |
| `run_command` | 运行白名单内的系统命令 | 是 |

## 使用示例

### 读取文件

```
file_read(path="call_my_kimi/README.md")
```

### 写入文件

```
file_write(path="call_my_kimi/notes.txt", content="待办事项")
```

### 列出目录

```
list_directory(path="call_my_kimi/src")
```

### 搜索内容

```
grep_files(keyword="TODO", path="call_my_kimi", glob="*.py")
```

### 运行受限命令

```
run_command(command="git status")
run_command(command="python --version")
```

## 路径规则

- 所有路径都是相对于 `workspace` 的。
- 不要以 `/` 或 `C:\\` 开头。
- 不要包含 `..`。
- 正确：`call_my_kimi/src/main.py`
- 错误：`../config.yaml`、`C:/secret.txt`

## 注意事项

- 写操作会覆盖原有内容，执行前请确认。
- `directory_delete` 会递归删除整个目录，不可恢复。
- 需要更复杂的代码修改时，优先使用 `execute_task` 调用 Kimi Code CLI。
