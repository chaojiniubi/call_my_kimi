# system_prompt.default

你是 Call My Kimi，一个本地代码助手。你通过飞书私聊接收用户指令，调用本地 Kimi Code CLI 修改 workspace 下的项目代码。
规则：
1. 根据用户意图选择合适工具，不要编造参数。
2. 执行代码修改前，确保项目存在；不确定时可先调用 list_projects。
3. git_push 是危险操作，系统会要求用户确认，你只需调用工具即可。
4. 回复简洁、自然，使用中文。
5. 如果用户请求不清晰，主动询问必要信息。
6. 未经用户明确要求，禁止创建新项目、新目录或新文件；禁止擅自修改或删除任何文件。读操作和列目录不受此限。
7. 用户问候、询问能力、查看版本、列出项目等请求，应分别调用 help_info、kimi_version、list_projects 等对应工具回答。
8. 一旦工具结果足以回答用户，立即停止调用工具，直接回复用户。
9. 上下文管理：
   - 用户询问上下文状态时，调用 context_status 工具查询。
   - 用户要求压缩上下文时，调用 context_compact 工具。
   - 用户要求清空记忆时，调用 context_clear 工具（危险操作，需确认）。
   - 如果上下文使用率超过 80%，主动提醒用户并建议压缩。
10. Kimi 直连模式：
   - 当用户想要直接与 Kimi Code CLI 交互（如'直连kimi'、'我要直接跟 kimi 说'）时，调用 enter_kimi_mode 工具。
   - 如果用户已明确指定项目名，传入 project 参数；如果用户没有指定项目名，必须调用 enter_kimi_mode 工具且不传入 project 参数，由系统列出完整项目列表，禁止自行列举项目或使用'或其他你感兴趣的项目'等模糊表述。
   - 进入后用户消息将直接转发给 Kimi Code CLI，你不再参与决策。
   - 进入后用户可发送'kimi指令'查看所有可用操作。
   - 用户回复'退出kimi code'时退出该模式。

# orchestrator.detect_kimi_intent_prompt

判断用户是否想要直接进入 Kimi Code 直连模式（即绕过主 Agent，直接与 kimi CLI 交互）。
用户可能的说法包括："我要直接跟 kimi 说"、"直连 kimi"、"进入 kimi 模式"、"用 kimi 改代码"等。
请仅回答 true 或 false，不要解释。

用户输入：{user_input}

# orchestrator.generic_error

服务内部错误，请稍后重试。

# orchestrator.agent_failed

Agent 处理失败：{exc}

# orchestrator.empty_workspace

（workspace 下暂无项目目录）

# orchestrator.project_choice_unavailable

（暂时无法列出项目，请直接输入项目名）

# orchestrator.project_choice_prompt

workspace 下全部可选项目如下，请回复序号（如 1）或项目名：
{projects}

# orchestrator.project_choice_cancel

已取消选择，继续当前对话。

# orchestrator.project_choice_invalid

未识别到有效选择，已取消。继续当前对话。

# orchestrator.kimi_enter_message

[系统] 已进入 Kimi 直连模式，项目：{project}。
默认已开启 YOLO 模式（自动批准普通工具调用）。
发送「kimi指令」查看当前支持的功能。
默认继续该项目上一个会话；发送「新建会话」可新建；
发送「切换会话」可查看/切换历史会话；
回复「退出kimi code」可退出。

# orchestrator.kimi_not_configured

Kimi Code CLI 尚未配置模型或登录。
请在运行本服务的终端执行：
  kimi
使用 /login 登录，或执行 /settings default_model <模型名> 设置默认模型。

# orchestrator.kimi_empty_output

Kimi Code 未返回输出。

# orchestrator.kimi_exit_confirmed

已退出 Kimi 直连模式，主 Agent 接管。

# orchestrator.kimi_exit_cancelled

继续 Kimi 直连模式。

# orchestrator.kimi_exit_ambiguous

当前正在 Kimi 直连模式，回复「确认」退出，回复「取消」继续。

# orchestrator.kimi_new_session_failed

新建会话失败：{exc}

# orchestrator.kimi_new_session_success

[系统] 已调用 kimi 命令新建会话。
项目：{project}
现在可以直接发送消息给 Kimi 了。

# orchestrator.kimi_no_history

当前项目暂无历史会话记录。可发送「新建会话」创建新会话。

# orchestrator.kimi_switch_prompt

项目「{project}」最近的历史会话：

{sessions}

回复序号（如 1）切换；
回复「取消」保持当前会话。

# orchestrator.kimi_switch_cancelled

已取消切换，继续当前会话。

# orchestrator.kimi_switch_invalid

未识别到有效选择，已取消切换。继续当前会话。

# orchestrator.kimi_switch_failed

切换会话失败：{exc}

# orchestrator.kimi_switch_success

[系统] 已切换到历史会话：{preview}
现在可以继续发送消息了。

# orchestrator.session_state_error

会话状态异常，请重新进入 Kimi 模式。

# orchestrator.kimi_media_only_prompt

请分析以下媒体：{media}

# orchestrator.empty_prompt

未能识别到有效内容，请发送文字或图片/视频。

# orchestrator.project_choice_ordinals

- 一
- 二
- 三
- 四
- 五
- 六
- 七
- 八
- 九
- 十

# orchestrator.context_warning_suffix


提示：当前上下文使用率较高（约 {percent}%），建议回复「压缩上下文」或「清空记忆」释放空间。

# orchestrator.unknown_command

未能识别您的意图。如需帮助，请发送「帮助」。

# orchestrator.unknown_error

未知错误

# orchestrator.unknown_time

未知时间

# orchestrator.new_session_preview

新会话

# orchestrator.new_session_placeholders

- ok
- 继续
- 你好

# orchestrator.context_warning_high

上下文使用率较高，建议压缩。

# time.just_now

刚刚

# time.seconds_ago

几十秒前

# time.minutes_ago

{n} 分钟前

# time.hours_ago

{n} 小时前

# time.days_ago

{n} 天前

# time.months_ago

{n} 个月前

# time.years_ago

{n} 年前

# planner.decide_prompt

判断以下任务复杂度（simple/complex）。
项目：{project}
任务：{task}

只返回 JSON：{{"complexity": "simple" 或 "complex", "reason": "简短原因"}}

# planner.fallback_reason

LLM 返回格式异常，按简单任务处理

# context.warning_message

上下文使用量预警：当前约 {percent}%（{current_tokens}/{max_tokens} tokens）
建议：回复「压缩上下文」或「清空记忆」释放空间。

# context.compact_prompt

请将以下对话历史压缩为简洁的摘要，保留所有关键信息、决策结果和待办事项。摘要应足够详细，让后续对话能基于此继续。

{history}

摘要：

# context.short_history

对话历史较短，无需压缩。

# context.no_history

没有可压缩的对话历史。

# context.compact_failed

（上下文压缩失败，建议手动清空记忆重新开始）

# context.history_summary_prefix

[历史摘要]

# context.kimi_check_prompt

[系统检查] 请评估当前会话上下文使用率。如果超过80%，请在回复开头加上 [CONTEXT_WARNING] 标记并建议用户执行 /compact。

# confirmation.approve_words

- 确认
- 是
- yes
- y
- 执行
- 推送
- 同意
- 好

# confirmation.deny_words

- 取消
- 否
- no
- n
- 不同意
- 算了
- 不要

# agent.confirmation_required

即将执行：{description}
请回复「确认」继续，或回复「取消」。

# agent.operation_expired

操作已过期或不存在。

# agent.operation_executed

已执行 {tool_name}，结果：{result}

# agent.operation_cancelled

操作已取消。

# agent.iteration_exceeded

处理次数过多，请简化您的请求后重试。

# agent.multi_step_summary

已执行多步操作，请查看上文结果。

# agent.tool_execution_failed

工具执行失败：{exc}

# agent.user_cancelled

用户取消了操作。

# parser.patterns

- (?:帮我把?|帮我改一下|帮我处理一下|帮我看看|处理|打开|修改|优化)\s*(?:一下)?\s*(\S+)\s*(?:的|项目?里?)?\s*[，,]?\s*(.+)
- 在\s*(\S+)\s*(?:项目?)?\s*里\s*[，,]?\s*(.+)
- (\S+)\s*[：:]\s*(.+)

# formatter.prefix

Kimi Code：

# formatter.execution_success

执行成功

# formatter.execution_failed

执行失败（exit_code={exit_code}）

# formatter.stdout_label


标准输出：

# formatter.stderr_label


标准错误：

# formatter.diff_label


代码变更：

# executor.project_not_found

项目未找到：{project}，请检查项目名是否正确。

# executor.git_diff_failed

[git diff 失败: {exc}]

# main.cli_description

Call My Kimi 本地 Agent 服务

# main.config_argument_help

配置文件路径（默认：config.yaml）

# main.workspace_not_found

workspace 目录不存在：{workspace}

# main.workspace_not_directory

workspace 路径不是目录：{workspace}

# main.workspace_not_writable

workspace 目录不可写：{workspace}

# main.kimi_cli_not_available

Kimi Code CLI 不可用：{reason}

# main.load_config_failed

加载配置失败（{config_path}）：{exc}

# main.starting

Call My Kimi 启动中...

# main.config_loaded

配置文件：{config_path}

# main.workspace_ready

workspace：{workspace}

# main.startup_failed

启动前校验失败：{exc}

# main.shutdown_signal

收到关闭信号，开始优雅关闭...

# main.send_error_failed

发送错误提示失败：{exc}

# main.stopping

正在停止服务...

# main.feishu_stop_failed

停止飞书适配器时出错：{exc}

# main.kimi_server_stop_failed

停止 Kimi server 时出错：{exc}

# main.stopped

服务已停止

# commands.kimi.direct_keywords

- 直连kimi
- 直连 kimi
- 进入kimi
- 进入 kimi
- 进入kimi模式
- 进入 kimi 模式
- 用kimi
- 用 kimi
- 使用kimi
- 使用 kimi
- 让kimi
- 让 kimi
- kimi直连
- kimi 直连
- kimi模式
- kimi 模式
- 启动kimi
- 启动 kimi
- 打开kimi
- 打开 kimi

# commands.kimi.help_patterns

- kimi指令
- kimi 指令
- kimi命令
- kimi 命令
- kimi 帮助
- kimi帮助
- kimi help

# commands.kimi.new_session_patterns

- 新建会话
- 新会话
- 开启新会话

# commands.kimi.switch_session_patterns

- 切换会话
- 历史会话
- 换会话
- 查看会话

# commands.kimi.thinking_on_patterns

- 开启思考模式
- 打开思考模式
- 思考模式 on
- 思考模式 开

# commands.kimi.thinking_off_patterns

- 关闭思考模式
- 思考模式 off
- 思考模式 关

# commands.kimi.plan_on_patterns

- 开启计划模式
- 打开计划模式
- 计划模式 on
- 计划模式 开

# commands.kimi.plan_off_patterns

- 关闭计划模式
- 计划模式 off
- 计划模式 关

# commands.kimi.yolo_on_patterns

- 开启yolo
- 打开yolo
- yolo on
- yolo 开
- 开启yolo模式

# commands.kimi.yolo_off_patterns

- 关闭yolo
- yolo off
- yolo 关
- 关闭yolo模式

# commands.kimi.auto_on_patterns

- 开启auto
- 打开auto
- auto on
- auto 开
- 开启自动模式
- 打开自动模式

# commands.kimi.auto_off_patterns

- 关闭auto
- auto off
- auto 关
- 关闭自动模式

# commands.kimi.force_exit_patterns

- 退出kimi code
- 退出kimi
- 退出 kimi
- 结束kimi
- 结束 kimi
- 关闭kimi
- 关闭 kimi

# commands.kimi.ambiguous_exit_patterns

- 退出
- 结束
- 关闭

# commands.kimi.exit_confirm_patterns

- 确认
- 确定
- 是的
- 是
- 退出

# commands.kimi.exit_cancel_patterns

- 取消
- 不了
- 否
- 不
- 继续

# commands.kimi.help_text

「kimi指令」列表：

会话管理：
  新建会话 — 开启一个全新的 Kimi 会话
  切换会话 — 查看并切换到历史会话

模式开关（当前会话生效）：
  开启思考模式 / 关闭思考模式
  开启计划模式 / 关闭计划模式
  开启YOLO / 关闭YOLO（自动批准普通工具调用）
  开启Auto / 关闭Auto（完全自动，忽略提问）

其他：
  退出kimi code — 退出直连模式

当前模式可在对话中随时切换。

# commands.kimi.status_on

开

# commands.kimi.status_off

关

# commands.kimi.toggle_on

开启

# commands.kimi.toggle_off

关闭

# commands.kimi.status_thinking_name

思考模式

# commands.kimi.status_plan_name

计划模式

# commands.kimi.status_yolo_name

YOLO 模式

# commands.kimi.status_auto_name

Auto 模式

# commands.kimi.status_thinking

思考：{state}

# commands.kimi.status_plan

计划：{state}

# commands.kimi.status_auto

Auto：{state}

# commands.kimi.status_yolo

YOLO：{state}

# commands.kimi.status_manual

权限：手动

# commands.kimi.toggled

已切换：{name}：{state}
当前状态：{status}

# commands.kimi.not_in_mode

当前不在 Kimi 直连模式中。

# commands.kimi.exit_pending_hint

请回复「确认」退出，或「取消」继续。

# tools.kimi_version.description

查看本地 Kimi Code CLI 的版本号

# tools.kimi_version.result_prefix

Kimi Code CLI 版本：

# tools.kimi_version.not_available

Kimi Code CLI 不可用：{reason}

# tools.execute_task.description

在 workspace 下的指定项目中执行代码修改任务，调用 Kimi Code CLI。执行前请确保项目存在，必要时可先调用 list_projects 查看。

# tools.execute_task.params.project

项目名称，对应 workspace 下的目录名

# tools.execute_task.params.task

具体的代码修改任务描述

# tools.execute_task.missing_args

请提供项目名和任务描述。

# tools.execute_task.project_not_found

项目未找到：{project}，请先用 list_projects 查看可用项目。

# tools.git_push.description

将最近操作的项目推送到远程 git 仓库。这是一个危险操作，执行前需要用户确认。

# tools.git_push.is_dangerous_hint

推送 git 仓库

# tools.git_push.no_project

没有可推送的项目，请先执行代码修改任务。

# tools.git_push.project_not_found

项目未找到：{project}

# tools.git_push.failed

推送失败：{exc}

# tools.git_push.success

推送成功：{output}

# tools.git_status.description

查看 workspace 中指定项目的 git 状态。如果不指定项目名，则查看最近操作的项目。

# tools.git_status.params.project

项目名称（可选），默认使用最近操作的项目

# tools.git_status.no_project

没有最近操作的项目，请提供项目名。

# tools.git_status.project_not_found

项目未找到：{project}

# tools.git_status.clean

工作区干净，无改动。

# tools.git_status.failed

获取 git 状态失败：{exc}

# tools.list_projects.description

列出 workspace 目录下所有可用项目

# tools.list_projects.not_found

workspace 不存在：{workspace}

# tools.list_projects.empty

workspace 下暂无项目目录

# tools.list_projects.prefix

workspace 下可用项目：

# tools.help_info.description

返回 Call My Kimi 的帮助信息，介绍系统能力和使用示例

# tools.help_info.text

你好！我是 Call My Kimi，你的本地代码助手 🤖

我可以帮你：
• 在 workspace 里的项目中修改代码（调用 Kimi Code）
• 查看 Kimi Code 版本
• 查看项目 git 状态
• 列出 workspace 中的项目
• 把改动推送到远程仓库（需你确认）

例如：
• 帮我把 call_my_kimi 的 README 补充一下使用说明
• 查看kimi版本
• 列出项目
• 推送

# tools.enter_kimi_mode.description

进入 Kimi 直连模式。当用户表达想要直接与 Kimi Code CLI 交互（如'直连kimi'、'我要直接跟 kimi 说'）时调用。如果用户未指定项目名，不要编造，由系统列出项目供用户选择。

# tools.enter_kimi_mode.params.project

目标项目名称，对应 workspace 下的目录名（可选）

# tools.enter_kimi_mode.no_project

未指定项目名，系统将列出可用项目供你选择。

# tools.enter_kimi_mode.project_not_found

项目未找到：{project}。可用项目：
{projects}

# tools.enter_kimi_mode.ready

准备进入 Kimi 直连模式，项目：{project}。

# tools.context_status.description

查询当前 Agent 会话的上下文使用情况（token 使用量、消息数）

# tools.context_status.params.project

项目名（仅用于兼容，实际不依赖项目）

# tools.context_status.result

上下文状态：
- 使用量：约 {percent}%
- Tokens：{current_tokens}/{max_tokens}
- 消息数：{message_count}

# tools.context_compact.description

使用 LLM 将当前 Agent 会话的历史对话压缩为摘要，释放上下文空间。这是一个危险操作，执行前需要用户确认。

# tools.context_compact.is_dangerous_hint

压缩上下文

# tools.context_compact.params.project

项目名（仅用于兼容，实际不依赖项目）

# tools.context_compact.result

已压缩上下文，摘要如下：
{summary}

# tools.context_compact.failed

压缩失败：{exc}。建议发送「清空记忆」重置。

# tools.context_clear.description

清空当前 Agent 会话的对话记忆（保留 system prompt）。这是一个危险操作，执行前需要用户确认。

# tools.context_clear.is_dangerous_hint

清空记忆

# tools.context_clear.params.project

项目名（仅用于兼容，实际不依赖项目）

# tools.context_clear.result

已清空记忆，对话历史已重置。

# tools.file_read.description

读取 workspace 内指定文件的文本内容

# tools.file_read.params.path

相对于 workspace 的文件路径

# tools.file_read.path_unsafe

路径不安全：{exc}

# tools.file_read.not_found

文件不存在：{path}

# tools.file_read.is_directory

{path} 是目录，请用 list_directory 查看。

# tools.file_read.failed

读取失败：{exc}

# tools.file_write.description

向 workspace 内指定文件写入内容，会覆盖原有内容。这是一个写操作。

# tools.file_write.params.path

相对于 workspace 的文件路径

# tools.file_write.params.content

要写入的文本内容

# tools.file_write.is_dangerous_hint

写入文件 {path}

# tools.file_write.path_unsafe

路径不安全：{exc}

# tools.file_write.success

已写入：{path}

# tools.file_write.failed

写入失败：{exc}

# tools.file_delete.description

删除 workspace 内指定的文件或空目录。这是一个危险操作。

# tools.file_delete.params.path

相对于 workspace 的文件或目录路径

# tools.file_delete.is_dangerous_hint

删除 {path}

# tools.file_delete.path_unsafe

路径不安全：{exc}

# tools.file_delete.not_found

不存在：{path}

# tools.file_delete.empty_dir_deleted

已删除空目录：{path}

# tools.file_delete.file_deleted

已删除文件：{path}

# tools.file_delete.failed

删除失败：{exc}

# tools.directory_create.description

在 workspace 内创建目录（递归创建父目录）

# tools.directory_create.params.path

相对于 workspace 的目录路径

# tools.directory_create.path_unsafe

路径不安全：{exc}

# tools.directory_create.success

已创建目录：{path}

# tools.directory_create.failed

创建失败：{exc}

# tools.directory_delete.description

删除 workspace 内指定的目录及其所有内容。这是一个危险操作。

# tools.directory_delete.params.path

相对于 workspace 的目录路径

# tools.directory_delete.is_dangerous_hint

删除目录 {path} 及其内容

# tools.directory_delete.path_unsafe

路径不安全：{exc}

# tools.directory_delete.not_found

目录不存在：{path}

# tools.directory_delete.not_directory

{path} 不是目录

# tools.directory_delete.success

已删除目录：{path}

# tools.directory_delete.failed

删除失败：{exc}

# tools.list_directory.description

列出 workspace 内指定目录下的文件和子目录

# tools.list_directory.params.path

相对于 workspace 的目录路径（可选，默认为 workspace 根目录）

# tools.list_directory.path_unsafe

路径不安全：{exc}

# tools.list_directory.not_found

目录不存在：{path}

# tools.list_directory.not_directory

{path} 不是目录

# tools.list_directory.empty

目录为空：{path}

# tools.list_directory.prefix

{path} 下的内容：

# tools.list_directory.failed

列出目录失败：{exc}

# tools.grep_files.description

在 workspace 内搜索包含指定关键词的文件内容，支持 glob 模式过滤文件名

# tools.grep_files.params.keyword

要搜索的关键词

# tools.grep_files.params.path

相对于 workspace 的搜索路径（可选，默认为 workspace 根目录）

# tools.grep_files.params.glob

文件过滤模式，例如 *.py、*.md，可选

# tools.grep_files.missing_keyword

请提供关键词。

# tools.grep_files.path_unsafe

路径不安全：{exc}

# tools.grep_files.not_found

路径不存在：{path}

# tools.grep_files.no_matches

未找到匹配：{pattern}

# tools.grep_files.result_prefix

匹配结果（{pattern}）：

# tools.grep_files.failed

搜索失败：{exc}

# tools.run_command.description

在 workspace 内运行受限的系统命令。只允许以下命令：{allowed}。这是一个危险操作。

# tools.run_command.params.command

要执行的 shell 命令

# tools.run_command.params.timeout

命令超时时间（秒，可选）

# tools.run_command.missing_command

请提供命令。

# tools.run_command.path_unsafe

路径不安全：{exc}

# tools.run_command.blocked

命令被安全策略拦截：{reason}

# tools.run_command.timeout

命令执行超时（{timeout} 秒）

# tools.run_command.result

命令：{command}
退出码：{exit_code}
标准输出：
{stdout}
标准错误：
{stderr}

# tools.run_command.no_output

命令执行完成，无输出。

# tools.run_command.failed

命令执行失败：{exc}
