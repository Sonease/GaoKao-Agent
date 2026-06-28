# -*- coding: utf-8 -*-
"""
高考志愿数据服务层 — 数据库连接模块
支持 SQLite（本地）和 已有 gaokao2025.sqlite 的兼容
"""

import sqlite3
import os
from datetime import datetime


class DBConn:
    """数据库连接类，兼容 gaokao2025 的 DBConn 接口"""

    conn = None
    db_path = None

    def __init__(self, db_path=None):
        """初始化数据库连接

        Args:
            db_path: 数据库文件路径。默认使用 data/gaokao2025.sqlite
                     如果不存在则自动创建并初始化schema
        """
        if db_path is None:
            # 默认路径：gaokao-data-service/data/gaokao2025.sqlite
            script_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            db_path = os.path.join(script_dir, "data", "gaokao2025.sqlite")

        self.db_path = db_path

        # 确保目录存在
        os.makedirs(os.path.dirname(db_path), exist_ok=True)

        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row  # 支持按列名访问

    def execSql(self, sqlstr):
        """执行SQL（INSERT/UPDATE/DELETE）"""
        curs = self.conn.cursor()
        curs.execute(sqlstr)
        self.conn.commit()
        curs.close()

    def execQuery(self, sqlstr, params=None):
        """执行查询SQL，返回列表"""
        curs = self.conn.cursor()
        if params:
            curs.execute(sqlstr, params)
        else:
            curs.execute(sqlstr)
        rows = curs.fetchall()
        curs.close()
        return rows

    def execQueryDict(self, sqlstr, params=None):
        """执行查询SQL，返回字典列表"""
        curs = self.conn.cursor()
        if params:
            curs.execute(sqlstr, params)
        else:
            curs.execute(sqlstr)
        columns = [desc[0] for desc in curs.description] if curs.description else []
        rows = curs.fetchall()
        curs.close()
        return [dict(zip(columns, row)) for row in rows]

    def execSqlWithParams(self, sqlstr, params):
        """带参数的安全SQL执行"""
        curs = self.conn.cursor()
        curs.execute(sqlstr, params)
        self.conn.commit()
        curs.close()

    def execMany(self, sqlstr, params_list):
        """批量执行SQL"""
        curs = self.conn.cursor()
        curs.executemany(sqlstr, params_list)
        self.conn.commit()
        curs.close()

    def tableExists(self, table_name):
        """检查表是否存在"""
        result = self.execQuery(
            "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
            (table_name,)
        )
        return len(result) > 0

    def initSchema(self, schema_path=None):
        """初始化数据库Schema

        Args:
            schema_path: schema.sql文件路径。默认使用 db/schema.sql
        """
        if schema_path is None:
            script_dir = os.path.dirname(os.path.abspath(__file__))
            schema_path = os.path.join(script_dir, "schema.sql")

        with open(schema_path, 'r', encoding='utf-8') as f:
            schema_sql = f.read()

        # 使用 executescript 处理包含多行语句的完整SQL
        try:
            self.conn.executescript(schema_sql)
            self.conn.commit()
        except Exception as e:
            # 表已存在等错误可以忽略
            if 'already exists' not in str(e).lower():
                print(f"Schema执行警告: {str(e)[:100]}")

        print(f"数据库Schema初始化完成: {self.db_path}")

    def insertOrReplace(self, table_name, data_dict):
        """插入或替换记录

        Args:
            table_name: 表名
            data_dict: 数据字典
        """
        columns = list(data_dict.keys())
        placeholders = ['?' for _ in columns]
        values = [data_dict[c] for c in columns]

        sql = f"INSERT OR REPLACE INTO {table_name} ({','.join(columns)}) VALUES ({','.join(placeholders)})"
        self.execSqlWithParams(sql, values)

    def close(self):
        """关闭数据库连接"""
        if self.conn:
            self.conn.close()


# 测试代码
if __name__ == '__main__':
    db = DBConn()
    db.initSchema()
    print(f"数据库路径: {db.db_path}")

    # 检查核心表
    for table in ['major_group_score', 'sino_foreign_program', 'overseas_university', 'study_abroad_path']:
        exists = db.tableExists(table)
        print(f"  表 {table}: {'✓ 存在' if exists else '✗ 不存在'}")

    db.close()
