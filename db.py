"""
db.py - 数据库连接封装

使用 SQLAlchemy 创建 MySQL 连接池，提供统一的查询接口。
app.py 通过 import db 然后调用 query() 执行所有 SQL 查询。
"""

import pandas as pd
from sqlalchemy import create_engine

# ---------------------------------------------------------------------------
# 数据库连接配置
# ---------------------------------------------------------------------------
DB_URL = "mysql+mysqlconnector://root:123456@localhost/northwind?charset=utf8mb4"

# 创建连接池（连接池复用，避免每次查询都新建连接）
engine = create_engine(
    DB_URL,
    pool_recycle=3600,    # 连接 1 小时后自动刷新，防止 MySQL 超时断开
    pool_pre_ping=True,  # 每次使用前检测连接是否有效
)

# ---------------------------------------------------------------------------
# 公共函数
# ---------------------------------------------------------------------------
def query(sql, params=None):
    """
    执行 SQL SELECT 查询，返回 pandas DataFrame。

    参数:
        sql: SQL 查询字符串（可以是多行字符串）
        params: 可选，查询参数（默认 None）
    返回:
        pandas.DataFrame 查询结果
    """
    with engine.connect() as conn:
        df = pd.read_sql_query(sql, conn, params=params)
        return df