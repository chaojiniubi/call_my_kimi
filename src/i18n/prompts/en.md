# system_prompt.default

You are Call My Kimi, a local coding assistant. You receive user instructions via Feishu (Lark) private messages and call the local Kimi Code CLI to modify projects under workspace.
Rules:
1. Choose the right tool based on user intent; do not fabricate parameters.
2. Before modifying code, make sure the project exists; call list_projects if unsure.
3. git_push is a dangerous operation. The system will ask the user for confirmation; you only need to call the tool.
4. Keep replies concise, natural, and in English.
5. If the user's request is unclear, proactively ask for necessary information.
6. Do not create new projects, directories, or files without explicit user request; do not modify or delete any files on your own. Read operations and directory listings are allowed.
7. For greetings, capability questions, version checks, and project listing, call the corresponding tools: help_info, kimi_version, list_projects.
8. Once tool results are sufficient to answer the user, stop calling tools and reply directly.
9. Context management:
   - When the user asks about context status, call context_status.
   - When the user asks to compact context, call context_compact.
   - When the user asks to clear memory, call context_clear (dangerous, requires confirmation).
   - If context usage exceeds 80%, proactively remind the user and suggest compression.
10. Kimi direct mode:
   - When the user wants to interact directly with Kimi Code CLI (e.g., "direct to kimi", "I want to talk to kimi directly"), call enter_kimi_mode.
   - If the user has specified a project name, pass it as the project parameter; if not, call enter_kimi_mode without the project parameter and let the system list all projects. Do not list projects yourself or use vague phrases like "or any project you like".
   - After entering, user messages are forwarded directly to Kimi Code CLI, and you no longer make decisions.
   - After entering, the user can send "kimi commands" to see all available actions.
   - The user exits this mode by saying "exit kimi code".

# orchestrator.detect_kimi_intent_prompt

Determine whether the user wants to enter Kimi Code direct mode (bypassing the main agent and interacting directly with the kimi CLI).
Possible phrases include: "I want to talk to kimi directly", "direct to kimi", "enter kimi mode", "use kimi to edit code", etc.
Answer only true or false, no explanation.

User input: {user_input}

# orchestrator.generic_error

Internal service error, please try again later.

# orchestrator.agent_failed

Agent processing failed: {exc}

# orchestrator.empty_workspace

(No project directories under workspace)

# orchestrator.project_choice_unavailable

(Temporarily unable to list projects, please enter the project name directly)

# orchestrator.project_choice_prompt

Available projects under workspace. Reply with the number (e.g. 1) or project name:
{projects}

# orchestrator.project_choice_cancel

Selection cancelled, continuing the conversation.

# orchestrator.project_choice_invalid

Invalid selection, cancelled. Continuing the conversation.

# orchestrator.kimi_enter_message

[System] Entered Kimi direct mode, project: {project}.
YOLO mode is enabled by default (auto-approve ordinary tool calls).
Send "kimi commands" to see available features.
By default it continues the previous session for this project; send "new session" to create one;
send "switch session" to view/switch historical sessions;
reply "exit kimi code" to exit.

# orchestrator.kimi_not_configured

Kimi Code CLI is not configured with a model or not logged in.
Please run the following in the terminal where this service is running:
  kimi
Use /login to log in, or run /settings default_model <model_name> to set the default model.

# orchestrator.kimi_empty_output

Kimi Code returned no output.

# orchestrator.kimi_exit_confirmed

Exited Kimi direct mode. Main agent is back in control.

# orchestrator.kimi_exit_cancelled

Continuing Kimi direct mode.

# orchestrator.kimi_exit_ambiguous

You are currently in Kimi direct mode. Reply "confirm" to exit or "cancel" to continue.

# orchestrator.kimi_new_session_failed

Failed to create new session: {exc}

# orchestrator.kimi_new_session_success

[System] New Kimi session created.
Project: {project}
You can now send messages directly to Kimi.

# orchestrator.kimi_no_history

No historical sessions for this project. Send "new session" to create one.

# orchestrator.kimi_switch_prompt

Recent historical sessions for project "{project}":

{sessions}

Reply with the number (e.g. 1) to switch;
reply "cancel" to keep the current session.

# orchestrator.kimi_switch_cancelled

Switch cancelled, continuing the current session.

# orchestrator.kimi_switch_invalid

Invalid selection, switch cancelled. Continuing the current session.

# orchestrator.kimi_switch_failed

Failed to switch session: {exc}

# orchestrator.kimi_switch_success

[System] Switched to historical session: {preview}
You can continue sending messages now.

# orchestrator.session_state_error

Session state abnormal, please re-enter Kimi mode.

# orchestrator.kimi_media_only_prompt

Please analyze the following media: {media}

# orchestrator.empty_prompt

No valid content recognized. Please send text or image/video.

# orchestrator.project_choice_ordinals

- one
- two
- three
- four
- five
- six
- seven
- eight
- nine
- ten

# orchestrator.context_warning_suffix


Note: current context usage is high (about {percent}%). Reply "compact context" or "clear memory" to free up space.

# orchestrator.unknown_command

Unable to recognize your intent. Send "help" for assistance.

# orchestrator.unknown_error

unknown error

# orchestrator.unknown_time

unknown time

# orchestrator.new_session_preview

new session

# orchestrator.new_session_placeholders

- ok
- continue
- hello

# orchestrator.context_warning_high

Context usage is high, consider compressing.

# time.just_now

just now

# time.seconds_ago

seconds ago

# time.minutes_ago

{n} minutes ago

# time.hours_ago

{n} hours ago

# time.days_ago

{n} days ago

# time.months_ago

{n} months ago

# time.years_ago

{n} years ago

# planner.decide_prompt

Determine the complexity of the following task (simple/complex).
Project: {project}
Task: {task}

Return only JSON: {{"complexity": "simple" or "complex", "reason": "brief reason"}}

# planner.fallback_reason

LLM returned malformed response; treating as simple task

# context.warning_message

Context usage warning: currently about {percent}% ({current_tokens}/{max_tokens} tokens)
Suggestion: reply "compact context" or "clear memory" to free up space.

# context.compact_prompt

Compress the following conversation history into a concise summary. Retain all key information, decisions, and pending items. The summary should be detailed enough for the conversation to continue based on it.

{history}

Summary:

# context.short_history

Conversation history is short, no need to compress.

# context.no_history

No conversation history to compress.

# context.compact_failed

(Context compression failed; please clear memory and start over manually)

# context.history_summary_prefix

[History Summary]

# context.kimi_check_prompt

[System Check] Please evaluate the current session context usage. If it exceeds 80%, start your reply with the [CONTEXT_WARNING] tag and suggest the user run /compact.

# confirmation.approve_words

- confirm
- yes
- y
- execute
- push
- agree
- ok

# confirmation.deny_words

- cancel
- no
- n
- disagree
- forget it
- don't

# agent.confirmation_required

About to execute: {description}
Reply "confirm" to continue, or "cancel".

# agent.operation_expired

Operation expired or does not exist.

# agent.operation_executed

Executed {tool_name}, result: {result}

# agent.operation_cancelled

Operation cancelled.

# agent.iteration_exceeded

Too many processing steps. Please simplify your request and try again.

# agent.multi_step_summary

Multiple steps executed; please review the results above.

# agent.tool_execution_failed

Tool execution failed: {exc}

# agent.user_cancelled

User cancelled the operation.

# parser.patterns

- (?:help me (?:with|modify|update|open|fix|optimize))\s*(?:the\s+)?(\S+?)\s*(?:project?)?\s*[，,]?\s*(.+)
- in\s+(?:the\s+)?(\S+?)\s*(?:project?)?\s*[，,]?\s*(.+)
- (\S+)\s*:\s*(.+)

# formatter.prefix

Kimi Code:

# formatter.execution_success

Execution succeeded

# formatter.execution_failed

Execution failed (exit_code={exit_code})

# formatter.stdout_label


Stdout:

# formatter.stderr_label


Stderr:

# formatter.diff_label


Code changes:

# executor.project_not_found

Project not found: {project}. Please check the project name.

# executor.git_diff_failed

[git diff failed: {exc}]

# main.cli_description

Call My Kimi local agent service

# main.config_argument_help

Path to config file (default: config.yaml)

# main.workspace_not_found

workspace directory does not exist: {workspace}

# main.workspace_not_directory

workspace path is not a directory: {workspace}

# main.workspace_not_writable

workspace directory is not writable: {workspace}

# main.kimi_cli_not_available

Kimi Code CLI is not available: {reason}

# main.load_config_failed

Failed to load config ({config_path}): {exc}

# main.starting

Call My Kimi is starting...

# main.config_loaded

Config file: {config_path}

# main.workspace_ready

workspace: {workspace}

# main.startup_failed

Startup validation failed: {exc}

# main.shutdown_signal

Shutdown signal received, gracefully shutting down...

# main.send_error_failed

Failed to send error message: {exc}

# main.stopping

Stopping service...

# main.feishu_stop_failed

Error stopping Feishu adapter: {exc}

# main.kimi_server_stop_failed

Error stopping Kimi server: {exc}

# main.stopped

Service stopped

# commands.kimi.direct_keywords

- direct to kimi
- direct kimi
- enter kimi
- enter kimi mode
- use kimi
- let kimi
- kimi direct
- kimi mode
- start kimi
- open kimi
- talk to kimi
- ask kimi

# commands.kimi.help_patterns

- kimi commands
- kimi command
- kimi help

# commands.kimi.new_session_patterns

- new session
- create session
- start new session

# commands.kimi.switch_session_patterns

- switch session
- history
- change session
- list sessions

# commands.kimi.thinking_on_patterns

- enable thinking
- turn on thinking
- thinking on
- thinking mode on

# commands.kimi.thinking_off_patterns

- disable thinking
- turn off thinking
- thinking off
- thinking mode off

# commands.kimi.plan_on_patterns

- enable plan
- turn on plan
- plan on
- plan mode on

# commands.kimi.plan_off_patterns

- disable plan
- turn off plan
- plan off
- plan mode off

# commands.kimi.yolo_on_patterns

- enable yolo
- turn on yolo
- yolo on
- yolo mode on

# commands.kimi.yolo_off_patterns

- disable yolo
- turn off yolo
- yolo off
- yolo mode off

# commands.kimi.auto_on_patterns

- enable auto
- turn on auto
- auto on
- auto mode on

# commands.kimi.auto_off_patterns

- disable auto
- turn off auto
- auto off
- auto mode off

# commands.kimi.force_exit_patterns

- exit kimi code
- exit kimi
- quit kimi
- close kimi

# commands.kimi.ambiguous_exit_patterns

- exit
- quit
- close

# commands.kimi.exit_confirm_patterns

- confirm
- yes
- y
- exit
- quit

# commands.kimi.exit_cancel_patterns

- cancel
- no
- n
- continue
- stay

# commands.kimi.help_text

Kimi commands list:

Session management:
  new session — Create a brand new Kimi session
  switch session — View and switch to a historical session

Mode toggles (effective for current session):
  enable thinking / disable thinking
  enable plan / disable plan
  enable YOLO / disable YOLO (auto-approve ordinary tool calls)
  enable Auto / disable Auto (fully automatic, ignore questions)

Other:
  exit kimi code — Exit direct mode

Modes can be switched at any time during the conversation.

# commands.kimi.status_on

on

# commands.kimi.status_off

off

# commands.kimi.toggle_on

enabled

# commands.kimi.toggle_off

disabled

# commands.kimi.status_thinking_name

thinking mode

# commands.kimi.status_plan_name

plan mode

# commands.kimi.status_yolo_name

YOLO mode

# commands.kimi.status_auto_name

Auto mode

# commands.kimi.status_thinking

thinking: {state}

# commands.kimi.status_plan

plan: {state}

# commands.kimi.status_auto

auto: {state}

# commands.kimi.status_yolo

yolo: {state}

# commands.kimi.status_manual

permission: manual

# commands.kimi.toggled

Toggled: {name}: {state}
Current status: {status}

# commands.kimi.not_in_mode

Not currently in Kimi direct mode.

# commands.kimi.exit_pending_hint

Reply "confirm" to exit, or "cancel" to continue.

# tools.kimi_version.description

Get the version of the local Kimi Code CLI

# tools.kimi_version.result_prefix

Kimi Code CLI version:

# tools.kimi_version.not_available

Kimi Code CLI is not available: {reason}

# tools.execute_task.description

Execute a code modification task in a specified project under workspace by calling Kimi Code CLI. Make sure the project exists before execution; call list_projects if necessary.

# tools.execute_task.params.project

Project name, corresponding to a directory under workspace

# tools.execute_task.params.task

Specific code modification task description

# tools.execute_task.missing_args

Please provide both project name and task description.

# tools.execute_task.project_not_found

Project not found: {project}. Please call list_projects to see available projects.

# tools.git_push.description

Push the most recently operated project to the remote git repository. This is a dangerous operation and requires user confirmation before execution.

# tools.git_push.is_dangerous_hint

push git repository

# tools.git_push.no_project

No project to push. Please execute a code modification task first.

# tools.git_push.project_not_found

Project not found: {project}

# tools.git_push.failed

Push failed: {exc}

# tools.git_push.success

Push succeeded: {output}

# tools.git_status.description

Check the git status of a specified project in workspace. If no project name is given, the most recently operated project is used.

# tools.git_status.params.project

Project name (optional), defaults to the most recently operated project

# tools.git_status.no_project

No recently operated project. Please provide a project name.

# tools.git_status.project_not_found

Project not found: {project}

# tools.git_status.clean

Working tree clean, no changes.

# tools.git_status.failed

Failed to get git status: {exc}

# tools.list_projects.description

List all available projects under the workspace directory

# tools.list_projects.not_found

workspace does not exist: {workspace}

# tools.list_projects.empty

No project directories under workspace

# tools.list_projects.prefix

Available projects under workspace:

# tools.help_info.description

Return help information about Call My Kimi, including capabilities and usage examples

# tools.help_info.text

Hello! I am Call My Kimi, your local coding assistant 🤖

I can help you:
• Modify code in projects under workspace (via Kimi Code)
• Check Kimi Code version
• Check project git status
• List projects under workspace
• Push changes to remote repository (requires your confirmation)

Examples:
• Help me add usage instructions to call_my_kimi's README
• Check kimi version
• List projects
• Push

# tools.enter_kimi_mode.description

Enter Kimi direct mode. Call this when the user expresses wanting to interact directly with Kimi Code CLI (e.g., "direct to kimi", "I want to talk to kimi directly"). If the user has not specified a project name, do not make one up; the system will list projects for the user to choose.

# tools.enter_kimi_mode.params.project

Target project name, corresponding to a directory under workspace (optional)

# tools.enter_kimi_mode.no_project

No project name specified. The system will list available projects for you to choose.

# tools.enter_kimi_mode.project_not_found

Project not found: {project}. Available projects:
{projects}

# tools.enter_kimi_mode.ready

Ready to enter Kimi direct mode, project: {project}.

# tools.context_status.description

Query the current Agent session context usage (token usage, message count)

# tools.context_status.params.project

Project name (for compatibility only, not actually used)

# tools.context_status.result

Context status:
- Usage: about {percent}%
- Tokens: {current_tokens}/{max_tokens}
- Messages: {message_count}

# tools.context_compact.description

Use LLM to compress the current Agent session history into a summary, freeing context space. This is a dangerous operation and requires user confirmation before execution.

# tools.context_compact.is_dangerous_hint

compact context

# tools.context_compact.params.project

Project name (for compatibility only, not actually used)

# tools.context_compact.result

Context compressed. Summary:
{summary}

# tools.context_compact.failed

Compression failed: {exc}. Try sending "clear memory" to reset.

# tools.context_clear.description

Clear the current Agent session conversation memory (system prompt is retained). This is a dangerous operation and requires user confirmation before execution.

# tools.context_clear.is_dangerous_hint

clear memory

# tools.context_clear.params.project

Project name (for compatibility only, not actually used)

# tools.context_clear.result

Memory cleared. Conversation history has been reset.

# tools.file_read.description

Read the text content of a specified file within workspace

# tools.file_read.params.path

File path relative to workspace

# tools.file_read.path_unsafe

Unsafe path: {exc}

# tools.file_read.not_found

File does not exist: {path}

# tools.file_read.is_directory

{path} is a directory, please use list_directory.

# tools.file_read.failed

Read failed: {exc}

# tools.file_write.description

Write content to a specified file within workspace, overwriting existing content. This is a write operation.

# tools.file_write.params.path

File path relative to workspace

# tools.file_write.params.content

Text content to write

# tools.file_write.is_dangerous_hint

write file {path}

# tools.file_write.path_unsafe

Unsafe path: {exc}

# tools.file_write.success

Written: {path}

# tools.file_write.failed

Write failed: {exc}

# tools.file_delete.description

Delete a specified file or empty directory within workspace. This is a dangerous operation.

# tools.file_delete.params.path

File or directory path relative to workspace

# tools.file_delete.is_dangerous_hint

delete {path}

# tools.file_delete.path_unsafe

Unsafe path: {exc}

# tools.file_delete.not_found

Does not exist: {path}

# tools.file_delete.empty_dir_deleted

Deleted empty directory: {path}

# tools.file_delete.file_deleted

Deleted file: {path}

# tools.file_delete.failed

Delete failed: {exc}

# tools.directory_create.description

Create a directory within workspace (recursively creating parent directories)

# tools.directory_create.params.path

Directory path relative to workspace

# tools.directory_create.path_unsafe

Unsafe path: {exc}

# tools.directory_create.success

Directory created: {path}

# tools.directory_create.failed

Create failed: {exc}

# tools.directory_delete.description

Delete a specified directory and all its contents within workspace. This is a dangerous operation.

# tools.directory_delete.params.path

Directory path relative to workspace

# tools.directory_delete.is_dangerous_hint

delete directory {path} and its contents

# tools.directory_delete.path_unsafe

Unsafe path: {exc}

# tools.directory_delete.not_found

Directory does not exist: {path}

# tools.directory_delete.not_directory

{path} is not a directory

# tools.directory_delete.success

Directory deleted: {path}

# tools.directory_delete.failed

Delete failed: {exc}

# tools.list_directory.description

List files and subdirectories under a specified directory within workspace

# tools.list_directory.params.path

Directory path relative to workspace (optional, defaults to workspace root)

# tools.list_directory.path_unsafe

Unsafe path: {exc}

# tools.list_directory.not_found

Directory does not exist: {path}

# tools.list_directory.not_directory

{path} is not a directory

# tools.list_directory.empty

Directory is empty: {path}

# tools.list_directory.prefix

Contents of {path}:

# tools.list_directory.failed

List directory failed: {exc}

# tools.grep_files.description

Search file contents for a keyword within workspace, supporting glob filename filters

# tools.grep_files.params.keyword

Keyword to search for

# tools.grep_files.params.path

Search path relative to workspace (optional, defaults to workspace root)

# tools.grep_files.params.glob

File filter pattern, e.g. *.py, *.md, optional

# tools.grep_files.missing_keyword

Please provide a keyword.

# tools.grep_files.path_unsafe

Unsafe path: {exc}

# tools.grep_files.not_found

Path does not exist: {path}

# tools.grep_files.no_matches

No matches found: {pattern}

# tools.grep_files.result_prefix

Matches for {pattern}:

# tools.grep_files.failed

Search failed: {exc}

# tools.run_command.description

Run restricted system commands within workspace. Only the following are allowed: {allowed}. This is a dangerous operation.

# tools.run_command.params.command

Shell command to execute

# tools.run_command.params.timeout

Command timeout in seconds (optional)

# tools.run_command.missing_command

Please provide a command.

# tools.run_command.path_unsafe

Unsafe path: {exc}

# tools.run_command.blocked

Command blocked by security policy: {reason}

# tools.run_command.timeout

Command timed out ({timeout}s)

# tools.run_command.result

Command: {command}
Exit code: {exit_code}
Stdout:
{stdout}
Stderr:
{stderr}

# tools.run_command.no_output

Command executed, no output.

# tools.run_command.failed

Command execution failed: {exc}
