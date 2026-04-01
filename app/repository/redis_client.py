import redis
from app.config import settings
from app.logger.logger import log_info, log_error


class RedisClient:

    def __init__(self):
        self.client = None
        self._connect()

    def _connect(self):
        """内部连接方法"""
        try:
            self.client = redis.Redis(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT,
                decode_responses=True,
                encoding='utf-8'
            )
            self.client.ping()
            log_info("redis_connected")
        except Exception as e:
            log_error("redis_connection_failed", error=str(e))
            raise

    def get_client(self):
        """获取 Redis 客户端，如果连接断开则重连"""
        if not self.client:
            self._connect()
        return self.client

    def close(self):
        """关闭连接"""
        if self.client:
            self.client.close()
            self.client = None
            log_info("redis_disconnected")


redis_client = RedisClient()