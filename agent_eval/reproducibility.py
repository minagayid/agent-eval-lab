"""Deterministic evidence over scored outputs and traces, excluding clocks."""

import hashlib
import json
from collections import Counter, defaultdict


def outcome_digest(rows):
    normalized = []
    for row in sorted(rows, key=lambda r: r["task_id"]):
        prediction = dict(row["prediction"])
        prediction.pop("latency_ms", None)
        prediction["trace"] = [
            {k: v for k, v in event.items() if k not in {"timestamp", "latency_ms"}}
            for event in prediction["trace"]
        ]
        metrics = {k: v for k, v in row["metrics"].items() if k != "latency_ms"}
        normalized.append({**row, "prediction": prediction, "metrics": metrics})
    payload = json.dumps(normalized, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def group_results(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["category"]].append(row)
    summary = {}
    for category, group in sorted(groups.items()):
        failed = sorted(r["task_id"] for r in group if not r["success"])
        counts = Counter(code for r in group for code in set(r["failures"]))
        summary[category] = {
            "tasks": len(group),
            "failed": len(failed),
            "failed_task_ids": failed,
            "tasks_with_code": dict(sorted(counts.items())),
        }
    return summary
