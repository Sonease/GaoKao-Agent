# -*- coding: utf-8 -*-
"""
高考志愿数据服务层 — 统一查询接口
提供三大数据域的结构化查询能力
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db.db_conn import DBConn


SUBJECTS = ["物理", "历史", "化学", "生物", "政治", "思想政治", "地理"]
TREND_YEARS = ['2022', '2023', '2024']
TREND_STABLE_THRESHOLD = 0.05
CURRICULUM_ALIASES = {
    "3+1+2物理": ["3+1+2物理", "物理类"],
    "物理类": ["3+1+2物理", "物理类"],
    "3+1+2历史": ["3+1+2历史", "历史类"],
    "历史类": ["3+1+2历史", "历史类"],
    "3+3综合": ["3+3综合", "综合类"],
    "综合类": ["3+3综合", "综合类"],
}


def normalize_curriculum(curriculum):
    """Return the canonical external curriculum label."""
    if curriculum in ("物理类", "3+1+2物理"):
        return "3+1+2物理"
    if curriculum in ("历史类", "3+1+2历史"):
        return "3+1+2历史"
    if curriculum in ("综合类", "3+3综合"):
        return "3+3综合"
    return curriculum


def curriculum_values(curriculum):
    """Return DB-compatible aliases for a curriculum query value."""
    if not curriculum:
        return []
    return CURRICULUM_ALIASES.get(curriculum, [curriculum])


def parse_subjects(subject_combination):
    if not subject_combination:
        return []
    normalized = (subject_combination
                  .replace("，", "+")
                  .replace(",", "+")
                  .replace("、", "+")
                  .replace("/", "+")
                  .replace(" ", ""))
    subjects = []
    for subject in normalized.split("+"):
        if not subject:
            continue
        subjects.append("政治" if subject == "思想政治" else subject)
    return subjects


def is_subject_compatible(requirement, candidate_subjects):
    if not requirement:
        return True

    text = str(requirement).strip()
    if text in ("不限", "无要求", "不提科目要求"):
        return True

    candidate = set("政治" if s == "思想政治" else s for s in candidate_subjects)
    required = []
    for subject in SUBJECTS:
        normalized_subject = "政治" if subject == "思想政治" else subject
        if subject in text and normalized_subject not in required:
            required.append(normalized_subject)

    return all(subject in candidate for subject in required)


def build_rank_windows(rank):
    return {
        "rush": (max(1, int(rank * 0.85)), int(rank * 1.00)),
        "match": (max(1, int(rank * 0.95)), int(rank * 1.15)),
        "safe": (int(rank * 1.15), int(rank * 1.40)),
    }


def classify_rank_band(candidate_rank, group_rank):
    if not candidate_rank or not group_rank:
        return None, "待确认", "位次数据待确认 [无来源]"

    ratio = round(group_rank / candidate_rank, 2)
    if 0.85 <= ratio < 1.00:
        band = "冲"
    elif 0.95 <= ratio <= 1.15:
        band = "稳"
    elif 1.15 < ratio <= 1.40:
        band = "保"
    elif ratio > 1.40:
        band = "过保/可能浪费位次"
    else:
        band = "超冲"
    return ratio, band, f"专业组参考位次约为考生位次的 {ratio:.2f} 倍，属于{band}"


def is_confirmed_number(value):
    if value is None:
        return False
    text = str(value).strip()
    if not text or "待确认" in text or "无来源" in text:
        return False
    try:
        float(text)
        return True
    except (TypeError, ValueError):
        return False


def parse_rank_number(value):
    if not is_confirmed_number(value):
        return None
    try:
        return int(float(str(value).strip()))
    except (TypeError, ValueError):
        return None


def analyze_three_year_trend(trend, expected_years=None):
    """Classify minScoreOrder trend only when all expected years are verified."""
    expected_years = [str(y) for y in (expected_years or TREND_YEARS)]
    covered = sorted(str(y) for y in trend.keys())
    missing = [year for year in expected_years if year not in trend]
    rank_series = {}
    invalid_years = []

    for year in expected_years:
        row = trend.get(year) or {}
        rank = parse_rank_number(row.get('minScoreOrder'))
        if rank is None:
            rank_series[year] = "待确认 [无来源]"
            if year in trend:
                invalid_years.append(year)
        else:
            rank_series[year] = rank

    if missing or invalid_years:
        parts = []
        if missing:
            parts.append(f"缺少年份: {','.join(missing)}")
        if invalid_years:
            parts.append(f"位次不可核验年份: {','.join(invalid_years)}")
        reason = "；".join(parts) + "，三年趋势数据不足，不能推断 [无来源]"
        return {
            'trend_status': '数据不足',
            'trend_reason': reason,
            'trend_risk': '待确认 [无来源]',
            'biennial_pattern': '待确认 [无来源]',
            'trend_rank_series': rank_series,
            'trend_years_covered': covered,
            'trend_missing_years': missing,
        }

    ranks = [rank_series[year] for year in expected_years]
    d1 = ranks[1] - ranks[0]
    d2 = ranks[2] - ranks[1]
    avg_rank = max(sum(ranks) / len(ranks), 1)
    max_span_ratio = (max(ranks) - min(ranks)) / avg_rank
    change_1 = d1 / max(ranks[0], 1)
    change_2 = d2 / max(ranks[1], 1)

    reason = (
        f"三年minScoreOrder={expected_years[0]}:{ranks[0]}, "
        f"{expected_years[1]}:{ranks[1]}, {expected_years[2]}:{ranks[2]}；"
        f"相邻变化={d1:+d}/{change_1:+.1%}, {d2:+d}/{change_2:+.1%}"
    )

    if max_span_ratio <= TREND_STABLE_THRESHOLD:
        status = '稳定'
        risk = '三年位次要求整体稳定，仍需结合计划变化和当年招生章程复核'
    elif d1 < 0 and d2 < 0:
        status = '上升'
        risk = '位次要求连续上升，需提高安全边际'
    elif d1 > 0 and d2 > 0:
        status = '下降'
        risk = '位次要求连续下降，但不得假定当年继续下降'
    else:
        status = '波动'
        risk = '三年位次波动，需保守使用'

    if d1 * d2 < 0:
        biennial_pattern = '疑似大小年'
        risk = f"{risk}；存在大小年风险"
    else:
        biennial_pattern = '未见三年交替波动'

    return {
        'trend_status': status,
        'trend_reason': reason,
        'trend_risk': risk,
        'biennial_pattern': biennial_pattern,
        'trend_rank_series': rank_series,
        'trend_years_covered': covered,
        'trend_missing_years': [],
    }


def classify_plan_change(plan_change_percent):
    if not is_confirmed_number(plan_change_percent):
        return "待确认", "招生计划变化待确认 [无来源]"

    change = float(plan_change_percent)
    if abs(change) > 20:
        return "高风险", f"招生计划变化 {change:.2f}%，超过20%，需修正位次预期"
    return "已核验", f"招生计划变化 {change:.2f}%，未超过20%"


class DataQueryService:
    """统一数据查询服务"""

    def __init__(self, db_path=None):
        self.db = DBConn(db_path)

    # ============================================================
    # 1. 国内院校专业组查询
    # ============================================================

    def query_major_groups(self, province, year, rank_range=None,
                           subject_combination=None, tiers=None,
                           batch="本科批", curriculum=None,
                           candidate_rank=None):
        """查询专业组投档线

        Args:
            province: 省份（如"广东"）
            year: 年份（如"2024"）
            rank_range: 位次区间 (min_rank, max_rank)
            subject_combination: 选科组合（如"物理+化学+生物"）
            tiers: 院校层次过滤（如["985", "211"]）
            batch: 批次
            curriculum: 选科类别

        Returns:
            专业组投档线列表
        """
        conditions = ["province = ?", "year = ?"]
        params = [province, str(year)]

        if batch:
            conditions.append("batchName = ?")
            params.append(batch)

        curriculum_aliases = curriculum_values(curriculum)
        if curriculum_aliases:
            placeholders = ", ".join(["?" for _ in curriculum_aliases])
            conditions.append(f"curriculum IN ({placeholders})")
            params.extend(curriculum_aliases)

        if rank_range:
            conditions.append("CAST(minScoreOrder AS INTEGER) BETWEEN ? AND ?")
            params.extend([str(rank_range[0]), str(rank_range[1])])

        if tiers:
            tier_conditions = " OR ".join(["college_tier LIKE ?" for _ in tiers])
            conditions.append(f"({tier_conditions})")
            params.extend([f"%{t}%" for t in tiers])

        where_clause = " AND ".join(conditions)
        sql = f"""
            SELECT
                legalName, college_tier, majorGroup, groupName,
                province, year, curriculum, batchName,
                subjectRequirement, minScore, minScoreOrder,
                avgScore, majorCount, planEnrollNum, prevYearPlanNum,
                planChangePercent, source, source_url, confidence, notes
            FROM major_group_score
            WHERE {where_clause}
            ORDER BY CAST(minScoreOrder AS INTEGER) ASC
        """

        results = self.db.execQueryDict(sql, params)

        if subject_combination:
            candidate_subjects = parse_subjects(subject_combination)
            results = [
                r for r in results
                if is_subject_compatible(r.get('subjectRequirement'), candidate_subjects)
            ]

        if candidate_rank is None and rank_range:
            candidate_rank = int((int(rank_range[0]) + int(rank_range[1])) / 2)

        # 三年趋势附加上下文
        for r in results:
            r['trend'] = self._get_three_year_trend(
                r['legalName'], r['majorGroup'], province)
            r.update(analyze_three_year_trend(r['trend']))
            r['curriculum'] = normalize_curriculum(r.get('curriculum'))
            r['subjectRequirement'] = r.get('subjectRequirement') or "选科要求待确认 [无来源]"

            try:
                group_rank = int(r.get('minScoreOrder') or 0)
            except (TypeError, ValueError):
                group_rank = None
            r['rank_ratio'], r['rank_band'], r['rank_band_reason'] = classify_rank_band(
                candidate_rank, group_rank)

            notes = r.get('notes') or ''
            if not r.get('planEnrollNum'):
                if "招生计划待确认 [无来源]" not in notes:
                    notes = f"{notes}；招生计划待确认 [无来源]" if notes else "招生计划待确认 [无来源]"
                r['planEnrollNum'] = "待确认 [无来源]"
            if not r.get('prevYearPlanNum'):
                r['prevYearPlanNum'] = "待确认 [无来源]"
            if not r.get('planChangePercent'):
                r['planChangePercent'] = "待确认 [无来源]"
            r['plan_change_risk'], r['plan_change_reason'] = classify_plan_change(
                r.get('planChangePercent'))
            if r['trend_missing_years']:
                trend_note = f"近三年趋势缺少年份: {','.join(r['trend_missing_years'])}"
                if trend_note not in notes:
                    notes = f"{notes}；{trend_note}" if notes else trend_note
            r['notes'] = notes

        return results

    def query_rank_density(self, province, year, curriculum, rank):
        """Query one-division density; return an explicit missing state when unavailable."""
        if not self.db.tableExists('one_division_table'):
            return {
                "status": "missing",
                "density": "待确认",
                "message": "一分一段表缺失，排位密度待确认 [无来源]",
            }

        aliases = curriculum_values(curriculum)
        placeholders = ", ".join(["?" for _ in aliases]) if aliases else "?"
        params = [province, str(year)]
        if aliases:
            params.extend(aliases)
        else:
            params.append(curriculum)
        params.append(str(rank))

        rows = self.db.execQueryDict(
            f"""SELECT score, cum_rank, section_count, source, source_url, confidence
                FROM one_division_table
                WHERE province=? AND year=? AND curriculum IN ({placeholders})
                  AND CAST(cum_rank AS INTEGER) >= ?
                ORDER BY CAST(cum_rank AS INTEGER) ASC
                LIMIT 1""",
            params,
        )
        if not rows:
            return {
                "status": "missing",
                "density": "待确认",
                "message": "一分一段表缺失，排位密度待确认 [无来源]",
            }
        row = rows[0]
        section_count = row.get('section_count')
        if section_count is None:
            return {
                "status": "missing",
                "density": "待确认",
                "message": "一分一段表缺少分段人数，排位密度待确认 [无来源]",
                "source": row.get('source'),
                "source_url": row.get('source_url'),
            }
        count = int(section_count)
        density = "密集区" if count >= 300 else "稀疏区" if count < 100 else "中等区"
        return {
            "status": "ok",
            "density": density,
            "section_count": count,
            "score": row.get('score'),
            "cum_rank": row.get('cum_rank'),
            "source": row.get('source'),
            "source_url": row.get('source_url'),
            "confidence": row.get('confidence'),
        }

    def _get_three_year_trend(self, legal_name, major_group, province):
        """获取专业组三年位次趋势"""
        years = ['2022', '2023', '2024']
        trend = {}
        for yr in years:
            rows = self.db.execQueryDict(
                """SELECT minScore, minScoreOrder
                   FROM major_group_score
                   WHERE legalName=? AND majorGroup=? AND province=? AND year=?""",
                (legal_name, major_group, province, yr)
            )
            if rows:
                trend[yr] = rows[0]
        return trend

    def query_school_info(self, college_name=None, province=None, tier=None):
        """查询院校基本信息

        Args:
            college_name: 院校名称（模糊匹配）
            province: 所在省份
            tier: 院校层次
        """
        conditions = ["1=1"]
        params = []

        # 尝试从 major_group_score 获取
        if college_name:
            conditions.append("college_tier IS NOT NULL")
        if province:
            conditions.append("province = ?")
            params.append(province)
        if tier:
            conditions.append("college_tier LIKE ?")
            params.append(f"%{tier}%")

        where_clause = " AND ".join(conditions)
        sql = f"""
            SELECT DISTINCT legalName, college_tier
            FROM major_group_score
            WHERE {where_clause}
            ORDER BY legalName
        """
        return self.db.execQueryDict(sql, params)

    # ============================================================
    # 2. 中外合办查询
    # ============================================================

    def query_sino_foreign(self, province=None, plan_type=None,
                           budget_range=None, subject_combination=None,
                           institution_type=None):
        """查询中外合办项目

        Args:
            province: 招生省份
            plan_type: 'plan_nei'计划内 / 'plan_wai'计划外
            budget_range: 预算区间 (min, max) 万/年
            subject_combination: 选科组合
            institution_type: 机构类型过滤
        """
        conditions = ["1=1"]
        params = []

        if province:
            conditions.append("(province = ? OR enroll_provinces LIKE ?)")
            params.extend([province, f"%{province}%"])

        if plan_type:
            conditions.append("(plan_type = ? OR plan_type = 'both')")
            params.append(plan_type)

        if institution_type:
            conditions.append("institution_type = ?")
            params.append(institution_type)

        if budget_range:
            conditions.append(
                """(CAST(REPLACE(REPLACE(tuition_year, '万', ''), '+', '') AS REAL)
                    BETWEEN ? AND ?)
                OR tuition_year IS NULL"""
            )
            params.extend([str(budget_range[0]), str(budget_range[1])])

        if subject_combination:
            if "物理" in subject_combination:
                conditions.append(
                    "(subject_requirement LIKE '%物理%' OR subject_requirement IS NULL)")

        where_clause = " AND ".join(conditions)
        sql = f"""
            SELECT
                program_name, chinese_institution, foreign_institution,
                foreign_country, institution_type, plan_type,
                province, city, training_model, major_name,
                degree_cn, degree_foreign,
                enroll_provinces, subject_requirement,
                gaokao_score_tier, tuition_year, tuition_total,
                domestic_tuition_phase, overseas_tuition_phase,
                score_2024, score_2023, score_2022, score_province,
                gaoyan_rate, employment_info, approval_status,
                source_url, source_name, verified, notes
            FROM sino_foreign_program
            WHERE {where_clause}
            ORDER BY institution_type, chinese_institution
        """
        results = self.db.execQueryDict(sql, params)
        for row in results:
            verified = str(row.get('verified') or '0') == '1'
            row['verification_status'] = '已核验' if verified else '待确认 [无来源]'
            if not row.get('source_name'):
                row['source_name'] = '待确认 [无来源]'
            if not row.get('source_url'):
                row['source_url'] = '待确认 [无来源]'
        return results

    def query_sino_foreign_by_name(self, program_name):
        """按名称查询中外合办项目"""
        return self.db.execQueryDict(
            """SELECT * FROM sino_foreign_program
               WHERE program_name LIKE ? OR chinese_institution LIKE ?""",
            (f"%{program_name}%", f"%{program_name}%")
        )

    # ============================================================
    # 3. 留学查询
    # ============================================================

    def query_overseas_universities(self, country=None, budget_range=None,
                                    gaokao_score_tier=None, language_level=None,
                                    qs_rank_max=None):
        """查询海外院校

        Args:
            country: 目标国家
            budget_range: 预算区间 (min, max) 万/年
            gaokao_score_tier: 高考分数层次
            language_level: 语言水平（如"雅思6.0"）
            qs_rank_max: QS排名上限
        """
        conditions = ["1=1"]
        params = []

        if country:
            conditions.append("country = ?")
            params.append(country)

        if gaokao_score_tier:
            conditions.append("accepts_gaokao = 1")

        if budget_range:
            conditions.append(
                """(CAST(tuition_year_min AS REAL) BETWEEN ? AND ?)
                OR tuition_year_min IS NULL"""
            )
            params.extend([str(budget_range[0]), str(budget_range[1])])

        if qs_rank_max:
            conditions.append(
                "CAST(qs_rank_2026 AS INTEGER) <= ?")
            params.append(str(qs_rank_max))

        where_clause = " AND ".join(conditions)
        sql = f"""
            SELECT
                university_name, university_name_en, country, city,
                qs_rank_2026, qs_rank_2025, the_rank_2026,
                is_top50, is_top100,
                accepts_gaokao, gaokao_score_requirement,
                gaokao_score_detail,
                ielts_requirement, toefl_requirement,
                tuition_year_min, tuition_year_max,
                living_cost_year, total_cost_4year,
                application_deadline_fall, enrollment_month,
                has_scholarship, scholarship_info,
                post_study_work_policy, website_url
            FROM overseas_university
            WHERE {where_clause}
            ORDER BY CAST(qs_rank_2026 AS INTEGER) ASC
        """
        return self.db.execQueryDict(sql, params)

    def query_study_paths(self, country=None, budget_range=None,
                          path_type=None):
        """查询留学路径方案"""
        conditions = ["1=1"]
        params = []

        if country:
            conditions.append("country = ?")
            params.append(country)

        if path_type:
            conditions.append("path_type = ?")
            params.append(path_type)

        if budget_range:
            conditions.append(
                "(CAST(budget_min AS REAL) BETWEEN ? AND ?) OR budget_min IS NULL")
            params.extend([str(budget_range[0]), str(budget_range[1])])

        where_clause = " AND ".join(conditions)
        sql = f"""
            SELECT * FROM study_abroad_path
            WHERE {where_clause}
            ORDER BY country, path_type
        """
        return self.db.execQueryDict(sql, params)

    # ============================================================
    # 4. 聚合统计查询
    # ============================================================

    def get_province_coverage(self):
        """获取各省份数据覆盖情况"""
        sql = """
            SELECT
                province,
                COUNT(DISTINCT legalName) as college_count,
                COUNT(DISTINCT majorGroup) as group_count,
                COUNT(*) as record_count,
                MIN(year) as earliest_year,
                MAX(year) as latest_year
            FROM major_group_score
            GROUP BY province
            ORDER BY college_count DESC
        """
        return self.db.execQueryDict(sql)

    def get_rank_coverage_report(self, province, year='2024',
                                 curriculum='3+1+2物理',
                                 subject_combination=None,
                                 ranks=None, rank_range=5000,
                                 batch='本科批'):
        """Check whether common candidate ranks can return tiered groups."""
        ranks = ranks or [500, 5000, 15000, 30000, 60000, 100000]
        report = []
        for rank in ranks:
            results = self.query_major_groups(
                province=province,
                year=str(year),
                rank_range=(max(1, rank - rank_range), rank + rank_range),
                subject_combination=subject_combination,
                curriculum=curriculum,
                batch=batch,
                candidate_rank=rank,
            )
            bands = {}
            for row in results:
                band = row.get('rank_band') or '待确认'
                bands[band] = bands.get(band, 0) + 1
            has_tiers = any(bands.get(b, 0) for b in ['冲', '稳', '保'])
            report.append({
                'rank': rank,
                'result_count': len(results),
                'bands': bands,
                'has_tiered_groups': has_tiers,
                'status': 'ok' if len(results) > 0 and has_tiers else 'gap',
            })
        return report

    def get_plan_quality_report(self, province=None, year=None):
        """Summarize verified plan counts and explicit unknown plan risks."""
        conditions = ["1=1"]
        params = []
        if province:
            conditions.append("province = ?")
            params.append(province)
        if year:
            conditions.append("year = ?")
            params.append(str(year))

        where_clause = " AND ".join(conditions)
        rows = self.db.execQueryDict(
            f"""
            SELECT
                COUNT(*) as total,
                SUM(CASE WHEN planEnrollNum IS NOT NULL AND planEnrollNum <> '' THEN 1 ELSE 0 END) as current_plan_count,
                SUM(CASE WHEN prevYearPlanNum IS NOT NULL AND prevYearPlanNum <> '' THEN 1 ELSE 0 END) as prev_plan_count,
                SUM(CASE WHEN planChangePercent IS NOT NULL AND planChangePercent <> '' THEN 1 ELSE 0 END) as change_count,
                SUM(CASE
                    WHEN planChangePercent IS NOT NULL AND planChangePercent <> ''
                     AND ABS(CAST(planChangePercent AS REAL)) > 20 THEN 1
                    ELSE 0 END) as high_risk_count
            FROM major_group_score
            WHERE {where_clause}
            """,
            params,
        )
        row = rows[0] if rows else {}
        total = int(row.get('total') or 0)
        change_count = int(row.get('change_count') or 0)
        unknown_count = max(0, total - change_count)
        return {
            'total': total,
            'current_plan_count': int(row.get('current_plan_count') or 0),
            'prev_plan_count': int(row.get('prev_plan_count') or 0),
            'change_count': change_count,
            'unknown_count': unknown_count,
            'high_risk_count': int(row.get('high_risk_count') or 0),
            'status': 'ok' if total > 0 and unknown_count == 0 else 'needs_verification',
            'message': (
                '招生计划变化已可核验'
                if total > 0 and unknown_count == 0
                else '招生计划待确认 [无来源]，不得将计划变化风险判为通过'
            ),
        }

    def get_candidate_pool(self, province, year='2024', curriculum='3+1+2物理',
                           subject_combination='物理+化学+生物', ranks=None,
                           rank_range=5000, bands=None, per_band=10,
                           batch='本科批'):
        """Build a rank-band candidate pool for prioritized plan verification."""
        ranks = ranks or [5000, 15000, 30000, 60000, 100000]
        bands = bands or ['冲', '稳', '保']
        band_windows = {'冲': 'rush', '稳': 'match', '保': 'safe'}
        seen = set()
        pool = []

        for rank in ranks:
            windows = build_rank_windows(rank)
            for band in bands:
                window_key = band_windows.get(band)
                band_range = windows.get(window_key) if window_key else None
                if not band_range:
                    band_range = (max(1, rank - rank_range), rank + rank_range)
                rows = self.query_major_groups(
                    province=province,
                    year=str(year),
                    rank_range=band_range,
                    subject_combination=subject_combination,
                    curriculum=curriculum,
                    batch=batch,
                    candidate_rank=rank,
                )
                band_rows = [r for r in rows if r.get('rank_band') == band]
                band_rows = sorted(
                    band_rows,
                    key=lambda r: abs((r.get('rank_ratio') or 0) - 1.0)
                )[:per_band]
                for row in band_rows:
                    key = (row.get('legalName'), row.get('majorGroup'), row.get('year'))
                    if key in seen:
                        continue
                    seen.add(key)
                    row = dict(row)
                    row['candidate_rank'] = rank
                    row['candidate_band'] = band
                    row['candidate_rank_range'] = band_range
                    row['plan_verified'] = is_confirmed_number(row.get('planChangePercent'))
                    pool.append(row)
        return pool

    def get_three_year_gap_diagnostics(self, province, expected_years=None):
        """Diagnose why a legalName+majorGroup lacks complete three-year data."""
        expected_years = [str(y) for y in (expected_years or ['2022', '2023', '2024'])]
        rows = self.db.execQueryDict(
            """
            SELECT legalName, majorGroup, subjectRequirement,
                   GROUP_CONCAT(year) as years_covered,
                   COUNT(*) as year_count
            FROM major_group_score
            WHERE province = ?
            GROUP BY legalName, majorGroup, subjectRequirement
            """,
            (province,),
        )
        diagnostics = []
        for row in rows:
            covered = set(str(y) for y in (row.get('years_covered') or '').split(',') if y)
            missing = [year for year in expected_years if year not in covered]
            if not missing:
                continue
            for year in missing:
                school_year_count = self.db.execQuery(
                    """SELECT COUNT(*) FROM major_group_score
                       WHERE province=? AND legalName=? AND year=?""",
                    (province, row['legalName'], year),
                )[0][0]
                if school_year_count == 0:
                    reason = '该校该年无专业组数据'
                    risk = '三年趋势数据不足 [无来源]'
                    action = '补采该校该年专业组投档线；补齐前趋势字段必须保持数据不足'
                    candidates = []
                else:
                    same_subject_rows = self.db.execQueryDict(
                        """SELECT majorGroup, groupName, minScoreOrder
                           FROM major_group_score
                           WHERE province=? AND legalName=? AND year=?
                             AND IFNULL(subjectRequirement, '') = IFNULL(?, '')
                           ORDER BY CAST(minScoreOrder AS INTEGER)
                           LIMIT 5""",
                        (province, row['legalName'], year, row.get('subjectRequirement')),
                    )
                    if same_subject_rows:
                        reason = '疑似专业组号变化或跨年组号不稳定'
                        risk = '新增/变更专业组风险'
                        action = '人工核对候选专业组是否为同一招生单元；未核验前不可沿用历史趋势'
                        candidates = same_subject_rows
                    else:
                        reason = '疑似选科要求变化、新增或撤销专业组'
                        risk = '三年趋势数据不足 [无来源]'
                        action = '核对选科要求和专业组新增/撤销情况；补齐前不可推断稳定性或大小年'
                        candidates = []
                diagnostics.append({
                    'legalName': row['legalName'],
                    'majorGroup': row['majorGroup'],
                    'subjectRequirement': row.get('subjectRequirement'),
                    'missing_year': year,
                    'years_covered': sorted(covered),
                    'reason': reason,
                    'risk': risk,
                    'action': action,
                    'candidate_groups': candidates,
                })
        return diagnostics

    def get_trend_quality_report(self, province=None, expected_years=None):
        """Summarize three-year trend usability and risk categories."""
        expected_years = [str(y) for y in (expected_years or TREND_YEARS)]
        conditions = ["1=1"]
        params = []
        if province:
            conditions.append("province = ?")
            params.append(province)
        where_clause = " AND ".join(conditions)
        rows = self.db.execQueryDict(
            f"""
            SELECT legalName, majorGroup, province
            FROM major_group_score
            WHERE {where_clause}
            GROUP BY legalName, majorGroup, province
            """,
            params,
        )
        by_status = {}
        by_biennial = {}
        insufficient = []
        risky = []
        for row in rows:
            trend = self._get_three_year_trend(
                row['legalName'], row['majorGroup'], row['province'])
            analysis = analyze_three_year_trend(trend, expected_years)
            status = analysis['trend_status']
            biennial = analysis['biennial_pattern']
            by_status[status] = by_status.get(status, 0) + 1
            by_biennial[biennial] = by_biennial.get(biennial, 0) + 1
            item = {
                'legalName': row['legalName'],
                'majorGroup': row['majorGroup'],
                'province': row['province'],
                'trend_status': status,
                'trend_risk': analysis['trend_risk'],
                'biennial_pattern': biennial,
                'trend_missing_years': analysis['trend_missing_years'],
                'trend_reason': analysis['trend_reason'],
            }
            if status == '数据不足':
                insufficient.append(item)
            if biennial == '疑似大小年':
                risky.append(item)
        return {
            'total': len(rows),
            'by_status': by_status,
            'by_biennial_pattern': by_biennial,
            'insufficient_count': len(insufficient),
            'biennial_risk_count': len(risky),
            'insufficient_samples': insufficient[:10],
            'biennial_risk_samples': risky[:10],
            'status': 'ok' if rows and not insufficient else 'needs_verification',
            'message': (
                '三年趋势字段可核验'
                if rows and not insufficient
                else '存在三年趋势数据不足，相关专业组必须标为数据不足/待确认 [无来源]'
            ),
        }

    def get_data_quality_report(self):
        """获取数据质量报告"""
        report = {}

        # 专业组数据量
        report['major_group_total'] = self.db.execQuery(
            "SELECT COUNT(*) FROM major_group_score")[0][0]

        # 中外合办数据量
        report['sino_foreign_total'] = self.db.execQuery(
            "SELECT COUNT(*) FROM sino_foreign_program")[0][0]

        # 留学数据量
        report['overseas_total'] = self.db.execQuery(
            "SELECT COUNT(*) FROM overseas_university")[0][0]

        # 按省份覆盖
        report['province_coverage'] = self.get_province_coverage()

        # 数据来源分布
        report['source_distribution'] = self.db.execQueryDict(
            """SELECT source, COUNT(*) as count
               FROM major_group_score
               GROUP BY source""")

        report['plan_quality'] = self.get_plan_quality_report()
        report['trend_quality'] = self.get_trend_quality_report()
        report['sino_foreign_quality'] = self.get_sino_foreign_quality_report()

        return report

    def get_sino_foreign_quality_report(self, province=None):
        """Summarize manual verification state for sino-foreign seed data."""
        conditions = ["1=1"]
        params = []
        if province:
            conditions.append("(province = ? OR enroll_provinces LIKE ?)")
            params.extend([province, f"%{province}%"])
        where_clause = " AND ".join(conditions)
        rows = self.db.execQueryDict(
            f"""
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN verified=1 THEN 1 ELSE 0 END) AS verified_count,
                SUM(CASE WHEN verified IS NULL OR verified<>1 THEN 1 ELSE 0 END) AS pending_count,
                SUM(CASE WHEN source_url IS NULL OR source_url='' THEN 1 ELSE 0 END) AS missing_source_count
            FROM sino_foreign_program
            WHERE {where_clause}
            """,
            params,
        )
        row = rows[0] if rows else {}
        total = row.get('total') or 0
        pending = row.get('pending_count') or 0
        return {
            'total': total,
            'verified_count': row.get('verified_count') or 0,
            'pending_count': pending,
            'missing_source_count': row.get('missing_source_count') or 0,
            'status': 'ok' if total and pending == 0 else 'needs_verification',
            'message': (
                '中外合办数据已核验'
                if total and pending == 0
                else '中外合办仍有待核验项目，正式报告需逐项标注待确认 [无来源]'
            ),
        }


# ============================================================
# CLI 入口
# ============================================================

def main():
    import argparse

    parser = argparse.ArgumentParser(description='高考志愿数据查询服务')
    parser.add_argument('--domain', choices=['gaokao', 'sino-foreign', 'overseas', 'paths', 'coverage', 'quality'],
                        default='coverage', help='查询域')
    parser.add_argument('--province', help='省份')
    parser.add_argument('--year', help='年份')
    parser.add_argument('--rank', type=int, help='考生位次')
    parser.add_argument('--rank-range', type=int, default=5000, help='位次搜索范围')
    parser.add_argument('--subject', help='选科组合')
    parser.add_argument('--curriculum', default='3+1+2物理', help='选科类别')
    parser.add_argument('--tier', help='院校层次')
    parser.add_argument('--country', help='目标国家')
    parser.add_argument('--budget-min', type=int, help='最低预算(万/年)')
    parser.add_argument('--budget-max', type=int, help='最高预算(万/年)')
    parser.add_argument('--plan-type', help='计划类型(plan_nei/plan_wai)')
    parser.add_argument('--path-type', help='路径类型')
    parser.add_argument('--db', help='数据库路径')

    args = parser.parse_args()
    service = DataQueryService(args.db)

    if args.domain == 'coverage':
        print("\n=== 省份数据覆盖 ===")
        coverage = service.get_province_coverage()
        for row in coverage:
            print(f"  {row['province']}: {row['college_count']}所院校, "
                  f"{row['group_count']}个专业组, "
                  f"{row['record_count']}条记录 "
                  f"({row['earliest_year']}-{row['latest_year']})")

    elif args.domain == 'quality':
        print("\n=== 数据质量报告 ===")
        report = service.get_data_quality_report()
        print(f"  专业组记录: {report['major_group_total']}")
        print(f"  中外合办项目: {report['sino_foreign_total']}")
        print(f"  海外院校: {report['overseas_total']}")

    elif args.domain == 'gaokao':
        if not args.province or not args.year:
            print("错误: 需要 --province 和 --year 参数")
            sys.exit(1)

        rank_range = None
        if args.rank:
            rank_range = (args.rank - args.rank_range, args.rank + args.rank_range)

        results = service.query_major_groups(
            province=args.province,
            year=args.year,
            rank_range=rank_range,
            subject_combination=args.subject,
            tiers=[args.tier] if args.tier else None,
            curriculum=args.curriculum,
            candidate_rank=args.rank
        )

        print(f"\n=== {args.province} {args.year}年 专业组投档线 ({len(results)}条) ===")
        for r in results[:20]:  # 前20条
            print(f"  {r['legalName']} | 组{r['majorGroup']} | "
                  f"{r['minScore']}分/{r['minScoreOrder']}名 | "
                  f"选科:{r.get('subjectRequirement','N/A')} | "
                  f"档位:{r.get('rank_band','待确认')} | "
                  f"来源:{r['source']}")

    elif args.domain == 'sino-foreign':
        budget_range = None
        if args.budget_min and args.budget_max:
            budget_range = (args.budget_min, args.budget_max)

        results = service.query_sino_foreign(
            province=args.province,
            plan_type=args.plan_type,
            budget_range=budget_range,
            subject_combination=args.subject
        )

        print(f"\n=== 中外合办项目 ({len(results)}条) ===")
        for r in results[:20]:
            print(f"  {r['chinese_institution']} × {r['foreign_institution']} | "
                  f"类型:{r['institution_type']} | "
                  f"模式:{r.get('training_model','N/A')} | "
                  f"学费:{r.get('tuition_year','N/A')}")

    elif args.domain == 'overseas':
        budget_range = None
        if args.budget_min and args.budget_max:
            budget_range = (args.budget_min, args.budget_max)

        results = service.query_overseas_universities(
            country=args.country,
            budget_range=budget_range
        )

        print(f"\n=== 海外院校 ({len(results)}条) ===")
        for r in results[:20]:
            print(f"  {r['university_name']} ({r['country']}) | "
                  f"QS:{r.get('qs_rank_2026','N/A')} | "
                  f"学费:{r.get('tuition_year_min','?')}-{r.get('tuition_year_max','?')}万/年 | "
                  f"接受高考:{'是' if r.get('accepts_gaokao') else '否'}")

    elif args.domain == 'paths':
        budget_range = None
        if args.budget_min and args.budget_max:
            budget_range = (args.budget_min, args.budget_max)

        results = service.query_study_paths(
            country=args.country,
            budget_range=budget_range,
            path_type=args.path_type
        )

        print(f"\n=== 留学路径方案 ({len(results)}条) ===")
        for r in results:
            print(f"  {r['path_name']} | {r['country']} | "
                  f"类型:{r['path_type']} | "
                  f"预算:{r.get('budget_min','?')}-{r.get('budget_max','?')}万/年 | "
                  f"难度:{r.get('difficulty','N/A')}")

    service.db.close()


if __name__ == '__main__':
    main()
