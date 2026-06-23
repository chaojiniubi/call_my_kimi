二、核心启动命令（CLI 层面）
进入项目目录后，直接输入 kimi 即可启动交互式 TUI。
表格
命令	作用
kimi	在当前目录启动交互会话
kimi --continue / -C	继续该目录下最近的会话
kimi --session [id] / -S [id]	按 ID 恢复会话；不带 ID 弹出选择器
kimi --prompt "..." / -p "..."	非交互执行单条指令，不打开 TUI，结果直接输出到终端
kimi --model <model> / -m <model>	指定模型别名启动（如 kimi-k2.5）
kimi --plan	以 Plan 模式启动（先探索规划，再动手改代码）
kimi --yolo / -y	自动批准普通工具调用，跳过确认（适合可信项目）
kimi --auto	自动权限模式，Agent 不再向你提问，审批自动处理
kimi --skills-dir <dir>	从指定目录加载 Skills，替换自动发现的目录
非交互示例（适合脚本/CI）：
bash
kimi -p "Summarize the current repository status"
kimi -m kimi-code/kimi-for-coding -p "Explain the latest diff"
kimi -p "List changed files" --output-format stream-json
三、常用斜杠命令（在 TUI 内输入 / 使用）
1. 会话与上下文管理
表格
命令	作用
/new / /clear	开启新会话，清空当前上下文
/sessions / /resume	浏览历史会话并切换恢复
/fork	从当前对话派生新会话（保留历史，独立继续）
/compact	手动压缩对话上下文，释放 token
/title [...] / /rename	查看或设置会话标题
/undo [n]	撤销最近 n 条提示
/reload	重载 config.toml 与 tui.toml 配置
2. 账号、模型与设置
表格
命令	作用
/login	登录（OAuth 或 API Key）
/logout	清除当前凭证
/model	切换当前会话使用的模型
/provider	管理供应商（查看/新增/删除）
/settings / /config	打开 TUI 设置面板
/experiments	打开实验功能面板
3. 模式与执行控制（重点）
表格
命令	作用
/yolo [on|off] / /yes	开关 YOLO 模式（自动批准普通工具）
/auto [on|off]	开关 Auto 模式（完全自动，不提问）
/plan [on|off]	开关 Plan 模式（大范围改动前先规划）
/plan clear	清除当前计划
/swarm on|off	开关 Swarm 模式（多 Agent 协作）
/goal [...]	启动自主目标模式，AI 跨多轮持续推进同一目标
/goal next <目标>	排队后续任务，当前 Goal 完成后自动衔接
4. 信息查询
表格
命令	作用
/help / /h	查看命令与快捷键列表
/usage	显示 token 用量、上下文消耗与配额
/status	显示版本、模型、工作目录、权限模式等
/version	显示 CLI 版本
/mcp	列出 MCP 服务器与连接状态
5. 项目与导出
表格
命令	作用
/init	扫描代码库并生成 AGENTS.md（向 AI 提供项目背景）
/export-md [...] / /export	导出当前会话为 Markdown
/export-debug-zip	导出调试 ZIP（含完整日志，适合提 bug）
/btw [question]	旁路对话：不打断主任务，开侧通道临时提问
四、常用子命令（在 shell 中直接使用）
表格
子命令	用途
kimi login	非交互式 OAuth 登录（适合终端直接授权）
kimi acp	启动 ACP 模式，供 IDE（Zed、JetBrains 等）直接驱动
kimi server run	启动本地 REST/WebSocket/Web 服务（后台守护进程）
kimi server run --foreground	前台运行服务
kimi server status	查看服务运行状态
kimi web	打开浏览器 UI（等价于 kimi server run --open）
kimi doctor	校验 config.toml 与 tui.toml 配置
kimi export [sessionId]	打包会话为 ZIP
kimi vis [sessionId]	在浏览器中启动会话可视化工具
kimi upgrade	检查并执行版本更新
kimi provider add <url>	批量导入供应商 registry
kimi provider list	列出已配置的供应商
kimi migrate	从旧版 kimi-cli 迁移数据
五、常用快捷键（TUI 内）
表格
快捷键	动作
Esc	中断流式输出 / 关闭弹窗
Ctrl-C	中断输出；空闲时连按两次退出
Shift-Tab	切换 Plan 模式
Ctrl-S	引导：输出中途插入消息，无需等结束
Ctrl-O	折叠 / 展开工具输出
Ctrl-G	在外部编辑器中编辑当前输入
Ctrl-V / Alt-V	粘贴图片或视频（Unix/macOS / Windows）
Enter	发送输入
Shift-Enter / Ctrl-J	插入换行
↑ / ↓	浏览输入历史
六、三种核心权限模式
表格
模式	说明	适用场景
默认	读操作自动执行；写文件、执行命令等需你确认	日常开发，安全优先
YOLO (--yolo / /yolo on)	自动批准普通工具调用（Read/Grep/Bash 等），但仍会提示高风险操作	可信项目，减少打断
Auto (--auto / /auto on)	所有审批自动处理，Agent 不再向你提问	批处理、CI、完全放手
Plan (--plan / /plan on)	先只读探索，产出修改计划，等你确认后再执行	大范围重构、不确定的改动
注意：YOLO 和 Auto 只在你信任的工作区使用。
七、推荐的最小工作流
1. 新项目上手
bash
cd your-project
kimi
# 在 TUI 内：
/init          # 生成 AGENTS.md，让 AI 熟悉项目
/plan on       # 大范围改动前先规划
2. 日常继续工作
bash
kimi --continue        # 继续当前目录最近的会话
# 或
kimi --session         # 从列表中选择
3. 快速单条指令（不进入 TUI）
bash
kimi -p "Fix all ESLint errors in src/" --yolo
4. 长任务与后台
输入任务后，Kimi 可将其放入后台执行
用 /tasks 查看后台任务列表
用 /taskstop <id> 停止
5. 上下文过长时
bash
/compact           # 压缩历史，保留关键信息
# 可选带提示：/compact "保留关于数据库迁移的讨论"
八、数据存放位置
默认所有本地数据（配置、会话记录、日志、缓存）保存在：
Linux/macOS: ~/.kimi-code/
Windows: 对应用户目录下
可通过环境变量 KIMI_CODE_HOME 迁移到别处。
