import akshare as ak
import os
from typing import List, Dict, Any
from app.repository.stock_repository import stock_repository
from app.logger.logger import log_info, log_error
from app.tools.ta_analysis_tool import TAAnalysisTool
from app.schemas.response import TAAnalysisResult

# 禁用代理，直连东方财富网
os.environ['HTTP_PROXY'] = ''
os.environ['HTTPS_PROXY'] = ''


class StockService:

    def get_recent_kline(self, stock_code: str, days: int = 30):
        """获取最近 N 天的 K 线数据，优先从缓存读取"""

        # 1️⃣ 查 Redis
        cache_data = stock_repository.get_kline_cache(stock_code)
        if cache_data:
            return cache_data

        # 2️⃣ 查 MySQL
        db_data = stock_repository.get_kline_last_n_days(stock_code, days)
        if db_data and len(db_data) >= days:
            stock_repository.set_kline_cache(stock_code, db_data)
            return db_data

        # 3️⃣ 调 akshare 拉数据
        try:
            log_info("fetch_kline_from_akshare", stock_code=stock_code)

            df = ak.stock_zh_a_hist(
                symbol=stock_code,
                period="daily",
                adjust=""
            )

            if df is None or df.empty:
                log_error("akshare_return_empty", stock_code=stock_code)
                return []

            df = df.tail(days)

            rows = []
            for _, row in df.iterrows():
                rows.append({
                    "trade_date": row["日期"],
                    "open": row["开盘"],
                    "high": row["最高"],
                    "low": row["最低"],
                    "close": row["收盘"],
                    "volume": row["成交量"],
                    "amount": row["成交额"]
                })

            # 入库
            stock_repository.insert_kline_batch(stock_code, rows)

            # 再查一次最新数据
            db_data = stock_repository.get_kline_last_n_days(stock_code, days)

            # 写缓存
            stock_repository.set_kline_cache(stock_code, db_data)

            return db_data
        except Exception as e:
            log_error("get_kline_failed", stock_code=stock_code, error=str(e))
            raise
    
    def analyze_technical_indicators(self, stock_code: str, days: int = 60) -> TAAnalysisResult:
        """
        技术指标分析
        
        Args:
            stock_code: 股票代码
            days: 获取的天数
            
        Returns:
            TAAnalysisResult: 技术指标分析结果
        """
        try:
            # 获取 K 线数据
            kline_data = self.get_recent_kline(stock_code, days)
            
            if not kline_data or len(kline_data) == 0:
                raise ValueError(f"未获取到股票 {stock_code} 的 K 线数据")
            
            # 使用 TA 工具进行分析
            analysis_result = TAAnalysisTool.analyze_klines(
                stock_code=stock_code,
                kline_data=kline_data
            )
            
            # 转换为 Pydantic 模型
            result = TAAnalysisResult(
                stock_code=analysis_result["stock_code"],
                trade_date=analysis_result["trade_date"],
                current_price=analysis_result["current_price"],
                lines={
                    "ma5": analysis_result["lines"]["ma5"],
                    "ma10": analysis_result["lines"]["ma10"],
                    "ma20": analysis_result["lines"]["ma20"]
                },
                volume={
                    "vol5": analysis_result["volume"]["vol5"]
                },
                oscillators={
                    "macd": analysis_result["oscillators"]["macd"],
                    "signal": analysis_result["oscillators"]["signal"],
                    "histogram": analysis_result["oscillators"]["histogram"],
                    "rsi": analysis_result["oscillators"]["rsi"]
                },
                candlestick_pattern={
                    "pattern_name": analysis_result["candlestick_pattern"]["pattern_name"],
                    "pattern_type": analysis_result["candlestick_pattern"]["pattern_type"],
                    "signal": analysis_result["candlestick_pattern"]["signal"],
                    "reliability": analysis_result["candlestick_pattern"]["reliability"],
                    "description": analysis_result["candlestick_pattern"]["description"]
                },
                trend={
                    "signal": analysis_result["trend"]["signal"],
                    "strength": analysis_result["trend"]["strength"],
                    "description": analysis_result["trend"]["description"]
                },
                latest_kline=analysis_result["latest_kline"],
                analysis_time=analysis_result["analysis_time"]
            )
            
            log_info("technical_analysis_completed", stock_code=stock_code)
            return result
            
        except Exception as e:
            log_error("technical_analysis_failed", stock_code=stock_code, error=str(e))
            raise


stock_service = StockService()