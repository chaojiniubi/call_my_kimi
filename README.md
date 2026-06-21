# Call My Kimi

基于 Python 3.12+ 的本地 Agent 服务，集成 Lark（飞书）机器人与 LLM 能力。

## 快速开始

```bash
# 安装依赖
pip install -r requirements.txt

# 复制示例配置并编辑
cp config.yaml.example config.yaml
# 编辑 config.yaml 填入你的 API 密钥

# 运行服务
python -m src.main
```

## 项目结构

```
├── src/
│   ├── adapters/      # 外部服务适配器（Lark 等）
│   ├── core/          # 核心业务逻辑
│   ├── llm/           # LLM 调用与编排
│   ├── models/        # 数据模型
│   └── utils/         # 工具函数
├── tests/             # 测试用例
├── pyproject.toml     # 项目配置
├── requirements.txt   # 依赖列表
└── config.yaml.example # 配置示例
```

## 开发

```bash
# 安装开发依赖
pip install -e ".[dev]"

# 运行测试
pytest
```

## 许可证

MIT
