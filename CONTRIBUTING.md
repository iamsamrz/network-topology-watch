# Contributing to Network Topology Watch

## Run the tests locally

From the repository root, create a virtual environment and run the standard library test suite. Use Python 3.9 or later. The tests use loopback sockets for TCP and HTTP checks and do not require access to a real network inventory.

```sh
python3 -m venv .venv
.venv/bin/python -m unittest -v
```

The suite checks that the fictional two-site demo marks Site B unreachable while Site A stays reachable, then records the recovery when Site B is restored.

## Check coverage locally

Install the same coverage tool version used by CI, run the suite, and report line coverage for the monitor code.

```sh
.venv/bin/python -m pip install coverage==7.10.7
.venv/bin/python -m coverage run --source=monitor -m unittest -v
.venv/bin/python -m coverage report --show-missing --fail-under=95
```

The report lists uncovered lines and returns a nonzero exit code when total coverage is below 95%.

## Before merging into main

Open a pull request against `main` and keep its branch up to date with `main`. GitHub requires all three jobs in the Tests workflow to pass.

- **test (3.9)** runs the test suite on Python 3.9.
- **test (3.13)** runs the same suite on Python 3.13.
- **Coverage (95%)** runs the suite on Python 3.13 and requires at least 95% line coverage for the monitor code.
