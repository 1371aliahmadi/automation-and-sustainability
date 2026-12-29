# Version 3, practice on the sentences used up by version 2

Model `qwen3.5:9b`, code 76c08c, 2026-12-29 12:45, 423 waits.
Left over: energy at 0.179 EUR/kWh minus 10 s per question at 40 EUR/h (both assumed for the time).

| system | saved % | wrong | questions | confirmations | waits with AI | left over EUR | worth it below s per answer |
|---|---|---|---|---|---|---|---|
| perfect form | 83.1 | 0 | 360 | 0 | 0 | -13.0 | 6.8 |
| script + form by qwen3.5:9b | 82.8 | 0 | 362 | 18 | 39 | -15.3 | 6.4 |
| keywords | 72.1 | 0 | 372 | 0 | 0 | -17.9 | 5.7 |
| script + agent qwen3.5-9b (earlier code d537a5) | 71.2 | 0 | 383 | 39 | 51 | -23.7 | 4.9 |
| version 2 agent | 58.3 | 5 | 389 | 49 | 423 | -29.7 | 3.9 |
| script + form by qwen3.5-9b (earlier code d537a5) | 48.2 | 0 | 362 | 0 | 39 | -24.6 | 3.9 |

Saved % by situation:

| kind | keywords | perfect form | version 2 agent | script + form by qwen3.5:9b | script + agent qwen3.5-9b (earlier code d537a5) | script + form by qwen3.5-9b (earlier code d537a5) |
|---|---|---|---|---|---|---|
| break | 80.0 | 80.0 | 66.0 | 80.0 | 80.0 | 80.0 |
| forgotten | 86.0 | 86.0 | 85.0 | 86.0 | 86.0 | 86.0 |
| lunch_rule | 62.0 | 90.0 | 36.0 | 89.0 | 60.0 | 0.0 |
| material | 71.0 | 71.0 | 69.0 | 71.0 | 71.0 | 71.0 |
| precision |  |  |  |  |  |  |
| setup |  |  |  |  |  |  |
| until | 97.0 | 97.0 | 87.0 | 97.0 | 95.0 | 97.0 |
