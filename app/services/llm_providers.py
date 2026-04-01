from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from app.logger.logger import log_info, log_error


class LLMProvider(ABC):
    """LLM 提供者抽象基类"""
    
    @abstractmethod
    def chat(self, messages: list, **kwargs) -> Dict[str, Any]:
        """
        对话接口
        
        Args:
            messages: 消息列表，格式 [{"role": "user", "content": "内容"}]
            **kwargs: 其他参数（temperature, max_tokens 等）
            
        Returns:
            包含 content、usage 等信息的字典
        """
        pass
    
    @abstractmethod
    def get_model_name(self) -> str:
        """获取模型名称"""
        pass


class DoubaoLLMProvider(LLMProvider):
    """豆包大模型提供者"""
    
    def __init__(self, api_key: str, model_name: str = "doubao-1-5-pro-32k-250115"):
        self.api_key = api_key
        self.model_name = model_name
        self._client = None
    
    def _get_client(self):
        """懒加载客户端"""
        if self._client is None:
            from volcengine.maas.v2 import MaasService
            
            self._client = MaasService(
                host="maas-api.volcengine.com",
                region="cn-beijing"
            )
        return self._client
    
    def chat(self, messages: list, **kwargs) -> Dict[str, Any]:
        """调用豆包大模型"""
        try:
            service = self._get_client()
            
            # 构建请求
            req = {
                "model": self.model_name,
                "messages": messages,
                "parameters": {
                    "max_new_tokens": kwargs.get("max_tokens", 1000),
                    "temperature": kwargs.get("temperature", 0.7),
                    "top_p": kwargs.get("top_p", 0.9)
                }
            }
            
            # 调用 API
            resp = service.chat_completion(req)
            
            # 解析响应
            if resp and resp.choices and len(resp.choices) > 0:
                content = resp.choices[0].message.content
                
                return {
                    "success": True,
                    "content": content,
                    "usage": {
                        "prompt_tokens": resp.usage.prompt_tokens if resp.usage else 0,
                        "completion_tokens": resp.usage.completion_tokens if resp.usage else 0,
                        "total_tokens": resp.usage.total_tokens if resp.usage else 0
                    },
                    "model": self.model_name
                }
            else:
                return {
                    "success": False,
                    "error": "API 返回空响应"
                }
                
        except Exception as e:
            log_error("doubao_llm_call_failed", error=str(e))
            return {
                "success": False,
                "error": str(e)
            }
    
    def get_model_name(self) -> str:
        return self.model_name


class LangChainLLMProvider(LLMProvider):
    """LangChain 封装的 LLM 提供者"""
    
    def __init__(self, llm):
        """
        初始化 LangChain LLM 提供者
        
        Args:
            llm: LangChain LLM 实例（如 ChatOpenAI, ChatAnthropic 等）
        """
        self.llm = llm
        self.model_name = getattr(llm, 'model_name', getattr(llm, 'model', 'unknown'))
    
    def chat(self, messages: list, **kwargs) -> Dict[str, Any]:
        """使用 LangChain 调用 LLM"""
        try:
            from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
            
            # 转换消息格式
            langchain_messages = []
            for msg in messages:
                role = msg["role"]
                content = msg["content"]
                
                if role == "system":
                    langchain_messages.append(SystemMessage(content=content))
                elif role == "assistant":
                    langchain_messages.append(AIMessage(content=content))
                else:  # user
                    langchain_messages.append(HumanMessage(content=content))
            
            # 调用 LangChain
            response = self.llm.invoke(langchain_messages)
            
            return {
                "success": True,
                "content": response.content,
                "usage": {
                    "prompt_tokens": getattr(response, 'usage_metadata', {}).get('input_tokens', 0),
                    "completion_tokens": getattr(response, 'usage_metadata', {}).get('output_tokens', 0),
                    "total_tokens": getattr(response, 'usage_metadata', {}).get('total_tokens', 0)
                },
                "model": self.model_name
            }
            
        except Exception as e:
            log_error("langchain_llm_call_failed", error=str(e))
            return {
                "success": False,
                "error": str(e)
            }
    
    def get_model_name(self) -> str:
        return self.model_name


def create_doubao_provider(api_key: str, model_name: str = None) -> DoubaoLLMProvider:
    """创建豆包 LLM 提供者"""
    model = model_name or "doubao-1-5-pro-32k-250115"
    return DoubaoLLMProvider(api_key=api_key, model_name=model)


def create_openai_provider(api_key: str, model_name: str = "gpt-4", base_url: str = None) -> LangChainLLMProvider:
    """创建 OpenAI LLM 提供者（通过 LangChain）"""
    from langchain_openai import ChatOpenAI
    
    llm = ChatOpenAI(
        api_key=api_key,
        base_url=base_url,
        model=model_name,
        temperature=0.7
    )
    
    return LangChainLLMProvider(llm)


def create_anthropic_provider(api_key: str, model_name: str = "claude-3-sonnet-20240229") -> LangChainLLMProvider:
    """创建 Anthropic LLM 提供者（通过 LangChain）"""
    from langchain_anthropic import ChatAnthropic
    
    llm = ChatAnthropic(
        api_key=api_key,
        model=model_name,
        temperature=0.7
    )
    
    return LangChainLLMProvider(llm)


def create_azure_openai_provider(
    api_key: str,
    azure_endpoint: str,
    deployment_name: str,
    api_version: str = "2024-02-15-preview"
) -> LangChainLLMProvider:
    """创建 Azure OpenAI LLM 提供者（通过 LangChain）"""
    from langchain_openai import AzureChatOpenAI
    
    llm = AzureChatOpenAI(
        api_key=api_key,
        azure_endpoint=azure_endpoint,
        deployment_name=deployment_name,
        api_version=api_version,
        temperature=0.7
    )
    
    return LangChainLLMProvider(llm)


# 工厂方法：根据配置创建对应的 LLM 提供者
def create_llm_provider(provider_type: str, **kwargs) -> LLMProvider:
    """
    工厂方法：创建 LLM 提供者
    
    Args:
        provider_type: 提供者类型 ("doubao", "openai", "anthropic", "azure_openai")
        **kwargs: 提供者所需的参数
        
    Returns:
        LLMProvider 实例
        
    Example:
        # 豆包
        provider = create_llm_provider("doubao", api_key="xxx")
        
        # OpenAI
        provider = create_llm_provider("openai", api_key="xxx", model_name="gpt-4")
        
        # Anthropic
        provider = create_llm_provider("anthropic", api_key="xxx", model_name="claude-3")
        
        # Azure OpenAI
        provider = create_llm_provider("azure_openai", 
                                      api_key="xxx",
                                      azure_endpoint="https://xxx.openai.azure.com",
                                      deployment_name="gpt-4")
    """
    providers = {
        "doubao": create_doubao_provider,
        "openai": create_openai_provider,
        "anthropic": create_anthropic_provider,
        "azure_openai": create_azure_openai_provider
    }
    
    if provider_type not in providers:
        raise ValueError(f"不支持的 LLM 提供者：{provider_type}")
    
    return providers[provider_type](**kwargs)
