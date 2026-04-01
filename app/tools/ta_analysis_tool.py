from typing import List, Dict, Any, Optional
from datetime import datetime
import numpy as np
from app.tools.candlestick_pattern_tool import CandlestickPatternTool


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
    def calculate_ema(prices: List[float], period: int) -> List[float]:
        """
        计算指数移动平均线（EMA）
        
        Args:
            prices: 价格列表（从旧到新）
            period: 周期
            
        Returns:
            EMA 值列表
        """
        if len(prices) < period:
            return []
        
        ema = []
        multiplier = 2 / (period + 1)
        
        # 第一个 EMA 使用 SMA
        first_sma = sum(prices[:period]) / period
        ema.append(first_sma)
        
        # 计算后续 EMA
        for i in range(period, len(prices)):
            next_ema = (prices[i] - ema[-1]) * multiplier + ema[-1]
            ema.append(next_ema)
        
        return ema
    
    @staticmethod
    def calculate_macd(prices: List[float]) -> Dict[str, float]:
        """
        计算 MACD 指标
        
        Args:
            prices: 价格列表（从旧到新）
            
        Returns:
            包含 macd, signal, histogram 的字典
        """
        if len(prices) < 26:
            return {"macd": None, "signal": None, "histogram": None}
        
        # 计算 EMA(12) 和 EMA(26)
        ema12 = TAAnalysisTool.calculate_ema(prices, 12)
        ema26 = TAAnalysisTool.calculate_ema(prices, 26)
        
        # 确保两个 EMA 长度一致
        min_len = min(len(ema12), len(ema26))
        if min_len == 0:
            return {"macd": None, "signal": None, "histogram": None}
        
        # DIF = EMA(12) - EMA(26)
        dif = [ema12[-i-1] - ema26[-i-1] for i in range(min_len)]
        
        # DEA = DIF 的 9 日 EMA
        dea = TAAnalysisTool.calculate_ema(dif, 9)
        
        if len(dea) == 0:
            return {"macd": None, "signal": None, "histogram": None}
        
        # MACD 柱状图 = 2 * (DIF - DEA)
        macd_histogram = 2 * (dif[-1] - dea[-1])
        
        return {
            "macd": round(dif[-1], 4),
            "signal": round(dea[-1], 4),
            "histogram": round(macd_histogram, 4)
        }
    
    @staticmethod
    def calculate_rsi(prices: List[float], period: int = 6) -> Optional[float]:
        """
        计算 RSI（相对强弱指标）
        
        Args:
            prices: 价格列表（从旧到新）
            period: 周期，默认 6 日
            
        Returns:
            RSI 值（0-100），如果数据不足则返回 None
        """
        if len(prices) < period + 1:
            return None
        
        # 计算价格变化
        changes = [prices[i] - prices[i-1] for i in range(1, len(prices))]
        
        # 分离上涨和下跌幅度
        gains = [change if change > 0 else 0 for change in changes[-period:]]
        losses = [-change if change < 0 else 0 for change in changes[-period:]]
        
        avg_gain = sum(gains) / period
        avg_loss = sum(losses) / period
        
        # 避免除以 0
        if avg_loss == 0:
            return 100.0
        
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        
        return round(rsi, 2)
    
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
        
        # 计算震荡指标
        macd_data = TAAnalysisTool.calculate_macd(closes)
        rsi = TAAnalysisTool.calculate_rsi(closes, 6)
        
        # K 线形态识别
        pattern_info = CandlestickPatternTool.detect_pattern(kline_data)
        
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
            "oscillators": {
                "macd": macd_data["macd"],
                "signal": macd_data["signal"],
                "histogram": macd_data["histogram"],
                "rsi": rsi
            },
            "candlestick_pattern": {
                "pattern_name": pattern_info["pattern_name"],
                "pattern_type": pattern_info["pattern_type"],
                "signal": pattern_info["signal"],
                "reliability": pattern_info["reliability"],
                "description": pattern_info["description"]
            },
            "trend": trend_info,
            "latest_kline": latest_kline,
            "analysis_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        
        return result
