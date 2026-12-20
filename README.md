# Lab 08 — LangGraph Specialist Swarm

**Student:** Mohamed Samir Mohamed  
**Student ID:** 221002164  
**Course:** Machine Learning Operations — Lab 08

## What this project does

This project implements a small software-development swarm using LangGraph. A deterministic **Supervisor** routes work between two specialists: a **Developer** that writes or revises Python and an independent **QA Engineer** that checks syntax and reviews the implementation against the request. QA rejection routes back to the Developer; approval ends the graph. A maximum of three developer attempts prevents an unbounded loop.

The graph uses a SQLite checkpointer keyed by `thread_id`, a conditional edge from the Supervisor, and a human approval pause before QA. Generated code is parsed and reviewed but is **not executed** by the application.

## Assignment requirements covered

- Two specialised agents: Developer and QA Engineer.
- Supervisor node routes the task based on shared state.
- Persistent memory: LangGraph `SqliteSaver` writes graph checkpoints to `artifacts/swarm_checkpoints.sqlite`.
- Conditional edge: Supervisor selects Developer, QA Engineer, or END; rejected work returns to the Developer.
- Deliverables: source code, architecture diagram (`architecture.mmd` and `artifacts/architecture.png`), and a sample successful collaboration log (`artifacts/successful_run.log`).

## Prerequisites

- Python 3.10+
- [Ollama](https://ollama.com) installed and running
- Approximately 1–2 GB free disk space for the default model

The default Developer and QA roles use `qwen2.5-coder:1.5b` through Ollama, with different role prompts. They are separate specialist nodes and separate configurable clients. If your computer can run multiple models, set `OLLAMA_DEVELOPER_MODEL` and `OLLAMA_QA_MODEL` to different installed Ollama model names.

## Run locally

```bash
ollama pull qwen2.5-coder:1.5b
python -m venv .venv
```

Activate the virtual environment, then install and run:

```bash
# macOS / Linux
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py "Write a Python function reverse_text(text) that returns the input string with its characters in reverse order." --auto-approve
```

```powershell
# Windows PowerShell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
py main.py "Write a Python function reverse_text(text) that returns the input string with its characters in reverse order." --auto-approve
```

Without `--auto-approve`, the CLI pauses before QA and asks for human approval. Each run prints Supervisor, Developer, and QA log lines plus the generated draft. The SQLite file is created automatically. To resume a paused execution, rerun with `--resume` and the same `--thread-id` and `--db` path, for example: `python main.py --resume --thread-id lab08-demo --db artifacts/swarm_checkpoints.sqlite --auto-approve`.

## Configure different specialist models (optional)

```bash
OLLAMA_DEVELOPER_MODEL=qwen2.5-coder:1.5b OLLAMA_QA_MODEL=llama3.2:3b python main.py "Your Python task" --auto-approve
```

The chosen QA model must first be downloaded with `ollama pull <model-name>`. On PowerShell, set the variables with `$env:OLLAMA_DEVELOPER_MODEL = "..."` and `$env:OLLAMA_QA_MODEL = "..."` before running.

## Run routing tests

```bash
python -m unittest discover -s tests -v
```

## Project files

```text
main.py                    CLI and interrupt/resume handling
src/state.py               Typed shared graph state
src/nodes.py               Supervisor, Developer, QA specialist nodes
src/routing.py             Conditional routing logic and retry cap
src/graph.py               LangGraph graph construction + checkpoint integration
architecture.mmd           Editable architecture diagram source
artifacts/architecture.png  Rendered architecture diagram
artifacts/successful_run.log  Example collaboration trace from an actual run
artifacts/approved_example.py  The example code from the successful run, with assertions
tests/test_routing.py      Routing unit tests
tests/test_approved_example.py  Tests for the approved example code
requirements.txt           Python dependencies
```
