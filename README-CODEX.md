# 高考志愿规划 Codex 适配版

这是从原 Harness/Claude Code 工作区迁移出的 Codex 原生项目。

## 使用方式

1. 在 Codex 中打开本目录。
2. 确认项目为 trusted project。
3. 使用 `$gaokao-zhiyuan` 运行完整流程。
4. 使用 `examples/synthetic_profile.json` 做首次联调。

## Codex 适配点

- `AGENTS.md`：项目级硬约束与交付质检规则。
- `.agents/skills/*/SKILL.md`：Codex repo-scoped skills。
- `.agents/references/*.md`：承接原 Memory 知识库。
- `OPEN_SOURCE_CHECKLIST.md`：开源发布前检查清单。

## 目录

```text
.
├── AGENTS.md
├── README-CODEX.md
├── .agents/
│   ├── skills/
│   └── references/
├── docs/
├── examples/
├── gaokao-data-service/
└── gaokao2025/
```

## 注意

Codex 的 `/xxx` 大多是内置 slash commands。项目工作流请用 `$gaokao-zhiyuan` 或通过 `/skills` 选择技能。
