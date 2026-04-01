from langgraph.graph import StateGraph, END
from typing import TypedDict, Dict, Any
from app.agent.state import AgentState, AnalysisStage
from app.agent.nodes import (
    DataCollectionNode,
    TechnicalAnalysisNode,
    PatternRecognitionNode,
    LLMInterpretationNode,
    ReportGenerationNode
)


def create_stock_analysis_graph(llm_config: Dict[str, Any] = None) -> StateGraph:
    """创建股票分析智能体工作流"""
    
    # 创建工作流图
    workflow = StateGraph(AgentState)
    
    # 初始化节点
    data_node = DataCollectionNode()
    ta_node = TechnicalAnalysisNode()
    pattern_node = PatternRecognitionNode()
    
    # 使用配置的 LLM 提供者
    llm_config = llm_config or {"provider_type": "doubao", "api_key": ""}
    llm_node = LLMInterpretationNode(**llm_config)
    
    report_node = ReportGenerationNode()
    
    # 添加节点
    workflow.add_node("data_collection", data_node.process)
    workflow.add_node("technical_analysis", ta_node.process)
    workflow.add_node("pattern_recognition", pattern_node.process)
    workflow.add_node("llm_interpretation", llm_node.process)
    workflow.add_node("report_generation", report_node.process)
    
    # 设置入口点
    workflow.set_entry_point("data_collection")
    
    # 添加边（顺序流程）
    workflow.add_edge("data_collection", "technical_analysis")
    workflow.add_edge("technical_analysis", "pattern_recognition")
    workflow.add_edge("pattern_recognition", "llm_interpretation")
    workflow.add_edge("llm_interpretation", "report_generation")
    workflow.add_edge("report_generation", END)
    
    # 编译工作流
    app = workflow.compile()
    
    return app


# 创建全局智能体实例（延迟初始化）
_stock_agent_app = None


def get_stock_agent_app(llm_config: Dict[str, Any] = None) -> StateGraph:
    """
    获取智能体应用实例（支持配置）
    
    Args:
        llm_config: LLM 配置，例如：
                   {"provider_type": "doubao", "api_key": "xxx"}
                   {"provider_type": "openai", "api_key": "xxx", "model_name": "gpt-4"}
    
    Returns:
        编译好的 StateGraph 实例
    """
    global _stock_agent_app
    
    if _stock_agent_app is None:
        _stock_agent_app = create_stock_analysis_graph(llm_config)
    
    return _stock_agent_app
