"""Declarative JSON workflow engine: steps, retries, caching, artifacts."""

from __future__ import annotations

import hashlib
import json
import subprocess
import time
from pathlib import Path


def _cache_key(workdir, step):
    payload = json.dumps(
        {
            "name": step.get("name"),
            "command": step.get("command"),
            "inputs": step.get("inputs", []),
        },
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def topo_steps(steps):
    by_name = {s["name"]: s for s in steps or []}
    order = []
    visited = set()
    temp = set()

    def visit(name):
        if name in temp:
            raise ValueError(f"cycle in workflow steps at {name}")
        if name in visited:
            return
        temp.add(name)
        for dep in by_name[name].get("depends_on", []) or []:
            if dep not in by_name:
                raise ValueError(f"unknown dependency {dep} for step {name}")
            visit(dep)
        temp.discard(name)
        visited.add(name)
        order.append(by_name[name])

    for step in steps or []:
        visit(step["name"])
    return order


class WorkflowRunner:
    def __init__(self, workdir, use_cache=True):
        self.workdir = Path(workdir)
        self.workdir.mkdir(parents=True, exist_ok=True)
        self.use_cache = bool(use_cache)
        self.cache_dir = self.workdir / ".workflow-cache"
        self.cache_dir.mkdir(exist_ok=True)

    def _run_command(self, command, env=None):
        completed = subprocess.run(
            command, shell=True, cwd=str(self.workdir), capture_output=True, text=True
        )
        return completed.returncode, completed.stdout, completed.stderr

    def run(self, workflow):
        steps = topo_steps(workflow.get("steps", []))
        results = {}
        artifacts = {}
        for step in steps:
            name = step["name"]
            retries = int(step.get("retries", 0))
            cache_key = _cache_key(str(self.workdir), step)
            cache_file = self.cache_dir / f"{cache_key}.json"
            if self.use_cache and cache_file.exists() and step.get("cache", True) is not False:
                cached = json.loads(cache_file.read_text(encoding="utf-8"))
                results[name] = {**cached, "cached": True}
                continue
            attempt = 0
            started = time.time()
            while True:
                code, stdout, stderr = self._run_command(step.get("command", "true"))
                if code == 0 or attempt >= retries:
                    break
                attempt += 1
                time.sleep(0.01)
            duration = round(time.time() - started, 4)
            record = {
                "name": name,
                "exit_code": code,
                "attempts": attempt + 1,
                "stdout": stdout,
                "stderr": stderr,
                "duration_seconds": duration,
                "cached": False,
            }
            results[name] = record
            if code != 0:
                return {
                    "status": "failed",
                    "steps": results,
                    "failed_step": name,
                    "artifacts": artifacts,
                }
            for artifact in step.get("artifacts", []) or []:
                artifacts[artifact] = str(self.workdir / artifact)
            if self.use_cache:
                cache_file.write_text(json.dumps(record), encoding="utf-8")
        return {"status": "success", "steps": results, "artifacts": artifacts}


def load_workflow(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return data
