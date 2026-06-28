# 高考志愿规划 Claude Code 工作区

> Claude Code 项目规范入口。与 Codex 版共用同一套数据服务、文档模板和合成样例。

## 项目简介

这是一个高考志愿规划 AI 辅助系统的 Claude Code 适配层。通过 Claude Code slash commands、项目规则和 Stop hook，将考生结构化画像转化为专业组级别的志愿推荐报告。

同一仓库也支持 Codex：

- Claude Code：读取 `CLAUDE.md`、`.claude/settings.json` 和 `.claude/skills/*/SKILL.md`。
- Codex：读取 `AGENTS.md`、`.agents/skills/*` 和 `.agents/references/*`。

## 目录结构

```text
.
├── CLAUDE.md                  # Claude Code 项目入口
├── .claude/settings.json      # Claude Code hook 与环境变量
├── .claude/skills/            # Claude Code 高考规划 Skills
├── gaokao-data-service/       # 本地数据服务
├── docs/                      # 模板、Schema、SOP 和设计说明
└── examples/                  # 合成样例
```

## Skill 调用约定

主入口：

```text
/gaokao-zhiyuan
```

子 Skill：

| Skill | 触发方式 | 职责 |
|---|---|---|
| gaokao-data-service | `/gaokao-data-service` | 本地数据查询、校验和增量更新 |
| gaokao-profile | `/gaokao-profile` | 画像解析 |
| gaokao-match | `/gaokao-match` | 院校专业组匹配 |
| gaokao-sino-foreign | `/gaokao-sino-foreign` | 中外合办评估 |
| gaokao-abroad | `/gaokao-abroad` | 留学与曲线路径评估 |
| gaokao-risk-check | `/gaokao-risk-check` | 风险审查 |
| gaokao-report | `/gaokao-report` | 报告生成 |

测试输入：

```text
examples/synthetic_profile.json
```

该文件是合成样例，不对应任何真实考生。

## 常用命令

```powershell
python -m pip install -r requirements.txt
python gaokao-data-service/main.py init
python gaokao-data-service/main.py query --domain coverage
python gaokao-data-service/main.py query --domain quality
python gaokao-data-service/main.py validate --province 广东
python gaokao-data-service/crawler/baidu_api.py --provinces 广东 湖南
```

## 关键约束

1. 推荐必须标注到专业组级别，不得用学校整体最低线替代专业组线。
2. 位次数据优先于分数数据。
3. 每个数据单元格必须内联标注来源编号，例如 `[N]`。
4. 查不到确切数据必须标注 `待确认 [无来源]`。
5. 推荐理由必须包含：画像特征 -> 专业匹配 -> 排位匹配 -> 预算匹配。
6. 必须过滤掉与考生选科组合不匹配的专业组。
7. 招生计划变化超过 20% 必须标注并修正位次预期。
8. 不承诺录取，不编造数据、来源、概率、费用或截止日期。
9. 中外合办和留学方案必须同时核验预算、语言能力、专业分流和申请风险。
10. 最终报告必须包含免责声明。

## 数据与隐私边界

本开源仓库不包含真实考生画像、完整 SQLite 数据库、原始 PDF/DOCX、字体、缓存、构建产物或旧项目 Git 历史。生成报告和真实画像不要提交到 Git。

## 参考说明

数据查询方案和早期 API 梳理曾参考 `hewguo/gaokao2025`，详见 `THIRD_PARTY_NOTICES.md`。当前仓库不包含该上游项目代码目录。
