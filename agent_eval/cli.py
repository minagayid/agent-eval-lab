import argparse
import json
from pathlib import Path

from .reporting import write_report
from .runner import benchmark, compare, load_tasks


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks", default="datasets/tasks/synthetic.jsonl")
    parser.add_argument("--agent", choices=["v1", "v2"], default="v2")
    parser.add_argument(
        "--predictions",
        help="JSON array of external agent predictions; never contains gold labels",
    )
    parser.add_argument("--output", default="reports/latest")
    parser.add_argument(
        "--compare", help="Compare against a prior report; fail on success regressions"
    )
    parser.add_argument("--export-inputs", type=Path, help="Write only agent-facing tasks and exit")
    args = parser.parse_args()
    if args.export_inputs:
        public = [task.public_input() for task in load_tasks(args.tasks)]
        with args.export_inputs.open("x", encoding="utf-8") as target:
            json.dump(public, target, ensure_ascii=False, indent=2)
        return
    if args.compare and Path(args.compare).resolve() == Path(args.output).with_suffix(".json").resolve():
        parser.error("Use a different output path to preserve the comparison baseline")
    report = benchmark(
        args.tasks,
        args.agent,
        json.loads(Path(args.predictions).read_text()) if args.predictions else None,
    )
    if args.compare:
        changes = compare(json.loads(Path(args.compare).read_text()), report)
    write_report(report, args.output)
    print(
        json.dumps(
            {"tasks": report["task_count"], "summary": report["summary"]}, indent=2
        )
    )
    if args.compare:
        print(json.dumps(changes, indent=2))
        if changes["regressed"]:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
