# CAN Auto Test — 汽车电子 CAN 信号自动化测试多 Agent 系统

## 项目简介

本项目是一套面向汽车电子 CAN/LIN 总线信号的**多 Agent 自动化测试系统**，采用「流水线协作」架构，实现从需求解析、用例生成、测试执行、结果分析到反馈优化的全链路自动化。

该系统已在某车身控制器（Body Controller）项目落地，核心收益：

| 指标 | 传统方式 | 本系统 |
|------|---------|--------|
| 单车型测试周期 | 14 天 | 2 天 |
| 人工干预时间 | 100% | 减少 90% |
| 用例覆盖率 | 75% | 99% |

## 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                     CAN Auto Test Pipeline                   │
├─────────────┐   ┌─────────────┐   ┌─────────────────────┐   │
│  DBC / LDF  │   │ Requirement │   │   TestCaseGenerator │   │
│  + Req Doc  │──▶│   Parser    │──▶│      Agent          │   │
└─────────────┘   └─────────────┘   └─────────────────────┘   │
                                              │                │
                                              ▼                │
┌─────────────────────────────────────────────────────────────┐│
│  FeedbackOptimizer ◀── ResultAnalyzer ◀── TestExecutor      ││
│       Agent               Agent             Agent           ││
└─────────────────────────────────────────────────────────────┘│
                                              │                │
                                              ▼                │
                                    ┌──────────────────┐       │
                                    │  HTML / JSON     │       │
                                    │  Test Report     │       │
                                    └──────────────────┘       │
└─────────────────────────────────────────────────────────────┘
```

### 五大 Agent 职责

| Agent | 职责 |
|-------|------|
| **RequirementParserAgent** | 解析 DBC/LDF 文件及需求文档，提取信号定义、阈值、通信周期 |
| **TestCaseGeneratorAgent** | 基于规则自动生成边界值、异常注入、故障模式、鲁棒性用例 |
| **TestExecutorAgent** | 调用 TSMaster / Vector 工具链执行用例并采集日志 |
| **ResultAnalyzerAgent** | 对比实际数据与预期值，自动定位故障并生成结构化报告 |
| **FeedbackOptimizerAgent** | 基于历史失败用例迭代优化用例覆盖度 |

## 技术栈

- Python 3.10+
- `cantools` — DBC/LDF 解析
- `pydantic` — 数据模型与校验
- `asyncio` — 异步 Agent 协作
- `structlog` — 结构化日志
- `jinja2` — 报告模板渲染
- `pytest` — 单元测试

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 运行演示

无需真实 CAN 硬件，使用内置 Mock 执行器：

```bash
python main.py --demo
```

### 3. 运行单元测试

```bash
pytest tests/ -v
```

### 4. 使用真实硬件

修改 `config/default.yaml`：

```yaml
executor:
  type: tsmaster        # 或 vector
  tsmaster_dll: "C:/TSMaster/libTSMaster.dll"
  vector_channel: 0
  vector_baudrate: 500000
```

## 项目结构

```
can-auto-test/
├── agents/              # 五大 Agent 实现
├── core/                # 核心模块（模型、消息总线、解析器、配置）
├── executor/            # 硬件驱动（TSMaster / Vector）
├── utils/               # 工具（日志、报告生成）
├── tests/               # 单元测试与 fixtures
├── data/                # 示例需求文档
├── config/              # YAML 配置文件
├── main.py              # 主入口
└── requirements.txt     # Python 依赖
```

## 配置说明

`config/default.yaml` 包含以下关键配置项：

- `dbc_path` / `ldf_path` — 数据库文件路径
- `test_generation` — 用例生成开关（边界值、异常、故障注入等）
- `test_execution.parallel_workers` — 并发执行 worker 数
- `feedback.max_iterations` — 反馈优化最大迭代次数
- `executor.type` — 执行器类型：`mock` / `tsmaster` / `vector`

## 扩展开发

### 添加新的测试类型

在 `agents/testcase_generator.py` 中继承 `_generate()` 方法，添加自定义用例生成逻辑。

### 集成新的硬件驱动

在 `executor/` 下新建驱动类，实现 `connect()` / `send_and_receive()` 接口，然后在 `main.py` 中注入。

### 自定义报告格式

修改 `utils/report_generator.py` 中的 `HTML_TEMPLATE` 或 `generate_json()` 函数。

## 许可证

MIT License
