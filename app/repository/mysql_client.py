import pymysql
from app.config import settings
from app.logger.logger import log_info, log_error


class MySQLClient:

    def __init__(self):
        self.connection = None
        self._connect()

    def _connect(self):
        """内部连接方法"""
        try:
            self.connection = pymysql.connect(
                host=settings.MYSQL_HOST,
                port=settings.MYSQL_PORT,
                user=settings.MYSQL_USER,
                password=settings.MYSQL_PASSWORD,
                database=settings.MYSQL_DB,
                cursorclass=pymysql.cursors.DictCursor,
                autocommit=True
            )
            log_info("mysql_connected")
        except Exception as e:
            log_error("mysql_connection_failed", error=str(e))
            raise

    def get_connection(self):
        """获取连接，如果连接断开则重连"""
        if not self.connection:
            self._connect()
        return self.connection

    def close(self):
        """关闭连接"""
        if self.connection:
            self.connection.close()
            self.connection = None
            log_info("mysql_disconnected")


mysql_client = MySQLClient()