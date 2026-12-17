import json

from sys_workflow_dag import WorkflowRunner, topo_steps
from sys_workflow_dag.cli import main


def test_order_failure_and_cache(tmp_path):
    runner = WorkflowRunner(tmp_path, use_cache=True)
    result = runner.run(
        {
            "steps": [
                {"name": "a", "command": 'python3 -c "print(1)"'},
                {"name": "b", "command": 'python3 -c "print(2)"', "depends_on": ["a"]},
            ]
        }
    )
    assert result["status"] == "success"
    assert list(result["steps"]) == ["a", "b"]
    cached = runner.run(
        {
            "steps": [
                {"name": "a", "command": 'python3 -c "print(1)"'},
            ]
        }
    )
    assert cached["steps"]["a"]["cached"] is True
    failed = runner.run(
        {
            "steps": [
                {"name": "boom", "command": 'python3 -c "import sys; sys.exit(2)"', "retries": 1},
            ]
        }
    )
    assert failed["status"] == "failed"
    assert failed["steps"]["boom"]["attempts"] == 2


def test_topo_cycle():
    import pytest

    with pytest.raises(ValueError):
        topo_steps([{"name": "a", "depends_on": ["b"]}, {"name": "b", "depends_on": ["a"]}])


def test_cli(capsys):
    assert main(["--json", "--no-cache"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "success"
