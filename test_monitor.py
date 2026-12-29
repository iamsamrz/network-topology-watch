import json
import socket
import tempfile
import unittest
from pathlib import Path

from monitor import Monitor, load_devices, probe


class MonitorTests(unittest.TestCase):
    def test_demo_outage_and_recovery(self):
        monitor = Monitor(load_devices(Path(__file__).with_name("sample.json")), demo=True)
        monitor.demo_sample()
        self.assertEqual(monitor.snapshot()["events"], [])
        monitor.outage = True
        monitor.demo_sample()
        monitor.demo_sample()
        self.assertEqual(len(monitor.snapshot()["events"]), 1)
        self.assertEqual(monitor.snapshot()["events"][0]["status"], "Unreachable")
        self.assertEqual(monitor.snapshot()["devices"][1]["status"], "Reachable")
        monitor.outage = False
        monitor.demo_sample()
        self.assertEqual([event["status"] for event in monitor.snapshot()["events"]],
                         ["Reachable", "Unreachable"])

    def test_duplicate_ids_rejected(self):
        device = {"id": "a", "name": "A", "host": "localhost", "port": 443}
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "inventory.json"
            path.write_text(json.dumps([device, device]))
            with self.assertRaisesRegex(ValueError, "Duplicate device"):
                load_devices(path)

    def test_tcp_connection(self):
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            device = {"host": "127.0.0.1", "port": listener.getsockname()[1]}
            self.assertIsNone(probe(device))
            listener.listen()
            self.assertIsNotNone(probe(device))


if __name__ == "__main__":
    unittest.main()
