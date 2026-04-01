from typing import List, Dict, Any
from datetime import datetime
import numpy as np


class TAAnalysisTool:
    """技术指标分析工具类"""
    
    @staticmethod
    def calculate_ma(prices: List[float], period: int) -> float:
        """
        计算简单移动平均线（MA）
        
        Args:
            prices: 价格列表（从旧到新）
            period: 周期
            
        Returns:
            MA 值，如果数据不足则返回 None
        """
        if len(prices) < period:
            return None
        
        recent_prices = prices[-period:]
        return round(sum(recent_prices) / period, 2)
    
    @staticmethod
    def calculate_volume_ma(volumes: List[float], period: int) -> float:
        """
        计算成交量均线
        
        Args:
            volumes: 成交量列表（从旧到新）
            period: 周期
            
        Returns:
            成交量 MA 值，如果数据不足则返回 None
        """
        if len(volumes) < period:
            return None
        
        recent_volumes = volumes[-period:]
        return round(sum(recent_volumes) / period, 2)
    
    @staticmethod
    def analyze_trend(
        current_price: float,
        ma5: float,
        ma10: float,
        ma20: float,
        kline_data: List[Dict[str, Any]]
    ) -> Dict[str, str]:
        """
        分析趋势
        
        Args:
            current_price: 当前价格
            ma5: 5 日均线
            ma10: 10 日均线
            ma20: 20 日均线
            kline_data: K 线数据列表
            
        Returns:
            包含 signal, strength, description 的字典
        """
        signals = []
        bullish_count = 0
        bearish_count = 0
        
        # 1. 价格与均线关系分析
        if ma5 and ma10 and ma20:
            # 多头排列：MA5 > MA10 > MA20
            if ma5 > ma10 > ma20:
                signals.append("均线多头排列")
                bullish_count += 3
            
            # 空头排列：MA5 < MA10 < MA20
            elif ma5 < ma10 < ma20:
                signals.append("均线空头排列")
                bearish_count += 3
            
            # 价格在 MA5 之上
            if current_price > ma5:
                signals.append("股价在 5 日均线之上")
                bullish_count += 1
            else:
                signals.append("股价在 5 日均线之下")
                bearish_count += 1
            
            # 价格在 MA20 之上
            if current_price > ma20:
                signals.append("股价在 20 日均线之上")
                bullish_count += 1
            else:
                signals.append("股价在 20 日均线之下")
                bearish_count += 1
        
        # 2. 近期走势分析（最近 3 天）
        if len(kline_data) >= 3:
            recent_closes = [kline_data[i]["close"] for i in range(-3, 0)]
            
            # 连续上涨
            if recent_closes[0] < recent_closes[1] < recent_closes[2]:
                signals.append("近期连续上涨")
                bullish_count += 2
            
            # 连续下跌
            elif recent_closes[0] > recent_closes[1] > recent_closes[2]:
                signals.append("近期连续下跌")
                bearish_count += 2
        
        # 3. 判断信号强度和方向
        total_score = bullish_count - bearish_count
        
        if total_score > 0:
            signal = "bullish"
            base_desc = "看涨信号"
        elif total_score < 0:
            signal = "bearish"
            base_desc = "看跌信号"
        else:
            signal = "neutral"
            base_desc = "中性震荡"
        
        # 强度判断
        abs_score = abs(total_score)
        if abs_score >= 5:
            strength = "strong"
            strength_desc = "强烈"
        elif abs_score >= 3:
            strength = "moderate"
            strength_desc = "中等"
        else:
            strength = "weak"
            strength_desc = "较弱"
        
        # 生成描述
        if signals:
            description = f"{base_desc}（{strength_desc}）：" + "；".join(signals[:3])
        else:
            description = f"{base_desc}（{strength_desc}）：数据不足，无法判断"
        
        return {
            "signal": signal,
            "strength": strength,
            "description": description
        }
    
    @staticmethod
    def analyze_klines(stock_code: str, kline_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        对 K 线数据进行完整的技术指标分析
        
        Args:
            stock_code: 股票代码
            kline_data: K 线数据列表（从旧到新排序）
            
        Returns:
            包含所有技术指标的分析结果字典
        """
        if not kline_data or len(kline_data) == 0:
            raise ValueError("K 线数据为空")
        
        # 提取价格序列
        closes = [float(k["close"]) for k in kline_data]
        volumes = [float(k["volume"]) for k in kline_data]
        
        # 获取最新数据
        latest_kline = kline_data[-1]
        current_price = float(latest_kline["close"])
        trade_date = latest_kline.get("trade_date", "")
        
        # 计算均线
        ma5 = TAAnalysisTool.calculate_ma(closes, 5)
        ma10 = TAAnalysisTool.calculate_ma(closes, 10)
        ma20 = TAAnalysisTool.calculate_ma(closes, 20)
        
        # 计算成交量均线
        vol5 = TAAnalysisTool.calculate_volume_ma(volumes, 5)
        
        # 趋势分析
        trend_info = TAAnalysisTool.analyze_trend(
            current_price=current_price,
            ma5=ma5,
            ma10=ma10,
            ma20=ma20,
            kline_data=kline_data
        )
        
        # 构建结果
        result = {
            "stock_code": stock_code,
            "trade_date": trade_date,
            "current_price": current_price,
            "lines": {
                "ma5": ma5,
                "ma10": ma10,
                "ma20": ma20
            },
            "volume": {
                "vol5": vol5
            },
            "trend": trend_info,
            "latest_kline": latest_kline,
            "analysis_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        
        return result
