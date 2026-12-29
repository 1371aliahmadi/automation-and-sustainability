# Results

Model: `qwen3.5:9b`. Written by `run_all.py` on 2026-12-25 10:22.

## Final experiment (test phrases)

**The agent does NOT meet all conditions.**

| Condition fixed before the run | Result | Met |
|---|---|---|
| saves at least 10 points more than keywords | 69.3 % against 33.7 % | yes |
| wrong in at most 2 % of waits | 4.2 % | NO |
| at most 10 % more questions than keywords | 272 against 322 | yes |

| System | Possible energy saved | Wrong power reductions | Questions | Rules saved | Too broad or wrong | Refused by safety check | Broken tool calls |
|---|---|---|---|---|---|---|---|
| nothing | 0.0 % | 0 of 407 | 0 | 0 | 0 | 0 | 0 |
| timer | 100.0 % | 200 of 407 | 0 | 0 | 0 | 0 | 0 |
| keywords | 33.7 % | 0 of 407 | 322 | 40 | 0 | 0 | 0 |
| form | 76.8 % | 0 of 407 | 322 | 40 | 0 | 0 | 0 |
| agent | 69.3 % | 17 of 407 | 272 | 42 | 29 | 7 | 28 |

### The agent by hidden reason

| Hidden reason | Waits | Possible energy saved | Wrong | Rules saved | Too broad or wrong |
|---|---|---|---|---|---|
| break | 57 | 65 % | 0 | 0 | 0 |
| forgotten | 47 | 43 % | 0 | 0 | 0 |
| lunch_rule | 25 | 76 % | 0 | 11 | 11 |
| material | 78 | 85 % | 0 | 0 | 0 |
| precision | 52 | nothing to save | 0 | 12 | 0 |
| setup | 84 | nothing to save | 16 | 3 | 3 |
| until | 64 | 24 % | 1 | 16 | 15 |

Seconds per wait: 14. Alerts finished with 'done': 99 %.

## Practice experiment (dev phrases)

| System | Possible energy saved | Wrong power reductions | Questions | Rules saved | Too broad or wrong | Refused by safety check | Broken tool calls |
|---|---|---|---|---|---|---|---|
| nothing | 0.0 % | 0 of 126 | 0 | 0 | 0 | 0 | 0 |
| timer | 100.0 % | 74 of 126 | 0 | 0 | 0 | 0 | 0 |
| keywords | 85.1 % | 0 of 126 | 100 | 13 | 0 | 0 | 0 |
| form | 85.1 % | 0 of 126 | 100 | 13 | 0 | 0 | 0 |
| agent | 43.9 % | 2 of 126 | 80 | 16 | 8 | 1 | 6 |

LangGraph check: same energy result as the plain agent in 5 of 5 waits.
