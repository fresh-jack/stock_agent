from typing import List, Dict, Any, Optional
from langchain_core.tools import BaseTool
from app.services.stock_service import stock_service
from app.repository.stock_repository import stock_repository
from app.logger.logger import log_info, log_error


class GetKlineTool(BaseTool):
    """获取 K 线数据工具"""
    
    name: str = "get_kline"
    description: str = """获取股票的历史 K 线数据（开盘价、收盘价、最高价、最低价、成交量等）
    
    参数:
        stock_code (str): 股票代码，例如 "688195", "000001"
        days (int): 获取的天数，默认 60 天
    
    返回:
        list: K 线数据列表，包含 trade_date, open, high, low, close, volume 等字段
    
    使用场景:
        - 需要分析股票价格走势时
        - 需要计算技术指标时
        - 需要了解股票历史表现时
    """
    
    def _run(self, stock_code: str, days: int = 60) -> Dict[str, Any]:
        try:
            log_info("tool_get_kline", stock_code=stock_code, days=days)
            
            # 获取 K 线数据
            kline_data = stock_service.get_recent_kline(stock_code, days)
            
            return {
                "success": True,
                "data": kline_data,
                "count": len(kline_data),
                "message": f"成功获取 {stock_code} 的 {len(kline_data)} 条 K 线数据"
            }
            
        except Exception as e:
            log_error("tool_get_kline_failed", error=str(e))
            return {
                "success": False,
                "error": str(e),
                "message": f"获取 K 线数据失败：{str(e)}"
            }


class GetBasicInfoTool(BaseTool):
    """获取股票基本信息工具"""
    
    name: str = "get_basic_info"
    description: str = """获取股票的基本信息（当前价格、均线、指标等）
    
    参数:
        stock_code (str): 股票代码，例如 "688195", "000001"
        days (int): 分析天数，默认 60 天
    
    返回:
        dict: 包含当前价格、MA5/MA10/MA20、MACD、RSI、趋势判断等信息
    
    使用场景:
        - 快速了解股票当前状态
        - 需要当前价格和基本技术指标
        - 进行初步技术分析
    """
    
    def _run(self, stock_code: str, days: int = 60) -> Dict[str, Any]:
        try:
            log_info("tool_get_basic_info", stock_code=stock_code, days=days)
            
            # 获取技术分析结果
            ta_result = stock_service.analyze_technical_indicators(stock_code, days)
            
            # 提取关键信息
            result = {
                "stock_code": ta_result.stock_code,
                "current_price": ta_result.current_price,
                "trade_date": ta_result.trade_date,
                "lines": {
                    "ma5": ta_result.lines.ma5,
                    "ma10": ta_result.lines.ma10,
                    "ma20": ta_result.lines.ma20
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
                },
                "candlestick_pattern": {
                    "pattern_name": ta_result.candlestick_pattern.pattern_name,
                    "signal": ta_result.candlestick_pattern.signal
                } if ta_result.candlestick_pattern.pattern_name != "无特殊形态" else None
            }
            
            return {
                "success": True,
                "data": result,
                "message": f"成功获取 {stock_code} 的基本信息"
            }
            
        except Exception as e:
            log_error("tool_get_basic_info_failed", error=str(e))
            return {
                "success": False,
                "error": str(e),
                "message": f"获取基本信息失败：{str(e)}"
            }


class CalculateIndicatorTool(BaseTool):
    """计算技术指标工具"""
    
    name: str = "calculate_indicator"
    description: str = """基于 K 线数据计算各种技术指标（均线、MACD、RSI、KDJ 等）
    
    参数:
        stock_code (str): 股票代码
        indicator_type (str): 指标类型，可选值：
            - "ma": 移动平均线（MA5, MA10, MA20）
            - "macd": 平滑异同移动平均线
            - "rsi": 相对强弱指标
            - "kdj": 随机指标
            - "boll": 布林带
            - "all": 所有指标
        days (int): 计算周期，默认 60 天
    
    返回:
        dict: 包含计算出的各项技术指标数值
    
    使用场景:
        - 需要详细的技术指标分析
        - 对比多个技术指标
        - 进行深度技术分析
    """
    
    def _run(self, stock_code: str, indicator_type: str = "all", days: int = 60) -> Dict[str, Any]:
        try:
            log_info("tool_calculate_indicator", 
                    stock_code=stock_code, 
                    indicator_type=indicator_type,
                    days=days)
            
            # 获取完整的技术分析
            ta_result = stock_service.analyze_technical_indicators(stock_code, days)
            
            # 根据类型筛选指标
            indicators = {}
            
            if indicator_type in ["ma", "all"]:
                indicators["moving_averages"] = {
                    "ma5": ta_result.lines.ma5,
                    "ma10": ta_result.lines.ma10,
                    "ma20": ta_result.lines.ma20,
                    "analysis": self._analyze_ma(ta_result.lines.ma5, ta_result.lines.ma10, ta_result.lines.ma20)
                }
            
            if indicator_type in ["macd", "all"]:
                indicators["macd"] = {
                    "macd": ta_result.oscillators.macd,
                    "signal": ta_result.oscillators.signal,
                    "histogram": ta_result.oscillators.histogram,
                    "analysis": self._analyze_macd(ta_result.oscillators.macd, ta_result.oscillators.signal)
                }
            
            if indicator_type in ["rsi", "all"]:
                indicators["rsi"] = {
                    "value": ta_result.oscillators.rsi,
                    "analysis": self._analyze_rsi(ta_result.oscillators.rsi)
                }
            
            # 添加 KDJ（简化版本，实际应该用更复杂的计算）
            if indicator_type in ["kdj", "all"]:
                indicators["kdj"] = {
                    "note": "KDJ 指标需要从 K 线数据计算，这里简化处理",
                    "analysis": "建议结合 RSI 和 MACD 一起使用"
                }
            
            # 添加布林带（简化版本）
            if indicator_type in ["boll", "all"]:
                indicators["boll"] = {
                    "note": "布林带需要从 K 线数据计算标准差",
                    "analysis": "建议使用专业图表软件查看"
                }
            
            # 总体分析
            indicators["summary"] = {
                "trend_signal": ta_result.trend.signal,
                "trend_strength": ta_result.trend.strength,
                "trend_description": ta_result.trend.description,
                "overall_analysis": self._generate_summary(indicators, ta_result.trend)
            }
            
            return {
                "success": True,
                "data": indicators,
                "message": f"成功计算 {stock_code} 的 {indicator_type} 指标"
            }
            
        except Exception as e:
            log_error("tool_calculate_indicator_failed", error=str(e))
            return {
                "success": False,
                "error": str(e),
                "message": f"计算技术指标失败：{str(e)}"
            }
    
    def _analyze_ma(self, ma5: float, ma10: float, ma20: float) -> str:
        """分析均线形态"""
        if all([ma5, ma10, ma20]):
            if ma5 > ma10 > ma20:
                return "多头排列（看涨）"
            elif ma5 < ma10 < ma20:
                return "空头排列（看跌）"
            else:
                return "震荡整理"
        return "数据不足"
    
    def _analyze_macd(self, macd: float, signal: float) -> str:
        """分析 MACD 指标"""
        if macd is None or signal is None:
            return "数据不足"
        
        if macd > signal:
            return "金叉（看涨信号）"
        else:
            return "死叉（看跌信号）"
    
    def _analyze_rsi(self, rsi: float) -> str:
        """分析 RSI 指标"""
        if rsi is None:
            return "数据不足"
        
        if rsi > 70:
            return "超买区（注意回调风险）"
        elif rsi < 30:
            return "超卖区（可能反弹）"
        else:
            return "正常区间"
    
    def _generate_summary(self, indicators: Dict, trend: Any) -> str:
        """生成综合分析"""
        summary_parts = []
        
        # 均线分析
        if "moving_averages" in indicators:
            ma_analysis = indicators["moving_averages"].get("analysis", "")
            if ma_analysis:
                summary_parts.append(f"均线：{ma_analysis}")
        
        # MACD 分析
        if "macd" in indicators:
            macd_analysis = indicators["macd"].get("analysis", "")
            if macd_analysis:
                summary_parts.append(f"MACD: {macd_analysis}")
        
        # RSI 分析
        if "rsi" in indicators:
            rsi_analysis = indicators["rsi"].get("analysis", "")
            if rsi_analysis:
                summary_parts.append(f"RSI: {rsi_analysis}")
        
        return "；".join(summary_parts) if summary_parts else "综合技术指标分析"


def create_stock_tools() -> List[BaseTool]:
    """创建股票分析工具列表"""
    return [
        GetKlineTool(),
        GetBasicInfoTool(),
        CalculateIndicatorTool()
    ]


def get_tools_by_names(names: List[str]) -> List[BaseTool]:
    """根据名称获取特定工具"""
    all_tools = {
        "get_kline": GetKlineTool,
        "get_basic_info": GetBasicInfoTool,
        "calculate_indicator": CalculateIndicatorTool
    }
    
    tools = []
    for name in names:
        if name in all_tools:
            tools.append(all_tools[name]())
    
    return tools
