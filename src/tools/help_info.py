"""帮助信息工具"""

from src.agent.tool import Tool, ToolParameter


class HelpInfoTool(Tool):
    """返回系统帮助信息"""

    @property
    def name(self) -> str:
        return "help_info"

    @property
    def description(self) -> str:
        return "返回 Call My Kimi 的帮助信息，介绍系统能力和使用示例"

    @property
    def parameters(self) -> list[ToolParameter]:
        return []

    async def execute(self, user_id: str, **kwargs) -> str:
        """返回帮助文本"""
        return (
            "你好！我是 Call My Kimi，你的本地代码助手 🤖\n\n"
            "我可以帮你：\n"
            "• 在 workspace 里的项目中修改代码（调用 Kimi Code）\n"
            "• 查看 Kimi Code 版本\n"
            "• 查看项目 git 状态\n"
            "• 列出 workspace 中的项目\n"
            "• 把改动推送到远程仓库（需你确认）\n\n"
            "例如：\n"
            "• 帮我把 call_my_kimi 的 README 补充一下使用说明\n"
            "• 查看kimi版本\n"
            "• 列出项目\n"
            "• 推送"
        )
