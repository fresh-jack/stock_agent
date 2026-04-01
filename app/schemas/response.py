from typing import List, Dict, Any, Optional
from pydantic import BaseModel


class TALine(BaseModel):
    """均线数据"""
    ma5: Optional[float] = None
    ma10: Optional[float] = None
    ma20: Optional[float] = None


class VolumeLine(BaseModel):
    """成交量均线数据"""
    vol5: Optional[float] = None


class OscillatorIndicators(BaseModel):
    """震荡指标"""
    macd: Optional[float] = None  # MACD 值（快线 - 慢线）
    signal: Optional[float] = None  # 信号线（DEA）
    histogram: Optional[float] = None  # MACD 柱状图
    rsi: Optional[float] = None  # RSI(6) 相对强弱指标


class CandlestickPattern(BaseModel):
    """K 线形态"""
    pattern_name: Optional[str] = None  # 形态名称
    pattern_type: Optional[str] = None  # 类型：reversal（反转）, continuation（延续）
    signal: Optional[str] = None  # bullish（看涨）, bearish（看跌）, neutral（中性）
    reliability: Optional[str] = None  # high（高）, medium（中）, low（低）
    description: Optional[str] = None  # 形态描述


class TrendSignal(BaseModel):
    """趋势信号"""
    signal: str  # "bullish"（看涨）, "bearish"（看跌）, "neutral"（中性）
    strength: str  # "strong"（强）, "moderate"（中等）, "weak"（弱）
    description: str  # 文字描述


class TAAnalysisResult(BaseModel):
    """技术指标分析结果"""
    stock_code: str
    trade_date: Optional[str] = None
    
    # 价格均线
    lines: TALine
    
    # 成交量均线
    volume: VolumeLine
    
    # 震荡指标
    oscillators: OscillatorIndicators
    
    # K 线形态
    candlestick_pattern: CandlestickPattern
    
    # 当前价格
    current_price: float
    
    # 趋势判断
    trend: TrendSignal
    
    # 原始 K 线数据（最近一条）
    latest_kline: Optional[Dict[str, Any]] = None
    
    # 分析时间戳
    analysis_time: str
