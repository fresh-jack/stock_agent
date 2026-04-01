import akshare as ak
import os
from app.repository.stock_repository import stock_repository
from app.logger.logger import log_info, log_error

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


stock_service = StockService()