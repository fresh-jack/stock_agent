from typing import Dict, Any, List, Optional, Annotated
from datetime import datetime
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage, ToolMessage
from langchain_core.tools import Tool
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from typing_extensions import TypedDict
from app.tools.stock_tools import create_stock_tools
from app.logger.logger import log_info, log_error


# 定义 Agent 状态（模块级别）
class AgentState(TypedDict):
    """Agent 工作流的状态"""
    messages: Annotated[List, lambda x, y: x + y]  # 消息累加


class StockAnalysisAgent:
    """股票分析智能体（基于 LangChain 1.2.14 + LangGraph）"""
    
    def __init__(self, llm_config: Dict[str, Any] = None):
        """
        初始化智能体
        
        Args:
            llm_config: LLM 配置
        """
        self.llm_config = llm_config or {
            "provider_type": "openai",
            "api_key": "",
            "model_name": "doubao-1-5-pro-32k-250115",
            "base_url": "https://ark.cn-beijing.volces.com/api/v3"
        }
        
        # 创建工具列表
        self.tools = create_stock_tools()
        
        # 创建 LLM（直接使用 ChatOpenAI）
        self.llm = ChatOpenAI(
            api_key=self.llm_config.get("api_key", ""),
            base_url=self.llm_config.get("base_url"),
            model=self.llm_config.get("model_name", "doubao-1-5-pro-32k-250115"),
            temperature=0.7
        )
        
        # 绑定工具到 LLM
        self.llm_with_tools = self.llm.bind_tools(self.tools)
        
        # 创建 Agent 图
        self.graph = self._create_agent_graph()
    
    def _create_agent_graph(self):
        """使用 LangGraph 创建 Agent 工作流（LangChain 1.2+ 推荐方式）"""
        
        # 创建工作流
        workflow = StateGraph(AgentState)
        
        # 创建工具节点
        tool_node = ToolNode(self.tools)
        
        # 添加节点
        workflow.add_node("agent", self._call_llm)
        workflow.add_node("tools", tool_node)
        
        # 设置入口点
        workflow.set_entry_point("agent")
        
        # 添加条件边
        workflow.add_conditional_edges(
            "agent",
            self._should_continue,
            {
                "continue": "tools",
                "end": END
            }
        )
        
        # 工具调用后回到 agent
        workflow.add_edge("tools", "agent")
        
        # 编译工作流
        return workflow.compile()
    
    def _create_agent(self):
        """创建 Tool Calling Agent（使用稳定版本）"""
        
        # 系统提示词
        system_prompt = """你是一位专业的股票分析助手。你可以使用以下工具来获取股票数据和分析技术指标：

可用工具：
- get_kline: 获取股票的历史 K 线数据
- get_basic_info: 获取股票的基本信息和技术指标
- calculate_indicator: 计算各种技术指标（MA、MACD、RSI 等）

请根据用户的问题，选择合适的工具进行分析。你的回答应该：
1. 专业、准确
2. 基于数据和事实
3. 提供清晰的投资建议
4. 提示投资风险

注意：只提供技术分析，不涉及基本面分析。"""

        # 提示词模板
        prompt = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            MessagesPlaceholder(variable_name="chat_history", optional=True),
            ("human", "{input}"),
            MessagesPlaceholder(variable_name="agent_scratchpad")
        ])
        
        # 使用 bind_tools 方法（稳定版本）
        llm_with_tools = self.llm.bind_tools(self.tools)
        
        # 创建简单的 agent 逻辑
        from langchain_core.runnables import RunnablePassthrough
        
        agent = (
            RunnablePassthrough.assign(
                agent_scratchpad=lambda x: x.get("agent_scratchpad", [])
            )
            | prompt
            | llm_with_tools
        )
        
        return agent
    
    def _call_llm(self, state: AgentState):
        """调用 LLM 进行处理"""
        messages = state["messages"]
        response = self.llm_with_tools.invoke(messages)
        return {"messages": [response]}
    
    def _should_continue(self, state: AgentState) -> str:
        """判断是否继续调用工具"""
        last_message = state["messages"][-1]
        
        # 如果有 tool_calls，继续调用工具
        if hasattr(last_message, "tool_calls") and len(last_message.tool_calls) > 0:
            return "continue"
        else:
            return "end"
    
    def analyze(self, query: str, stock_code: str = None, chat_history: List = None) -> Dict[str, Any]:
        """
        执行股票分析
        
        Args:
            query: 用户问题
            stock_code: 股票代码（可选，如果 query 中已包含则不需要）
            chat_history: 聊天历史（可选）
            
        Returns:
            分析结果
        """
        try:
            log_info("agent_analyze_query", query=query, stock_code=stock_code)
            
            # 构建输入
            if stock_code and stock_code not in query:
                input_text = f"关于股票 {stock_code}，{query}"
            else:
                input_text = query
            
            # 构建消息列表
            messages = []
            
            # 添加系统提示词
            messages.append(SystemMessage(content="""你是一位专业的股票分析助手。你可以使用以下工具来获取股票数据和分析技术指标：

可用工具：
- get_kline: 获取股票的历史 K 线数据
- get_basic_info: 获取股票的基本信息和技术指标
- calculate_indicator: 计算各种技术指标（MA、MACD、RSI 等）

请根据用户的问题，选择合适的工具进行分析。你的回答应该：
1. 专业、准确
2. 基于数据和事实
3. 提供清晰的投资建议
4. 提示投资风险

注意：只提供技术分析，不涉及基本面分析。"""))
            
            # 添加聊天历史
            if chat_history:
                messages.extend(chat_history)
            
            # 添加用户问题
            messages.append(HumanMessage(content=input_text))
            
            # 执行 Agent 工作流
            result = self.graph.invoke({"messages": messages})
            
            # 提取最终回答
            final_messages = result.get("messages", [])
            answer = ""
            tools_used = []
            
            for msg in final_messages:
                if isinstance(msg, AIMessage):
                    answer = msg.content
                    # 检查是否使用了工具
                    if hasattr(msg, "tool_calls") and msg.tool_calls:
                        tools_used = [tc["name"] for tc in msg.tool_calls]
            
            # 返回结果
            response = {
                "success": True,
                "query": query,
                "stock_code": stock_code,
                "answer": answer,
                "analysis_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "model": self.llm_config.get("model_name", "doubao-1-5-pro-32k-250115"),
                "tools_used": tools_used
            }
            
            log_info("agent_analysis_completed", 
                    query=query,
                    stock_code=stock_code)
            
            return response
            
        except Exception as e:
            log_error("agent_analysis_failed", error=str(e))
            return {
                "success": False,
                "error": str(e),
                "message": "分析失败，请稍后重试"
            }
    
    def chat(self, query: str, stock_code: str = None) -> str:
        """
        简单的聊天接口
        
        Args:
            query: 用户问题
            stock_code: 股票代码
            
        Returns:
            AI 回答
        """
        result = self.analyze(query, stock_code)
        
        if result["success"]:
            return result["answer"]
        else:
            return f"抱歉，分析失败：{result.get('error', '未知错误')}"


def create_stock_analysis_agent(llm_config: Dict[str, Any] = None) -> StockAnalysisAgent:
    """
    创建股票分析智能体工厂函数
    
    Args:
        llm_config: LLM 配置
    
    Returns:
        StockAnalysisAgent 实例
    """
    return StockAnalysisAgent(llm_config)
