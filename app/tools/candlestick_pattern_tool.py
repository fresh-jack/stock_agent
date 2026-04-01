from typing import List, Dict, Any, Optional


class CandlestickPatternTool:
    """K 线形态识别工具类"""
    
    @staticmethod
    def is_doji(open_price: float, close_price: float, high_price: float, low_price: float) -> bool:
        """
        判断是否为十字星（Doji）
        
        条件：
        - 实体很小（开盘价≈收盘价）
        - 有上下影线
        
        Returns:
            True/False
        """
        body = abs(close_price - open_price)
        total_range = high_price - low_price
        
        if total_range == 0:
            return False
        
        # 实体小于总范围的 1/3
        return body < (total_range * 0.1)
    
    @staticmethod
    def is_bullish_engulfing(prev_open: float, prev_close: float, 
                             curr_open: float, curr_close: float) -> bool:
        """
        判断是否为阳包阴（Bullish Engulfing）
        
        条件：
        - 前一天是阴线（收盘 < 开盘）
        - 当天是阳线（收盘 > 开盘）
        - 当天的实体完全包住前一天的实体
        
        Returns:
            True/False
        """
        # 前一天是阴线
        if prev_close >= prev_open:
            return False
        
        # 当天是阳线
        if curr_close <= curr_open:
            return False
        
        # 当天开盘低于昨天收盘，当天收盘高于昨天开盘
        return curr_open < prev_close and curr_close > prev_open
    
    @staticmethod
    def is_bearish_engulfing(prev_open: float, prev_close: float, 
                            curr_open: float, curr_close: float) -> bool:
        """
        判断是否为阴包阳（Bearish Engulfing）
        
        条件：
        - 前一天是阳线（收盘 > 开盘）
        - 当天是阴线（收盘 < 开盘）
        - 当天的实体完全包住前一天的实体
        
        Returns:
            True/False
        """
        # 前一天是阳线
        if prev_close <= prev_open:
            return False
        
        # 当天是阴线
        if curr_close >= curr_open:
            return False
        
        # 当天开盘高于昨天收盘，当天收盘低于昨天开盘
        return curr_open > prev_close and curr_close < prev_open
    
    @staticmethod
    def is_hammer(open_price: float, close_price: float, 
                  high_price: float, low_price: float) -> bool:
        """
        判断是否为锤子线（Hammer）
        
        条件：
        - 下影线长度是实体的 2 倍以上
        - 上影线很短或没有
        - 出现在下跌趋势中（这里简化判断）
        
        Returns:
            True/False
        """
        body = abs(close_price - open_price)
        lower_shadow = min(open_price, close_price) - low_price
        upper_shadow = high_price - max(open_price, close_price)
        
        if body == 0:
            return False
        
        # 下影线至少是实体的 2 倍
        if lower_shadow < (body * 2):
            return False
        
        # 上影线很短
        return upper_shadow < (body * 0.5)
    
    @staticmethod
    def is_shooting_star(open_price: float, close_price: float, 
                        high_price: float, low_price: float) -> bool:
        """
        判断是否为射击之星（Shooting Star / 倒锤头）
        
        条件：
        - 上影线长度是实体的 2 倍以上
        - 下影线很短或没有
        - 通常出现在上涨趋势中
        
        Returns:
            True/False
        """
        body = abs(close_price - open_price)
        upper_shadow = high_price - max(open_price, close_price)
        lower_shadow = min(open_price, close_price) - low_price
        
        if body == 0:
            return False
        
        # 上影线至少是实体的 2 倍
        if upper_shadow < (body * 2):
            return False
        
        # 下影线很短
        return lower_shadow < (body * 0.5)
    
    @staticmethod
    def is_morning_star(kline_data: List[Dict[str, Any]]) -> bool:
        """
        判断是否为早晨之星（Morning Star）- 底部反转形态
        
        条件：
        - 第一天是大阴线
        - 第二天是小实体（十字星最佳）
        - 第三天是大阳线，且深入到第一天内部
        
        Returns:
            True/False
        """
        if len(kline_data) < 3:
            return False
        
        day3 = kline_data[-1]
        day2 = kline_data[-2]
        day1 = kline_data[-3]
        
        # 第一天是大阴线
        body1 = abs(float(day1["close"]) - float(day1["open"]))
        range1 = float(day1["high"]) - float(day1["low"])
        if float(day1["close"]) >= float(day1["open"]) or body1 < range1 * 0.5:
            return False
        
        # 第二天是小实体（十字星或小阴小阳）
        body2 = abs(float(day2["close"]) - float(day2["open"]))
        range2 = float(day2["high"]) - float(day2["low"])
        if body2 > range2 * 0.3:
            return False
        
        # 第三天是大阳线，且收盘价进入第一天实体
        body3 = abs(float(day3["close"]) - float(day3["open"]))
        range3 = float(day3["high"]) - float(day3["low"])
        if float(day3["close"]) <= float(day3["open"]) or body3 < range3 * 0.5:
            return False
        
        # 第三天收盘价要深入到第一天
        if float(day3["close"]) <= (float(day1["open"]) + float(day1["close"])) / 2:
            return False
        
        return True
    
    @staticmethod
    def is_evening_star(kline_data: List[Dict[str, Any]]) -> bool:
        """
        判断是否为黄昏之星（Evening Star）- 顶部反转形态
        
        条件与早晨之星相反
        
        Returns:
            True/False
        """
        if len(kline_data) < 3:
            return False
        
        day3 = kline_data[-1]
        day2 = kline_data[-2]
        day1 = kline_data[-3]
        
        # 第一天是大阳线
        body1 = abs(float(day1["close"]) - float(day1["open"]))
        range1 = float(day1["high"]) - float(day1["low"])
        if float(day1["close"]) <= float(day1["open"]) or body1 < range1 * 0.5:
            return False
        
        # 第二天是小实体
        body2 = abs(float(day2["close"]) - float(day2["open"]))
        range2 = float(day2["high"]) - float(day2["low"])
        if body2 > range2 * 0.3:
            return False
        
        # 第三天是大阴线，且开盘高于第二天最高
        body3 = abs(float(day3["close"]) - float(day3["open"]))
        range3 = float(day3["high"]) - float(day3["low"])
        if float(day3["close"]) >= float(day3["open"]) or body3 < range3 * 0.5:
            return False
        
        # 第三天收盘价要深入到第一天
        if float(day3["close"]) >= (float(day1["open"]) + float(day1["close"])) / 2:
            return False
        
        return True
    
    @staticmethod
    def detect_pattern(kline_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        检测最新的 K 线形态
        
        Args:
            kline_data: K 线数据列表（从旧到新排序）
            
        Returns:
            包含 pattern_name, pattern_type, signal, reliability, description 的字典
        """
        if not kline_data or len(kline_data) < 2:
            return {
                "pattern_name": None,
                "pattern_type": None,
                "signal": None,
                "reliability": None,
                "description": "数据不足"
            }
        
        latest = kline_data[-1]
        curr_open = float(latest["open"])
        curr_close = float(latest["close"])
        curr_high = float(latest["high"])
        curr_low = float(latest["low"])
        
        # 获取前一天的数据
        prev = kline_data[-2] if len(kline_data) >= 2 else None
        prev_open = float(prev["open"]) if prev else None
        prev_close = float(prev["close"]) if prev else None
        
        patterns_found = []
        
        # 1. 十字星
        if CandlestickPatternTool.is_doji(curr_open, curr_close, curr_high, curr_low):
            patterns_found.append({
                "name": "十字星 (Doji)",
                "type": "reversal",
                "signal": "neutral",
                "reliability": "medium",
                "description": "多空力量平衡，可能变盘"
            })
        
        # 2. 阳包阴（看涨吞没）
        if prev and CandlestickPatternTool.is_bullish_engulfing(
            prev_open, prev_close, curr_open, curr_close):
            patterns_found.append({
                "name": "阳包阴 (Bullish Engulfing)",
                "type": "reversal",
                "signal": "bullish",
                "reliability": "high",
                "description": "强烈看涨反转信号，多头完全吞噬空头"
            })
        
        # 3. 阴包阳（看跌吞没）
        if prev and CandlestickPatternTool.is_bearish_engulfing(
            prev_open, prev_close, curr_open, curr_close):
            patterns_found.append({
                "name": "阴包阳 (Bearish Engulfing)",
                "type": "reversal",
                "signal": "bearish",
                "reliability": "high",
                "description": "强烈看跌反转信号，空头完全吞噬多头"
            })
        
        # 4. 锤子线
        if CandlestickPatternTool.is_hammer(curr_open, curr_close, curr_high, curr_low):
            patterns_found.append({
                "name": "锤子线 (Hammer)",
                "type": "reversal",
                "signal": "bullish",
                "reliability": "medium",
                "description": "底部支撑强劲，可能反弹"
            })
        
        # 5. 射击之星
        if CandlestickPatternTool.is_shooting_star(curr_open, curr_close, curr_high, curr_low):
            patterns_found.append({
                "name": "射击之星 (Shooting Star)",
                "type": "reversal",
                "signal": "bearish",
                "reliability": "medium",
                "description": "顶部压力明显，可能回调"
            })
        
        # 6. 早晨之星（需要 3 天数据）
        if len(kline_data) >= 3 and CandlestickPatternTool.is_morning_star(kline_data):
            patterns_found.append({
                "name": "早晨之星 (Morning Star)",
                "type": "reversal",
                "signal": "bullish",
                "reliability": "high",
                "description": "底部反转信号，由大阴、十字星、大阳组成"
            })
        
        # 7. 黄昏之星（需要 3 天数据）
        if len(kline_data) >= 3 and CandlestickPatternTool.is_evening_star(kline_data):
            patterns_found.append({
                "name": "黄昏之星 (Evening Star)",
                "type": "reversal",
                "signal": "bearish",
                "reliability": "high",
                "description": "顶部反转信号，由大阳、十字星、大阴组成"
            })
        
        # 返回最重要的形态（优先级：吞没 > 三星 > 锤子/射击 > 十字星）
        if patterns_found:
            # 按可靠性排序
            priority_map = {"high": 3, "medium": 2, "low": 1}
            patterns_found.sort(key=lambda x: priority_map.get(x["reliability"], 0), reverse=True)
            return patterns_found[0]
        
        # 没有发现明显形态
        return {
            "pattern_name": "无特殊形态",
            "pattern_type": None,
            "signal": None,
            "reliability": None,
            "description": "未检测到明显的 K 线形态"
        }
