# Claude Code 使用说明

本仓库同时支持 Codex 和 Claude Code。Claude Code 入口由以下文件组成：

- `CLAUDE.md`
- `.claude/settings.json`
- `.claude/skills/*/SKILL.md`

## 快速使用

在 Claude Code 中打开仓库根目录，然后运行：

```text
/gaokao-zhiyuan
```

分步运行：

```text
/gaokao-profile examples/synthetic_profile.json
/gaokao-match examples/synthetic_profile.json
/gaokao-risk-check
/gaokao-report
```

## 数据服务

```powershell
python gaokao-data-service/main.py init
python gaokao-data-service/main.py query --domain coverage
python gaokao-data-service/main.py query --domain quality
```

默认数据库会生成在 `gaokao-data-service/data/gaokao2025.sqlite`，该文件已被 `.gitignore` 排除。

## 与 Codex 版的关系

Claude Code 版和 Codex 版共享同一套业务规则、文档模板、合成样例和数据服务，只是 skill 的放置目录不同：

- Codex：`.agents/skills/*/SKILL.md`
- Claude Code：`.claude/skills/*/SKILL.md`
