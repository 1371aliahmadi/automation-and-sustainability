# Automation and Sustainability: when is an AI agent worth it?

Two small AI agents for a metal workshop, tested against simple software, with an honest count of savings and costs.

| Agent | Job | Result |
|---|---|---|
| [Energy agent](energy-agent) | lowers the power of machines that are on but not working | saves 70 % of the possible energy, 0 wrong decisions in 466 waits |
| [Tool agent](tool-agent) | uses every cutting tool as long as it is safe | uses 74 % of the tool life instead of 57 % |

![Results of both agents](figures/results.png)

## The design

```
sensors -> software notices something -> worker answers in free text -> script reads plain answers
                                                                              |
                                                 difficult answers: local language model fills in a form
                                                                              |
                                                 code checks safety and decides. The safe answer always wins
```

In an earlier version the language model decided everything: 58 % saved, 5 wrong decisions. With the same model, but the script in front and
the safety rules in code, it was 83 % and 0 wrong on the same waits (these waits were also used to improve it). In the final test with
new answers it was 70 % and 0 wrong. The design mattered more than the model.

## What it taught

- **Language models are for words, not for numbers.** Forecasts, dates and safety checks are better in normal code.
- **The AI is cheap, people's time is not.** Qwen used less than 1 cent of electricity (graphics card only). Answering the questions cost
  more than the energy was worth.
- **Buttons beat free text.** Where a few buttons are enough, no language model is needed.

Savings, costs and limits: [REPORT.md](REPORT.md).

## Start

Python 3.10 or newer. The language model runs locally with [Ollama](https://ollama.com) (`qwen3.5:9b`).

```
cd energy-agent
python -m venv .venv
.venv\Scripts\activate
pip install -e .[test] scikit-learn
python -m pytest
python run_v3.py --final --only form

cd ..\tool-agent
python -m pytest
python run_keeper.py --agent
```

## Real and simulated

Real: the power of four machine tools for one year, the lives and sensor signals of 12 cutting tools, and the workers' answers to the energy
agent, written by people outside the project. Simulated: the reasons for waiting, the workers' reaction times, the look at the tool and
the switching. No real factory was controlled.

Built with Python, Ollama, Qwen, LangGraph, MCP and scikit-learn, with the help of an AI assistant (Claude).

## License

Code: MIT. The two datasets below are not mine and keep their own license.

## Data

- Machine power: KIT Karlsruhe, https://doi.org/10.35097/bjdg3m3rg5jv3skk, CC BY 4.0
- Cutting tools: Piecuch and Zabinski, https://doi.org/10.6084/m9.figshare.28589216, CC BY 4.0
