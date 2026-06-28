# -*- coding: utf-8 -*-
"""
增量更新调度器 — 定时检测数据变化并增量同步
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db.db_conn import DBConn
from datetime import datetime


class IncrementalUpdater:
    """增量更新管理器"""

    def __init__(self, db_path=None):
        self.db = DBConn(db_path)

    def get_last_update_time(self, domain, province=None):
        """获取上次更新时间"""
        conditions = ["domain = ?"]
        params = [domain]
        if province:
            conditions.append("source_url LIKE ?")
            params.append(f"%{province}%")

        where = " AND ".join(conditions)
        rows = self.db.execQueryDict(
            f"""SELECT MAX(finished_at) as last_update
                FROM data_source_log
                WHERE {where}""",
            params
        )
        return rows[0]['last_update'] if rows and rows[0]['last_update'] else None

    def detect_changes(self, domain, province, year):
        """检测数据变化（对比已有数据和最新API返回）

        简化实现：对比记录数变化
        """
        # 当前记录数
        current = self.db.execQuery(
            """SELECT COUNT(*) FROM major_group_score
               WHERE province=? AND year=?""",
            (province, str(year))
        )[0][0]

        print(f"  [{province}] {year}年: 当前{current}条记录")
        return current

    def mark_updated(self, domain, table, province, record_count):
        """标记更新完成"""
        if self.db.tableExists('data_source_log'):
            self.db.execSqlWithParams(
                """INSERT INTO data_source_log
                   (domain, table_name, source_type, source_url,
                    record_count, status, started_at, finished_at)
                   VALUES (?, ?, 'incremental', ?, ?, 'success',
                           datetime('now'), datetime('now'))""",
                (domain, table, f"省份={province}", record_count)
            )

    def get_stale_data_summary(self):
        """获取需要更新的过期数据概览"""
        print("\n=== 数据时效性检查 ===")

        # 按省份+年份的最新记录统计
        rows = self.db.execQueryDict("""
            SELECT province, year, COUNT(*) as cnt,
                   MAX(updated_at) as last_update
            FROM major_group_score
            GROUP BY province, year
            ORDER BY year DESC, province
        """)

        current_year = str(datetime.now().year)
        stale = []

        for row in rows:
            age = "未知"
            if row['last_update']:
                try:
                    update_date = datetime.strptime(
                        row['last_update'][:10], '%Y-%m-%d')
                    days_ago = (datetime.now() - update_date).days
                    age = f"{days_ago}天前"
                except Exception:
                    pass

            is_current = row['year'] == current_year
            marker = "⚠ 过期" if (not is_current and row['year'] < current_year) else ""
            status = f"{row['province']} {row['year']}年: {row['cnt']}条 | 更新: {age} {marker}"
            print(f"  {status}")

            if not is_current:
                stale.append(row)

        return stale

    def close(self):
        self.db.close()


def main():
    import argparse
    parser = argparse.ArgumentParser(description='增量更新调度')
    parser.add_argument('--check', action='store_true', help='检查数据时效性')
    parser.add_argument('--db', default=None, help='数据库路径')
    args = parser.parse_args()

    updater = IncrementalUpdater(args.db)

    if args.check:
        stale = updater.get_stale_data_summary()
        if stale:
            print(f"\n⚠ {len(stale)}条过期数据，建议运行完整爬取更新")
        else:
            print("\n✓ 所有数据为当前年份")

    updater.close()


if __name__ == '__main__':
    main()
