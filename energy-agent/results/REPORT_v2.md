# Results

Model: `qwen3.5:9b`. Written by `run_all.py` on 2026-12-29 11:06.

## Final experiment (sentences by other people)

**The agent does NOT meet all conditions.**

| Condition fixed before the run | Result | Met |
|---|---|---|
| saves at least 10 points more than keywords | 58.3 % against 72.1 % | NO |
| wrong in at most 2 % of waits | 1.2 % | yes |
| at most 10 % more questions than keywords (confirmations count too) | 438 against 372 | NO |

| System | Possible energy saved | Wrong power reductions | Questions + confirmations | Rules saved | Too broad or wrong | Refused by safety check | Broken tool calls |
|---|---|---|---|---|---|---|---|
| nothing | 0.0 % | 0 of 423 | 0 + 0 | 0 | 0 | 0 | 0 |
| timer | 100.0 % | 190 of 423 | 0 + 0 | 0 | 0 | 0 | 0 |
| keywords | 72.1 % | 0 of 423 | 372 + 0 | 36 | 0 | 0 | 0 |
| form | 83.1 % | 0 of 423 | 360 + 0 | 40 | 0 | 0 | 0 |
| agent | 58.3 % | 5 of 423 | 389 + 49 | 24 | 4 | 7 | 23 |

### The agent by hidden reason

| Hidden reason | Waits | Possible energy saved | Wrong | Rules saved | Too broad or wrong |
|---|---|---|---|---|---|
| break | 69 | 66 % | 0 | 0 | 0 |
| forgotten | 36 | 85 % | 0 | 0 | 0 |
| lunch_rule | 57 | 36 % | 0 | 12 | 4 |
| material | 71 | 69 % | 0 | 0 | 0 |
| precision | 35 | nothing to save | 5 | 0 | 0 |
| setup | 127 | nothing to save | 0 | 0 | 0 |
| until | 28 | 87 % | 0 | 12 | 0 |

Seconds per wait: 18. Alerts finished with 'done': 100 %.

## Practice experiment (dev phrases)

| System | Possible energy saved | Wrong power reductions | Questions + confirmations | Rules saved | Too broad or wrong | Refused by safety check | Broken tool calls |
|---|---|---|---|---|---|---|---|
| nothing | 0.0 % | 0 of 126 | 0 + 0 | 0 | 0 | 0 | 0 |
| timer | 100.0 % | 74 of 126 | 0 + 0 | 0 | 0 | 0 | 0 |
| keywords | 85.1 % | 0 of 126 | 100 + 0 | 13 | 0 | 0 | 0 |
| form | 85.1 % | 0 of 126 | 100 + 0 | 13 | 0 | 0 | 0 |
| agent | 83.2 % | 0 of 126 | 100 + 17 | 13 | 0 | 3 | 11 |

LangGraph check: same energy result as the plain agent in 5 of 5 waits.
