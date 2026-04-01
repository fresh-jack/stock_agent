import json
from datetime import datetime
from app.repository.mysql_client import mysql_client
from app.repository.redis_client import redis_client
from app.logger.logger import log_info


class StockRepository:

    CACHE_PREFIX = "stock-agent:kline:"

    def __init__(self):
        self.mysql = mysql_client.get_connection()
        self.redis = redis_client.get_client()

    # =========================
    # MySQL 部分
    # =========================

    def insert_kline_batch(self, stock_code: str, rows: list):
        """批量插入 K 线数据到 MySQL"""
        sql = """
        INSERT INTO stock_kline_daily
        (stock_code, trade_date, open, high, low, close, volume, amount)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
        ON DUPLICATE KEY UPDATE
            open=VALUES(open),
            high=VALUES(high),
            low=VALUES(low),
            close=VALUES(close),
            volume=VALUES(volume),
            amount=VALUES(amount)
        """

        try:
            with self.mysql.cursor() as cursor:
                data = [
                    (
                        stock_code,
                        row["trade_date"],
                        row["open"],
                        row["high"],
                        row["low"],
                        row["close"],
                        row["volume"],
                        row["amount"]
                    )
                    for row in rows
                ]
                cursor.executemany(sql, data)

            log_info("kline_batch_inserted", stock_code=stock_code, count=len(rows))
        except Exception as e:
            log_error("kline_batch_insert_failed", stock_code=stock_code, error=str(e))
            raise

    def get_kline_last_n_days(self, stock_code: str, n: int = 30):
        """从 MySQL 获取最近 N 天的 K 线数据"""
        sql = """
        SELECT * FROM stock_kline_daily
        WHERE stock_code=%s
        ORDER BY trade_date DESC
        LIMIT %s
        """

        try:
            with self.mysql.cursor() as cursor:
                cursor.execute(sql, (stock_code, n))
                result = cursor.fetchall()

            result = list(reversed(result))

            # 统一转换日期
            for row in result:
                if row.get("trade_date"):
                    row["trade_date"] = row["trade_date"].strftime("%Y-%m-%d")

            return result
        except Exception as e:
            log_info("get_kline_from_db_failed", stock_code=stock_code, error=str(e))
            raise

    # =========================
    # Redis 部分
    # =========================

    def get_kline_cache(self, stock_code: str):
        """从 Redis 获取 K 线缓存"""
        try:
            key = self.CACHE_PREFIX + stock_code
            data = self.redis.get(key)

            if data:
                log_info("kline_cache_hit", stock_code=stock_code)
                return json.loads(data)

            log_info("kline_cache_miss", stock_code=stock_code)
            return None
        except Exception as e:
            log_info("get_kline_cache_failed", stock_code=stock_code, error=str(e))
            return None

    def set_kline_cache(self, stock_code: str, data: list, ttl=600):
        """设置 K 线数据到 Redis 缓存"""
        try:
            key = self.CACHE_PREFIX + stock_code

            # 统一把 date 转成字符串
            serialized_data = []
            for row in data:
                new_row = dict(row)
                if "trade_date" in new_row and new_row["trade_date"]:
                    new_row["trade_date"] = new_row["trade_date"].strftime("%Y-%m-%d")
                serialized_data.append(new_row)

            self.redis.setex(key, ttl, json.dumps(serialized_data))
            log_info("kline_cache_set", stock_code=stock_code, ttl=ttl)
        except Exception as e:
            log_info("set_kline_cache_failed", stock_code=stock_code, error=str(e))


stock_repository = StockRepository()