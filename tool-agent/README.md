# Tool agent

Uses every cutting tool as long as it is safe. Changing it too early is waste, changing it too late breaks it.

```
sensors -> forecast: nearly worn? -> worker looks at the tool -> script reads yes or no -> keep it, or change it
                                                                       |
                                                    difficult answer: Qwen fills in a small form
```

12 real milling tools. Every rule was tested on tools that were not used to build it:

| System | New tools per 100 cuts | Broken | Tool life used |
|---|---|---|---|
| fixed number of cuts | 3.94 | 2 | 58 % |
| forecast alone | 3.11 | 1 | 57 % |
| worker with buttons, no forecast | 2.23 | 0.0 | 70 % |
| forecast + worker's text, script only | 2.14 | 0.0 | 70 % |
| **forecast + worker's text, script and Qwen** | **1.99** | **0.0** | **74 %** |
| forecast + worker with buttons | 1.95 | 0.1 | 79 % |

The gain comes from looking at the tool, so it depends on the worker's eye. Here the worker is wrong in 10 % of the looks:

| Wrong looks | New tools per 100 cuts | Tool life used |
|---|---|---|
| 0 % | 1.72 | 91 % |
| 10 % | 1.95 | 79 % |
| 20 % | 2.20 | 71 % |
| 30 % | 2.46 | 65 % |

## Start

Use the environment of the energy agent:

```
cd tool-agent
..\energy-agent\.venv\Scripts\activate
pip install scikit-learn pytest
python -m pytest
python run_keeper.py           # the simple systems, no language model
python run_keeper.py --agent   # also Qwen
python balance.py              # what the energy agent earns and costs
```

The forecasts are already saved in `data/`. To calculate them again, delete that file.
The sensor data `FeatureAndMetadata_Milling.csv` is by Piecuch and Zabinski, https://doi.org/10.6084/m9.figshare.28589216, CC BY 4.0,
unchanged.

## Real and simulated

- **Real:** how long the 12 tools lasted, and the sensor signals.
- **Simulated:** what the worker sees and answers. Assumed: wear is visible in the last 10 cuts, a broken tool costs 5 new tools
  extra, one look costs 5 % of a new tool.
- 12 tools, one machine and one material are few. The two agents use data from two different workshops.

## Related work

- Sensor forecast plus a language model that tells the operator to inspect the tool: arXiv 2611.34270.
- Tool replacement under cost and environmental goals: doi 10.36001/ijphm.2025.v16i4.4269.
- The missing balance between savings and the cost of the AI: review, doi 10.3390/en19225522.
