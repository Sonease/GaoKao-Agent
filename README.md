# 高考志愿规划 AI 工作区

这是一个面向高考志愿规划场景的 AI 工作区，同时支持 Codex 和 Claude Code。它把“考生画像解析、专业组匹配、冲稳保分档、中外合办与留学路径评估、风险审查、报告生成”整理成可复用的 skills，并配套一个本地 SQLite 数据查询服务。

> 说明：本仓库是开源准备版，不包含真实考生资料、完整数据库、原始 PDF/DOCX 数据源或生成报告。

## 主要功能

- 通过 Codex skills 或 Claude Code slash commands 编排高考志愿规划流程。
- 使用专业组粒度数据进行查询、筛选和冲稳保判断。
- 对选科、位次、招生计划变化、预算、语言能力等风险做结构化检查。
- 支持中外合作办学、海外本科/硕士路径和曲线路径的辅助评估。
- 提供本地数据服务，支持初始化数据库、查询覆盖度、数据质量检查和增量导入。

## 快速开始

安装依赖：

```powershell
python -m pip install -r requirements.txt
```

初始化本地数据库：

```powershell
python gaokao-data-service/main.py init
```

查看数据覆盖情况：

```powershell
python gaokao-data-service/main.py query --domain coverage
```

本地数据库默认生成在：

```text
gaokao-data-service/data/gaokao2025.sqlite
```

该路径已加入 `.gitignore`，不会被提交到仓库。

## Codex 使用方式

在 Codex 中打开本仓库后，可以调用完整流程：

```text
$gaokao-zhiyuan
```

也可以按阶段调用：

- `$gaokao-profile`：解析考生画像。
- `$gaokao-match`：按专业组进行院校匹配。
- `$gaokao-sino-foreign`：评估中外合作办学。
- `$gaokao-abroad`：评估留学和曲线路径。
- `$gaokao-risk-check`：执行风险审查。
- `$gaokao-report`：生成报告。
- `$gaokao-data-service`：查询和校验本地数据。

测试输入可使用：

```text
examples/synthetic_profile.json
```

这是合成样例，不对应任何真实考生。

## Claude Code 使用方式

在 Claude Code 中打开本仓库根目录后，可以调用完整流程：

```text
/gaokao-zhiyuan
```

Claude Code 入口文件：

- `CLAUDE.md`
- `.claude/settings.json`
- `.claude/skills/*/SKILL.md`

更详细说明见 `README-CLAUDE.md`。

## 目录结构

```text
.
├── .agents/                  # Codex repo-scoped skills 与 references
├── .claude/                  # Claude Code hooks 与 skills
├── docs/                     # 模板、Schema、SOP 和设计说明
├── examples/                 # 合成样例数据
├── gaokao-data-service/      # 本地数据查询、导入、校验服务
├── AGENTS.md                 # 项目级工作规则
├── CLAUDE.md                 # Claude Code 项目入口
├── LICENSE                   # MIT License
├── README-CLAUDE.md          # Claude Code 使用说明
├── SKILLS.md                 # skills 索引
├── THIRD_PARTY_NOTICES.md    # 第三方来源和许可说明
└── OPEN_SOURCE_CHECKLIST.md  # 开源发布前检查清单
```

## 数据与隐私边界

本仓库不会提交以下内容：

- 真实考生画像、分数、位次、预算、偏好或生成报告。
- 完整 SQLite 数据库。
- 原始 PDF/DOCX 招生资料。
- 字体文件、本机 IDE 配置、构建产物、缓存文件。
- 旧项目的嵌套 Git 历史。

如果你要发布派生数据，请先确认数据源授权，并在文档中保留来源、获取时间和处理方式。

## 第三方引用

本项目的数据查询方案和早期 API 梳理曾参考：

```text
https://github.com/hewguo/gaokao2025
```

当前仓库已移除 `gaokao2025/` 旧版代码目录，但仍在 `THIRD_PARTY_NOTICES.md` 中保留参考来源，便于说明项目演进脉络。

## 开源状态

- 已添加 MIT License。
- 已移除完整数据库、真实报告、原始 PDF/DOCX、字体、缓存、构建产物和旧项目 Git 历史。
- 已保留第三方参考说明，见 `THIRD_PARTY_NOTICES.md`。
- 推送前建议在 GitHub 上再次开启 secret scanning 和分支保护。

## 许可证

本项目采用 MIT License，详见 `LICENSE`。

## 免责声明

本项目仅用于高考志愿规划辅助分析和流程自动化实验，不构成录取承诺或正式填报建议。实际志愿填报应以各省教育考试院、高校招生章程和当年正式招生计划为准。
