# What the final experiments show

The newest version comes first.

# Version 3 (29 Dec 2026)

A script reads yes and no, Qwen reads only the rest.

| Practice run, 423 waits | Saved | Wrong |
|---|---|---|
| script + form, first try | 48.2 % | 0 |
| script + agent | 71.2 % | 0 |
| script + form, corrected | 82.8 % | 0 |

- First try: Qwen wrote "no" in all 39 forms. The likely reason was our instruction "if you cannot tell, write no".
- A "no" for a whole week was saved without asking the worker. Now the worker confirms it.
- "Yes should be ready" was read as a yes. Now the script reads it as a no.

New answers for the final test: `data/sentences_new.csv`, two people. A third person misunderstood the task. Those answers were taken
out before the test and used for practice (`data/sentences_removed.csv`). One person corrected answer 3 before the test.

**Final test, 466 waits: 70.2 % saved, 0 wrong, 429 questions and 15 confirmations. All three conditions are met** (keywords
31.6 %, 426 questions).

- Qwen read 217 answers and filled in 212 forms correctly. The other 5 are one sentence, "Until 11:30 don't change anything": it wrote
  "may be low only until 11:30". The code treats a yes with an end as a no, so nothing went wrong, but energy was lost.
- 28.6 of the 51.5 lost kWh are breaks. One worker answered "Don't do that" there, and the system obeyed.
- The keyword script failed at "Turn off". With the word "off" added afterwards it reaches 71.6 %. But the same rule would read "No, it
  could be off" as a yes. A word list has to grow with every new worker, and each new word can bring a new mistake.

# Version 1

Model `qwen3.5:9b`, local, 25 Dec 2026. The numbers in `results/REPORT_v1.md` were recomputed from the raw rows.
All 17 wrong power reductions were read one by one.

## Verdict: not good enough

| Condition fixed before the run | Agent | Met |
|---|---|---|
| saves at least 10 points more than the keyword script | 69.3 % against 33.7 % | yes |
| wrong in at most 2 % of waits | 4.2 % (17 of 407) | **no** |
| at most 10 % more questions than the keyword script | 272 against 322 | yes |

## Where the 17 mistakes come from

| Cause | Mistakes |
|---|---|
| "At noon this week" was saved as "all day this week" | 10 |
| "Not now, ... I need the axes" was read as "I do not need it now" | 5 |
| "Hands off" was understood, but the agent waited 15 minutes and then lowered the power without asking again | 1 |
| "Needed until 14:45" was saved as "may be lowered until 14:45" | 1 |

## The answer to the question of this project

Does "today" stay today? **Yes for days, no for hours.**

- "Today" was saved correctly in 12 of 12 rules.
- The weekly lunch permission was saved correctly in 0 of 11 rules. 9 lost the lunch hours, 2 said the opposite.
- "Until 11:00" was saved the wrong way round in 15 of 16 rules. It caused only one mistake, because
  the rule also carries the worker's own words, and the model usually followed the words.
- The agent acted on a saved rule without asking 45 times. 37 of these were outside lunch, where nobody had
  given permission. They produced 16.9 of the 69.3 points of saved energy. **Without this luck it is 52.4 %.**

The safety check did not stop this. It checks that a rule is valid, not that the rule says what the worker meant.

## Flaws in the experiment itself

- The experiments of one machine overlap in time: the 407 waits are only **275 different** real waits. Counting each
  once gives 5.5 % wrong instead of 4.2 %. The verdict stays the same.
- "Not now, the new program is being loaded and I need the axes" can honestly be misunderstood. Without this
  sentence 3.1 % are wrong. The verdict stays the same.
- One model, one run, sentences by one author. `form` (76.8 %) knows the truth and is an upper limit, not a real system.

## Rules for version 2

The test sentences are now known, so they can never be a final test again. Version 2 needs new sentences, written by
other people, and a machine that has not been used. Planned changes:

1. Done: `save_rule` must always state the hours, "all day" is no longer the silent default.
2. Done: before a rule is saved, the program says in plain words what it will do, and the worker must say yes.
   This also catches the wrong direction ("needed until" saved as "may be lowered until"), so there is still one tool.
3. Done: the final experiments do not overlap, and they include a machine that has not been used (`DMU125MB`).
4. Done: 21 sentences by three other people in `data/sentences.csv`, copied exactly. Sentences written by AI chatbots are
   kept apart in `data/sentences_from_ai.csv` and are not part of the final test.
5. Done: the question is fixed ("May I lower the power?"). The new sentences showed the problem: three people simply
   answered "yes" or "ja" in some situations. In the logs of version 1 the model asked "do you need the machine?" in 349
   of 352 questions, where the same "yes" means the opposite.

## Result of version 2 on the final test (29 Dec 2026)

**The simple keyword script beats the agent.** 423 waits, 21 sentences by three people, one run with `qwen3.5:9b`.

| | keywords | agent | form |
|---|---|---|---|
| possible energy saved | 72.1 % | 58.3 % | 83.1 % |
| wrong power reductions | 0 | 5 (1.2 %) | 0 |
| questions + confirmations | 372 | 389 + 49 | 360 |

Only one of three conditions is met (wrong in at most 2 % of waits).

**Main cause: the agent still thinks the question is "do you need the machine?".** The question is now "may I lower the
power?", but in short answers the agent often mixes up the direction:

- "not today" and "nein. heute uberhaupt nicht" (17 answers): 5 times read as "the machine is not needed today". These are
  all 5 wrong power reductions.
- "this week at lunchtime yes and dont ask again" and similar (22 answers): 16 times the first rule said "keep ready". Ten
  times no rule was saved in the end, four times the wrong one. Lunch makes up 45.0 of the 75.7 lost kWh, because
  without a rule nobody can be asked while the workers are away.
- Plain yes answers (126): 13 times the power stayed up, mostly after "ja  pause", which the agent called unclear.

What worked: the confirmation rejected 25 wrong rules, "until" was understood (87 % saved, version 1: 24 %), and every
"not now" was respected.

**Practice was misleading.** The agent reached 83.2 % in practice, because the practice sentences explain themselves
("Bin in der Pause, kann runter"). Real answers are shorter and depend on the question. Practice sentences must look like
real ones.

The first attempt stopped after 3 of 12 experiments with "HTTP 400" from Ollama and was continued later. The error did not
come back, so its cause is unknown. The prompt and the tools were not changed in between.

These 21 sentences are now used up: the next version needs new ones for an honest final test.

## First practice run of version 2 (29 Dec 2026, 126 waits, before the fixed question)

| | Version 1 | Version 2, first practice |
|---|---|---|
| possible energy saved | 43.9 % | 67.1 % |
| wrong power reductions | 2 | 0 |
| rules exactly right | 6 of 16 | 11 of 11 |
| questions + confirmations | 80 + 0 | 102 + 16 |

The same waits and the same model, one run each. Five wrong rules reached the worker and all five were rejected. No saved rule lost its hours.
The keyword script and the form reach 85.1 % on these waits.

The biggest loss was one wait (2.3 kWh): a rule said "keep ready until 12:00" and the agent finished at once instead of
waiting until 12:00 and asking again. The instructions never told it to. This sentence was added to the prompt because of
the practice data, before the agent had seen any final test. After that, nothing is changed any more.

## Known before the final test of version 2

These points were written down on 29 Dec 2026, before the agent was run on the new sentences:

- The keyword script was given "yes" and "no" after the new sentences had been read. This makes the test harder for the
  agent, not easier: without it the script would reach 27.1 % on the final test, with it 72.1 %.
- The script reads 19 of the 21 sentences correctly. It fails on a bare "no" (it cannot know that this holds all day) and on
  the typing mistake "lunctime".
- The form reaches 83.1 %. Condition 1 therefore needs at least 82.1 % from the agent, almost as good as the form. A miss is
  likely. The condition stays as it was.
- What this already suggests: when people answer a yes/no question briefly, a small script reads them nearly as well
  as needed. Three people are too few to generalise.

A confirmation is not a guarantee: 10 % of the simulated workers say yes without reading. That share is invented.
The simulated worker otherwise always notices a wrong rule, which is kinder than reality.
