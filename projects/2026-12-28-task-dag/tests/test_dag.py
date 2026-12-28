"""Unit test suite for TaskDAG."""

import json
import os
import sys
import tempfile
import unittest

from taskdag.models import Task, Workflow, TaskResult, WorkflowReport
from taskdag.graph import (
    validate_dag,
    compute_stages,
    topological_sort,
    get_upstream,
    get_downstream,
    render_ascii_plan,
    render_ascii_tree,
)
from taskdag.runner import WorkflowRunner
from taskdag.cli import main as cli_main


class TestModels(unittest.TestCase):
    def test_task_creation_and_dict(self):
        t = Task(name="t1", command="echo hello", dependencies=["t0"], description="test task")
        d = t.to_dict()
        self.assertEqual(d["name"], "t1")
        self.assertEqual(d["command"], "echo hello")
        self.assertEqual(d["dependencies"], ["t0"])
        restored = Task.from_dict(d)
        self.assertEqual(restored.name, t.name)
        self.assertEqual(restored.command, t.command)

    def test_workflow_from_dict_and_json(self):
        data = {
            "name": "demo",
            "description": "test workflow",
            "tasks": [
                {"name": "a", "command": "echo A"},
                {"name": "b", "command": "echo B", "dependencies": ["a"]},
            ],
        }
        wf = Workflow.from_dict(data)
        self.assertEqual(wf.name, "demo")
        self.assertEqual(len(wf.tasks), 2)
        self.assertIn("a", wf.tasks)
        self.assertIn("b", wf.tasks)
        json_str = wf.to_json()
        wf2 = Workflow.from_json(json_str)
        self.assertEqual(wf2.name, wf.name)
        self.assertEqual(len(wf2.tasks), 2)

    def test_workflow_tasks_as_dict(self):
        data = {
            "name": "dict_tasks",
            "tasks": {
                "a": {"command": "echo 1"},
                "b": {"command": "echo 2", "dependencies": ["a"]},
            },
        }
        wf = Workflow.from_dict(data)
        self.assertIn("a", wf.tasks)
        self.assertEqual(wf.tasks["b"].dependencies, ["a"])


class TestGraphAlgorithms(unittest.TestCase):
    def test_valid_linear_dag(self):
        wf = Workflow("linear")
        wf.add_task(Task("a"))
        wf.add_task(Task("b", dependencies=["a"]))
        wf.add_task(Task("c", dependencies=["b"]))

        errors = validate_dag(wf)
        self.assertEqual(errors, [])
        stages = compute_stages(wf)
        self.assertEqual(stages, [["a"], ["b"], ["c"]])
        self.assertEqual(topological_sort(wf), ["a", "b", "c"])

    def test_diamond_dag_stages(self):
        # A -> B, A -> C, B -> D, C -> D
        wf = Workflow("diamond")
        wf.add_task(Task("a"))
        wf.add_task(Task("b", dependencies=["a"]))
        wf.add_task(Task("c", dependencies=["a"]))
        wf.add_task(Task("d", dependencies=["b", "c"]))

        errors = validate_dag(wf)
        self.assertEqual(errors, [])
        stages = compute_stages(wf)
        self.assertEqual(len(stages), 3)
        self.assertEqual(stages[0], ["a"])
        self.assertEqual(stages[1], ["b", "c"])
        self.assertEqual(stages[2], ["d"])

    def test_missing_dependency(self):
        wf = Workflow("missing_dep")
        wf.add_task(Task("b", dependencies=["nonexistent"]))
        errors = validate_dag(wf)
        self.assertTrue(len(errors) > 0)
        self.assertIn("nonexistent", errors[0])

    def test_self_cycle(self):
        wf = Workflow("self_cycle")
        wf.add_task(Task("a", dependencies=["a"]))
        errors = validate_dag(wf)
        self.assertTrue(len(errors) > 0)
        self.assertIn("Cyclic dependency", errors[0])

    def test_mutual_cycle(self):
        wf = Workflow("mutual_cycle")
        wf.add_task(Task("a", dependencies=["b"]))
        wf.add_task(Task("b", dependencies=["a"]))
        errors = validate_dag(wf)
        self.assertTrue(len(errors) > 0)
        self.assertIn("Cyclic dependency", errors[0])

    def test_three_node_cycle(self):
        wf = Workflow("three_cycle")
        wf.add_task(Task("a", dependencies=["b"]))
        wf.add_task(Task("b", dependencies=["c"]))
        wf.add_task(Task("c", dependencies=["a"]))
        errors = validate_dag(wf)
        self.assertTrue(len(errors) > 0)
        self.assertIn("Cyclic dependency", errors[0])

    def test_upstream_downstream(self):
        wf = Workflow("inspect")
        wf.add_task(Task("root"))
        wf.add_task(Task("mid1", dependencies=["root"]))
        wf.add_task(Task("mid2", dependencies=["root"]))
        wf.add_task(Task("leaf", dependencies=["mid1", "mid2"]))

        self.assertEqual(get_upstream(wf, "leaf"), {"mid1", "mid2", "root"})
        self.assertEqual(get_upstream(wf, "root"), set())
        self.assertEqual(get_downstream(wf, "root"), {"mid1", "mid2", "leaf"})
        self.assertEqual(get_downstream(wf, "leaf"), set())

    def test_ascii_renders(self):
        wf = Workflow("ascii_test", "Demonstrating visuals")
        wf.add_task(Task("compile", command="gcc main.c"))
        wf.add_task(Task("test", command="./a.out", dependencies=["compile"]))
        plan_str = render_ascii_plan(wf)
        self.assertIn("Stage 0", plan_str)
        self.assertIn("compile", plan_str)
        self.assertIn("Stage 1", plan_str)
        tree_str = render_ascii_tree(wf)
        self.assertIn("compile", tree_str)


class TestWorkflowRunner(unittest.TestCase):
    def test_dry_run(self):
        wf = Workflow("dry_test")
        wf.add_task(Task("t1", command="false"))  # even failing command shouldn't execute
        wf.add_task(Task("t2", command="echo ok", dependencies=["t1"]))

        runner = WorkflowRunner(dry_run=True)
        report = runner.run(wf)
        self.assertTrue(report.success)
        self.assertEqual(report.succeeded, 2)
        self.assertEqual(report.results["t1"].status, "dry_run")
        self.assertEqual(report.results["t2"].status, "dry_run")

    def test_live_execution_success(self):
        wf = Workflow("live_success")
        py = sys.executable
        wf.add_task(Task("step1", command=f'"{py}" -c "print(\'hello step 1\')"'))
        wf.add_task(Task("step2", command=f'"{py}" -c "print(\'hello step 2\')"', dependencies=["step1"]))

        runner = WorkflowRunner()
        report = runner.run(wf)
        self.assertTrue(report.success)
        self.assertEqual(report.succeeded, 2)
        self.assertIn("hello step 1", report.results["step1"].stdout)
        self.assertIn("hello step 2", report.results["step2"].stdout)

    def test_live_execution_failure_and_skip(self):
        wf = Workflow("failure_cascade")
        py = sys.executable
        wf.add_task(Task("fail_task", command=f'"{py}" -c "import sys; sys.exit(42)"'))
        wf.add_task(Task("downstream_task", command=f'"{py}" -c "print(\'never runs\')"', dependencies=["fail_task"]))
        wf.add_task(Task("independent_task", command=f'"{py}" -c "print(\'independent\')"'))

        # With fail_fast=True: downstream_task is skipped, independent_task might be skipped if in later stage
        runner = WorkflowRunner(fail_fast=True)
        report = runner.run(wf)
        self.assertFalse(report.success)
        self.assertEqual(report.results["fail_task"].status, "failed")
        self.assertEqual(report.results["fail_task"].return_code, 42)
        self.assertEqual(report.results["downstream_task"].status, "skipped")

    def test_ignore_errors(self):
        wf = Workflow("ignore_err")
        py = sys.executable
        wf.add_task(Task("optional_fail", command=f'"{py}" -c "import sys; sys.exit(1)"', ignore_errors=True))
        wf.add_task(Task("next_step", command=f'"{py}" -c "print(\'ran fine\')"', dependencies=["optional_fail"]))

        runner = WorkflowRunner()
        report = runner.run(wf)
        self.assertTrue(report.success)
        self.assertEqual(report.results["optional_fail"].status, "success")
        self.assertEqual(report.results["next_step"].status, "success")


class TestCLI(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.TemporaryDirectory()
        self.wf_file = os.path.join(self.test_dir.name, "wf.json")
        py = sys.executable
        data = {
            "name": "cli_wf",
            "tasks": [
                {"name": "a", "command": f'"{py}" -c "print(\'step a\')"'},
                {"name": "b", "command": f'"{py}" -c "print(\'step b\')"', "dependencies": ["a"]},
            ],
        }
        with open(self.wf_file, "w", encoding="utf-8") as f:
            json.dump(data, f)

    def tearDown(self):
        self.test_dir.cleanup()

    def test_cli_validate(self):
        code = cli_main(["validate", self.wf_file])
        self.assertEqual(code, 0)

    def test_cli_plan(self):
        code = cli_main(["plan", self.wf_file])
        self.assertEqual(code, 0)

    def test_cli_graph(self):
        code = cli_main(["graph", self.wf_file])
        self.assertEqual(code, 0)

    def test_cli_run_dry(self):
        code = cli_main(["run", self.wf_file, "--dry-run", "-q"])
        self.assertEqual(code, 0)

    def test_cli_run_live(self):
        code = cli_main(["run", self.wf_file, "-q"])
        self.assertEqual(code, 0)

    def test_cli_run_json(self):
        code = cli_main(["run", self.wf_file, "--dry-run", "--json"])
        self.assertEqual(code, 0)

    def test_cli_init(self):
        new_file = os.path.join(self.test_dir.name, "init_test.json")
        code = cli_main(["init", new_file])
        self.assertEqual(code, 0)
        self.assertTrue(os.path.exists(new_file))
        # Validate the newly created starter template
        code_val = cli_main(["validate", new_file])
        self.assertEqual(code_val, 0)


if __name__ == "__main__":
    unittest.main()
