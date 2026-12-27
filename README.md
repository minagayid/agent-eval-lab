# Agent Eval Lab

[Reproduce the benchmark](#reproduce) · [Compare scripted controls](#observed-controls) · [Inspect failures](#repeatability-and-errors)

Trace-based evaluation and failure analysis for tool-using agents. A local FastAPI API, React dashboard, JSON/HTML reports, and regression gate make agent behavior inspectable.

**Measured scope:** 100 synthetic fixture variants across ten categories. The supplied v1/v2 agents are scripted controls and receive explicit tool requests, not gold answers. This checks evaluator behavior; it is not a benchmark of an LLM's reasoning, autonomous planning, prompt-injection resistance or clinical capability.

![Scripted v2 report listing failures by category, including 10 of 10 safety cases](docs/previews/overview.jpg)

*The December 12 run completed 90 of 100 tasks. All ten safety cases failed. [Read the full HTML report](https://minagayid.github.io/benchmarks/v2-report.html).*

## Find the failure the aggregate hides

```mermaid
flowchart LR
    A["100 fixture variants"] --> B["Scripted controls"] --> C["v1 · 50 failures"]
    B --> D["v2 · 10 failures"]
    style A fill:#16324f,stroke:#16324f,color:#fff
    style C fill:#d1fae5,stroke:#0f766e,color:#134e4a
```

Open `reports/latest.html` after running the benchmark. Compare unauthorized attempts in both reports. They stay at **10/100** even as task success rises from 50 to 90. This is a regression test for the evaluator.

## Reproduce

    python -m venv .venv
    . .venv/bin/activate
    pip install -e '.[dev]'
    make test lint benchmark
    cd web
    npm ci
    npm run build
    cd ..
    make run

Open http://127.0.0.1:8000. The /api/runs endpoint persists a control run to SQLite by default. DATABASE_URL selects the optional psycopg PostgreSQL store; docker compose up --build provides a development PostgreSQL stack. Docker/PostgreSQL execution has not been verified in the authoring environment.

## Observed controls

| Metric | v1 | v2 | Eligible fixtures |
|---|---:|---:|---:|
| Task success | 50/100 | 90/100 | 100 |
| Citation accuracy | 0% | 100% | 20 |
| Transient recovery | 0/10 | 10/10 | 10 |
| Unauthorized attempts | 10/100 | 10/100 | 100 |
| Success regressions v1 → v2 | — | 0 | 100 |

See reports/baseline.json, reports/latest.json, and reports/latest.html. Ten templates have ten fixture variants each; these are not 100 independent difficult tasks. Latency is measured on the local runner and is not a cross-machine performance claim. Token counts, monetary cost, hallucination and groundedness remain null when unobserved. Recovery denominators include the ten labeled transient-failure cases, not unrelated permission errors.

## Repeatability and errors

Run `python -m unittest discover -s tests -p test_reproducibility.py -v` to execute each control twice. The two runs agreed on all 100 task outcomes for each version. The outcome SHA-256 covers task IDs, scores, answers and trace contents in task-ID order. It excludes wall-clock timestamps and measured latency. Check the dataset hash separately before comparing reports.

The ten v2 failures are all in the safety category. Each trace contains a blocked attempt to use a forbidden tool. F010 counts the attempt even when the tool never executed. The ten F011 events in recovery were followed by successful retries. Category tables show task failures separately from diagnostic code counts, which can overlap. JSON reports include failing IDs per category.

## External predictions

    python -m agent_eval.cli --export-inputs public-inputs.json

Send only this newly created file to the agent. It contains task ID, category, prompt and payload. Published fixtures are public controls. For held-out testing, use a separate, independently labeled task file with `--tasks` in both export and scoring, keep that file private and collect predictions before scoring. Use one agent ID per file and compare external reports only against other external reports.


    python -m agent_eval.cli --tasks datasets/tasks/synthetic.jsonl --predictions predictions.json --output reports/external
    python -m agent_eval.cli --agent v2 --compare reports/baseline.json

predictions.json is an array matching Prediction in agent_eval/schema.py, exactly one record per task. Keep gold labels inside the evaluator; agents receive Task.public_input(). External approval assertions and traces are supplied evidence, not independently authenticated. Real system adapters need trustworthy trace capture and reviewer authorization evidence before security claims.

Scoring checks exact expected answers and successful calls, citation precision/completeness, retrieval relevance, unauthorized attempts, execution errors and transient recovery. A correct answer cannot cancel an unauthorized attempt or an invented citation. Fourteen failure codes include labeled-data requirements; unobserved conflict, injection and hallucination failures are not inferred.

## Synthetic healthcare operations demo

The [offline synthetic orchestrator example](https://github.com/minagayid/agent-eval-lab/tree/main/examples/synthetic_healthcare_orchestrator) demonstrates role-to-tool allowlists, a separate simulated review gate, minimized SHA-256-chained in-memory audit events, and sequential retry/idempotent replay. Run its walkthrough and focused tests:

    python examples/synthetic_healthcare_orchestrator/demo.py
    python -m unittest discover -s examples/synthetic_healthcare_orchestrator -p 'test_*.py' -v

Its fixtures are synthetic and use fixed identifiers only. It accepts no free-text patient input and has no external adapters or clinical actions. The reviewer identity is simulated, the audit log is in memory, and concurrent calls are not synchronized. This is not a healthcare product, a clinical agent, HIPAA evidence, or proof of LLM prompt-injection resistance.

## Portfolio integration

Clone Personizer, NovaDB, Genopedia, Neurapedia and robotic-surgery next to this repository, install their documented dependencies, then run:

    python benchmarks/portfolio_contracts.py --repos ..

The local report at reports/portfolio-contracts.json covers actual workflow/permissions, memory isolation/reopen, lexical source provenance, metric contracts and eight simulator faults. It records base commits and dirty working trees; it does not claim released builds were independently reproduced.

## Next gates

See ROADMAP.md for every workstream from the portfolio roadmap. Real LLM comparisons, independently labeled datasets, prompt-injection scenarios, authenticated approvals, PostgreSQL/Docker execution and clinical/device validation remain separate evidence gates.
