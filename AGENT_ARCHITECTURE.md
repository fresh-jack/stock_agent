# Stock Agent - LangGraph 智能体架构说明

## 📋 概述

本系统基于 **LangGraph** 构建了一个完整的股票分析智能体流程，集成了豆包大模型进行数据分析和报告生成。

---

## 🏗️ 架构设计

### 核心组件

```
app/
├── agent/
│   ├── state.py              # 智能体状态定义
│   ├── nodes.py              # 节点处理逻辑
│   ├── graph.py              # LangGraph 工作流
│   └── extended_nodes.py     # 可扩展节点示例
├── services/
│   ├── stock_service.py                    # 基础股票服务
│   └── stock_analysis_agent.service.py     # 智能体服务封装
├── tools/
│   ├── ta_analysis_tool.py          # 技术分析工具
│   └── candlestick_pattern_tool.py  # K 线形态识别
└── main.py                       # API 接口
```

---

## 🔄 智能体工作流程

### 5 个核心阶段

```mermaid
graph TB
    A[数据收集] --> B[技术分析]
    B --> C[形态识别]
    C --> D[LLM 解读]
    D --> E[报告生成]
```

### 详细说明

#### 1. **数据收集节点 (DataCollectionNode)**
- 从 akshare 获取股票历史 K 线数据
- 支持自定义天数（默认 60 天）
- 数据验证和错误处理

#### 2. **技术分析节点 (TechnicalAnalysisNode)**
计算以下技术指标：
- **均线系统**: MA5, MA10, MA20
- **成交量均线**: VOL5
- **震荡指标**: 
  - MACD（快线、慢线、柱状图）
  - RSI(6) 相对强弱指标
- **趋势判断**: 看涨/看跌/中性 + 强度评估

#### 3. **形态识别节点 (PatternRecognitionNode)**
识别 7 种常见 K 线形态：
- **单 K 线**: 十字星、锤子线、射击之星
- **双 K 线**: 阳包阴、阴包阳
- **三 K 线**: 早晨之星、黄昏之星

#### 4. **LLM 解读节点 (LLMInterpretationNode)**
使用豆包大模型 (`doubao-1-5-pro-32k-250115`) 进行专业分析：
- 综合所有技术指标
- 生成投资分析报告
- 提供操作建议
- 识别风险因素

**配置方式**：
在 `.env` 文件中设置：
```bash
DOUBAO_API_KEY=your_api_key_here
```

#### 5. **报告生成节点 (ReportGenerationNode)**
生成结构化 JSON 报告，包含：
- 分析摘要
- 完整技术指标
- K 线形态结果
- LLM 解读内容
- 置信度评估
- 元数据（日志、错误信息）

---

## 🚀 使用方法

### API 调用

#### 1. 基础技术分析
```bash
GET http://127.0.0.1:8000/ta-analysis/{stock_code}?days=60
```

**返回示例**：
```json
{
  "stock_code": "688195",
  "current_price": 287.37,
  "lines": {
    "ma5": 280.44,
    "ma10": 264.02,
    "ma20": 243.1
  },
  "oscillators": {
    "macd": 5.23,
    "signal": 4.12,
    "histogram": 2.22,
    "rsi": 60.87
  },
  "candlestick_pattern": {
    "pattern_name": "阳包阴 (Bullish Engulfing)",
    "signal": "bullish",
    "reliability": "high"
  },
  "trend": {
    "signal": "bullish",
    "strength": "strong"
  }
}
```

#### 2. 智能体完整分析
```bash
GET http://127.0.0.1:8000/agent/analyze/{stock_code}?days=60
```

**返回示例**：
```json
{
  "stock_code": "688195",
  "analysis_time": "2026-04-01 16:35:12",
  "summary": "当前呈强烈看涨趋势。均线多头排列，MACD 金叉，RSI 处于健康区间...",
  "technical_indicators": {...},
  "candlestick_patterns": [...],
  "investment_advice": "1. 短期走势强劲，可持股待涨\n2. 关键支撑位 280 元，压力位 295 元\n3. 建议逢低买入，止损位 275 元...",
  "confidence_level": 0.8,
  "risk_factors": [],
  "metadata": {
    "data_points": 60,
    "messages": [
      "成功收集 60 条 K 线数据",
      "技术指标计算完成",
      "检测到 1 个 K 线形态",
      "LLM 分析完成",
      "分析报告生成完成"
    ],
    "errors": []
  }
}
```

---

## 🔧 扩展开发指南

### 添加新节点

#### 步骤 1: 创建节点类

在 `extended_nodes.py` 中添加：

```python
from app.agent.state import AgentState

class MyCustomNode:
    def process(self, state: AgentState) -> AgentState:
        try:
            # 你的处理逻辑
            stock_code = state["stock_code"]
            
            # 更新状态
            state["custom_field"] = result
            state["messages"].append("自定义节点处理完成")
            
        except Exception as e:
            state["errors"].append(str(e))
        
        return state
```

#### 步骤 2: 注册到工作流

修改 `graph.py`：

```python
from app.agent.extended_nodes import MyCustomNode

def create_stock_analysis_graph():
    workflow = StateGraph(AgentState)
    
    # ... 现有节点
    
    # 添加新节点
    custom_node = MyCustomNode()
    workflow.add_node("my_custom_node", custom_node.process)
    
    # 添加边
    workflow.add_edge("pattern_recognition", "my_custom_node")
    workflow.add_edge("my_custom_node", "llm_interpretation")
    
    return workflow.compile()
```

#### 步骤 3: 在 LLM 中使用新数据

修改 `nodes.py` 中的 `LLMInterpretationNode._build_prompt()`：

```python
def _build_prompt(self, state: AgentState) -> str:
    custom_data = state.get("custom_field", {})
    
    prompt = f"""
    ... 现有内容 ...
    
    ## 自定义分析
    {json.dumps(custom_data, ensure_ascii=False)}
    """
    
    return prompt
```

---

## 📊 已实现的扩展节点示例

### 1. 市场环境分析节点 (MarketContextNode)
- 获取大盘指数
- 分析板块走势
- 评估市场情绪

### 2. 风险评估节点 (RiskAssessmentNode)
- 波动率分析
- 回撤风险评估
- 技术面风险预警

### 3. 舆情分析节点 (SentimentAnalysisNode)
- 新闻舆情分析
- 社交媒体情绪
- 资金流向分析

**使用方法**：参考 `extended_nodes.py` 中的注释说明

---

## ⚙️ 配置说明

### 环境变量 (.env)

```bash
# 数据库配置
REDIS_HOST=localhost
REDIS_PORT=6379

MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_password
MYSQL_DB=stock_agent

# 豆包大模型配置
DOUBAO_API_KEY=your_doubao_api_key

# 应用配置
APP_ENV=dev
```

### 依赖安装

```bash
pip install -r requirements.txt
```

**新增依赖**：
- `langgraph>=0.2.0` - 智能体工作流编排
- `langchain-core>=0.3.0` - LLM 应用框架
- `volcengine>=1.0.0` - 豆包大模型 SDK

---

## 🎯 实战案例

### 案例 1: 简单技术分析

```python
from app.services.stock_service import stock_service

result = stock_service.analyze_technical_indicators("688195")
print(f"MA5: {result.lines.ma5}")
print(f"RSI: {result.oscillators.rsi}")
print(f"趋势：{result.trend.signal}")
```

### 案例 2: 智能体完整分析

```python
from app.services.stock_analysis_agent.service import stock_analysis_agent_service

report = stock_analysis_agent_service.analyze("688195", days=60)
print(f"分析摘要：{report['summary']}")
print(f"投资建议：{report['investment_advice']}")
print(f"置信度：{report['confidence_level']}")
```

### 案例 3: 自定义工作流

```python
from app.agent.graph import create_stock_analysis_graph

# 创建工作流
workflow = create_stock_analysis_graph()

# 初始化状态
initial_state = {
    "stock_code": "688195",
    "days": 60,
    # ... 其他字段
}

# 执行
final_state = workflow.invoke(initial_state)
```

---

## 📝 最佳实践

### 1. 错误处理
所有节点都实现了统一的错误处理模式：
```python
try:
    # 处理逻辑
except Exception as e:
    state["errors"].append(str(e))
return state
```

### 2. 日志记录
每个关键步骤都有日志：
```python
log_info("agent_node_name", stock_code=stock_code)
log_error("agent_node_failed", error=str(e))
```

### 3. 状态管理
通过 `AgentState` TypedDict 保证类型安全：
```python
def process(self, state: AgentState) -> AgentState:
    # 类型检查通过
```

### 4. 可扩展性
- 节点之间松耦合
- 易于添加新功能
- 支持条件分支和循环

---

## 🔍 调试技巧

### 查看处理日志
```python
report = agent_service.analyze("688195")
print(report["metadata"]["messages"])
```

### 检查错误信息
```python
if report["metadata"]["errors"]:
    print("错误:", report["metadata"]["errors"])
```

### 追踪执行阶段
```python
print(f"当前阶段：{final_state['current_stage']}")
```

---

## 📈 未来规划

- [ ] 添加基本面分析节点
- [ ] 集成更多 LLM 提供商（OpenAI、Claude）
- [ ] 实现多股对比分析
- [ ] 添加实时行情监控
- [ ] 支持自定义分析策略
- [ ] 图形化工作流编辑器

---

## 🤝 贡献指南

欢迎提交 Issue 和 Pull Request！

---

## 📄 许可证

MIT License
