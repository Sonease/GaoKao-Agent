#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gaokao-data-service 总入口
初始化数据库 → 预填充数据 → 数据校验 → 质量报告
"""

import sys
import os
import argparse
import csv
import json

# 确保可以导入同目录模块
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from db.db_conn import DBConn
from db.seed_sino_foreign import seed_sino_foreign
from db.seed_overseas import seed_overseas
from service.query import DataQueryService
from service.validate import DataValidator
from service.update import IncrementalUpdater


def cmd_init(args):
    """初始化数据库和预填充种子数据"""
    print("=" * 60)
    print("gaokao-data-service 初始化")
    print("=" * 60)

    db = DBConn(args.db)

    # 1. 初始化Schema
    print("\n[1/3] 初始化数据库Schema...")
    db.initSchema()
    db.close()

    # 2. 预填充中外合办数据
    print("\n[2/3] 预填充中外合办数据...")
    sino_count = seed_sino_foreign(args.db)
    print(f"  中外合办: {sino_count} 条")

    # 3. 预填充留学数据
    print("\n[3/3] 预填充留学数据...")
    uni_count, path_count = seed_overseas(args.db)
    print(f"  海外院校: {uni_count} 条")
    print(f"  留学路径: {path_count} 条")

    print("\n" + "=" * 60)
    print("初始化完成！")
    print(f"数据库路径: {args.db or 'data/gaokao2025.sqlite'}")

    # 快速验证
    db = DBConn(args.db)
    tables = ['major_group_score', 'one_division_table', 'sino_foreign_program',
              'overseas_university', 'study_abroad_path', 'data_source_log']
    for t in tables:
        exists = db.tableExists(t)
        if exists:
            count = db.execQuery(f"SELECT COUNT(*) FROM {t}")[0][0]
            print(f"  ✓ {t} ({count}条)")
        else:
            print(f"  ✗ {t} (不存在)")
    db.close()


def cmd_query(args):
    """查询数据"""
    service = DataQueryService(args.db)

    if args.domain == 'coverage':
        print("\n=== 省份数据覆盖 ===")
        coverage = service.get_province_coverage()
        if coverage:
            for row in coverage:
                print(f"  {row['province']}: {row['college_count']}所, "
                      f"{row['group_count']}组, {row['record_count']}条 "
                      f"({row['earliest_year']}-{row['latest_year']})")
        else:
            print("  (暂无数据，请先运行爬虫: python crawler/baidu_api.py)")

    elif args.domain == 'quality':
        report = service.get_data_quality_report()
        print(f"\n=== 数据质量报告 ===")
        print(f"  专业组: {report['major_group_total']} 条")
        print(f"  中外合办: {report['sino_foreign_total']} 条")
        print(f"  海外院校: {report['overseas_total']} 条")
        plan_quality = report.get('plan_quality', {})
        if plan_quality:
            print(f"  招生计划变化已核验: {plan_quality.get('change_count', 0)}/{plan_quality.get('total', 0)} 条")
            print(f"  招生计划变化待确认: {plan_quality.get('unknown_count', 0)} 条")
            print(f"  招生计划>20%风险: {plan_quality.get('high_risk_count', 0)} 条")
            if plan_quality.get('status') != 'ok':
                print(f"  {plan_quality.get('message')}")
        trend_quality = report.get('trend_quality', {})
        if trend_quality:
            print(f"  三年趋势数据不足: {trend_quality.get('insufficient_count', 0)}/{trend_quality.get('total', 0)} 组")
            print(f"  疑似大小年风险: {trend_quality.get('biennial_risk_count', 0)} 组")
            if trend_quality.get('status') != 'ok':
                print(f"  {trend_quality.get('message')}")
        sino_quality = report.get('sino_foreign_quality', {})
        if sino_quality:
            print(f"  中外合办已核验: {sino_quality.get('verified_count', 0)}/{sino_quality.get('total', 0)} 条")
            print(f"  中外合办待核验: {sino_quality.get('pending_count', 0)} 条")
            if sino_quality.get('status') != 'ok':
                print(f"  {sino_quality.get('message')}")

    elif args.domain == 'sino-foreign':
        results = service.query_sino_foreign(
            province=args.province,
            plan_type=args.plan_type
        )
        print(f"\n=== 中外合办 ({len(results)}条) ===")
        for r in results:
            print(f"  {r['chinese_institution']} × {r['foreign_institution']}")
            print(f"    类型:{r['institution_type']} | 模式:{r.get('training_model','N/A')} | "
                  f"学费:{r.get('tuition_year','N/A')}")
            if r.get('score_2024'):
                print(f"    2024分数:{r['score_2024']}")
            print(f"    核验:{r.get('verification_status','待确认 [无来源]')} | "
                  f"来源:{r.get('source_name','待确认 [无来源]')} | "
                  f"{r.get('source_url','待确认 [无来源]')}")

    elif args.domain == 'overseas':
        results = service.query_overseas_universities(
            country=args.country
        )
        print(f"\n=== 海外院校 ({len(results)}条) ===")
        for r in results:
            print(f"  {r['university_name']} | QS:{r.get('qs_rank_2026','N/A')} | "
                  f"学费:{r.get('tuition_year_min','?')}-{r.get('tuition_year_max','?')}万/年")

    elif args.domain == 'paths':
        results = service.query_study_paths(
            country=args.country,
            path_type=args.path_type
        )
        print(f"\n=== 留学路径 ({len(results)}条) ===")
        for r in results:
            print(f"  {r['path_name']} | {r['country']} | "
                  f"类型:{r['path_type']} | 预算:{r.get('budget_total_4year','N/A')}")

    elif args.domain == 'gaokao':
        if not args.province or not args.year or not args.rank:
            print("错误: gaokao 查询需要 --province、--year、--rank 参数")
            service.db.close()
            sys.exit(1)

        rank_range = (
            max(1, args.rank - args.rank_range),
            args.rank + args.rank_range
        )
        results = service.query_major_groups(
            province=args.province,
            year=args.year,
            rank_range=rank_range,
            subject_combination=args.subject,
            curriculum=args.curriculum or "3+1+2物理",
            tiers=[args.tier] if args.tier else None,
            batch=args.batch,
            candidate_rank=args.rank,
        )
        density = service.query_rank_density(
            args.province, args.year, args.curriculum or "3+1+2物理", args.rank)

        print(f"\n=== {args.province} {args.year}年 专业组投档线 ({len(results)}条) ===")
        if density.get('status') == 'missing':
            print(f"  {density['message']}")
        if not results:
            print("  暂无数据，请先运行爬虫")
        for r in results[:50]:
            print(f"  {r['legalName']} | {r['majorGroup']} | {r.get('groupName') or '待确认 [无来源]'}")
            print(f"    选科:{r.get('subjectRequirement')} | "
                  f"投档:{r.get('minScore','待确认 [无来源]')}分/"
                  f"{r.get('minScoreOrder','待确认 [无来源]')}名 | "
                  f"计划:{r.get('planEnrollNum','待确认 [无来源]')} | "
                  f"变化:{r.get('planChangePercent','待确认 [无来源]')}")
            print(f"    档位:{r.get('rank_band','待确认')} | "
                  f"{r.get('rank_band_reason','位次数据待确认 [无来源]')} | "
                  f"计划风险:{r.get('plan_change_risk','待确认')} | "
                  f"{r.get('plan_change_reason','招生计划变化待确认 [无来源]')}")
            print(f"    趋势:{r.get('trend_status','数据不足')} | "
                  f"{r.get('biennial_pattern','待确认 [无来源]')} | "
                  f"{r.get('trend_risk','待确认 [无来源]')}")
            print(f"    来源:{r.get('source','待确认 [无来源]')} | "
                  f"置信度:{r.get('confidence','待确认 [无来源]')}")

    service.db.close()


def cmd_validate(args):
    """数据校验"""
    validator = DataValidator(args.db)
    if args.province:
        validator.validate_province(args.province)
    validator.generate_report()
    validator.close()


def cmd_crawl(args):
    """执行爬虫"""
    print("请使用: python crawler/baidu_api.py [参数]")
    print("示例:")
    print("  python crawler/baidu_api.py --provinces 广东 湖南")
    print("  python crawler/baidu_api.py --provinces 广东 --years 2024")
    print("  python crawler/baidu_api.py --single 华南理工大学:广东:2024")




def _parse_int_list(value, default):
    if not value:
        return default
    return [int(v.strip()) for v in str(value).split(',') if v.strip()]


def _resolve_rank_inputs(args, default):
    has_min = getattr(args, 'rank_min', None) is not None
    has_max = getattr(args, 'rank_max', None) is not None
    if has_min or has_max:
        if not (has_min and has_max):
            raise ValueError('--rank-min and --rank-max must be provided together')
        rank_min = int(args.rank_min)
        rank_max = int(args.rank_max)
        if rank_min <= 0 or rank_max <= 0 or rank_min > rank_max:
            raise ValueError('--rank-min/--rank-max must be positive and rank-min <= rank-max')
        step = int(getattr(args, 'rank_step', None) or 5000)
        if step <= 0:
            raise ValueError('--rank-step must be positive')
        ranks = list(range(rank_min, rank_max + 1, step))
        if ranks[-1] != rank_max:
            ranks.append(rank_max)
        mode = 'estimated_range'
        desc = f'{rank_min}-{rank_max}, step={step}'
    else:
        ranks = _parse_int_list(getattr(args, 'ranks', None), default)
        mode = 'estimated_multi_rank' if len(ranks) > 1 else 'single_rank'
        desc = ','.join(str(r) for r in ranks)
    if getattr(args, 'estimated', False) and mode == 'single_rank':
        mode = 'estimated_single_rank'
    return ranks, mode, desc


def _add_issue(bucket, category, code, message, action, severity='fail', count=None):
    bucket.append({
        'severity': severity,
        'category': category,
        'code': code,
        'message': message,
        'action': action,
        'count': count,
    })


def cmd_candidate_pool(args):
    """Build a prioritized candidate pool for plan verification."""
    service = DataQueryService(args.db)
    try:
        ranks, rank_mode, rank_desc = _resolve_rank_inputs(
            args, [5000, 15000, 30000, 60000, 100000])
        pool = service.get_candidate_pool(
            province=args.province,
            year=args.year,
            curriculum=args.curriculum,
            subject_combination=args.subject,
            ranks=ranks,
            rank_range=args.rank_range,
            per_band=args.per_band,
            batch=args.batch,
        )
        print(f"\n=== Candidate Pool: {args.province} {args.year} ({len(pool)} groups) ===")
        if rank_mode != 'single_rank':
            print(f"预估模式: 使用位次输入 {rank_desc}；出分后需用官方单一位次重跑 candidate-pool/quality-gate")
        unverified = 0
        schools = []
        for row in pool:
            if row['legalName'] not in schools:
                schools.append(row['legalName'])
            if not row.get('plan_verified'):
                unverified += 1
            print(
                f"  rank={row['candidate_rank']} {row['candidate_band']} | "
                f"{row['legalName']} group={row['majorGroup']} | "
                f"minRank={row.get('minScoreOrder')} | "
                f"trend={row.get('trend_status')} | "
                f"biennial={row.get('biennial_pattern')} | "
                f"planChange={row.get('planChangePercent')} | "
                f"planRisk={row.get('plan_change_risk')}"
            )
        print(f"\nCandidate schools: {len(schools)}")
        print(f"Plan changes needing verification: {unverified}/{len(pool)}")
        if unverified:
            print("Plan risk is not cleared; do not mark as passed in final reports.")
        trend_pending = sum(1 for row in pool if row.get('trend_status') == '数据不足')
        if trend_pending:
            print(f"Three-year trend pending: {trend_pending}/{len(pool)}; mark as 数据不足/待确认 [无来源].")
        if args.schools_out:
            with open(args.schools_out, 'w', encoding='utf-8', newline='') as f:
                for school in schools:
                    f.write(school + '\n')
            print(f"Candidate school list written: {args.schools_out}")
    finally:
        service.db.close()


def cmd_import_one_division(args):
    """Import one-division CSV. Required columns: score,cum_rank,section_count."""
    db = DBConn(args.db)
    try:
        db.initSchema()
        count = 0
        with open(args.file, 'r', encoding='utf-8-sig', newline='') as f:
            reader = csv.DictReader(f)
            required = {'score', 'cum_rank', 'section_count'}
            missing = required - set(reader.fieldnames or [])
            if missing:
                raise ValueError(f"CSV missing columns: {', '.join(sorted(missing))}")
            for row in reader:
                db.execSqlWithParams(
                    """
                    INSERT OR REPLACE INTO one_division_table
                    (province, year, curriculum, score, cum_rank, section_count,
                     source, source_url, confidence, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))
                    """,
                    (
                        args.province, str(args.year), args.curriculum,
                        int(row['score']), int(row['cum_rank']), int(row['section_count']),
                        args.source, args.source_url or args.file, args.confidence,
                    ),
                )
                count += 1
        db.execSqlWithParams(
            """
            INSERT INTO data_source_log (
                domain, table_name, source_type, source_url, record_count,
                status, started_at, finished_at
            ) VALUES (?, ?, ?, ?, ?, 'success', datetime('now'), datetime('now'))
            """,
            (
                'gaokao',
                'one_division_table',
                'manual_csv',
                args.source_url or args.file,
                count,
            ),
        )
        print(f"Imported one-division rows: {args.province} {args.year} {args.curriculum} {count}")
    finally:
        db.close()


def cmd_quality_gate(args):
    """Run hard pre-delivery data quality checks."""
    service = DataQueryService(args.db)
    failures = []
    warnings = []
    try:
        ranks, rank_mode, rank_desc = _resolve_rank_inputs(
            args, [5000, 15000, 30000, 60000, 100000])
        pool = service.get_candidate_pool(
            province=args.province,
            year=args.year,
            curriculum=args.curriculum,
            subject_combination=args.subject,
            ranks=ranks,
            rank_range=args.rank_range,
            per_band=args.per_band,
            batch=args.batch,
        )
        if not pool:
            _add_issue(
                failures, 'coverage', 'empty_candidate_pool',
                'Candidate pool is empty; cannot build tiered recommendations',
                'Check province/year/curriculum/batch/rank inputs or data coverage.',
            )

        band_counts = {}
        for row in pool:
            band = row.get('candidate_band')
            band_counts[band] = band_counts.get(band, 0) + 1
        if band_counts.get('保', 0) == 0:
            _add_issue(
                failures, 'recommendation_mix', 'no_safe_groups',
                'Candidate pool has no safe groups; all-rush/no-safe risk',
                'Broaden rank inputs or add safer candidate ranks before delivery.',
                count=0,
            )

        plan_unknown = [r for r in pool if not r.get('plan_verified')]
        if plan_unknown:
            _add_issue(
                failures, 'plan_change', 'plan_change_pending',
                f'Plan risk not cleared: {len(plan_unknown)}/{len(pool)} candidate groups have empty planChangePercent',
                'Keep 招生计划变化 as 待确认 [无来源] or verify planChangePercent before using these groups.',
                count=len(plan_unknown),
            )
        high_plan_risk = [r for r in pool if r.get('plan_change_risk') == '高风险']
        if high_plan_risk:
            _add_issue(
                failures, 'plan_change', 'plan_change_gt_20pct',
                f'Plan change >20% groups: {len(high_plan_risk)}',
                'Flag >20% plan-change risk in the report and adjust rank-fit reasoning.',
                count=len(high_plan_risk),
            )

        trend_pending = [r for r in pool if r.get('trend_status') == '数据不足']
        if trend_pending:
            _add_issue(
                failures, 'trend', 'trend_data_insufficient',
                f'Three-year trend pending: {len(trend_pending)}/{len(pool)} candidate groups',
                'Do not infer stability or biennial pattern; output 数据不足/待确认 [无来源] for these rows.',
                count=len(trend_pending),
            )
        biennial_risk = [r for r in pool if r.get('biennial_pattern') == '疑似大小年']
        if biennial_risk:
            _add_issue(
                warnings, 'trend', 'suspected_biennial_pattern',
                f'Suspected biennial-pattern risk: {len(biennial_risk)} candidate groups',
                'Mark 大小年风险 and avoid overconfident rank-fit language.',
                severity='warn',
                count=len(biennial_risk),
            )

        for rank in ranks:
            density = service.query_rank_density(args.province, args.year, args.curriculum, rank)
            if density.get('status') != 'ok':
                _add_issue(
                    warnings, 'rank_density', 'rank_density_pending',
                    f'{rank}: rank density pending [no source]',
                    'Keep rank-density reasoning as 待确认 [无来源] until one-division data is imported.',
                    severity='warn',
                )

        missing_source = service.db.execQuery(
            """SELECT COUNT(*) FROM major_group_score
               WHERE province=? AND year=? AND (source IS NULL OR source='')""",
            (args.province, str(args.year)),
        )[0][0]
        if missing_source:
            _add_issue(
                failures, 'source', 'major_group_source_missing',
                f'Major-group rows missing source: {missing_source}',
                'Do not use unsourced major-group rows in recommendations.',
                count=missing_source,
            )

        if rank_mode != 'single_rank':
            _add_issue(
                warnings, 'rank_input', 'estimated_rank_mode',
                f'Estimated mode: rank input {rank_desc}',
                'Before final delivery, rerun with the official single rank or keep a clear estimated-mode disclaimer.',
                severity='warn',
            )

        payload = {
            'province': args.province,
            'year': args.year,
            'rank_mode': rank_mode,
            'rank_input': rank_desc,
            'candidate_pool_count': len(pool),
            'band_counts': band_counts,
            'failures': failures,
            'warnings': warnings,
            'passed': not failures,
        }
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(f"\n=== Quality Gate: {args.province} {args.year} ===")
            print(f"Candidate pool: {len(pool)} groups | bands: {band_counts}")
            if rank_mode != 'single_rank':
                print(f"预估模式: 使用位次输入 {rank_desc}；最终报告前需用官方单一位次复核")
            if warnings:
                print("\nWarnings:")
                for item in warnings:
                    print(f"  - [{item['category']}/{item['code']}] {item['message']}")
                    print(f"    action: {item['action']}")
            if failures:
                print("\nFailed:")
                for item in failures:
                    print(f"  - [{item['category']}/{item['code']}] {item['message']}")
                    print(f"    action: {item['action']}")
        if failures:
            sys.exit(2)
        if not args.json:
            print("\nPassed: ready for manual report review")
    finally:
        service.db.close()

def main():
    parser = argparse.ArgumentParser(
        description='gaokao-data-service — 高考志愿数据服务层',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  python main.py init                          初始化数据库+填充种子数据
  python main.py query --domain coverage       查看省份数据覆盖
  python main.py query --domain quality         查看数据质量报告
  python main.py query --domain gaokao --province 广东 --year 2024 --rank 15000 --curriculum "3+1+2物理"
  python main.py query --domain sino-foreign    查询中外合办
  python main.py query --domain overseas        查询海外院校
  python main.py query --domain paths           查询留学路径
  python main.py validate --province 广东       校验广东省数据
  python main.py crawl                          查看爬虫使用说明
        """
    )

    subparsers = parser.add_subparsers(dest='command', help='子命令')

    # init
    init_parser = subparsers.add_parser('init', help='初始化数据库')
    init_parser.add_argument('--db', default=None, help='数据库路径')

    # query
    query_parser = subparsers.add_parser('query', help='查询数据')
    query_parser.add_argument('--domain', default='coverage',
                              choices=['coverage', 'quality', 'gaokao', 'sino-foreign', 'overseas', 'paths'],
                              help='查询域')
    query_parser.add_argument('--province', default=None, help='省份')
    query_parser.add_argument('--year', default=None, help='年份')
    query_parser.add_argument('--rank', type=int, default=None, help='考生位次')
    query_parser.add_argument('--rank-range', type=int, default=5000, help='位次搜索范围')
    query_parser.add_argument('--subject', default=None, help='选科组合')
    query_parser.add_argument('--curriculum', default='3+1+2物理', help='选科类别')
    query_parser.add_argument('--tier', default=None, help='院校层次')
    query_parser.add_argument('--batch', default='本科批', help='批次')
    query_parser.add_argument('--country', default=None, help='国家')
    query_parser.add_argument('--plan-type', default=None, help='计划类型')
    query_parser.add_argument('--path-type', default=None, help='路径类型')
    query_parser.add_argument('--db', default=None, help='数据库路径')

    # validate
    validate_parser = subparsers.add_parser('validate', help='数据校验')
    validate_parser.add_argument('--province', default=None, help='省份')
    validate_parser.add_argument('--db', default=None, help='数据库路径')

    # crawl
    subparsers.add_parser('crawl', help='爬虫使用说明')

    # candidate-pool
    candidate_parser = subparsers.add_parser('candidate-pool', help='build candidate pool')
    candidate_parser.add_argument('--province', default='广东', help='province')
    candidate_parser.add_argument('--year', default='2024', help='year')
    candidate_parser.add_argument('--curriculum', default='3+1+2物理', help='curriculum')
    candidate_parser.add_argument('--subject', default='物理+化学+生物', help='subject combination')
    candidate_parser.add_argument('--ranks', default='5000,15000,30000,60000,100000', help='comma separated ranks')
    candidate_parser.add_argument('--rank-min', type=int, default=None, help='estimated rank range lower bound')
    candidate_parser.add_argument('--rank-max', type=int, default=None, help='estimated rank range upper bound')
    candidate_parser.add_argument('--rank-step', type=int, default=5000, help='estimated rank range step')
    candidate_parser.add_argument('--estimated', action='store_true', help='mark rank input as estimated')
    candidate_parser.add_argument('--rank-range', type=int, default=5000, help='rank search range')
    candidate_parser.add_argument('--per-band', type=int, default=10, help='max candidates per rank band')
    candidate_parser.add_argument('--batch', default='本科批', help='batch')
    candidate_parser.add_argument('--schools-out', default=None, help='write candidate school names')
    candidate_parser.add_argument('--db', default=None, help='database path')

    # import-one-division
    od_parser = subparsers.add_parser('import-one-division', help='import one-division CSV')
    od_parser.add_argument('--province', required=True, help='province')
    od_parser.add_argument('--year', required=True, help='year')
    od_parser.add_argument('--curriculum', required=True, help='curriculum')
    od_parser.add_argument('--file', required=True, help='CSV with score,cum_rank,section_count')
    od_parser.add_argument('--source', required=True, help='source name')
    od_parser.add_argument('--source-url', default=None, help='source URL or file provenance')
    od_parser.add_argument('--confidence', default='high', help='confidence')
    od_parser.add_argument('--db', default=None, help='database path')

    # quality-gate
    gate_parser = subparsers.add_parser('quality-gate', help='run pre-delivery quality gate')
    gate_parser.add_argument('--province', default='广东', help='province')
    gate_parser.add_argument('--year', default='2024', help='year')
    gate_parser.add_argument('--curriculum', default='3+1+2物理', help='curriculum')
    gate_parser.add_argument('--subject', default='物理+化学+生物', help='subject combination')
    gate_parser.add_argument('--ranks', default='5000,15000,30000,60000,100000', help='comma separated ranks')
    gate_parser.add_argument('--rank-min', type=int, default=None, help='estimated rank range lower bound')
    gate_parser.add_argument('--rank-max', type=int, default=None, help='estimated rank range upper bound')
    gate_parser.add_argument('--rank-step', type=int, default=5000, help='estimated rank range step')
    gate_parser.add_argument('--estimated', action='store_true', help='mark rank input as estimated')
    gate_parser.add_argument('--rank-range', type=int, default=5000, help='rank search range')
    gate_parser.add_argument('--per-band', type=int, default=10, help='max candidates per rank band')
    gate_parser.add_argument('--batch', default='本科批', help='batch')
    gate_parser.add_argument('--json', action='store_true', help='emit machine-readable quality gate result')
    gate_parser.add_argument('--db', default=None, help='database path')

    args = parser.parse_args()

    if args.command == 'init':
        cmd_init(args)
    elif args.command == 'query':
        cmd_query(args)
    elif args.command == 'validate':
        cmd_validate(args)
    elif args.command == 'crawl':
        cmd_crawl(args)
    elif args.command == 'candidate-pool':
        cmd_candidate_pool(args)
    elif args.command == 'import-one-division':
        cmd_import_one_division(args)
    elif args.command == 'quality-gate':
        cmd_quality_gate(args)
    else:
        parser.print_help()


if __name__ == '__main__':
    main()
