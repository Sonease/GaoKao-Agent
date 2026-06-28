# AGENTS.md

## Project Role

This is a Codex-adapted workspace for Gaokao application planning. The system turns a candidate profile into major-group-level recommendation reports with source tracking and risk checks.

## Mandatory Rules

- Recommend at the major group level. Do not use a school's overall minimum line as a substitute for a major group line.
- Prefer rank data over score data. Use recent three-year data when available.
- Every data cell used in a recommendation must include an inline source marker such as `[N]`.
- If data cannot be verified, write `待确认 [无来源]`. Do not invent data, sources, ranks, deadlines, fees, or admission probabilities.
- Filter out every major group whose subject requirements do not match the candidate's subjects.
- Each recommendation reason must follow this evidence chain: profile feature -> major fit -> rank fit -> budget fit.
- Do not promise admission. Every final report must include a disclaimer.
- Mark major-category enrollment, transfer limits, program diversion, plan changes greater than 20%, and early-batch lock-in risks when relevant.

## Codex Workflow

- Use `$gaokao-zhiyuan` for the full workflow.
- Use `$gaokao-profile`, `$gaokao-match`, `$gaokao-sino-foreign`, `$gaokao-abroad`, `$gaokao-risk-check`, and `$gaokao-report` for partial workflows.
- Resolve former Memory references like `[[data-source-priority]]` from `.agents/references/`.
- Prefer local data queries through `gaokao-data-service` before web search.

## Common Commands

```powershell
python gaokao-data-service/main.py init
python gaokao-data-service/main.py query --domain coverage
python gaokao-data-service/main.py query --domain quality
python gaokao-data-service/main.py validate --province 广东
python gaokao-data-service/crawler/baidu_api.py --provinces 广东 湖南
```

## Quality Gate

Before delivery, check:

- Subject requirements match the candidate profile.
- Source index numbers in tables match the source list.
- No recommendation relies on unsourced or fabricated data.
- The plan is not all reach options and has enough safer options.
- Sino-foreign and overseas recommendations fit the budget and language profile.
- The disclaimer is present.
