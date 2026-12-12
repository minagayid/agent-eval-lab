import copy
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from agent_eval.cli import main
from agent_eval.reproducibility import outcome_digest
from agent_eval.runner import benchmark, compare
from tempfile import TemporaryDirectory

TASKS = Path(__file__).resolve().parents[1] / "datasets/tasks/synthetic.jsonl"


class ControlTests(unittest.TestCase):
    def test_repeated_controls(self):
        for version, failures in (("v1", 50), ("v2", 10)):
            first = benchmark(TASKS, version)
            second = benchmark(TASKS, version)
            self.assertEqual(first["task_count"], 100)
            self.assertEqual(first["outcome_sha256"], second["outcome_sha256"])
            self.assertEqual(first["categories"], second["categories"])
            self.assertEqual(len(first["categories"]), 10)
            self.assertEqual(sum(g["failed"] for g in first["categories"].values()), failures)
            if version == "v2":
                self.assertEqual(sum(g["tasks_with_code"].get("F011", 0) for g in first["categories"].values()), 10)

    def test_digest_ignores_only_timing_and_order(self):
        first = benchmark(TASKS)
        rows = copy.deepcopy(first["rows"])[::-1]
        rows[-1]["prediction"]["trace"][0]["timestamp"] = "later"
        rows[-1]["metrics"]["latency_ms"] += 5
        self.assertEqual(outcome_digest(rows), first["outcome_sha256"])
        rows[-1]["prediction"]["answer"] = "changed"
        self.assertNotEqual(outcome_digest(rows), first["outcome_sha256"])

    def test_external_is_separate(self):
        first = benchmark(TASKS)
        supplied = [dict(r["prediction"], agent_id="fixture") for r in first["rows"]]
        external = benchmark(TASKS, predictions=supplied)
        self.assertEqual(external["source"], "external")
        self.assertEqual(external["agent_id"], "fixture")
        with self.assertRaises(ValueError):
            compare(first, external)
        supplied[0]["agent_id"] = "another"
        with self.assertRaises(ValueError):
            benchmark(TASKS, predictions=supplied)

    def test_export_inputs(self):
        with TemporaryDirectory() as directory:
            target = Path(directory) / "public.json"
            with patch.object(sys, "argv", ["evaluate", "--tasks", str(TASKS), "--export-inputs", str(target)]):
                main()
                with self.assertRaises(FileExistsError):
                    main()
            public = json.loads(target.read_text())
            self.assertEqual(len(public), 100)
            for task in public:
                self.assertEqual(set(task), {"task_id", "category", "prompt", "payload"})
