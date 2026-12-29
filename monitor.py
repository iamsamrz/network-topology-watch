"""Local TCP reachability monitor with a fictional topology demo."""
import argparse
import copy
import json
import math
import socket
import threading
import time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PAGE = Path(__file__).with_name("index.html")


def load_devices(path):
    devices = json.loads(Path(path).read_text())
    if not isinstance(devices, list) or not devices:
        raise ValueError("Provide a non-empty JSON array of devices.")
    ids = set()
    for device in devices:
        if not isinstance(device, dict):
            raise ValueError("Each device must be an object.")
        for key in ("id", "name", "host"):
            if not isinstance(device.get(key), str) or not device[key].strip():
                raise ValueError(f"Each device needs a non-empty {key}.")
        if device["id"] in ids:
            raise ValueError(f"Duplicate device ID: {device['id']}")
        if type(device.get("port")) is not int or not 1 <= device["port"] <= 65535:
            raise ValueError(f"Invalid TCP port for {device['id']}.")
        ids.add(device["id"])
    for device in devices:
        if device.get("parent") is not None and (
            not isinstance(device["parent"], str) or device["parent"] not in ids
            or device["parent"] == device["id"]
        ):
            raise ValueError(f"Invalid parent for {device['id']}.")
    return devices


def probe(device):
    started = time.monotonic()
    try:
        with socket.create_connection((device["host"], device["port"]), timeout=2):
            return round((time.monotonic() - started) * 1000, 1)
    except OSError:
        return None


class Monitor:
    def __init__(self, devices, demo):
        self.devices = devices
        self.demo = demo
        self.outage = False
        self.results = {}
        self.events = deque(maxlen=30)
        self.lock = threading.Lock()

    def observe(self, device, latency):
        status = "Reachable" if latency is not None else "Unreachable"
        old = self.results.get(device["id"])
        history = [] if old is None else old["history"]
        if (old and old["status"] != status) or (old is None and latency is None):
            self.events.appendleft({
                "time": time.strftime("%H:%M:%S UTC", time.gmtime()),
                "device": device["name"], "status": status,
            })
        self.results[device["id"]] = {
            "id": device["id"], "name": device["name"], "parent": device.get("parent"),
            "status": status, "latency": latency, "history": (history + [latency])[-30:],
        }

    def demo_sample(self):
        for index, device in enumerate(self.devices):
            latency = None if self.outage and device["id"] == "site-b" else (index + 1) * 7
            self.observe(device, latency)

    def poll(self, interval):
        while True:
            if self.demo:
                with self.lock:
                    self.demo_sample()
            else:
                for device in self.devices:
                    latency = probe(device)
                    with self.lock:
                        self.observe(device, latency)
            time.sleep(interval)

    def snapshot(self):
        with self.lock:
            return {
                "demo": self.demo, "outage": self.outage,
                "devices": copy.deepcopy(list(self.results.values())),
                "events": list(self.events),
            }


def handler(monitor):
    class Handler(BaseHTTPRequestHandler):
        def send(self, response, content_type, status=200):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(response)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(response)

        def do_GET(self):
            if self.path == "/":
                self.send(PAGE.read_bytes(), "text/html; charset=utf-8")
            elif self.path == "/api/status":
                self.send(json.dumps(monitor.snapshot()).encode(), "application/json")
            else:
                self.send_error(404)

        def do_POST(self):
            if self.path != "/api/demo/toggle" or not monitor.demo:
                self.send_error(404)
                return
            if self.headers.get("X-Topology-Demo") != "1":
                self.send_error(403)
                return
            with monitor.lock:
                monitor.outage = not monitor.outage
                monitor.demo_sample()
            self.send(b"{}", "application/json")

    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", help="JSON inventory for TCP monitoring. Omit for demo.")
    parser.add_argument("--port", type=int, default=8767)
    parser.add_argument("--interval", type=float, default=5)
    args = parser.parse_args()
    if not math.isfinite(args.interval) or args.interval < 1:
        parser.error("--interval must be a finite number of seconds, at least 1")
    if not 1 <= args.port <= 65535:
        parser.error("--port must be between 1 and 65535")
    try:
        devices = load_devices(args.config or Path(__file__).with_name("sample.json"))
        monitor = Monitor(devices, demo=args.config is None)
        with ThreadingHTTPServer(("127.0.0.1", args.port), handler(monitor)) as server:
            threading.Thread(target=monitor.poll, args=(args.interval,), daemon=True).start()
            print(f"Network Topology Watch · http://127.0.0.1:{args.port}", flush=True)
            server.serve_forever()
    except (ValueError, OSError) as exc:
        parser.exit(2, f"{exc}\n")
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
