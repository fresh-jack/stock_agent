# LLM Provider 使用指南

## 📋 概述

本系统采用**抽象工厂模式**设计 LLM 提供者，支持轻松切换不同的语言模型，包括豆包、OpenAI、Anthropic、Azure OpenAI 等。

---

## 🏗️ 架构设计

### 核心组件

```
app/services/
├── llm_providers.py          # LLM 提供者抽象层
│   ├── LLMProvider (抽象基类)
│   ├── DoubaoLLMProvider     # 豆包实现
│   ├── LangChainLLMProvider  # LangChain 封装
│   └── 工厂函数
└── stock_analysis_agent.service.py  # 智能体服务
```

### 设计模式

1. **策略模式**：不同 LLM 提供者实现统一接口
2. **工厂模式**：根据配置创建对应的提供者实例
3. **适配器模式**：LangChain 适配不同厂商的 API

---

## 🔧 支持的 LLM 提供者

### 1. 豆包大模型（原生 SDK）
- **型号**: `doubao-1-5-pro-32k-250115`
- **特点**: 中文优化，适合 A 股分析
- **依赖**: `volcengine>=1.0.0`

### 2. OpenAI GPT（通过 LangChain）
- **型号**: `gpt-4`, `gpt-3.5-turbo` 等
- **特点**: 全球通用，英文报告优秀
- **依赖**: `langchain-openai>=0.3.0`

### 3. Anthropic Claude（通过 LangChain）
- **型号**: `claude-3-opus-20240229`, `claude-3-sonnet-20240229`
- **特点**: 长上下文，逻辑推理强
- **依赖**: `langchain-anthropic>=0.3.0`

### 4. Azure OpenAI（通过 LangChain）
- **型号**: 部署在 Azure 的 GPT 模型
- **特点**: 企业级，合规性好
- **依赖**: `langchain-openai>=0.3.0`

---

## 🚀 使用方法

### 方式 1: 在代码中配置

#### 使用豆包
```python
from app.services.stock_analysis_agent.service import get_stock_analysis_agent_service

llm_config = {
    "provider_type": "doubao",
    "api_key": "your_doubao_api_key"
}

agent_service = get_stock_analysis_agent_service(llm_config)
report = agent_service.analyze("688195", days=60)
```

#### 使用 OpenAI GPT-4
```python
from app.services.stock_analysis_agent.service import get_stock_analysis_agent_service

llm_config = {
    "provider_type": "openai",
    "api_key": "your_openai_api_key",
    "model_name": "gpt-4"  # 可选
}

agent_service = get_stock_analysis_agent_service(llm_config)
report = agent_service.analyze("AAPL", days=60)
```

#### 使用 Claude
```python
llm_config = {
    "provider_type": "anthropic",
    "api_key": "your_anthropic_api_key",
    "model_name": "claude-3-sonnet-20240229"
}

agent_service = get_stock_analysis_agent_service(llm_config)
report = agent_service.analyze("NVDA", days=60)
```

#### 使用 Azure OpenAI
```python
llm_config = {
    "provider_type": "azure_openai",
    "api_key": "your_azure_api_key",
    "azure_endpoint": "https://your-resource.openai.azure.com",
    "deployment_name": "gpt-4-deployment"
}

agent_service = get_stock_analysis_agent_service(llm_config)
report = agent_service.analyze("MSFT", days=60)
```

### 方式 2: 环境变量配置

修改 `.env` 文件：

```bash
# 豆包配置
DOUBAO_API_KEY=your_doubao_api_key

# OpenAI 配置
OPENAI_API_KEY=your_openai_api_key

# Anthropic 配置
ANTHROPIC_API_KEY=your_anthropic_api_key

# Azure OpenAI 配置
AZURE_OPENAI_API_KEY=your_azure_api_key
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com
AZURE_OPENAI_DEPLOYMENT=gpt-4-deployment
```

然后在代码中使用：

```python
from app.config import settings

llm_config = {
    "provider_type": "doubao",
    "api_key": settings.DOUBAO_API_KEY  # 从环境变量读取
}
```

### 方式 3: API 调用时指定

修改 `main.py` 中的配置：

```python
@app.get("/agent/analyze/{stock_code}")
def agent_analyze(stock_code: str, days: int = 60):
    # 动态选择 LLM 提供者
    provider = request.query_params.get("provider", "doubao")
    
    llm_config = {
        "provider_type": provider,
        "api_key": settings.DOUBAO_API_KEY if provider == "doubao" else settings.OPENAI_API_KEY
    }
    
    agent_service = get_stock_analysis_agent_service(llm_config)
    report = agent_service.analyze(stock_code, days)
    return report
```

调用：
```bash
# 使用豆包
GET /agent/analyze/688195?provider=doubao

# 使用 OpenAI
GET /agent/analyze/AAPL?provider=openai
```

---

## 🔍 直接调用 LLM Provider

你也可以直接使用 LLM Provider，不通过智能体：

### 示例 1: 使用豆包
```python
from app.services.llm_providers import create_llm_provider

# 创建提供者
provider = create_llm_provider(
    "doubao",
    api_key="your_api_key"
)

# 调用
messages = [
    {"role": "user", "content": "你好，请介绍一下自己"}
]

result = provider.chat(messages)
print(result["content"])
```

### 示例 2: 使用 LangChain + OpenAI
```python
from langchain_openai import ChatOpenAI
from app.services.llm_providers import LangChainLLMProvider

# 创建 LangChain LLM
llm = ChatOpenAI(
    api_key="your_api_key",
    model="gpt-4",
    temperature=0.7
)

# 包装为 Provider
provider = LangChainLLMProvider(llm)

# 调用
messages = [
    {"role": "system", "content": "你是一位股票分析师"},
    {"role": "user", "content": "分析一下贵州茅台的技术走势"}
]

result = provider.chat(messages)
print(f"模型：{provider.get_model_name()}")
print(f"内容：{result['content']}")
```

---

## 🎯 自定义 LLM Provider

### 添加新的 LLM 提供者

#### 步骤 1: 继承抽象基类

```python
# my_custom_llm.py
from app.services.llm_providers import LLMProvider
from typing import Dict, Any

class MyCustomLLMProvider(LLMProvider):
    def __init__(self, api_key: str, model_name: str = "custom-model"):
        self.api_key = api_key
        self.model_name = model_name
    
    def chat(self, messages: list, **kwargs) -> Dict[str, Any]:
        # 实现你的调用逻辑
        try:
            # 调用你的 API
            response = call_your_api(messages, kwargs)
            
            return {
                "success": True,
                "content": response.content,
                "usage": {
                    "total_tokens": response.tokens
                },
                "model": self.model_name
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def get_model_name(self) -> str:
        return self.model_name
```

#### 步骤 2: 添加工厂函数

```python
# my_custom_llm.py
def create_my_custom_provider(api_key: str, model_name: str = None):
    model = model_name or "custom-model"
    return MyCustomLLMProvider(api_key=api_key, model_name=model)
```

#### 步骤 3: 注册到工厂

```python
# 在 llm_providers.py 的 create_llm_provider 中
providers = {
    "doubao": create_doubao_provider,
    "openai": create_openai_provider,
    "anthropic": create_anthropic_provider,
    "azure_openai": create_azure_openai_provider,
    "my_custom": create_my_custom_provider  # 添加你的提供者
}
```

#### 步骤 4: 使用

```python
provider = create_llm_provider(
    "my_custom",
    api_key="your_api_key"
)

result = provider.chat(messages)
```

---

## 📊 LangChain vs 原生 SDK

### 原生 SDK（如豆包）
**优点**：
- ✅ 性能最优
- ✅ 功能最全
- ✅ 依赖少

**缺点**：
- ❌ 每个厂商 API 不同
- ❌ 切换成本高

### LangChain 封装
**优点**：
- ✅ 统一接口
- ✅ 易于切换
- ✅ 丰富的生态

**缺点**：
- ❌ 多一层封装
- ❌ 依赖较多

### 本系统的选择
- **豆包**: 使用原生 SDK（性能优先）
- **其他**: 使用 LangChain（便利性优先）

---

## ⚙️ 配置最佳实践

### 开发环境
```python
llm_config = {
    "provider_type": "doubao",  # 便宜，快速迭代
    "api_key": os.getenv("DOUBAO_API_KEY")
}
```

### 生产环境
```python
# 根据用户区域自动选择
if user_region == "CN":
    llm_config = {"provider_type": "doubao", ...}
elif user_region == "US":
    llm_config = {"provider_type": "openai", ...}
else:
    llm_config = {"provider_type": "anthropic", ...}
```

### 降级策略
```python
try:
    provider = create_llm_provider("doubao", ...)
    result = provider.chat(messages)
except:
    # 降级到备用 provider
    provider = create_llm_provider("openai", ...)
    result = provider.chat(messages)
```

---

## 🔍 调试技巧

### 查看使用的模型
```python
print(f"当前模型：{provider.get_model_name()}")
```

### 查看 Token 消耗
```python
result = provider.chat(messages)
print(f"总 Token: {result['usage']['total_tokens']}")
print(f"输入 Token: {result['usage']['prompt_tokens']}")
print(f"输出 Token: {result['usage']['completion_tokens']}")
```

### 错误处理
```python
result = provider.chat(messages)
if not result["success"]:
    print(f"调用失败：{result['error']}")
```

---

## 📈 性能对比

| Provider | 响应时间 | Token 价格 | 中文能力 | 适用场景 |
|----------|---------|-----------|---------|---------|
| 豆包 | ~1s | ¥ | ⭐⭐⭐⭐⭐ | A 股分析 |
| GPT-4 | ~2s | $$$ | ⭐⭐⭐⭐ | 全球市场 |
| Claude-3 | ~1.5s | $$ | ⭐⭐⭐⭐ | 长文本分析 |
| Azure GPT | ~1.5s | $$ | ⭐⭐⭐⭐ | 企业应用 |

---

## 🎯 总结

### 何时使用哪个 Provider？

1. **A 股分析 + 中文报告** → 豆包
2. **美股/港股分析** → OpenAI GPT-4
3. **需要长上下文** → Claude-3
4. **企业合规要求** → Azure OpenAI

### 快速切换

只需修改一行配置：
```python
llm_config = {"provider_type": "doubao"}  # 改为 "openai" 即可切换
```

所有底层调用细节自动处理！✨
