# sys-workflow-dag

Declarative JSON workflow engine running local steps with dependency ordering, retries, content caching, and artifact tracking. Built with Python for systems utilities, schedulers, and process management, it is designed to run locally and be exercised entirely offline in tests.

## Problem

Ad-hoc shell pipelines lose ordering and rerun everything. This runner topo-sorts steps by `depends_on`, retries failures, caches successes by command hash, and halts on first failure.

## Quickstart

1. Install:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

2. Demo workflow:

```bash
sys-workflow-dag --json
```

3. Custom workflow file:

```bash
sys-workflow-dag pipeline.json --workdir ./out --json
```

## Architecture

Steps declare `name/command/depends_on/retries/artifacts`. Runner executes shell commands in topo order capturing stdout/stderr/exit codes; cache hits (command+inputs hash) skip re-execution unless disabled.

## Usage

```python
from sys_workflow_dag import WorkflowRunner

result = WorkflowRunner("./work").run(workflow)
print(result["status"])
```

CLI flags: optional positional `workflow`, `--workdir DIR`, `--no-cache`, and `--json`. Exit `1` on step failure.

## License

Apache-2.0. See [LICENSE](LICENSE).
