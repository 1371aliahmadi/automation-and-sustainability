# Energy agent

Machine tools often stay on while nobody works with them. This program watches the power of a machine, asks the worker
"The machine is waiting. May I lower the power?", understands the answer in free text (German or English), remembers it
only as long as it holds, and lowers the power when that is safe.

**The idea:** a small script reads the simple answers, a local language model (Qwen) reads only the difficult ones, code
calculates all dates and checks safety, and the worker confirms every long permission.

## Results

Final test with new workers' answers, 466 waits:

| System | Possible energy saved | Wrong power reductions | Questions and confirmations |
|---|---|---|---|
| Keyword script, no AI | 31.6 % | 0 | 426 |
| **This system: script first, Qwen for the rest** | **70.2 %** | **0** | **444** |
| Perfect form (upper limit) | 83.1 % | 0 | 381 |

Earlier test, 423 waits, used to improve the system:

| System | Possible energy saved | Wrong power reductions | Waits that needed the model |
|---|---|---|---|
| Keyword script, no AI | 72.1 % | 0 | 0 |
| Version 2: the model reads everything | 58.3 % | 5 | 423 |
| Version 3: script first, model for the rest | 82.8 % | 0 | 39 |

The keyword script depends on its word list. It did not know "turn off". With this one word added afterwards it would reach 71.6 %
in the final test, the same level as Qwen. Qwen understood it without a change.

"Possible energy" is what a perfect helper could save after the alert. "Wrong" means that the power was low while the
worker still needed the machine.

The goal was set before the final test and reached: at least 10 points better than the keyword script, at most 2 % wrong, at most
10 % more questions.

## How it works

```
real power data -> machine is waiting -> saved rule? -> ask the worker -> script reads yes or no
                                                                              |
                                              difficult answer: Qwen fills in a small form
                                                                              |
                               code calculates dates -> worker confirms -> safety check -> lower the power
```

- A "no" always wins, whether it comes from the script or from the model.
- Every rule has an end. "Today" ends today.
- If something is unclear, the machine stays ready.

## Start (Windows, Command Prompt)

```
cd energy-agent
python -m venv .venv
.venv\Scripts\activate
pip install -e .[test]
python -m pytest
python run_v3.py --only form
```

The last command needs [Ollama](https://ollama.com) with a Qwen model. It can be stopped with Ctrl+C and started again.

| Command | What it does |
|---|---|
| `python -m waiting_agent.run --system all` | the simple systems, no language model needed |
| `python run_v3.py --only form` | version 3 on the practice answers |
| `python run_v3.py --final --only form` | the final test |
| `python run_all.py` | version 2, where the model decides everything |
| `python -m waiting_agent.run --system graph --approve` | the LangGraph version, you confirm every power reduction |

Another model, for example Claude (paid by use, needs an API key):

```
set LLM_BASE_URL=https://api.anthropic.com/v1/
set LLM_MODEL=claude-opus-5-6
set LLM_API_KEY=your-key
python run_v3.py --only form
```

Never write the key into a file. The workers' answers then leave this computer.

## Files

| File | Task |
|---|---|
| `detect.py` | finds waiting machines in the power data |
| `reader.py` | reads yes and no, no AI |
| `team.py` | version 3: script, model and worker together |
| `rules.py`, `factory.py` | rules with an end, safety check, simulated factory |
| `agent.py`, `tools.py` | version 2: agent loop with tools |
| `graph_agent.py`, `mcp_server.py` | the same agent with LangGraph, and its tools for MCP |
| `baselines.py`, `score.py` | simple competitors and the scoring |

Use the tools in Claude Desktop (Settings, Developer, Edit config):

```json
{"mcpServers": {"machine-waiting": {
  "command": "C:\\path\\to\\energy-agent\\.venv\\Scripts\\python.exe",
  "args": ["-m", "waiting_agent.mcp_server"]}}}
```

## Real and simulated

- **Real:** the power of four machine tools for every minute of 2024, and when they waited.
- **Written by people outside the project:** the workers' answers.
- **Simulated:** the reasons for waiting, how fast workers answer, and the switching.

So the project shows how well the system handles answers. It does not show the savings of a real factory. The time a
machine needs to warm up again is not included. The workers' answers come from only a few people.

The development, the mistakes and what they taught are in [ANALYSIS.md](ANALYSIS.md).

## Related work

Agents often turn a one-time request into a standing rule: The Memory Trap, arXiv 2611.07554. This project applies that to
machine energy.

## Data

KIT Karlsruhe, "High-resolution energy data from a sustainable industrial production area in Karlsruhe",
https://doi.org/10.35097/bjdg3m3rg5jv3skk, CC BY 4.0. Changes: see `scripts/prepare_data.py`.
