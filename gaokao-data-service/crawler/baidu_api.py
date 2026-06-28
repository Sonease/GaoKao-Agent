# -*- coding: utf-8 -*-
"""
扩展版百度高考API爬虫
支持多省份参数化、专业组粒度聚合、增量更新
数据查询方案的早期 API 梳理曾参考 https://github.com/hewguo/gaokao2025，
详见 THIRD_PARTY_NOTICES.md。
"""

import requests
import json
import sys
import os
import time
import argparse
import re
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from db.db_conn import DBConn

# ============================================================
# 配置
# ============================================================

# 省份与选科类别映射
PROVINCE_CURRICULUM_MAP = {
    "广东": "3+1+2物理",
    "湖南": "3+1+2物理",
    "浙江": "3+3综合",
    "江苏": "3+1+2物理",
    "湖北": "3+1+2物理",
    "福建": "3+1+2物理",
    "山东": "3+3综合",
    "北京": "3+3综合",
    "上海": "3+3综合",
    "天津": "3+3综合",
}

# 院校层次映射（基于高校标签）
COLLEGE_TIER_MAP = {
    "985": "985/211/双一流",
    "211": "211/双一流",
    "双一流": "双一流",
}

# API基础URL
BASE_URLS = {
    "school_list": "https://gaokao.baidu.com/gk/gkschool/list?rn=10&",
    "school_score": "https://gaokao.baidu.com/gk/gkschool/schoolscore",
    "major_score": "https://gaokao.baidu.com/gk/gkschool/majorscore",
    "recruit_plan": "https://gaokao.baidu.com/gk/gkschool/getrecruitingscheme",
}

REQUEST_DELAY = 0.5  # API请求间隔（秒）


def normalize_curriculum(curriculum):
    if curriculum in ("物理类", "3+1+2物理"):
        return "3+1+2物理"
    if curriculum in ("历史类", "3+1+2历史"):
        return "3+1+2历史"
    if curriculum in ("综合类", "3+3综合"):
        return "3+3综合"
    return curriculum


class BaiduGaokaoCrawler:
    """百度高考API多省份爬虫"""

    def __init__(self, db_path=None, delay=None):
        self.db = DBConn(db_path)
        self.delay = delay or REQUEST_DELAY
        if not self.db.tableExists('major_group_score'):
            self.db.initSchema()

    # ============================================================
    # 学校清单
    # ============================================================

    def get_school_list(self, pageno=1):
        """获取学校清单（分页）"""
        url = f"{BASE_URLS['school_list']}pn={pageno}"
        try:
            resp = requests.get(url, timeout=30)
            data = resp.json()
            if data.get('errno') == 0:
                return data['data']['ranking']['tRow']
        except Exception as e:
            print(f"  ✗ 获取学校列表失败(pn={pageno}): {e}")
        return []

    def sync_all_schools(self, max_pages=300):
        """同步所有学校基本信息"""
        print("\n=== 同步学校清单 ===")
        count = 0
        for pn in range(1, max_pages + 1):
            schools = self.get_school_list(pn)
            if not schools:
                break
            for school in schools:
                try:
                    self._insert_school(school)
                    count += 1
                except Exception as e:
                    print(f"  ✗ {school.get('college_name', '?')}: {e}")
            print(f"  第{pn}页完成，累计{count}所")
            time.sleep(self.delay)
        print(f"学校同步完成：{count}所")
        return count

    def _insert_school(self, school):
        """插入学校信息（兼容 gaokao2025 college_info 表）"""
        if self.db.tableExists('college_info'):
            # 检查是否已存在
            existing = self.db.execQuery(
                "SELECT id FROM college_info WHERE college_name=?",
                (school.get('college_name', ''),)
            )
            if existing:
                return  # 已存在，跳过

    # ============================================================
    # 学校投档线（按省份+年份）
    # ============================================================

    def get_school_score(self, college_name, province, year, curriculum="3+3综合"):
        """获取学校投档线"""
        params = {
            "school": college_name,
            "province": province,
            "year": str(year),
            "curriculum": curriculum
        }
        try:
            resp = requests.get(BASE_URLS['school_score'], params=params, timeout=30)
            data = resp.json()
            if data.get('errno') == 0:
                return data['data']['school_score'].get('dataList', [])
        except Exception as e:
            print(f"  ✗ {college_name} {province} {year}: {e}")
        return []

    # ============================================================
    # 专业分数线（含专业组字段）— 核心方法
    # ============================================================

    def get_major_scores(self, college_name, province, year, curriculum=""):
        """获取专业分数线（含majorGroup字段）

        百度API返回到 majorscore 接口中包含 majorGroup 字段。
        此方法按专业组分页，返回所有专业分数线。
        """
        all_scores = []
        pn = 1

        while True:
            params = {
                "school": college_name,
                "province": province,
                "year": str(year),
                "curriculum": curriculum,
                "rn": "50",
                "pn": str(pn),
                "version": "2",
                "needFilter": "1"
            }
            try:
                resp = requests.get(BASE_URLS['major_score'], params=params, timeout=30)
                data = resp.json()

                if data.get('errno') != 0:
                    break

                major_data = data['data']['major_score']
                scores = major_data.get('dataList', [])

                if not scores:
                    break

                # 检查年份
                if scores[0].get('year') != str(year):
                    break

                all_scores.extend(scores)
                pn += len(scores)
                time.sleep(0.1)  # 分页间小延迟

            except Exception as e:
                print(f"  ✗ {college_name} {province} {year} pn={pn}: {e}")
                break

        return all_scores

    def aggregate_major_group_scores(self, major_scores, college_name, province, year):
        """将专业分数线聚合为专业组级别

        原理：同一 legalName + majorGroup + province + year 的专业分数线聚合，
        取组内最低分/最低位次作为该专业组的投档参考线。
        """
        from collections import defaultdict

        groups = defaultdict(list)
        for score in major_scores:
            group_key = score.get('majorGroup', '')
            if group_key:
                groups[group_key].append(score)
            else:
                # 无专业组划分的，用"default"作为组标识
                groups['default'].append(score)

        aggregated = []
        for group_id, scores in groups.items():
            # 解析分数和位次
            valid_scores = []
            for s in scores:
                try:
                    score_val = int(s.get('minScore', 0))
                    order_val = int(s.get('minScoreOrder', 0))
                    if score_val > 0:
                        valid_scores.append((score_val, order_val, s))
                except (ValueError, TypeError):
                    continue

            if not valid_scores:
                continue

            # 组内最低分为专业组投档分
            min_record = min(valid_scores, key=lambda x: x[0])

            # 提取选科要求
            select_course = scores[0].get('specialCourse', '') or scores[0].get('simplifySpecialCourse', '')

            # 专业组名称
            group_name = f"{college_name}-{group_id}组"
            if group_id == 'default':
                group_name = f"{college_name}-默认组"

            # 专业列表
            major_names = list(set(s.get('majorName', '') for s in scores if s.get('majorName')))

            aggregated.append({
                'legalName': college_name,
                'college_tier': None,  # 后续从college_info补充
                'majorGroup': group_id if group_id != 'default' else 'N/A',
                'groupName': group_name,
                'province': province,
                'year': str(year),
                'curriculum': normalize_curriculum(scores[0].get('curriculum', '')),
                'batchName': scores[0].get('batchName', ''),
                'subjectRequirement': select_course,
                'minScore': str(min_record[0]),
                'minScoreOrder': str(min_record[1]),
                'avgScore': str(sum(v[0] for v in valid_scores) // len(valid_scores)),
                'majorCount': len(valid_scores),
                'planEnrollNum': '',
                'prevYearPlanNum': '',
                'planChangePercent': '',
                'source': 'baidu_api',
                'source_url': BASE_URLS['major_score'],
                'confidence': 'high' if len(valid_scores) > 1 else 'medium',
                'notes': f'组内专业: {", ".join(major_names[:5])}{"..." if len(major_names) > 5 else ""}'
            })

        return aggregated

    # ============================================================
    # 招生计划
    # ============================================================

    def get_recruit_plan(self, college_name, province, year, curriculum="3+1+2物理"):
        """获取招生计划。

        百度计划接口对 3+1+2 省份常用 "物理类/历史类"，而专业线接口
        使用 "3+1+2物理/3+1+2历史"。这里按顺序尝试别名；后续仍只在
        能匹配到专业组时写入计划数。
        """
        candidates = []
        for item in [curriculum, normalize_curriculum(curriculum)]:
            if item and item not in candidates:
                candidates.append(item)
        alias_map = {
            "3+1+2物理": "物理类",
            "3+1+2历史": "历史类",
            "3+3综合": "综合类",
        }
        alias = alias_map.get(normalize_curriculum(curriculum))
        if alias and alias not in candidates:
            candidates.append(alias)
        if not candidates:
            candidates.append(curriculum)

        for curriculum_value in candidates:
            all_plans = []
            pn = 0
            rn = 50

            while True:
                params = {
                    "query": college_name,
                    "province": province,
                    "year": str(year),
                    "curriculum": curriculum_value,
                    "pn": str(pn),
                    "rn": str(rn)
                }
                try:
                    resp = requests.get(BASE_URLS['recruit_plan'], params=params, timeout=30)
                    data = resp.json()
                    plans = data.get('data', {}).get('list', [])
                    if not plans:
                        break
                    all_plans.extend(plans)
                    pn += rn
                    time.sleep(0.1)
                except Exception as e:
                    print(f"  ✗ 招生计划 {college_name} {province} {year}: {e}")
                    break

            if all_plans:
                return all_plans

        return []
    def _group_token(self, group_id):
        text = str(group_id or "").strip()
        digits = "".join(re.findall(r"\d+", text))
        return digits or text

    def _flatten_plan_values(self, value):
        if isinstance(value, dict):
            values = []
            for k, v in value.items():
                values.append(str(k))
                values.extend(self._flatten_plan_values(v))
            return values
        if isinstance(value, list):
            values = []
            for item in value:
                values.extend(self._flatten_plan_values(item))
            return values
        if value is None:
            return []
        return [str(value)]

    def _plan_text(self, plan):
        fields = [
            'majorGroup', 'major_group', 'group', 'specialGroup', 'groupName',
            'selectSubjects', 'batch_name', 'batchName', 'major_name',
            'majorName', 'spname', 'name', 'remark', 'remarks'
        ]
        selected = [str(plan.get(f, "")) for f in fields if plan.get(f)]
        return " ".join(selected or self._flatten_plan_values(plan))

    def _plan_group_token(self, plan):
        for field in ['majorGroup', 'major_group', 'group', 'specialGroup', 'groupName']:
            value = plan.get(field)
            if not value:
                continue
            token = self._group_token(value)
            if token:
                return token
        return None

    def _plan_matches_group(self, plan, group):
        token = self._group_token(group.get('majorGroup'))
        if not token:
            return False

        direct_token = self._plan_group_token(plan)
        if direct_token and direct_token == token:
            return True

        text = self._plan_text(plan)
        patterns = [
            rf"专业组\s*{re.escape(token)}",
            rf"{re.escape(token)}\s*组",
            rf"组别\s*{re.escape(token)}",
            rf"组号\s*{re.escape(token)}",
            rf"院校专业组\s*{re.escape(token)}",
        ]
        return any(re.search(pattern, text) for pattern in patterns)

    def _plan_num(self, plan):
        preferred_fields = [
            'planEnrollNum', 'enroll_num', 'enrollNum', 'num', 'plan_num',
            'planNum', 'recruitNum', 'recruit_num', 'zhaoshengrenshu',
            'count', 'amount', '招生人数', '计划人数', '计划招生'
        ]
        for field in preferred_fields:
            value = plan.get(field)
            if value is None:
                continue
            match = re.search(r"\d+", str(value))
            if match:
                return int(match.group(0))

        for key, value in plan.items():
            key_text = str(key).lower()
            if not (
                ('enroll' in key_text and 'num' in key_text)
                or ('plan' in key_text and 'num' in key_text)
                or '招生人数' in str(key)
                or '计划人数' in str(key)
            ):
                continue
            match = re.search(r"\d+", str(value))
            if match:
                return int(match.group(0))
        return None

    def _group_major_names(self, group):
        notes = str(group.get('notes') or '')
        if '...' in notes or '组内专业:' not in notes:
            return []
        text = notes.split('组内专业:', 1)[1]
        names = [item.strip() for item in text.split(',') if item.strip()]
        try:
            major_count = int(group.get('majorCount') or 0)
        except (TypeError, ValueError):
            major_count = 0
        if major_count and len(names) == major_count:
            return names
        return []

    def _plan_major_name(self, plan):
        for field in ['major_name', 'majorName', 'spname', 'name']:
            value = plan.get(field)
            if value:
                return str(value).strip()
        return ''

    def _sum_group_plan_by_major_names(self, plans, group):
        major_names = self._group_major_names(group)
        if not major_names:
            return None

        unmatched = set(major_names)
        total = 0
        matched = 0
        for plan in plans:
            if not isinstance(plan, dict):
                continue
            plan_name = self._plan_major_name(plan)
            if plan_name not in unmatched:
                continue
            num = self._plan_num(plan)
            if num is None:
                continue
            total += num
            matched += 1
            unmatched.remove(plan_name)

        return total if matched and not unmatched else None

    def _sum_group_plan(self, plans, group):
        total = 0
        matched = 0
        for plan in plans:
            if not isinstance(plan, dict) or not self._plan_matches_group(plan, group):
                continue
            num = self._plan_num(plan)
            if num is not None:
                total += num
                matched += 1
        if matched:
            return total
        return self._sum_group_plan_by_major_names(plans, group)
    def _append_note_sql(self, legal_name, major_group, province, year, note):
        sql = """
            UPDATE major_group_score
            SET notes = CASE
                    WHEN notes IS NULL OR notes = '' THEN ?
                    WHEN instr(notes, ?) = 0 THEN notes || '；' || ?
                    ELSE notes
                END,
                updated_at = datetime('now')
            WHERE legalName=? AND majorGroup=? AND province=? AND year=?
        """
        self.db.execSqlWithParams(
            sql, (note, note, note, legal_name, major_group, province, str(year)))

    def update_recruit_plans(self, college_name, province, year, curriculum):
        """Conservatively backfill plan counts for existing major groups."""
        groups = self.db.execQueryDict(
            """SELECT legalName, majorGroup, province, year, majorCount, notes
               FROM major_group_score
               WHERE legalName=? AND province=? AND year=?""",
            (college_name, province, str(year))
        )
        if not groups:
            return 0

        plans = self.get_recruit_plan(college_name, province, year, curriculum)
        prev_plans = self.get_recruit_plan(college_name, province, int(year) - 1, curriculum)
        updated = 0

        if not plans:
            for group in groups:
                self._append_note_sql(
                    group['legalName'], group['majorGroup'], province, year,
                    "招生计划待确认 [无来源]")
            return 0

        for group in groups:
            current = self._sum_group_plan(plans, group)
            previous = self._sum_group_plan(prev_plans, group) if prev_plans else None
            if current is None:
                self._append_note_sql(
                    group['legalName'], group['majorGroup'], province, year,
                    "招生计划待确认 [无来源]")
                continue

            change = ''
            if previous and previous > 0:
                change = str(round((current - previous) / previous * 100, 2))

            self.db.execSqlWithParams(
                """UPDATE major_group_score
                   SET planEnrollNum=?, prevYearPlanNum=?, planChangePercent=?,
                       updated_at=datetime('now')
                   WHERE legalName=? AND majorGroup=? AND province=? AND year=?""",
                (str(current), str(previous) if previous is not None else '',
                 change, group['legalName'], group['majorGroup'], province, str(year))
            )
            updated += 1

        return updated

    # ============================================================
    # 主流程：按省份爬取
    # ============================================================

    def crawl_province(self, province, years=None, college_filter=None,
                       max_colleges=None, start_index=0,
                       skip_plans=False, plans_only=False):
        """爬取指定省份的完整数据"""
        if years is None:
            years = [2024, 2023, 2022]

        curriculum = PROVINCE_CURRICULUM_MAP.get(province, "3+3综合")
        print(f"\n{'='*60}")
        print(f"开始爬取: {province} | 选科类别: {curriculum} | 年份: {years}")
        print(f"{'='*60}")

        # 1. 获取学校清单
        print("\n[1/4] 获取学校清单...")
        all_schools = []
        for pn in range(1, 300):
            schools = self.get_school_list(pn)
            if not schools:
                break
            for s in schools:
                name = s.get('college_name', '')
                current_index = len(all_schools)
                if current_index < start_index:
                    all_schools.append({'_skip': True})
                    continue
                all_schools.append({
                    'name': name,
                    'province': s.get('province', ''),
                    'tags': s.get('tag', []),
                    'nature': s.get('nature', ''),
                    'school_type': s.get('school_type', '')
                })
                selected_count = len([s for s in all_schools if not s.get('_skip')])
                if max_colleges and selected_count >= max_colleges:
                    break
            if pn % 10 == 0:
                print(f"  已获取 {len(all_schools)} 所院校...")
            selected_count = len([s for s in all_schools if not s.get('_skip')])
            if max_colleges and selected_count >= max_colleges:
                break
            time.sleep(self.delay)

        all_schools = [s for s in all_schools if not s.get('_skip')]
        print(f"  共获取 {len(all_schools)} 所院校")

        # 过滤：可选
        if college_filter:
            all_schools = [s for s in all_schools if college_filter(s)]
            print(f"  过滤后: {len(all_schools)} 所")

        # 限制数量（测试用）
        if max_colleges:
            all_schools = all_schools[:max_colleges]
            print(f"  限制数量: {len(all_schools)} 所")

        # 2. 爬取专业分数线并聚合为专业组
        print(f"\n[2/4] 爬取专业分数线（含专业组聚合）...")
        total_groups = 0
        errors = 0

        if plans_only:
            print("  (--plans-only 已启用，跳过专业分数线爬取)")
        else:
            for i, school in enumerate(all_schools):
                name = school['name']
                tier = self._get_college_tier(school['tags'])

                for year in years:
                    try:
                        major_scores = self.get_major_scores(name, province, year, curriculum)

                        if major_scores:
                            # 聚合为专业组
                            groups = self.aggregate_major_group_scores(
                                major_scores, name, province, year)

                            # 补充院校层次
                            for g in groups:
                                g['college_tier'] = tier

                            # 写入数据库
                            for g in groups:
                                try:
                                    self.db.insertOrReplace('major_group_score', g)
                                    total_groups += 1
                                except Exception as e:
                                    errors += 1
                                    if errors <= 5:
                                        print(f"  DB写入错误: {name} 组{g['majorGroup']}: {e}")

                    except Exception as e:
                        errors += 1
                        if errors <= 10:
                            print(f"  ✗ {name} {year}: {e}")

                    time.sleep(0.2)

                # 进度报告
                if (i + 1) % 20 == 0:
                    print(f"  进度: {i+1}/{len(all_schools)} | "
                          f"专业组: {total_groups} | 错误: {errors}")

        print(f"\n  专业组聚合完成: {total_groups} 个专业组 | 错误: {errors}")

        # 3. 爬取招生计划
        print(f"\n[3/4] 爬取招生计划...")
        plan_count = 0
        if skip_plans:
            print(f"  (--skip-plans 已启用，跳过招生计划)")
        else:
            for i, school in enumerate(all_schools):
                name = school['name']
                for year in years:
                    try:
                        plan_count += self.update_recruit_plans(
                            name, province, year, curriculum)
                    except Exception as e:
                        errors += 1
                        if errors <= 10:
                            print(f"  ✗ 招生计划更新失败: {name} {year}: {e}")
                    time.sleep(0.2)
                if (i + 1) % 20 == 0:
                    print(f"  计划进度: {i+1}/{len(all_schools)} | 已更新专业组: {plan_count}")

        # 4. 记录数据来源
        print(f"\n[4/4] 记录数据来源...")
        self._log_data_source('gaokao', 'major_group_score',
                              'baidu_api', f"省份={province} 年份={years}",
                              total_groups)

        print(f"\n=== {province} 爬取完成 ===")
        print(f"  专业组: {total_groups} | 错误: {errors}")
        return total_groups

    def crawl_multiple_provinces(self, provinces, years=None, max_colleges=None,
                                 start_index=0, skip_plans=False, plans_only=False):
        """爬取多个省份"""
        summary = {}
        for province in provinces:
            count = self.crawl_province(
                province, years, max_colleges=max_colleges,
                start_index=start_index,
                skip_plans=skip_plans, plans_only=plans_only)
            summary[province] = count
        print(f"\n{'='*60}")
        print("全部爬取完成！")
        for prov, cnt in summary.items():
            print(f"  {prov}: {cnt} 个专业组")
        return summary

    # ============================================================
    # 辅助方法
    # ============================================================

    def _get_college_tier(self, tags):
        """从标签提取院校层次"""
        if not tags:
            return "普通"
        if "985" in tags:
            return "985/211/双一流"
        if "211" in tags:
            return "211/双一流"
        if "双一流" in tags:
            return "双一流"
        return "普通"

    def _log_data_source(self, domain, table, source_type, detail, record_count):
        """记录数据来源"""
        if self.db.tableExists('data_source_log'):
            sql = """INSERT INTO data_source_log
                     (domain, table_name, source_type, source_url, record_count, status, started_at, finished_at)
                     VALUES (?, ?, ?, ?, ?, 'success', datetime('now'), datetime('now'))"""
            try:
                self.db.execSqlWithParams(sql, (domain, table, source_type, detail, record_count))
            except Exception:
                pass

    def close(self):
        self.db.close()


# ============================================================
# CLI入口
# ============================================================

def main():
    parser = argparse.ArgumentParser(description='百度高考API多省份爬虫')
    parser.add_argument('--provinces', nargs='+', default=['广东', '浙江'],
                        help='目标省份列表')
    parser.add_argument('--years', nargs='+', type=int, default=[2024, 2023, 2022],
                        help='目标年份列表')
    parser.add_argument('--max-colleges', type=int, default=None,
                        help='限制爬取院校数量（测试用）')
    parser.add_argument('--start-index', type=int, default=0,
                        help='从学校列表的指定序号开始爬取（用于分片补爬）')
    parser.add_argument('--delay', type=float, default=0.5,
                        help='API请求间隔（秒）')
    parser.add_argument('--db', default=None,
                        help='数据库路径')
    parser.add_argument('--sync-schools', action='store_true',
                        help='仅同步学校清单')
    parser.add_argument('--single', type=str, default=None,
                        help='爬取单个学校（格式：学校名:省份:年份，如 华南理工大学:广东:2024）')
    parser.add_argument('--skip-plans', action='store_true',
                        help='跳过招生计划，调试用')
    parser.add_argument('--plans-only', action='store_true',
                        help='仅补充招生计划，避免重复爬专业线')

    args = parser.parse_args()

    crawler = BaiduGaokaoCrawler(db_path=args.db, delay=args.delay)

    try:
        if args.sync_schools:
            crawler.sync_all_schools()

        elif args.single:
            parts = args.single.split(':')
            school_name = parts[0]
            province = parts[1] if len(parts) > 1 else '广东'
            year = int(parts[2]) if len(parts) > 2 else 2024

            curriculum = PROVINCE_CURRICULUM_MAP.get(province, "3+3综合")
            print(f"爬取单校: {school_name} {province} {year}")

            major_scores = crawler.get_major_scores(school_name, province, year, curriculum)
            print(f"  专业分数: {len(major_scores)} 条")

            groups = crawler.aggregate_major_group_scores(major_scores, school_name, province, year)
            print(f"  专业组: {len(groups)} 个")

            tier = crawler._get_college_tier([])  # 从数据中取
            for g in groups:
                g['college_tier'] = tier
                print(f"    组{g['majorGroup']}: "
                      f"{g['minScore']}分/{g['minScoreOrder']}名 | "
                      f"{g['majorCount']}个专业 | "
                      f"选科:{g.get('subjectRequirement', 'N/A')}")
                crawler.db.insertOrReplace('major_group_score', g)

            print(f"\n写入数据库完成")

            if not args.skip_plans:
                updated = crawler.update_recruit_plans(
                    school_name, province, year, curriculum)
                print(f"招生计划更新专业组: {updated}")

        else:
            crawler.crawl_multiple_provinces(
                args.provinces, years=args.years, max_colleges=args.max_colleges,
                start_index=args.start_index,
                skip_plans=args.skip_plans, plans_only=args.plans_only)

    finally:
        crawler.close()


if __name__ == '__main__':
    main()
