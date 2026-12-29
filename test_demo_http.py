"""Exercise the same dashboard endpoints used by the demo controls."""
import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.request import Request, urlopen

from monitor import Monitor, handler, load_devices


class DemoHTTPTests(unittest.TestCase):
    def test_two_site_outage_and_recovery(self):
        devices = load_devices(Path(__file__).with_name("sample.json"))
        monitor = Monitor(devices, demo=True)
        monitor.demo_sample()
        with ThreadingHTTPServer(("127.0.0.1", 0), handler(monitor)) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            self.addCleanup(thread.join)
            try:
                origin = f"http://127.0.0.1:{server.server_port}"

                def status():
                    with urlopen(origin + "/api/status", timeout=5) as response:
                        return json.load(response)

                def toggle_outage():
                    request = Request(origin + "/api/demo/toggle", method="POST",
                                      headers={"X-Topology-Demo": "1"})
                    with urlopen(request, timeout=5) as response:
                        self.assertEqual(response.status, 200)

                with urlopen(origin, timeout=5) as response:
                    self.assertIn(b"Simulate Site B outage", response.read())
                self.assertTrue(all(d["status"] == "Reachable" for d in status()["devices"]))
                toggle_outage()
                outage = status()
                self.assertEqual([d["id"] for d in outage["devices"]
                                  if d["status"] == "Unreachable"], ["site-b"])
                self.assertEqual(outage["events"][0]["device"], "Site B uplink")
                toggle_outage()
                recovery = status()
                self.assertTrue(all(d["status"] == "Reachable" for d in recovery["devices"]))
                self.assertEqual([(event["device"], event["status"]) for event in recovery["events"]],
                                 [("Site B uplink", "Reachable"), ("Site B uplink", "Unreachable")])
            finally:
                server.shutdown()
