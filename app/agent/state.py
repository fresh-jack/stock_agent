from typing import TypedDict, List, Dict, Any, Optional
from enum import Enum


class AnalysisStage(Enum):
    """分析阶段"""
    DATA_COLLECTION = "data_collection"  # 数据收集
    TECHNICAL_ANALYSIS = "technical_analysis"  # 技术分析
    PATTERN_RECOGNITION = "pattern_recognition"  # 形态识别
    LLM_INTERPRETATION = "llm_interpretation"  # LLM 解读
    REPORT_GENERATION = "report_generation"  # 报告生成


class AgentState(TypedDict):
    """智能体状态"""
    
    # 输入参数
    stock_code: str  # 股票代码
    days: int  # 分析天数
    
    # 原始数据
    kline_data: Optional[List[Dict[str, Any]]]  # K 线数据
    
    # 技术指标分析结果
    technical_indicators: Optional[Dict[str, Any]]  # 技术指标（MA、MACD、RSI 等）
    candlestick_patterns: Optional[List[Dict[str, Any]]]  # K 线形态列表
    
    # 数据分析结果
    market_context: Optional[Dict[str, Any]]  # 市场环境分析
    risk_factors: Optional[List[str]]  # 风险因素
    
    # LLM 生成内容
    analysis_summary: Optional[str]  # 分析摘要
    investment_advice: Optional[str]  # 投资建议
    confidence_level: Optional[float]  # 置信度（0-1）
    
    # 最终报告
    final_report: Optional[Dict[str, Any]]  # 完整分析报告
    
    # 流程控制
    current_stage: AnalysisStage  # 当前阶段
    messages: List[str]  # 处理消息日志
    errors: List[str]  # 错误信息
    
    # 元数据
    analysis_time: Optional[str]  # 分析时间
