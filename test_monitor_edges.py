import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from http.server import ThreadingHTTPServer
import threading

import monitor


class MonitorEdgeTests(unittest.TestCase):
    def test_invalid_inventories(self):
        device = {"id": "site", "name": "Site", "host": "example.invalid", "port": 443}
        cases = [[], [None], [dict(device, host="")], [dict(device, port=True)],
                 [dict(device, parent="missing")]]
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "inventory.json"
            for value in cases:
                with self.subTest(value=value):
                    path.write_text(json.dumps(value))
                    with self.assertRaises(ValueError):
                        monitor.load_devices(path)

    def test_one_poll_in_each_mode(self):
        devices = monitor.load_devices(Path(__file__).with_name("sample.json"))
        for demo in (True, False):
            instance = monitor.Monitor(devices, demo=demo)
            with patch("monitor.time.sleep", side_effect=KeyboardInterrupt), patch(
                "monitor.probe", return_value=12
            ) as probe:
                with self.assertRaises(KeyboardInterrupt):
                    instance.poll(5)
                self.assertEqual(len(instance.snapshot()["devices"]), len(devices))
                self.assertEqual(probe.call_count, 0 if demo else len(devices))

    def test_http_rejects_unknown_routes_and_missing_demo_header(self):
        instance = monitor.Monitor([], demo=True)
        with ThreadingHTTPServer(("127.0.0.1", 0), monitor.handler(instance)) as server:
            thread = threading.Thread(target=server.serve_forever)
            thread.start()
            try:
                origin = f"http://127.0.0.1:{server.server_port}"
                for route, method, code in (
                    ("/missing", "GET", 404),
                    ("/missing", "POST", 404),
                    ("/api/demo/toggle", "POST", 403),
                ):
                    with self.assertRaises(HTTPError) as raised:
                        urlopen(Request(origin + route, method=method), timeout=5)
                    with raised.exception as response:
                        self.assertEqual(response.code, code)
                self.assertFalse(instance.snapshot()["outage"])
            finally:
                server.shutdown()
                thread.join()

    def test_cli_errors(self):
        for args, message in (
            (["--port", "0"], "--port"),
            (["--interval", "nan"], "--interval"),
            (["--config", "nonexistent-test-file.json"], "nonexistent-test-file.json"),
        ):
            with self.subTest(args=args), patch("sys.argv", ["monitor.py"] + args):
                output = io.StringIO()
                with contextlib.redirect_stderr(output), self.assertRaises(SystemExit) as raised:
                    monitor.main()
                self.assertEqual(raised.exception.code, 2)
                self.assertIn(message, output.getvalue())

    def test_cli_starts_local_server(self):
        with patch("sys.argv", ["monitor.py", "--port", "8768"]), patch(
            "monitor.ThreadingHTTPServer"
        ) as server, patch("monitor.threading.Thread") as worker, contextlib.redirect_stdout(
            io.StringIO()
        ):
            server.return_value.__enter__.return_value.serve_forever.side_effect = KeyboardInterrupt
            monitor.main()
            self.assertEqual(server.call_args.args[0], ("127.0.0.1", 8768))
            worker.return_value.start.assert_called_once()
