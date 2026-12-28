"""Command-line interface for TaskDAG."""

import argparse
import json
import os
import sys
from typing import List, Optional
from taskdag.models import Workflow, TaskResult
from taskdag.graph import validate_dag, render_ascii_plan, render_ascii_tree
from taskdag.runner import WorkflowRunner


def load_workflow_file(filepath: str) -> Workflow:
    if not os.path.isfile(filepath):
        raise FileNotFoundError(f"Workflow file not found: {filepath}")
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()
    try:
        return Workflow.from_json(content)
    except json.JSONDecodeError as err:
        raise ValueError(f"Invalid JSON in workflow file '{filepath}': {err}")


def cmd_validate(args: argparse.Namespace) -> int:
    try:
        wf = load_workflow_file(args.workflow)
    except Exception as e:
        print(f"[ERROR] {e}", file=sys.stderr)
        return 1

    errors = validate_dag(wf)
    if errors:
        print(f"Workflow '{wf.name}' is INVALID with {len(errors)} error(s):", file=sys.stderr)
        for err in errors:
            print(f"  \u2718 {err}", file=sys.stderr)
        return 1

    print(f"[OK] Workflow '{wf.name}' is valid DAG ({len(wf.tasks)} tasks).")
    return 0


def cmd_plan(args: argparse.Namespace) -> int:
    try:
        wf = load_workflow_file(args.workflow)
        errors = validate_dag(wf)
        if errors:
            for err in errors:
                print(f"[ERROR] {err}", file=sys.stderr)
            return 1
        print(render_ascii_plan(wf))
        return 0
    except Exception as e:
        print(f"[ERROR] {e}", file=sys.stderr)
        return 1


def cmd_graph(args: argparse.Namespace) -> int:
    try:
        wf = load_workflow_file(args.workflow)
        errors = validate_dag(wf)
        if errors:
            for err in errors:
                print(f"[ERROR] {err}", file=sys.stderr)
            return 1
        print(render_ascii_tree(wf))
        return 0
    except Exception as e:
        print(f"[ERROR] {e}", file=sys.stderr)
        return 1


def cmd_run(args: argparse.Namespace) -> int:
    try:
        wf = load_workflow_file(args.workflow)
    except Exception as e:
        print(f"[ERROR] {e}", file=sys.stderr)
        return 1

    errors = validate_dag(wf)
    if errors:
        print(f"[ERROR] Cannot run invalid workflow:", file=sys.stderr)
        for err in errors:
            print(f"  \u2718 {err}", file=sys.stderr)
        return 1

    def on_start(task_name: str):
        if not args.json and not args.quiet:
            task = wf.tasks[task_name]
            cmd_hint = f" ($ {task.command})" if task.command else ""
            prefix = "[DRY-RUN]" if args.dry_run else "[RUN]"
            sys.stdout.write(f"{prefix} Starting '{task_name}'{cmd_hint}...\n")
            sys.stdout.flush()

    def on_finish(res: TaskResult):
        if not args.json and not args.quiet:
            if res.status == "success":
                badge = "\u2714 OK"
            elif res.status == "dry_run":
                badge = "\u2139 DRY-RUN"
            elif res.status == "skipped":
                badge = "\u23ed SKIPPED"
            else:
                badge = "\u2718 FAILED"
            msg = f"  -> {badge} '{res.task_name}' in {res.duration_sec:.2f}s"
            if res.error_message:
                msg += f" ({res.error_message})"
            print(msg)
            if res.stdout and not args.dry_run and args.verbose:
                print("     [STDOUT]: " + res.stdout.strip().replace("\n", "\n     "))
            if res.stderr and not args.dry_run:
                print("     [STDERR]: " + res.stderr.strip().replace("\n", "\n     "), file=sys.stderr)

    runner = WorkflowRunner(
        fail_fast=args.fail_fast,
        dry_run=args.dry_run,
        on_task_start=on_start,
        on_task_finish=on_finish,
    )

    report = runner.run(wf)

    if args.json:
        print(json.dumps(report.to_dict(), indent=2))
    else:
        print("-" * 60)
        status_str = "SUCCESS" if report.success else "FAILURE"
        print(f"Pipeline Result: {status_str}")
        print(f"Total: {report.total_tasks} | Succeeded: {report.succeeded} | Failed: {report.failed} | Skipped: {report.skipped}")
        print(f"Total execution time: {report.total_duration_sec:.3f}s")

    return 0 if report.success else 1


def cmd_init(args: argparse.Namespace) -> int:
    filename = args.output or "workflow.json"
    if os.path.exists(filename) and not args.force:
        print(f"[ERROR] File '{filename}' already exists. Use --force to overwrite.", file=sys.stderr)
        return 1

    sample = {
        "name": "starter-pipeline",
        "description": "Sample TaskDAG workflow",
        "tasks": [
            {
                "name": "lint",
                "command": "python3 -c \"print('Linting passed!')\"",
                "description": "Run static analysis",
            },
            {
                "name": "test",
                "command": "python3 -c \"print('Tests passed!')\"",
                "description": "Run automated test suite",
            },
            {
                "name": "build",
                "command": "python3 -c \"print('Build complete!')\"",
                "dependencies": ["lint", "test"],
                "description": "Compile package artifact",
            },
            {
                "name": "deploy",
                "command": "python3 -c \"print('Deployed successfully!')\"",
                "dependencies": ["build"],
                "description": "Deploy artifact to target environment",
            },
        ],
    }

    with open(filename, "w", encoding="utf-8") as f:
        json.dump(sample, f, indent=2)

    print(f"[OK] Created sample workflow at '{filename}'.")
    print(f"Inspect plan with: ./run.py plan {filename}")
    print(f"Execute with:      ./run.py run {filename}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="taskdag",
        description="Lightweight Directed Acyclic Graph (DAG) Task Orchestrator",
    )
    subparsers = parser.add_subparsers(dest="subcommand", required=True)

    # validate
    p_val = subparsers.add_parser("validate", help="Validate workflow graph for cycles and missing dependencies")
    p_val.add_argument("workflow", help="Path to workflow JSON file")
    p_val.set_defaults(func=cmd_validate)

    # plan
    p_plan = subparsers.add_parser("plan", help="Show execution stages and task ordering")
    p_plan.add_argument("workflow", help="Path to workflow JSON file")
    p_plan.set_defaults(func=cmd_plan)

    # graph
    p_graph = subparsers.add_parser("graph", help="Display ASCII dependency graph representation")
    p_graph.add_argument("workflow", help="Path to workflow JSON file")
    p_graph.set_defaults(func=cmd_graph)

    # run
    p_run = subparsers.add_parser("run", help="Execute workflow tasks")
    p_run.add_argument("workflow", help="Path to workflow JSON file")
    p_run.add_argument("--dry-run", action="store_true", help="Simulate execution without running commands")
    p_run.add_argument("--no-fail-fast", dest="fail_fast", action="store_false", help="Continue independent tasks if one fails")
    p_run.set_defaults(fail_fast=True)
    p_run.add_argument("-q", "--quiet", action="store_true", help="Suppress per-task progress logs")
    p_run.add_argument("-v", "--verbose", action="store_true", help="Show task stdout in real-time")
    p_run.add_argument("--json", action="store_true", help="Output machine-readable JSON execution report")
    p_run.set_defaults(func=cmd_run)

    # init
    p_init = subparsers.add_parser("init", help="Generate a starter workflow JSON file")
    p_init.add_argument("output", nargs="?", default="workflow.json", help="Output file name (default: workflow.json)")
    p_init.add_argument("-f", "--force", action="store_true", help="Overwrite existing file")
    p_init.set_defaults(func=cmd_init)

    return parser


def main(args: Optional[List[str]] = None) -> int:
    parser = build_parser()
    parsed = parser.parse_args(args)
    return parsed.func(parsed)
