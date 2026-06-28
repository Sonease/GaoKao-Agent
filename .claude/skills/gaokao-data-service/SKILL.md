---
name: gaokao-data-service
description: 高考志愿数据服务层——统一的数据查询、校验和增量更新接口，覆盖国内院校投档线、中外合办项目和高考后留学数据
triggers:
  - /gaokao-data-service
---

# gaokao-data-service：高考志愿数据服务层 Skill

## 功能说明

为其他高考志愿规划 Skill 提供结构化的本地数据查询服务。优先使用本地 SQLite 数据库；缺失数据必须标注 `待确认 [无来源]`，不得编造。

## 常用命令

```powershell
# 初始化数据库和种子数据
python gaokao-data-service/main.py init

# 查看数据覆盖和质量
python gaokao-data-service/main.py query --domain coverage
python gaokao-data-service/main.py query --domain quality

# 查询国内院校专业组
python gaokao-data-service/main.py query --domain gaokao --province 广东 --year 2024 --rank 15000 --curriculum "3+1+2物理"

# 查询中外合办、海外院校、留学路径
python gaokao-data-service/main.py query --domain sino-foreign --province 广东
python gaokao-data-service/main.py query --domain overseas
python gaokao-data-service/main.py query --domain paths

# 数据校验
python gaokao-data-service/main.py validate --province 广东

# 查看爬虫用法
python gaokao-data-service/main.py crawl
```

## 数据域

| domain | 内容 |
|---|---|
| `gaokao` | 国内院校专业组投档线、位次、招生计划 |
| `coverage` | 本地数据覆盖情况 |
| `quality` | 数据质量报告 |
| `sino-foreign` | 中外合作办学机构/项目 |
| `overseas` | 海外院校录取要求与排名 |
| `paths` | 留学路径方案 |

## 查询原则

1. 推荐必须使用专业组粒度，不得用学校整体最低线替代。
2. 位次优先于分数。
3. 每个数据单元格都要保留来源标注。
4. 查不到或未核验的数据写 `待确认 [无来源]`。
5. 招生计划变化超过 20% 时必须提示风险。
6. 输出推荐前必须过滤选科要求。

## 数据目录

默认数据库路径：

```text
gaokao-data-service/data/gaokao2025.sqlite
```

该文件是本地运行产物，已被 `.gitignore` 排除，不应提交。

## 参考

- `gaokao-data-service/main.py`
- `gaokao-data-service/db/schema.sql`
- `gaokao-data-service/service/query.py`
- `[[data-source-priority]]`
- `[[chong-wen-bao-rules]]`
- `[[admission-tier-system]]`
