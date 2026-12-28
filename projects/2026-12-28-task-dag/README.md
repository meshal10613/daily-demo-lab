# TaskDAG

A zero-dependency, lightweight Directed Acyclic Graph (DAG) task runner and dependency graph orchestrator for Python.

## Problem

Automation workflows, data pipelines, build scripts, and multi-step deployment jobs often consist of interdependent tasks. Developers frequently resort to brittle shell scripts or overly heavyweight workflow orchestration frameworks (like Airflow or Celery) just to execute a few tasks in dependency order.

Plain scripts lack:
- Cycle detection (infinite loops caused by circular dependencies).
- Automatic topological stage grouping (knowing which tasks can run sequentially or in concurrent waves).
- Dry-run validation and dependency visualization.
- Granular error handling, downstream skip logic, and graceful failure modes.

## Features

- **Zero External Dependencies**: Pure Python 3 standard library.
- **Graph Validation & Cycle Detection**: Detects missing dependencies, self-loops, and circular chains with exact cycle paths.
- **Topological Stage Resolution**: Computes optimal execution stages (Kahn's algorithm) to determine prerequisites and parallelism waves.
- **Transitive Dependency Querying**: Inspect recursive upstream prerequisites and downstream dependents for any task.
- **Execution Engine**: Executes tasks, captures stdout/stderr, tracks execution duration, and supports dry-run mode.
- **Robust Failure Policies**: Downstream tasks are automatically skipped when an upstream prerequisite fails; tasks can selectively set `ignore_errors`.
- **ASCII Graph & Plan Visualizer**: Clear visual representations of stages and dependency trees.
- **CLI & Programmatic API**: Full-featured command-line interface with JSON output support for CI/CD integration.

## Setup

Ensure you have Python 3.8+ installed. No external packages are needed.

```bash
chmod +x run.py
```

## Usage

### 1. Initialize a workflow file

Create a starter workflow file:

```bash
./run.py init workflow.json
```

Example `workflow.json`:
```json
{
  "name": "demo-pipeline",
  "description": "Sample CI/CD pipeline",
  "tasks": [
    {
      "name": "lint",
      "command": "echo 'Linting source code...'",
      "description": "Static code analysis"
    },
    {
      "name": "test-unit",
      "command": "echo 'Running unit tests...'",
      "description": "Run unit test suite"
    },
    {
      "name": "build",
      "command": "echo 'Compiling binary...'",
      "dependencies": ["lint", "test-unit"],
      "description": "Build release artifact"
    },
    {
      "name": "deploy",
      "command": "echo 'Deploying to staging...'",
      "dependencies": ["build"],
      "description": "Deploy binary"
    }
  ]
}
```

### 2. Validate DAG Structure

Check for missing dependencies or circular loops:

```bash
./run.py validate workflow.json
```

### 3. Inspect Plan and Visualization

View execution stages:

```bash
./run.py plan workflow.json
```

Render ASCII tree representation:

```bash
./run.py graph workflow.json
```

### 4. Execute the Pipeline

Perform a dry-run:

```bash
./run.py run workflow.json --dry-run
```

Run tasks live:

```bash
./run.py run workflow.json
```

Run with JSON output (ideal for scripting and CI):

```bash
./run.py run workflow.json --json
```

## Running Tests

Run the test suite using Python's standard `unittest`:

```bash
python3 -m unittest discover -s tests
```
