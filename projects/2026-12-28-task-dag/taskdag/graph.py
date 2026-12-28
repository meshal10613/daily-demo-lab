"""DAG algorithms: validation, cycle detection, topological sorting, stages."""

from collections import defaultdict, deque
from typing import Dict, List, Set, Tuple
from taskdag.models import Workflow


def validate_dag(workflow: Workflow) -> List[str]:
    """Validates the workflow. Returns a list of error messages (empty if valid)."""
    errors: List[str] = []

    # 1. Check for missing dependencies
    for name, task in workflow.tasks.items():
        for dep in task.dependencies:
            if dep not in workflow.tasks:
                errors.append(f"Task '{name}' references unknown dependency '{dep}'")

    if errors:
        return errors

    # 2. Cycle detection using Depth-First Search (DFS) with 3 states
    # 0 = unvisited, 1 = visiting (in current recursion path), 2 = completed
    state: Dict[str, int] = {}

    def dfs(current: str, path: List[str]) -> bool:
        state[current] = 1
        for dep in workflow.tasks[current].dependencies:
            if state.get(dep, 0) == 1:
                # Cycle found!
                if dep in path:
                    cycle_start = path.index(dep)
                    cycle_loop = path[cycle_start:] + [dep]
                else:
                    cycle_loop = path + [dep]
                cycle_repr = " -> ".join(cycle_loop)
                errors.append(f"Cyclic dependency detected: {cycle_repr}")
                return True
            if state.get(dep, 0) == 0:
                if dfs(dep, path + [dep]):
                    return True
        state[current] = 2
        return False

    for node in sorted(workflow.tasks.keys()):
        if state.get(node, 0) == 0:
            if dfs(node, [node]):
                break

    return errors


def compute_stages(workflow: Workflow) -> List[List[str]]:
    """Groups tasks into sequential execution stages.

    Tasks in stage 0 have no prerequisites. Tasks in stage k only depend
    on tasks from stages < k. Tasks within each stage are sorted alphabetically.
    """
    errors = validate_dag(workflow)
    if errors:
        raise ValueError(f"Cannot compute stages for invalid DAG: {errors[0]}")

    # in_degree: number of unresolved prerequisites for each task
    in_degree: Dict[str, int] = {}
    # dependents: list of tasks that depend on task T
    dependents: Dict[str, List[str]] = defaultdict(list)

    for name, task in workflow.tasks.items():
        in_degree[name] = len(task.dependencies)
        for dep in task.dependencies:
            dependents[dep].append(name)

    stages: List[List[str]] = []
    current_stage = [name for name, deg in in_degree.items() if deg == 0]
    current_stage.sort()

    while current_stage:
        stages.append(current_stage)
        next_stage: List[str] = []
        for completed in current_stage:
            for child in dependents[completed]:
                in_degree[child] -= 1
                if in_degree[child] == 0:
                    next_stage.append(child)
        next_stage.sort()
        current_stage = next_stage

    return stages


def topological_sort(workflow: Workflow) -> List[str]:
    """Returns a flattened list of task names in valid execution order."""
    stages = compute_stages(workflow)
    order = []
    for stage in stages:
        order.extend(stage)
    return order


def get_upstream(workflow: Workflow, task_name: str) -> Set[str]:
    """Returns all recursive prerequisites that must run before task_name."""
    if task_name not in workflow.tasks:
        raise KeyError(f"Task '{task_name}' does not exist in workflow")

    upstream: Set[str] = set()
    queue = deque(workflow.tasks[task_name].dependencies)
    while queue:
        dep = queue.popleft()
        if dep not in upstream:
            upstream.add(dep)
            if dep in workflow.tasks:
                for next_dep in workflow.tasks[dep].dependencies:
                    if next_dep not in upstream:
                        queue.append(next_dep)
    return upstream


def get_downstream(workflow: Workflow, task_name: str) -> Set[str]:
    """Returns all tasks that recursively depend on task_name."""
    if task_name not in workflow.tasks:
        raise KeyError(f"Task '{task_name}' does not exist in workflow")

    # build reverse graph
    reverse_graph: Dict[str, List[str]] = defaultdict(list)
    for name, task in workflow.tasks.items():
        for dep in task.dependencies:
            reverse_graph[dep].append(name)

    downstream: Set[str] = set()
    queue = deque(reverse_graph[task_name])
    while queue:
        child = queue.popleft()
        if child not in downstream:
            downstream.add(child)
            for next_child in reverse_graph[child]:
                if next_child not in downstream:
                    queue.append(next_child)
    return downstream


def render_ascii_plan(workflow: Workflow) -> str:
    """Renders a clean human-readable execution plan with stages."""
    stages = compute_stages(workflow)
    lines = []
    lines.append(f"Workflow: {workflow.name} ({len(workflow.tasks)} task{'s' if len(workflow.tasks) != 1 else ''})")
    if workflow.description:
        lines.append(f"Description: {workflow.description}")
    lines.append("=" * 60)

    for i, stage in enumerate(stages):
        lines.append(f"Stage {i} ({len(stage)} task{'s' if len(stage) != 1 else ''}):")
        for idx, task_name in enumerate(stage):
            is_last = (idx == len(stage) - 1)
            prefix = "\u2514\u2500\u2500" if is_last else "\u251c\u2500\u2500"
            task = workflow.tasks[task_name]
            cmd_display = f" -> $ {task.command}" if task.command else " (no command)"
            lines.append(f"  {prefix} [{task_name}]{cmd_display}")
            if task.dependencies:
                indent = "      " if is_last else "\u2502     "
                lines.append(f"  {indent}prerequisites: {', '.join(task.dependencies)}")
            if task.ignore_errors:
                indent = "      " if is_last else "\u2502     "
                lines.append(f"  {indent}[ignore_errors: true]")

    lines.append("=" * 60)
    lines.append(f"Total Stages: {len(stages)} | Total Tasks: {len(workflow.tasks)}")
    return "\n".join(lines)


def render_ascii_tree(workflow: Workflow) -> str:
    """Renders a tree diagram showing prerequisites for each terminal leaf task."""
    stages = compute_stages(workflow)
    lines = [f"Workflow Dependency Tree: {workflow.name}", "-" * 50]

    for stage_idx, stage in enumerate(stages):
        lines.append(f"Stage {stage_idx}")
        for task_name in stage:
            task = workflow.tasks[task_name]
            deps = f" (deps: {', '.join(task.dependencies)})" if task.dependencies else " (root)"
            lines.append(f"  \u25aa {task_name}{deps}")
    return "\n".join(lines)
