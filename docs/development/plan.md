# Call My Kimi 开发计划

> 注：本计划为项目初版实现计划，已完成并合并到 `master`。后续迭代请在此目录外维护新的设计文档。

## 目标

构建本地飞书机器人 Agent，接收私聊命令，调用 Kimi Code CLI 修改 `workspace/` 下项目代码，并将结果回传飞书。

## 技术栈

- Python 3.12+
- LiteLLM
- lark-oapi
- Pydantic
- Loguru
- Pytest

## 全局约束

- 平台：飞书企业自建应用机器人，私聊
- AI 工具：Kimi Code CLI（`kimi`）
- 项目位置：本地 `workspace/` 目录
- 反馈方式：执行完成后一次性总结
- 执行策略：简单任务直接执行，复杂任务先发计划
- 推送确认：回复「推送」或「push」
- 权限：飞书 `open_id` 白名单

## 任务列表

1. 项目脚手架
2. 抽象基类 `PlatformAdapter` / `CodeAssistantAdapter`
3. `LLMClient` LiteLLM 封装
4. `CommandParser` 命令解析
5. `TaskPlanner` 任务规划
6. `KimiCodeAdapter` Kimi Code CLI 调用
7. `Executor` 执行编排
8. `GitOperator` Git 操作
9. `MessageFormatter` 消息格式化
10. `StateManager` 状态管理
11. `FeishuAdapter` 飞书适配器
12. `main.py` 服务入口
13. 测试覆盖
14. 集成测试
15. 代码审查与修复
16. 冒烟测试与合并

## 历史参考

- 详细实现步骤与代码见 `docs/superpowers/plans/2026-06-21-call-my-kimi.md`
- 原始设计文档见 `docs/superpowers/specs/2026-06-21-call-my-kimi-design.md`
