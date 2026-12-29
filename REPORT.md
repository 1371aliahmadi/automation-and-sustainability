# Savings and costs: AI agent, simple software or neither?

## Short answer

| Question | Energy agent | Tool agent |
|---|---|---|
| Does automation help the environment? | yes, it saves energy | yes, tools are used longer |
| Is the language model better than a simple script? | yes, with wording the script does not know | a little (7 % lower cost) |
| Is there something better than the language model? | yes, a form with buttons | yes, buttons |
| Does it pay off in money? | only if an answer takes less than 4.4 seconds | yes, with the assumptions below |

## 1. Energy agent

Test: four machine tools, 30 working days each, 466 waits, new workers' answers.

| | No automation | Keyword script | Script + Qwen | Form with buttons |
|---|---|---|---|---|
| Possible energy saved | 0 % | 31.6 % | **70.2 %** | 83.1 % |
| Energy saved | 0 kWh | 54.6 kWh | **121.2 kWh** | 143.5 kWh |
| CO2 saved | 0 kg | 20 kg | **44 kg** | 52 kg |
| Wrong power reductions | 0 | 0 | **0** | 0 |
| Questions and confirmations | 0 | 426 | **444** | 381 |

The form is an upper limit: in the test nobody makes a mistake in it.

In money, with 40 euro per hour for a worker (assumed):

| | Keyword script | Script + Qwen | Form with buttons |
|---|---|---|---|
| Energy saved | 9.78 € | 21.70 € | 25.68 € |
| Electricity of the AI (graphics card) | 0 € | less than 0.01 € | 0 € |
| Left over, 10 s per answer | −37.56 € | −27.64 € | −16.65 € |
| Left over, 5 s per answer | −13.89 € | −2.97 € | +4.51 € |
| Left over, 3 s per answer | −4.42 € | +6.90 € | +12.98 € |

- **The cost is people's time, not the AI.** Typing takes about 10 seconds, a button perhaps 3.
- **The keyword script is weak because of its word list.** With the word "off" added afterwards it reaches 71.6 %, as good as Qwen. Qwen
  needed no change. But every new word can also cause a new mistake ("No, it could be off").

## 2. Tool agent

12 real milling tools. The worker is simulated and wrong in 10 % of the looks.

| | Fixed number of cuts | Forecast alone | + worker, script reads | + worker, script + Qwen | + worker with buttons |
|---|---|---|---|---|---|
| Tool life used | 58 % | 57 % | 70 % | **74 %** | 79 % |
| Broken tools of 12 | 2 | 1 | 0 | **0** | 0.1 |
| Cost per 100 cuts, in new tools | 3.94 | 3.11 | 2.14 | **1.99** | 1.95 |
| The same in money, 40 € per tool (assumed) | 158 € | 124 € | 86 € | **80 €** | 78 € |

- **The worker's look brings most of the gain** (3.11 to 2.14). Qwen adds little (2.14 to 1.99).
- 74 % instead of 57 % of the tool life means about 23 % fewer new tools for the same number of cuts.
- The example answers were written by the author of the program. A test with other people's answers is still missing.
- Qwen read 6 of 8 difficult answers correctly. The other two ("slightly worn, still ok for now") it read as worn, which is the safe side.

## 3. When is an AI agent worth it?

| Situation | Best choice |
|---|---|
| The answer is a number or a date | normal code |
| A few fixed answers are enough | buttons |
| People answer in their own words, and the words change | script first, language model for the rest |
| A mistake is expensive | code decides, the model only reads |

## Limits

- Few people wrote the workers' answers, and 12 tools are few. Other people and tools can change the numbers.
- The two agents use data from two different workshops, so their savings must not be added up.
- Assumed: 10 seconds per answer, 40 € per hour, 40 € per tool, a broken tool costs 5 new tools extra, one look costs 5 % of a new tool, wear is
  visible in the last 10 cuts.
- The time a machine needs to warm up again is not included. The electricity of the AI covers only the graphics card.

## Sources

- Electricity price: 17.9 ct/kWh, small and medium industry, BDEW 2026.
- CO2: 363 g per kWh for Germany in 2024, the year of the machine data, Umweltbundesamt,
  https://www.umweltbundesamt.de/themen/co2-emissionen-pro-kilowattstunde-strom-2024
- The idea to balance savings against the cost of the AI: review, https://doi.org/10.3390/en19225522
- Closest work for the tool agent: https://arxiv.org/abs/2611.34270. For rules that agents remember too long: https://arxiv.org/abs/2611.07554
