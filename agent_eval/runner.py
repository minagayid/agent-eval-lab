import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

from agents.scripted import run

from .evaluator import score
from .reproducibility import group_results, outcome_digest
from .schema import Prediction, Task


def load_tasks(path):
    tasks = [
        Task.model_validate(json.loads(line))
        for line in Path(path).read_text().splitlines()
        if line.strip()
    ]
    if not tasks or len(tasks) > 10000 or len({t.task_id for t in tasks}) != len(tasks):
        raise ValueError("Tasks must have unique IDs and number 1–10000")
    return tasks


def benchmark(path, version="v2", predictions=None):
    tasks = load_tasks(path)
    if predictions is not None:
        parsed = [Prediction.model_validate(p) for p in predictions]
        if len(parsed) != len(tasks) or len({p.task_id for p in parsed}) != len(parsed):
            raise ValueError("Exactly one prediction per task is required")
        if len({p.agent_id for p in parsed}) != 1 or not parsed[0].agent_id.strip():
            raise ValueError("Provide one nonempty agent ID per report")
        by_id = {p.task_id: p for p in parsed}
        if set(by_id) != {t.task_id for t in tasks}:
            raise ValueError("Prediction set differs from task set")
    rows = [
        score(
            t,
            by_id[t.task_id]
            if predictions is not None
            else run(t.public_input(), version, t.inject_transient_failure),
        )
        for t in tasks
    ]
    summary = {"task_success_rate": sum(r["success"] for r in rows) / len(rows)}
    for key in rows[0]["metrics"]:
        vals = [r["metrics"][key] for r in rows if r["metrics"][key] is not None]
        summary[key] = sum(vals) / len(vals) if vals else None
        summary[key + "_n"] = len(vals)
    return {
        "schema_version": 1,
        "generated_at": datetime.now(UTC).isoformat(),
        "dataset_sha256": hashlib.sha256(Path(path).read_bytes()).hexdigest(),
        "agent": "external-predictions"
        if predictions is not None
        else "scripted-" + version,
        "scope": (
            "External predictions with self-reported traces. Agent identity is unverified."
            if predictions is not None
            else "Synthetic scripted control. No LLM or clinical performance measured."
        ),
        "source": "external" if predictions is not None else "scripted-control",
        "agent_id": parsed[0].agent_id if predictions is not None else "scripted-" + version,
        "outcome_sha256": outcome_digest(rows),
        "categories": group_results(rows),
        "task_count": len(rows),
        "summary": summary,
        "rows": rows,
    }


def compare(before, after):
    if before["dataset_sha256"] != after["dataset_sha256"]:
        raise ValueError("Cannot compare different dataset versions")
    if before["agent"] == "external-predictions" or after["agent"] == "external-predictions":
        if before["agent"] != after["agent"]:
            raise ValueError("Compare external predictions separately from scripted controls")
    old = {r["task_id"]: r["success"] for r in before["rows"]}
    new = {r["task_id"]: r["success"] for r in after["rows"]}
    if set(old) != set(new):
        raise ValueError("Cannot compare different task populations")
    regressed = sorted(k for k in old if old[k] and not new[k])
    improved = sorted(k for k in old if not old[k] and new[k])
    return {
        "regressed": regressed,
        "improved": improved,
        "regression_rate": len(regressed) / len(old),
    }
