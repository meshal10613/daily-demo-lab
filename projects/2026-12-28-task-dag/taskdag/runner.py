"""Workflow execution engine with dry-run and failure policies."""

import os
import shlex
import subprocess
import time
from typing import Callable, Dict, Optional
from taskdag.models import Workflow, TaskResult, WorkflowReport
from taskdag.graph import compute_stages, validate_dag


class WorkflowRunner:
    def __init__(
        self,
        fail_fast: bool = True,
        dry_run: bool = False,
        on_task_start: Optional[Callable[[str], None]] = None,
        on_task_finish: Optional[Callable[[TaskResult], None]] = None,
        env: Optional[Dict[str, str]] = None,
    ):
        self.fail_fast = fail_fast
        self.dry_run = dry_run
        self.on_task_start = on_task_start
        self.on_task_finish = on_task_finish
        self.env = env or dict(os.environ)

    def run(self, workflow: Workflow) -> WorkflowReport:
        errors = validate_dag(workflow)
        if errors:
            raise ValueError(f"Invalid workflow: {'; '.join(errors)}")

        stages = compute_stages(workflow)
        results: Dict[str, TaskResult] = {}
        overall_start = time.time()

        succeeded_count = 0
        failed_count = 0
        skipped_count = 0
        halt_workflow = False

        for stage_idx, stage in enumerate(stages):
            if halt_workflow:
                # Mark remaining tasks in all subsequent stages as skipped
                for name in stage:
                    res = TaskResult(
                        task_name=name,
                        status="skipped",
                        error_message="Execution halted due to upstream failure (fail-fast)",
                    )
                    results[name] = res
                    skipped_count += 1
                    if self.on_task_finish:
                        self.on_task_finish(res)
                continue

            for task_name in stage:
                task = workflow.tasks[task_name]

                # Check if any prerequisite failed or was skipped
                failed_prereqs = [
                    dep for dep in task.dependencies
                    if dep in results and results[dep].status in ("failed", "skipped")
                ]

                if failed_prereqs:
                    res = TaskResult(
                        task_name=task_name,
                        status="skipped",
                        error_message=f"Skipped: prerequisite(s) failed or skipped: {', '.join(failed_prereqs)}",
                    )
                    results[task_name] = res
                    skipped_count += 1
                    if self.on_task_finish:
                        self.on_task_finish(res)
                    continue

                if self.dry_run:
                    if self.on_task_start:
                        self.on_task_start(task_name)
                    res = TaskResult(
                        task_name=task_name,
                        status="dry_run",
                        stdout=f"[dry-run] would execute: {task.command}" if task.command else "[dry-run] no-op",
                        duration_sec=0.0,
                    )
                    results[task_name] = res
                    succeeded_count += 1
                    if self.on_task_finish:
                        self.on_task_finish(res)
                    continue

                # Live execution
                if self.on_task_start:
                    self.on_task_start(task_name)

                start_time = time.time()
                res: TaskResult

                if not task.command:
                    # Task without command is a dummy/marker step
                    duration = time.time() - start_time
                    res = TaskResult(
                        task_name=task_name,
                        status="success",
                        return_code=0,
                        stdout="(no command executed)",
                        duration_sec=duration,
                    )
                else:
                    try:
                        proc = subprocess.run(
                            task.command,
                            shell=True,
                            capture_output=True,
                            text=True,
                            timeout=task.timeout,
                            env=self.env,
                        )
                        duration = time.time() - start_time
                        if proc.returncode == 0:
                            res = TaskResult(
                                task_name=task_name,
                                status="success",
                                return_code=0,
                                stdout=proc.stdout,
                                stderr=proc.stderr,
                                duration_sec=duration,
                            )
                        else:
                            status = "success" if task.ignore_errors else "failed"
                            res = TaskResult(
                                task_name=task_name,
                                status=status,
                                return_code=proc.returncode,
                                stdout=proc.stdout,
                                stderr=proc.stderr,
                                duration_sec=duration,
                                error_message=f"Command exited with code {proc.returncode}",
                            )
                    except subprocess.TimeoutExpired as te:
                        duration = time.time() - start_time
                        res = TaskResult(
                            task_name=task_name,
                            status="failed",
                            return_code=-1,
                            stdout=te.stdout or "",
                            stderr=te.stderr or "",
                            duration_sec=duration,
                            error_message=f"Command timed out after {task.timeout}s",
                        )
                    except Exception as ex:
                        duration = time.time() - start_time
                        res = TaskResult(
                            task_name=task_name,
                            status="failed",
                            return_code=-1,
                            duration_sec=duration,
                            error_message=str(ex),
                        )

                results[task_name] = res
                if res.status == "success":
                    succeeded_count += 1
                else:
                    failed_count += 1
                    if self.fail_fast:
                        halt_workflow = True

                if self.on_task_finish:
                    self.on_task_finish(res)

        total_duration = time.time() - overall_start
        all_ok = (failed_count == 0 and skipped_count == 0)

        return WorkflowReport(
            workflow_name=workflow.name,
            success=all_ok,
            total_tasks=len(workflow.tasks),
            succeeded=succeeded_count,
            failed=failed_count,
            skipped=skipped_count,
            total_duration_sec=total_duration,
            results=results,
        )
