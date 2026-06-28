# -*- coding: utf-8 -*-
"""
数据校验引擎 — 多源交叉验证
1. 百度API数据 vs 第三方Excel汇总
2. 内部一致性检查
3. 置信度标注
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db.db_conn import DBConn
from service.query import DataQueryService


class DataValidator:
    """数据校验器"""

    def __init__(self, db_path=None):
        self.db = DBConn(db_path)
        self.issues = []

    def validate_province(self, province):
        """对指定省份做全量校验"""
        print(f"\n=== 数据校验: {province} ===")

        # 1. 年份完整性
        self._check_year_completeness(province)

        # 2. 位次合理性
        self._check_rank_consistency(province)

        # 3. 重复记录
        self._check_duplicates(province)

        # 4. 缺失选科信息
        self._check_missing_subject(province)

        # 5. 院校层次完整性
        self._check_tier_completeness(province)

        # 6. 招生计划补全与风险闭环
        self._check_plan_quality(province)

        # 7. 常见位次覆盖
        self._check_rank_coverage(province)

        # 8. 三年趋势缺口诊断
        self._check_three_year_gap_diagnostics(province)

        # 9. 中外合作办学核验状态
        self._check_sino_foreign_quality(province)

        return self.issues

    def _check_year_completeness(self, province):
        """检查三年数据完整性"""
        sql = """
            SELECT legalName, majorGroup,
                   GROUP_CONCAT(year ORDER BY year) as years_covered,
                   COUNT(*) as year_count
            FROM major_group_score
            WHERE province = ?
            GROUP BY legalName, majorGroup
        """
        rows = self.db.execQueryDict(sql, (province,))
        missing_years = []
        expected_years = {'2022', '2023', '2024'}

        for row in rows:
            covered = set(row['years_covered'].split(','))
            missing = expected_years - covered
            if missing:
                missing_years.append({
                    'legalName': row['legalName'],
                    'majorGroup': row['majorGroup'],
                    'missing_years': list(missing),
                    'type': 'year_gap'
                })

        issue_count = len(missing_years)
        self.issues.append({
            'check': '三年完整性',
            'total': len(rows),
            'issues': issue_count,
            'detail': f'{issue_count}个专业组缺少年份数据'
        })
        print(f"  [三年完整性] {len(rows)}个专业组, {issue_count}个缺少年份")
        return missing_years

    def _check_rank_consistency(self, province):
        """检查位次趋势一致性"""
        sql = """
            SELECT legalName, majorGroup,
                   MAX(CASE WHEN year='2022' THEN CAST(minScoreOrder AS INTEGER) END) as rank_2022,
                   MAX(CASE WHEN year='2023' THEN CAST(minScoreOrder AS INTEGER) END) as rank_2023,
                   MAX(CASE WHEN year='2024' THEN CAST(minScoreOrder AS INTEGER) END) as rank_2024
            FROM major_group_score
            WHERE province = ?
            GROUP BY legalName, majorGroup
            HAVING rank_2023 IS NOT NULL AND rank_2024 IS NOT NULL
        """
        rows = self.db.execQueryDict(sql, (province,))
        anomalies = []

        for row in rows:
            r22, r23, r24 = row.get('rank_2022'), row.get('rank_2023'), row.get('rank_2024')
            if r24 and r23:
                # 位次波动超过30%标记异常
                change = abs(r24 - r23) / max(r23, 1)
                if change > 0.3:
                    anomalies.append({
                        'legalName': row['legalName'],
                        'majorGroup': row['majorGroup'],
                        'rank_2023': r23,
                        'rank_2024': r24,
                        'change_pct': f'{change*100:.1f}%',
                        'type': 'rank_spike'
                    })

        self.issues.append({
            'check': '位次合理性',
            'total': len(rows),
            'issues': len(anomalies),
            'detail': f'{len(anomalies)}个专业组位次波动超过30%'
        })
        print(f"  [位次合理性] {len(rows)}个专业组, {len(anomalies)}个异常波动")
        return anomalies

    def _check_duplicates(self, province):
        """检查重复记录"""
        sql = """
            SELECT legalName, majorGroup, province, year, COUNT(*) as cnt
            FROM major_group_score
            WHERE province = ?
            GROUP BY legalName, majorGroup, province, year
            HAVING cnt > 1
        """
        rows = self.db.execQueryDict(sql, (province,))

        self.issues.append({
            'check': '重复记录',
            'issues': len(rows),
            'detail': f'{len(rows)}组重复记录' if rows else '无重复'
        })
        print(f"  [重复记录] {len(rows)}组")

    def _check_missing_subject(self, province):
        """检查选科要求缺失"""
        sql = """
            SELECT COUNT(*) as cnt FROM major_group_score
            WHERE province = ? AND (subjectRequirement IS NULL OR subjectRequirement = '')
        """
        rows = self.db.execQueryDict(sql, (province,))
        cnt = rows[0]['cnt'] if rows else 0

        total = self.db.execQuery("SELECT COUNT(*) FROM major_group_score WHERE province=?",
                                   (province,))[0][0]

        self.issues.append({
            'check': '选科信息',
            'issues': cnt,
            'total': total,
            'detail': f'{cnt}/{total}条缺少选科要求'
        })
        print(f"  [选科信息] {cnt}/{total}条缺少选科要求")

    def _check_tier_completeness(self, province):
        """检查院校层次标注"""
        sql = """
            SELECT COUNT(*) as cnt FROM major_group_score
            WHERE province = ? AND (college_tier IS NULL OR college_tier = '')
        """
        rows = self.db.execQueryDict(sql, (province,))
        cnt = rows[0]['cnt'] if rows else 0

        self.issues.append({
            'check': '院校层次',
            'issues': cnt,
            'detail': f'{cnt}条缺少院校层次标注'
        })
        print(f"  [院校层次] {cnt}条缺失")

    def _check_plan_quality(self, province):
        """检查招生计划补全率；未知计划不能判为无风险。"""
        service = DataQueryService(self.db.db_path)
        try:
            report = service.get_plan_quality_report(province=province)
        finally:
            service.db.close()

        unknown = report['unknown_count']
        self.issues.append({
            'check': '招生计划风险',
            'total': report['total'],
            'issues': unknown,
            'detail': report['message']
        })
        print(
            f"  [招生计划风险] 已核验变化 {report['change_count']}/{report['total']} 条, "
            f"待确认 {unknown} 条, >20%风险 {report['high_risk_count']} 条"
        )
        if unknown:
            print("    招生计划待确认 [无来源]，不得将计划变化风险判为通过")

    def _check_rank_coverage(self, province):
        """检查典型位次段是否能返回可分档专业组。"""
        service = DataQueryService(self.db.db_path)
        try:
            report = service.get_rank_coverage_report(
                province=province,
                year='2024',
                curriculum='3+1+2物理',
                subject_combination='物理+化学+生物',
                ranks=[500, 5000, 15000, 30000, 60000, 100000],
            )
        finally:
            service.db.close()

        gaps = [r for r in report if r['status'] != 'ok']
        self.issues.append({
            'check': '常见位次覆盖',
            'total': len(report),
            'issues': len(gaps),
            'detail': f"{len(gaps)}个位次段无法返回可分档专业组"
        })
        print("  [常见位次覆盖] 广东物理类 2024 / 物化生:")
        for row in report:
            bands = ', '.join(f"{k}:{v}" for k, v in sorted(row['bands'].items())) or '无'
            marker = 'OK' if row['status'] == 'ok' else '缺口'
            print(f"    {row['rank']}: {row['result_count']}条 | {bands} | {marker}")

    def _check_three_year_gap_diagnostics(self, province):
        """Print top-level diagnostics for groups missing three-year data."""
        service = DataQueryService(self.db.db_path)
        try:
            diagnostics = service.get_three_year_gap_diagnostics(province)
            trend_report = service.get_trend_quality_report(province)
        finally:
            service.db.close()

        by_reason = {}
        by_action = {}
        for item in diagnostics:
            by_reason[item['reason']] = by_reason.get(item['reason'], 0) + 1
            by_action[item['action']] = by_action.get(item['action'], 0) + 1
        self.issues.append({
            'check': 'three_year_gap_diagnostics',
            'total': len(diagnostics),
            'issues': len(diagnostics),
            'detail': {
                'reasons': by_reason,
                'actions': by_action,
                'trend_status': trend_report.get('by_status', {}),
                'biennial_pattern': trend_report.get('by_biennial_pattern', {}),
            },
        })
        print(f"  [三年趋势可用性] {trend_report['total']}个专业组")
        for status, count in sorted(trend_report.get('by_status', {}).items()):
            print(f"    {status}: {count}")
        print(f"    疑似大小年: {trend_report.get('biennial_risk_count', 0)}")
        if trend_report.get('insufficient_count'):
            print("    三年趋势数据不足的专业组必须输出: 数据不足/待确认 [无来源]")

        print(f"  [三年缺年诊断] {len(diagnostics)}个缺失年份单元")
        for reason, count in sorted(by_reason.items(), key=lambda kv: kv[1], reverse=True):
            print(f"    {reason}: {count}")
        if by_action:
            print("    可执行动作:")
            for action, count in sorted(by_action.items(), key=lambda kv: kv[1], reverse=True):
                print(f"      - {action}: {count}")
        for item in diagnostics[:5]:
            missing = item.get('missing_year')
            covered = ','.join(item.get('years_covered') or []) or '无'
            print(
                f"    样例: {item['legalName']} {item['majorGroup']} "
                f"缺{missing}，已覆盖{covered}；{item['risk']}；{item['action']}"
            )

    def _check_sino_foreign_quality(self, province):
        """Check whether sino-foreign seed data is manually verified."""
        service = DataQueryService(self.db.db_path)
        try:
            report = service.get_sino_foreign_quality_report(province)
        finally:
            service.db.close()

        self.issues.append({
            'check': '中外合办核验',
            'total': report['total'],
            'issues': report['pending_count'],
            'detail': report['message'],
        })
        print(
            f"  [中外合办核验] 已核验 {report['verified_count']}/{report['total']} 条, "
            f"待核验 {report['pending_count']} 条, 缺来源 {report['missing_source_count']} 条"
        )
        if report['pending_count']:
            print("    中外合办项目不得作为已核验事实交付；需逐项标注待确认 [无来源]")

    def cross_validate_with_third_party(self, province, year, third_party_data=None):
        """与第三方数据源交叉校验（预留接口）

        Args:
            province: 省份
            year: 年份
            third_party_data: 第三方数据 [{legalName, majorGroup, minScore, minScoreOrder}, ...]
        """
        if not third_party_data:
            print("  (无第三方校验数据，跳过)")
            return []

        mismatches = []
        for tp in third_party_data:
            db_records = self.db.execQueryDict(
                """SELECT minScore, minScoreOrder FROM major_group_score
                   WHERE legalName=? AND majorGroup=? AND province=? AND year=?""",
                (tp['legalName'], tp['majorGroup'], province, str(year))
            )
            if db_records:
                db_score = int(db_records[0]['minScore'])
                tp_score = int(tp['minScore'])
                if abs(db_score - tp_score) > 5:
                    mismatches.append({
                        'legalName': tp['legalName'],
                        'majorGroup': tp['majorGroup'],
                        'db_score': db_score,
                        'tp_score': tp_score,
                        'diff': abs(db_score - tp_score)
                    })

        self.issues.append({
            'check': '第三方交叉校验',
            'checks': len(third_party_data),
            'mismatches': len(mismatches),
            'detail': f'{len(mismatches)}条数据与第三方差异>5分'
        })
        print(f"  [第三方交叉校验] {len(mismatches)}/{len(third_party_data)}条不匹配")
        return mismatches

    def generate_report(self, province=None):
        """生成数据质量报告"""
        print(f"\n{'='*60}")
        print("数据质量报告")
        print(f"{'='*60}")

        # 汇总统计
        total_groups = self.db.execQuery(
            "SELECT COUNT(*) FROM major_group_score")[0][0]
        total_provinces = self.db.execQuery(
            "SELECT COUNT(DISTINCT province) FROM major_group_score")[0][0]
        total_schools = self.db.execQuery(
            "SELECT COUNT(DISTINCT legalName) FROM major_group_score")[0][0]

        print(f"\n总量统计:")
        print(f"  院校数: {total_schools}")
        print(f"  省份数: {total_provinces}")
        print(f"  专业组记录: {total_groups}")

        # 来源分布
        sources = self.db.execQueryDict(
            "SELECT source, COUNT(*) as cnt FROM major_group_score GROUP BY source")
        print(f"\n数据来源:")
        for s in sources:
            print(f"  {s['source']}: {s['cnt']}条")

        # 置信度分布
        try:
            conf = self.db.execQueryDict(
                "SELECT confidence, COUNT(*) as cnt FROM major_group_score GROUP BY confidence")
            print(f"\n置信度分布:")
            for c in conf:
                print(f"  {c['confidence']}: {c['cnt']}条")
        except Exception:
            pass

        return {
            'total_groups': total_groups,
            'total_provinces': total_provinces,
            'total_schools': total_schools,
            'sources': sources
        }

    def close(self):
        self.db.close()


# ============================================================
# CLI
# ============================================================

def main():
    import argparse
    parser = argparse.ArgumentParser(description='数据校验')
    parser.add_argument('--province', default=None, help='校验省份')
    parser.add_argument('--all', action='store_true', help='校验所有省份')
    parser.add_argument('--report', action='store_true', help='仅生成质量报告')
    parser.add_argument('--db', default=None, help='数据库路径')
    args = parser.parse_args()

    validator = DataValidator(args.db)

    if args.report:
        validator.generate_report()
    elif args.all:
        provinces = validator.db.execQuery(
            "SELECT DISTINCT province FROM major_group_score")
        for (p,) in provinces:
            validator.validate_province(p)
        validator.generate_report()
    elif args.province:
        validator.validate_province(args.province)
    else:
        validator.generate_report()

    validator.close()


if __name__ == '__main__':
    main()
