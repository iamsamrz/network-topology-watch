# Network Topology Watch

A local console for tracking TCP reachability and connection time on a configured network. It shows parent links and records device transitions in an in-memory incident feed.

## Quick start

Requires Python 3.9 or later. No third-party dependencies.

```sh
python3 monitor.py
```

Open http://127.0.0.1:8767. Click **Simulate Site B outage**, then **Restore Site B**, to see both transitions in the incident feed. The fictional demo makes no network probes.

To monitor your own endpoints, copy `sample.json` and replace its example entries with endpoints you administer. Use unique IDs. Each optional `parent` refers to an ID in the same file.

```sh
python3 monitor.py --config inventory.json --interval 10
```

The server binds to loopback. Checks measure TCP connection success and connection time for the configured port. Topology links come from the inventory. Recent observations and incidents reset when the server restarts.

## Tests

```sh
python3 -m unittest -v
```

To run the same 95% line coverage gate as GitHub Actions:

```sh
python3 -m pip install coverage==7.10.7
python3 -m coverage run --source=monitor -m unittest -v
python3 -m coverage report --fail-under=95
```

## Contributing

See the [contributor guide](CONTRIBUTING.md) for local tests, coverage, and the checks required to merge into `main`.
