from typing import Dict, Any, List
import json
from datetime import datetime
from app.agent.state import AgentState, AnalysisStage
from app.services.stock_service import stock_service
from app.repository.stock_repository import stock_repository
from app.logger.logger import log_info, log_error


class DataCollectionNode:
    """数据收集节点"""
    
    def process(self, state: AgentState) -> AgentState:
        """收集股票数据"""
        try:
            stock_code = state["stock_code"]
            days = state["days"]
            
            log_info("agent_collect_data", stock_code=stock_code, days=days)
            
            # 获取 K 线数据
            kline_data = stock_service.get_recent_kline(stock_code, days)
            
            if not kline_data or len(kline_data) == 0:
                state["errors"].append(f"未获取到股票 {stock_code} 的 K 线数据")
                return state
            
            # 更新状态
            state["kline_data"] = kline_data
            state["current_stage"] = AnalysisStage.TECHNICAL_ANALYSIS
            state["messages"].append(f"成功收集 {len(kline_data)} 条 K 线数据")
            
            log_info("agent_data_collected", stock_code=stock_code, count=len(kline_data))
            
        except Exception as e:
            error_msg = f"数据收集失败：{str(e)}"
            log_error("agent_data_collection_failed", error=str(e))
            state["errors"].append(error_msg)
        
        return state


class TechnicalAnalysisNode:
    """技术分析节点"""
    
    def process(self, state: AgentState) -> AgentState:
        """执行技术分析"""
        try:
            if not state.get("kline_data"):
                state["errors"].append("没有 K 线数据，无法进行技术分析")
                return state
            
            stock_code = state["stock_code"]
            kline_data = state["kline_data"]
            
            log_info("agent_technical_analysis", stock_code=stock_code)
            
            # 使用已有的技术分析服务
            ta_result = stock_service.analyze_technical_indicators(
                stock_code=stock_code,
                days=len(kline_data)
            )
            
            # 提取技术指标
            state["technical_indicators"] = {
                "current_price": ta_result.current_price,
                "lines": {
                    "ma5": ta_result.lines.ma5,
                    "ma10": ta_result.lines.ma10,
                    "ma20": ta_result.lines.ma20
                },
                "volume": {
                    "vol5": ta_result.volume.vol5
                },
                "oscillators": {
                    "macd": ta_result.oscillators.macd,
                    "signal": ta_result.oscillators.signal,
                    "histogram": ta_result.oscillators.histogram,
                    "rsi": ta_result.oscillators.rsi
                },
                "trend": {
                    "signal": ta_result.trend.signal,
                    "strength": ta_result.trend.strength,
                    "description": ta_result.trend.description
                }
            }
            
            state["current_stage"] = AnalysisStage.PATTERN_RECOGNITION
            state["messages"].append("技术指标计算完成")
            
            log_info("agent_technical_analysis_completed", stock_code=stock_code)
            
        except Exception as e:
            error_msg = f"技术分析失败：{str(e)}"
            log_error("agent_technical_analysis_failed", error=str(e))
            state["errors"].append(error_msg)
        
        return state


class PatternRecognitionNode:
    """形态识别节点"""
    
    def process(self, state: AgentState) -> AgentState:
        """K 线形态识别"""
        try:
            if not state.get("kline_data"):
                state["errors"].append("没有 K 线数据，无法进行形态识别")
                return state
            
            from app.tools.candlestick_pattern_tool import CandlestickPatternTool
            
            kline_data = state["kline_data"]
            
            log_info("agent_pattern_recognition", stock_code=state["stock_code"])
            
            # 检测 K 线形态
            pattern = CandlestickPatternTool.detect_pattern(kline_data)
            
            # 保存形态结果
            state["candlestick_patterns"] = [pattern] if pattern.get("pattern_name") != "无特殊形态" else []
            state["current_stage"] = AnalysisStage.LLM_INTERPRETATION
            state["messages"].append(f"检测到 {len(state['candlestick_patterns'])} 个 K 线形态")
            
            log_info("agent_pattern_recognition_completed", 
                    stock_code=state["stock_code"], 
                    patterns=len(state["candlestick_patterns"]))
            
        except Exception as e:
            error_msg = f"形态识别失败：{str(e)}"
            log_error("agent_pattern_recognition_failed", error=str(e))
            state["errors"].append(error_msg)
        
        return state


class LLMInterpretationNode:
    """LLM 解读节点"""
    
    def __init__(self, provider_type: str = "doubao", **kwargs):
        """
        初始化 LLM 节点
        
        Args:
            provider_type: LLM 提供者类型 ("doubao", "openai", "anthropic", "azure_openai")
            **kwargs: 提供者所需的配置参数（如 api_key 等）
        """
        from app.services.llm_providers import create_llm_provider, LLMProvider
        
        self.provider_type = provider_type
        self.llm_provider: LLMProvider = create_llm_provider(provider_type, **kwargs)
    
    def _build_prompt(self, state: AgentState) -> str:
        """构建给 LLM 的提示词"""
        ta = state.get("technical_indicators", {})
        patterns = state.get("candlestick_patterns", [])
        
        prompt = f"""你是一位专业的股票分析师。请根据以下技术指标进行分析：

## 基本信息
- 股票代码：{state['stock_code']}
- 分析时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## 技术指标
- 当前价格：{ta.get('current_price', 'N/A')}
- 均线系统：
  * MA5: {ta.get('lines', {}).get('ma5', 'N/A')}
  * MA10: {ta.get('lines', {}).get('ma10', 'N/A')}
  * MA20: {ta.get('lines', {}).get('ma20', 'N/A')}
- 成交量均线 (VOL5): {ta.get('volume', {}).get('vol5', 'N/A')}
- MACD: {ta.get('oscillators', {}).get('macd', 'N/A')}
- RSI(6): {ta.get('oscillators', {}).get('rsi', 'N/A')}
- 趋势判断：{ta.get('trend', {}).get('description', 'N/A')}

## K 线形态
{json.dumps(patterns, ensure_ascii=False, indent=2) if patterns else '未检测到特殊形态'}

## 要求
请用简洁专业的语言回答以下问题：
1. 当前技术面走势如何？（看涨/看跌/震荡）
2. 关键支撑位和压力位在哪里？
3. 短期（1-5 天）的操作建议是什么？
4. 需要关注哪些风险因素？
5. 对该股票的总体评价和投资建议

注意：仅基于技术指标分析，不涉及基本面分析。"""
        
        return prompt
    
    def _call_llm(self, prompt: str) -> Dict[str, Any]:
        """调用 LLM（使用 LangChain 或原生 SDK）"""
        try:
            # 构建消息列表
            messages = [
                {
                    "role": "system",
                    "content": "你是一位专业的股票分析师，擅长技术分析并提供投资建议。"
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ]
            
            # 调用 LLM 提供者
            result = self.llm_provider.chat(
                messages=messages,
                temperature=0.7,
                max_tokens=1000
            )
            
            return result
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def process(self, state: AgentState) -> AgentState:
        """使用 LLM 解读技术指标"""
        try:
            log_info("agent_llm_interpretation", stock_code=state["stock_code"])
            
            # 构建提示词
            prompt = self._build_prompt(state)
            
            # 调用 LLM
            result = self._call_llm(prompt)
            
            if result["success"]:
                # 解析 LLM 返回的内容
                content = result["content"]
                
                # 简单分割不同部分的回答
                sections = content.split('\n')
                
                state["analysis_summary"] = content[:500] if len(content) > 500 else content
                state["investment_advice"] = content
                state["confidence_level"] = 0.8  # 默认置信度
                state["messages"].append("LLM 分析完成")
                
                log_info("agent_llm_interpretation_completed", 
                        stock_code=state["stock_code"],
                        model=self.llm_provider.get_model_name(),
                        tokens_used=result.get("usage", {}).get("total_tokens", 0))
            else:
                error_msg = f"LLM 调用失败：{result.get('error', '未知错误')}"
                log_error("agent_llm_call_failed", error=result.get('error'))
                state["errors"].append(error_msg)
                # 降级处理：使用模板生成摘要
                state["analysis_summary"] = self._generate_fallback_summary(state)
                state["investment_advice"] = "由于 LLM 服务暂时不可用，请参考技术指标数据自行判断。"
            
            state["current_stage"] = AnalysisStage.REPORT_GENERATION
            
        except Exception as e:
            error_msg = f"LLM 解读失败：{str(e)}"
            log_error("agent_llm_interpretation_failed", error=str(e))
            state["errors"].append(error_msg)
            state["current_stage"] = AnalysisStage.REPORT_GENERATION
        
        return state
    
    def _generate_fallback_summary(self, state: AgentState) -> str:
        """降级方案：基于规则的摘要生成"""
        ta = state.get("technical_indicators", {})
        trend = ta.get("trend", {})
        
        summary_parts = []
        
        # 趋势判断
        if trend.get("signal") == "bullish":
            summary_parts.append(f"当前呈{trend.get('strength', '')}看涨趋势。")
        elif trend.get("signal") == "bearish":
            summary_parts.append(f"当前呈{trend.get('strength', '')}看跌趋势。")
        else:
            summary_parts.append("当前处于震荡整理阶段。")
        
        # 均线分析
        lines = ta.get("lines", {})
        if all([lines.get("ma5"), lines.get("ma10"), lines.get("ma20")]):
            if lines["ma5"] > lines["ma10"] > lines["ma20"]:
                summary_parts.append("均线呈多头排列，短期走势较强。")
            elif lines["ma5"] < lines["ma10"] < lines["ma20"]:
                summary_parts.append("均线呈空头排列，短期走势较弱。")
        
        # RSI 分析
        rsi = ta.get("oscillators", {}).get("rsi")
        if rsi:
            if rsi > 70:
                summary_parts.append("RSI 进入超买区，注意回调风险。")
            elif rsi < 30:
                summary_parts.append("RSI 进入超卖区，可能迎来反弹。")
        
        return " ".join(summary_parts)


class ReportGenerationNode:
    """报告生成节点"""
    
    def process(self, state: AgentState) -> AgentState:
        """生成最终分析报告"""
        try:
            log_info("agent_report_generation", stock_code=state["stock_code"])
            
            # 构建完整报告
            report = {
                "stock_code": state["stock_code"],
                "analysis_time": state.get("analysis_time", datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
                "summary": state.get("analysis_summary", ""),
                "technical_indicators": state.get("technical_indicators", {}),
                "candlestick_patterns": state.get("candlestick_patterns", []),
                "investment_advice": state.get("investment_advice", ""),
                "confidence_level": state.get("confidence_level", 0.0),
                "risk_factors": state.get("risk_factors", []),
                "metadata": {
                    "data_points": len(state.get("kline_data", [])),
                    "analysis_stages_completed": [
                        stage.value for stage in [
                            AnalysisStage.DATA_COLLECTION,
                            AnalysisStage.TECHNICAL_ANALYSIS,
                            AnalysisStage.PATTERN_RECOGNITION,
                            AnalysisStage.LLM_INTERPRETATION,
                            AnalysisStage.REPORT_GENERATION
                        ]
                    ],
                    "messages": state.get("messages", []),
                    "errors": state.get("errors", [])
                }
            }
            
            state["final_report"] = report
            state["messages"].append("分析报告生成完成")
            
            log_info("agent_report_generation_completed", 
                    stock_code=state["stock_code"],
                    report_generated=True)
            
        except Exception as e:
            error_msg = f"报告生成失败：{str(e)}"
            log_error("agent_report_generation_failed", error=str(e))
            state["errors"].append(error_msg)
        
        return state
