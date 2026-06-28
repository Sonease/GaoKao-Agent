# 开源发布检查清单

当前状态：已完成本地开源前清理。

## 已完成

- 已添加 `LICENSE`，采用 MIT License。
- 已初始化新的 Git 仓库，未沿用原始嵌套历史。
- 已移除 `gaokao2025/` 旧版目录。
- 已加入 Claude Code 适配层：`CLAUDE.md`、`.claude/settings.json` 和 `.claude/skills/*/SKILL.md`。
- 已移除完整 SQLite 数据库和原始第三方数据包。
- 已移除真实或半真实考生画像、生成报告、PDF/DOCX、字体、缓存、构建产物和本机 IDE 配置。
- 已提供合成样例：`examples/synthetic_profile.json`。
- 已保留第三方参考说明：`THIRD_PARTY_NOTICES.md`。
- 已执行本地敏感文件类型检查和 `git add --dry-run .` 检查。

## 发布前最后确认

- 在 GitHub 仓库设置中开启 secret scanning。
- 推送前确认 `git status` 和 `git add --dry-run .` 输出符合预期。
- 如后续重新引入上游代码、图片、字体、数据库或原始数据，应先确认授权。
