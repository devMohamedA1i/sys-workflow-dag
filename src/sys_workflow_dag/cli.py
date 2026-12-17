"""CLI for sys-workflow-dag."""

from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path

from . import __version__
from .core import WorkflowRunner


def build_parser():
    p = argparse.ArgumentParser(prog="sys-workflow-dag", description="Workflow DAG demo.")
    p.add_argument("workflow", nargs="?", default=None)
    p.add_argument("--workdir", default=None)
    p.add_argument("--no-cache", action="store_true")
    p.add_argument("--json", action="store_true")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


DEMO = {
    "steps": [
        {"name": "build", "command": 'python3 -c "print(21 * 2)"'},
        {"name": "report", "command": 'python3 -c "print(42)"', "depends_on": ["build"]},
    ]
}


def main(argv=None):
    args = build_parser().parse_args(argv)
    workdir = args.workdir or tempfile.mkdtemp(prefix="workflow-demo-")
    if args.workflow:
        workflow = json.loads(Path(args.workflow).read_text(encoding="utf-8"))
    else:
        workflow = DEMO
    runner = WorkflowRunner(workdir, use_cache=not args.no_cache)
    result = runner.run(workflow)
    print(
        json.dumps(result, indent=2)
        if args.json
        else f"status={result['status']} steps={list(result['steps'])}"
    )
    return 0 if result["status"] == "success" else 1


if __name__ == "__main__":
    raise SystemExit(main())
