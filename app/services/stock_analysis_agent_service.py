from typing import Dict, Any
from datetime import datetime
from app.agent.graph import get_stock_agent_app
from app.agent.state import AgentState, AnalysisStage
from app.logger.logger import log_info, log_error


class StockAnalysisAgentService:
    """股票分析智能体服务"""
    
    def __init__(self, llm_config: Dict[str, Any] = None):
        """
        初始化智能体服务
        
        Args:
            llm_config: LLM 配置，例如：
                       {"provider_type": "doubao", "api_key": "xxx"}
                       {"provider_type": "openai", "api_key": "xxx", "model_name": "gpt-4"}
        """
        self.llm_config = llm_config or {
            "provider_type": "doubao",
            "api_key": ""  # 从环境变量读取
        }
        self.agent = get_stock_agent_app(self.llm_config)
    
    def analyze(self, stock_code: str, days: int = 60) -> Dict[str, Any]:
        """
        执行完整的股票分析流程
        
        Args:
            stock_code: 股票代码
            days: 分析天数
            
        Returns:
            最终分析报告
        """
        try:
            log_info("agent_start_analysis", stock_code=stock_code, days=days)
            
            # 初始化状态
            initial_state: AgentState = {
                "stock_code": stock_code,
                "days": days,
                "kline_data": None,
                "technical_indicators": None,
                "candlestick_patterns": None,
                "market_context": None,
                "risk_factors": None,
                "analysis_summary": None,
                "investment_advice": None,
                "confidence_level": None,
                "final_report": None,
                "current_stage": AnalysisStage.DATA_COLLECTION,
                "messages": [],
                "errors": [],
                "analysis_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            
            # 运行智能体工作流
            final_state = self.agent.invoke(initial_state)
            
            # 检查是否有错误
            if final_state.get("errors"):
                log_error("agent_execution_errors", 
                         stock_code=stock_code,
                         errors=final_state["errors"])
            
            # 返回最终报告
            report = final_state.get("final_report")
            
            if not report:
                raise Exception("报告生成失败")
            
            log_info("agent_analysis_completed", 
                    stock_code=stock_code,
                    report_success=True)
            
            return report
            
        except Exception as e:
            log_error("agent_analysis_failed", 
                     stock_code=stock_code,
                     error=str(e))
            raise


# 创建全局服务实例（延迟初始化）
_stock_analysis_agent_service = None


def get_stock_analysis_agent_service(llm_config: Dict[str, Any] = None):
    """
    获取智能体服务实例（支持配置）
    
    Args:
        llm_config: LLM 配置
    
    Returns:
        StockAnalysisAgentService 实例
    """
    global _stock_analysis_agent_service
    
    if _stock_analysis_agent_service is None:
        _stock_analysis_agent_service = StockAnalysisAgentService(llm_config)
    
    return _stock_analysis_agent_service
