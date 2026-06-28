-- ============================================================
-- 高考志愿数据服务层 — 数据库 Schema
-- 数据查询方案的早期表结构梳理曾参考：
-- https://github.com/hewguo/gaokao2025
-- ============================================================

-- ============================================================
-- 1. 国内院校投档线 — 基础表（已有）
-- ============================================================

-- 高校信息表（已有，来自gaokao2025）
-- CREATE TABLE IF NOT EXISTS college_info (
--     id INTEGER PRIMARY KEY AUTOINCREMENT,
--     logourl TEXT,
--     college_name TEXT,
--     rankTypeShow TEXT,
--     rankType TEXT,
--     rank TEXT,
--     globalRank TEXT,
--     uniqueRank TEXT,
--     province TEXT,
--     city TEXT,
--     location TEXT,
--     school_type TEXT,
--     education TEXT,
--     nature TEXT,
--     batch TEXT,
--     score_city TEXT,
--     score_list TEXT,
--     tag TEXT,
--     logo BLOB
-- );

-- 学校投档线表（已有）
-- CREATE TABLE IF NOT EXISTS schoolscore (
--     id INTEGER PRIMARY KEY AUTOINCREMENT,
--     legalName TEXT,
--     province TEXT,
--     year TEXT,
--     curriculum TEXT,
--     batchName TEXT,
--     enrollType TEXT,
--     minScore TEXT,
--     minScoreOrder TEXT,
--     minCha TEXT,
--     enrollNum TEXT
-- );

-- 专业分数线表（已有）
-- CREATE TABLE IF NOT EXISTS majorscore (
--     id INTEGER PRIMARY KEY AUTOINCREMENT,
--     legalName TEXT,
--     majorName TEXT,
--     province TEXT,
--     year TEXT,
--     curriculum TEXT,
--     batchName TEXT,
--     tags TEXT,
--     minScore TEXT,
--     minScoreOrder TEXT,
--     simpleMajorName TEXT,
--     majorNameDesc TEXT,
--     simplifySpecialCourse TEXT,
--     specialCourse TEXT,
--     majorGroup TEXT
-- );

-- 招生计划表（已有）
-- CREATE TABLE IF NOT EXISTS college_plan (
--     id INTEGER PRIMARY KEY AUTOINCREMENT,
--     legalName TEXT,
--     major_name TEXT,
--     province TEXT,
--     curriculum TEXT,
--     category TEXT,
--     year TEXT,
--     batch_name TEXT,
--     enroll_num TEXT,
--     tuition TEXT,
--     lengthOfSchooling TEXT,
--     selectSubjects TEXT
-- );

-- ============================================================
-- 2. 国内院校投档线 — 新增核心表
-- ============================================================

-- 专业组投档线聚合表（新增：专业组粒度核心数据）
CREATE TABLE IF NOT EXISTS major_group_score (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    -- 院校标识
    legalName TEXT NOT NULL,              -- 院校名称
    college_tier TEXT,                    -- 院校层次：985/211/双一流/省重点/普通

    -- 专业组标识
    majorGroup TEXT NOT NULL,             -- 专业组号（如"201"、"202"）
    groupName TEXT,                       -- 专业组名称

    -- 地域与年份
    province TEXT NOT NULL,               -- 招生省份
    year TEXT NOT NULL,                   -- 招生年份

    -- 选科与批次
    curriculum TEXT,                      -- 选科类别（3+1+2物理/3+1+2历史/3+3综合）
    batchName TEXT,                       -- 批次名称（本科批/提前批等）
    subjectRequirement TEXT,              -- 选科要求（如"物理+化学"）

    -- 投档数据
    minScore TEXT,                        -- 组内最低投档分
    minScoreOrder TEXT,                   -- 组内最低投档位次
    avgScore TEXT,                        -- 组内平均分（如有）
    majorCount INTEGER,                   -- 组内专业数

    -- 招生计划
    planEnrollNum TEXT,                   -- 当年计划招生人数（组内合计）
    prevYearPlanNum TEXT,                 -- 上年计划招生人数
    planChangePercent TEXT,               -- 计划变化百分比

    -- 元信息
    source TEXT DEFAULT 'baidu_api',      -- 数据来源
    source_url TEXT,                      -- 来源URL
    confidence TEXT DEFAULT 'high',       -- 数据置信度：high/medium/low
    notes TEXT,                           -- 备注（如"计划变动修正"、"新增组-参考值"）
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now')),

    -- 唯一约束：同一院校+专业组+省份+年份唯一
    UNIQUE(legalName, majorGroup, province, year)
);

-- 专业组三年趋势视图索引
CREATE INDEX IF NOT EXISTS idx_mgs_lookup
    ON major_group_score(legalName, majorGroup, province, year);

-- 一分一段表（本轮先做安全降级，后续接入爬虫/解析器）
CREATE TABLE IF NOT EXISTS one_division_table (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    province TEXT NOT NULL,
    year TEXT NOT NULL,
    curriculum TEXT NOT NULL,
    score INTEGER NOT NULL,
    cum_rank INTEGER NOT NULL,
    section_count INTEGER,
    source TEXT,
    source_url TEXT,
    confidence TEXT DEFAULT 'medium',
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now')),
    UNIQUE(province, year, curriculum, score)
);

CREATE INDEX IF NOT EXISTS idx_odt_lookup
    ON one_division_table(province, year, curriculum, cum_rank);

-- ============================================================
-- 3. 中外合办数据
-- ============================================================

-- 中外合办机构/项目表
CREATE TABLE IF NOT EXISTS sino_foreign_program (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    -- 基本信息
    program_name TEXT NOT NULL,             -- 项目/机构名称
    chinese_institution TEXT NOT NULL,      -- 中方院校
    foreign_institution TEXT NOT NULL,      -- 外方院校
    foreign_country TEXT,                   -- 外方国家/地区

    -- 办学属性
    institution_type TEXT NOT NULL,         -- 'independent'独立法人 / 'secondary'二级学院 / 'project'合作项目
    plan_type TEXT,                         -- 'plan_nei'计划内 / 'plan_wai'计划外 / 'both'两者皆有
    education_level TEXT DEFAULT '本科',    -- 本科/硕士/博士

    -- 地域信息
    province TEXT,                          -- 办学省份
    city TEXT,                              -- 办学城市

    -- 培养模式
    training_model TEXT,                    -- '4+0' / '3+1' / '2+2' / '1+3' / 'mixed'
    major_name TEXT,                        -- 专业名称（合作项目特有）
    degree_cn TEXT,                         -- 中方授予学位
    degree_foreign TEXT,                    -- 外方授予学位

    -- 招生信息
    enroll_provinces TEXT,                  -- 招生省份（逗号分隔，独立法人机构适用）
    enroll_year_start TEXT,                 -- 首届招生年份
    subject_requirement TEXT,               -- 选科要求
    gaokao_score_tier TEXT,                 -- 高考分数层次要求（如"一本线以上"、"本科线以上"）

    -- 费用
    tuition_year TEXT,                      -- 年学费（人民币）
    tuition_total TEXT,                     -- 四年总学费
    domestic_tuition_phase TEXT,            -- 国内阶段学费
    overseas_tuition_phase TEXT,            -- 海外阶段学费

    -- 历年投档线（计划内项目，从百度API/招生网获取）
    score_2024 TEXT,                        -- 2024年最低投档分/位次
    score_2023 TEXT,                        -- 2023年最低投档分/位次
    score_2022 TEXT,                        -- 2022年最低投档分/位次
    score_province TEXT,                    -- 分数线对应的省份

    -- 升学与就业
    gaoyan_rate TEXT,                       -- 保研率/深造率
    employment_info TEXT,                   -- 就业信息

    -- 元信息
    approval_status TEXT DEFAULT 'approved', -- 审批状态
    source_url TEXT,                        -- 来源URL
    source_name TEXT,                       -- 来源名称
    verified INTEGER DEFAULT 0,             -- 是否人工验证
    notes TEXT,                             -- 备注
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now')),

    UNIQUE(program_name, chinese_institution, foreign_institution)
);

CREATE INDEX IF NOT EXISTS idx_sfp_province ON sino_foreign_program(province);
CREATE INDEX IF NOT EXISTS idx_sfp_plan_type ON sino_foreign_program(plan_type);

-- ============================================================
-- 4. 高考后留学数据
-- ============================================================

-- 海外院校表
CREATE TABLE IF NOT EXISTS overseas_university (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    -- 基本信息
    university_name TEXT NOT NULL,          -- 院校名称（中英文）
    university_name_en TEXT,                -- 英文名称
    country TEXT NOT NULL,                  -- 国家/地区
    city TEXT,                              -- 所在城市

    -- 排名
    qs_rank_2026 TEXT,                      -- QS 2026排名
    qs_rank_2025 TEXT,                      -- QS 2025排名
    the_rank_2026 TEXT,                     -- THE 2026排名
    is_top50 INTEGER DEFAULT 0,             -- 是否Top50
    is_top100 INTEGER DEFAULT 0,            -- 是否Top100

    -- 本科录取要求
    accepts_gaokao INTEGER DEFAULT 0,       -- 是否接受高考成绩直录
    gaokao_score_requirement TEXT,          -- 高考成绩要求
    gaokao_score_detail TEXT,               -- 高考成绩详细要求（如各科要求）
    ielts_requirement TEXT,                 -- 雅思要求
    toefl_requirement TEXT,                 -- 托福要求
    alevel_requirement TEXT,                -- A-Level要求（如有）
    other_requirements TEXT,                -- 其他录取要求（面试/作品集等）

    -- 费用（人民币）
    tuition_year_min TEXT,                  -- 年学费最低（万）
    tuition_year_max TEXT,                  -- 年学费最高（万）
    living_cost_year TEXT,                  -- 年生活费（万）
    total_cost_4year TEXT,                  -- 四年总费用区间（万）

    -- 申请时间线
    application_deadline_fall TEXT,         -- 秋季入学申请截止
    application_deadline_spring TEXT,       -- 春季入学申请截止
    enrollment_month TEXT DEFAULT '9',      -- 入学月份

    -- 奖学金
    has_scholarship INTEGER DEFAULT 0,      -- 是否有国际生奖学金
    scholarship_info TEXT,                  -- 奖学金信息

    -- 其他
    post_study_work_policy TEXT,            -- 毕业后工签政策
    website_url TEXT,                       -- 官网URL
    source_url TEXT,                        -- 数据来源URL
    notes TEXT,                             -- 备注
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now')),

    UNIQUE(university_name, country)
);

CREATE INDEX IF NOT EXISTS idx_ou_country ON overseas_university(country);
CREATE INDEX IF NOT EXISTS idx_ou_accepts_gaokao ON overseas_university(accepts_gaokao);

-- 留学路径方案表
CREATE TABLE IF NOT EXISTS study_abroad_path (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    -- 路径标识
    path_name TEXT NOT NULL,                -- 路径名称
    path_type TEXT NOT NULL,                -- 'direct'直接申请 / 'foundation'预科 / 'transfer'转学 / 'postgrad'国内本→海外硕
    country TEXT NOT NULL,                  -- 目标国家/地区

    -- 预算
    budget_min TEXT,                        -- 最低预算（万/年）
    budget_max TEXT,                        -- 最高预算（万/年）
    budget_total_4year TEXT,               -- 四年总预算区间（万）

    -- 录取要求
    gaokao_score_min TEXT,                  -- 最低高考分数要求
    language_min TEXT,                      -- 最低语言要求
    other_requirements TEXT,                -- 其他要求

    -- 时间线
    timeline_json TEXT,                     -- 时间线关键节点（JSON格式）
    preparation_months TEXT,                -- 建议准备周期（月）

    -- 评估
    difficulty TEXT,                        -- 难度：low/medium/high
    success_rate_hint TEXT,                 -- 成功率参考

    -- 优劣势
    pros TEXT,                              -- 优势（逗号分隔）
    cons TEXT,                              -- 劣势（逗号分隔）

    -- 典型院校
    example_universities TEXT,              -- 典型院校（逗号分隔）

    -- 元信息
    source_url TEXT,                        -- 来源URL
    notes TEXT,                             -- 备注
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now')),

    UNIQUE(path_name, country)
);

-- ============================================================
-- 5. 数据来源追踪表
-- ============================================================

CREATE TABLE IF NOT EXISTS data_source_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    domain TEXT NOT NULL,                    -- 数据域：gaokao/sino-foreign/overseas
    table_name TEXT NOT NULL,               -- 表名
    source_type TEXT NOT NULL,              -- 来源类型：api/crawl/manual/pdf_parse
    source_url TEXT,                        -- 来源URL
    record_count INTEGER,                   -- 更新记录数
    status TEXT DEFAULT 'success',          -- success/failed/partial
    error_msg TEXT,                         -- 错误信息
    started_at TEXT,
    finished_at TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);
