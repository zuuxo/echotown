# EchoTown

EchoTown is a Python simulation of how rumors spread through a digital city.

Each resident has personality traits such as trust, anxiety, memory, influence, and tendency to distort information. A rumor starts somewhere in town and spreads through a social graph. Along the way, it mutates, strengthens, weakens, or dies out.

## Features

- Procedurally generated town population
- Social graph with neighborhoods and hubs
- Agent-based rumor spreading
- Rumor mutation over time
- Anxiety / panic scoring
- Detailed event log
- JSON export of simulation state
- Optional graph visualization with `networkx` and `matplotlib`
- CLI interface

## Installation

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```bash
python main.py --population 300 --steps 20 --seed 42 --rumor "A strange light was seen over the river"
```

Export results:

```bash
python main.py --population 400 --steps 25 --export run.json
```

Plot network after simulation:

```bash
python main.py --population 200 --steps 15 --plot
```

## Example output

- initial rumor source
- how many people heard it
- final panic score
- number of unique rumor variants
- top spreaders

## Project structure

```text
EchoTown/
├── echotown/
│   ├── __init__.py
│   ├── agent.py
│   ├── city.py
│   ├── config.py
│   ├── names.py
│   ├── rumor.py
│   ├── simulation.py
│   ├── utils.py
│   └── visualization.py
├── examples/
│   └── sample_run.sh
├── main.py
├── requirements.txt
└── README.md
```

## Ideas for future improvements

- newspapers and local media agents
- competing rumors and fact-checks
- district-level economy effects
- GUI dashboard
- saving and replaying simulation timelines
- epidemic-like calibration models
