# Version 3, final test with new sentences

Model `qwen3.5:9b`, code 4854df, 2026-12-29 13:35, 466 waits.
Left over: energy at 0.179 EUR/kWh minus 10 s per question at 40 EUR/h (both assumed for the time).

| system | saved % | wrong | questions | confirmations | waits with AI | left over EUR | worth it below s per answer |
|---|---|---|---|---|---|---|---|
| perfect form | 83.1 | 0 | 381 | 0 | 0 | -16.6 | 6.1 |
| script + form by qwen3.5:9b | 70.2 | 0 | 429 | 15 | 217 | -27.6 | 4.4 |
| keywords | 31.6 | 0 | 426 | 0 | 0 | -37.6 | 2.1 |

Saved % by situation:

| kind | keywords | perfect form | script + form by qwen3.5:9b |
|---|---|---|---|
| break | 0.0 | 80.0 | 39.0 |
| forgotten | 44.0 | 78.0 | 78.0 |
| lunch_rule | 77.0 | 94.0 | 91.0 |
| material | 0.0 | 75.0 | 75.0 |
| precision |  |  |  |
| setup |  |  |  |
| until | 91.0 | 91.0 | 38.0 |
