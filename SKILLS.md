# Codex Skills Index

本项目的 Codex skills 位于隐藏目录 `.agents/skills/`。这是 Codex repo-scoped skill 的标准位置。

| 调用名 | 文件位置 | 职责 |
|---|---|---|
| `$gaokao-zhiyuan` | `.agents/skills/gaokao-zhiyuan/SKILL.md` | 完整编排 |
| `$gaokao-profile` | `.agents/skills/gaokao-profile/SKILL.md` | 画像解析 |
| `$gaokao-match` | `.agents/skills/gaokao-match/SKILL.md` | 院校专业组匹配 |
| `$gaokao-sino-foreign` | `.agents/skills/gaokao-sino-foreign/SKILL.md` | 中外合办匹配 |
| `$gaokao-abroad` | `.agents/skills/gaokao-abroad/SKILL.md` | 留学与曲线路径 |
| `$gaokao-risk-check` | `.agents/skills/gaokao-risk-check/SKILL.md` | 风险检查 |
| `$gaokao-report` | `.agents/skills/gaokao-report/SKILL.md` | 报告生成 |
| `$gaokao-data-service` | `.agents/skills/gaokao-data-service/SKILL.md` | 数据查询和校验 |

查看命令：

```powershell
Get-ChildItem -Force .\.agents\skills
```
