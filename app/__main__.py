"""FL-200 live dashboard.

  python3 -m app                                           # simulator + ground truth only
  python3 -m app --model Base http://localhost:11434/v1 phi4-mini:3.8b
  python3 -m app --model Fine-tuned http://localhost:8080/v1 fl200 \\
                --model Base http://localhost:11434/v1 phi4-mini:3.8b

Then open http://127.0.0.1:8000. Everything runs locally; no internet needed.
"""

from __future__ import annotations

import argparse
import json
import queue
import threading
import time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from sim.dataset import system_prompt
from sim.simulator import FAULTS, load_spec

from .live import LiveMachine
from .model import ModelSpec, ModelWorker, probe

ROOT = Path(__file__).resolve().parent.parent
STATIC = Path(__file__).resolve().parent / "static"


def _num(v):
    return round(v, 2) if isinstance(v, float) else v


class Hub:
    def __init__(self, machine: LiveMachine, speed: float, same_windows: bool = False):
        self.machine = machine
        self.speed = speed
        self.paused = False
        # same-windows mode: every model analyzes the same window; the next round starts when all have answered
        self.same_windows = same_windows
        self.round_end = -1  # window end handed to all models in the current round
        self.round_done: set[int] = set()  # models that answered the current round
        self.clients: set[queue.Queue] = set()
        self.lock = threading.Lock()
        self.cond = threading.Condition()
        self.latest_end = -1
        self.recent = deque(maxlen=1500)
        self.alerts: list[dict] = []  # incidents, oldest first
        self.alert_seq = 0  # incident ids stay unique after old incidents are trimmed
        self.open_alert: dict[int, dict] = {}  # model idx (-1 = truth) -> its open incident
        self.sensors = deque(maxlen=120)
        self.truth: dict | None = None
        self.workers: list[ModelWorker] = []
        self.models: list[ModelSpec] = []

    # ---------- pub/sub ----------
    def broadcast(self, event: str, data) -> None:
        msg = f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"
        with self.lock:
            for q in list(self.clients):
                q.put(msg)

    def subscribe(self) -> queue.Queue:
        q: queue.Queue = queue.Queue()
        with self.lock:
            q.put(f"event: snapshot\ndata: {json.dumps(self.snapshot(), ensure_ascii=False)}\n\n")
            self.clients.add(q)
        return q

    def unsubscribe(self, q: queue.Queue) -> None:
        with self.lock:
            self.clients.discard(q)

    def snapshot(self) -> dict:
        spec = self.machine.spec
        return {
            "lines": list(self.recent),
            "sensors": list(self.sensors),
            "state": self.full_state(),
            "truth": self.truth,
            "verdicts": [w.last_verdict for w in self.workers],
            "alerts": self.alerts[-300:],
            "models": [{"label": m.label, "model": m.model, "base_url": m.base_url} for m in self.models],
            "sensor_spec": {k: s for k, s in spec["sensors"].items() if k != "fill"},
            "faults": FAULTS,
        }

    # ---------- alert history ----------
    def record_alert(self, model: int, pred: dict, start: int, end: int, evidence_ids: list[int], agrees) -> None:
        """Merge consecutive verdicts with the same status/fault/component into one incident."""
        status = pred.get("status")
        key = (status, pred.get("fault"), pred.get("component"))
        with self.lock:
            cur = self.open_alert.get(model)
            updates = []
            if cur and (cur["status"], cur["fault"], cur["component"]) == key:
                cur.update(last_end=end, time_last=self.machine.clock(end), count=cur["count"] + 1,
                           evidence_ids=evidence_ids or cur["evidence_ids"], agreed=cur["agreed"] + bool(agrees),
                           scored=cur["scored"] + (agrees is not None))
                updates.append(cur)
            else:
                if cur:
                    cur["open"] = False
                    cur["closed_at"] = self.machine.clock(end)
                    del self.open_alert[model]
                    updates.append(cur)
                if status in ("warning", "alarm"):
                    new = {"id": self.alert_seq, "model": model, "status": status, "fault": pred.get("fault"),
                           "component": pred.get("component"), "action": pred.get("action"),
                           "first_end": end, "last_end": end, "start": start,
                           "time_first": self.machine.clock(end), "time_last": self.machine.clock(end),
                           "count": 1, "agreed": int(bool(agrees)), "scored": int(agrees is not None),
                           "evidence_ids": evidence_ids, "open": True}
                    self.alert_seq += 1
                    self.alerts.append(new)
                    self.open_alert[model] = new
                    updates.append(new)
            if len(self.alerts) > 2000:
                del self.alerts[:500]
        for a in updates:
            self.broadcast("alert", a)

    def full_state(self) -> dict:
        return {**self.machine.state(), "speed": self.speed, "paused": self.paused, "same_windows": self.same_windows}

    # ---------- windows for workers ----------
    def wait_for_window(self, last_end: int) -> int:
        """The window end a model should analyze next: the newest window, or the current round's in same-windows mode."""
        with self.cond:
            while True:
                target = self.round_end if self.same_windows else self.latest_end
                if target > last_end:
                    return target
                self.cond.wait()

    def finished(self, model: int, end: int) -> None:
        """A model answered the window ending at `end`."""
        with self.cond:
            if end == self.round_end:
                self.round_done.add(model)
            self._next_round()

    def _next_round(self) -> None:
        """Start a new round once every model answered the current one and a newer window exists (cond held)."""
        everyone_done = self.round_end < 0 or self.round_done >= {w.idx for w in self.workers}  # < 0: no round yet
        if self.same_windows and everyone_done and self.latest_end > self.round_end:
            self.round_end = self.latest_end
            self.round_done = set()
            self.cond.notify_all()

    def set_same_windows(self, on: bool) -> None:
        with self.cond:
            self.same_windows = on
            if on:  # start with the newest window; models that already answered it count as done
                self.round_end = self.latest_end
                self.round_done = {w.idx for w in self.workers if w.last_end >= self.round_end}
                self._next_round()
            self.cond.notify_all()

    # ---------- the clock ----------
    def loop(self) -> None:
        while True:
            if not self.paused:
                self.step()
            time.sleep(self.speed)

    def step(self) -> None:
        released = self.machine.tick()
        out, new_sensors = [], []
        for idx, ln in released:
            d = {"id": idx, "text": ln.text, "kind": ln.kind, "sign": ln.sign, "tick": ln.tick}
            out.append(d)
            self.recent.append(d)
            if ln.values:
                s = {"tick": ln.tick, "values": {k: _num(v) for k, v in ln.values.items()}}
                self.sensors.append(s)
                new_sensors.append(s)
        got = self.machine.window()
        if got:
            start, win = got
            t = self.machine.truth(win)
            end = start + len(win) - 1
            reason = self.machine.unscored_reason(start, end)
            self.truth = {"start": start, "end": end, "truth": t, "unscored": reason,
                          "evidence_ids": [start + n - 1 for n in t["evidence"]]}
            # an unscored window closes the truth's open incident instead of extending it
            self.record_alert(-1, {"status": "unscored"} if reason else t, start, end, self.truth["evidence_ids"], True)
        self.broadcast("lines", {"lines": out, "sensors": new_sensors})
        if self.truth:
            self.broadcast("truth", self.truth)
        self.broadcast("state", self.full_state())
        if got:
            with self.cond:
                self.latest_end = self.truth["end"]
                self._next_round()
                self.cond.notify_all()

    # ---------- commands ----------
    def command(self, path: str, body: dict) -> dict:
        m = self.machine
        if path == "/api/inject":
            m.inject(body.get("fault", ""), body.get("valve"), body.get("sensor"))
        elif path == "/api/operate":
            m.operate(body.get("op", ""))
        elif path == "/api/repair":
            m.repair()
            body = {**body, "fault": m.last_fault}  # the page words a sensor swap differently from a restart
        elif path == "/api/firmware":
            m.set_firmware(body.get("firmware", ""))
        elif path == "/api/speed":
            self.speed = min(5.0, max(0.1, float(body.get("seconds", 1.0))))
        elif path == "/api/pause":
            self.paused = bool(body.get("paused", not self.paused))
        elif path == "/api/same_windows":
            self.set_same_windows(bool(body.get("on", not self.same_windows)))
        else:
            raise KeyError(path)
        st = self.full_state()
        self.broadcast("state", st)
        if path in ("/api/inject", "/api/operate", "/api/repair"):
            self.broadcast("activity", {"action": path.rsplit("/", 1)[1], **body})
        return st


def make_handler(hub: Hub):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):  # quiet
            pass

        def _json(self, code: int, data) -> None:
            payload = json.dumps(data).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def do_GET(self):
            path = urlsplit(self.path).path
            if path in ("/", "/index.html"):
                page = (STATIC / "index.html").read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(page)))
                self.end_headers()
                self.wfile.write(page)
            elif path == "/events":
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Connection", "keep-alive")
                self.end_headers()
                q = hub.subscribe()
                try:
                    self.wfile.write(b"retry: 1000\n\n")
                    while True:
                        try:
                            msg = q.get(timeout=15)
                        except queue.Empty:
                            msg = ": ping\n\n"
                        self.wfile.write(msg.encode())
                        self.wfile.flush()
                except (BrokenPipeError, ConnectionResetError, OSError):
                    pass
                finally:
                    hub.unsubscribe(q)
            elif path == "/api/state":
                self._json(200, hub.full_state())
            else:
                self._json(404, {"error": "not found"})

        def do_POST(self):
            n = int(self.headers.get("Content-Length") or 0)
            try:
                body = json.loads(self.rfile.read(n) or b"{}")
                self._json(200, hub.command(urlsplit(self.path).path, body))
            except KeyError:
                self._json(404, {"error": "not found"})
            except (ValueError, TypeError) as e:
                self._json(409, {"error": str(e)})

    return Handler


def main() -> None:
    ap = argparse.ArgumentParser(prog="python3 -m app", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--speed", type=float, default=1.0, help="real seconds per 30 s log interval")
    ap.add_argument("--seed", type=int)
    ap.add_argument("--firmware", choices=["fw3", "fw2"], default="fw3")
    ap.add_argument("--model", action="append", nargs="+", default=[], metavar="ARG",
                    help="LABEL URL MODEL [API_KEY_ENV] — an OpenAI-compatible endpoint; repeat to compare models")
    ap.add_argument("--same-windows", action="store_true",
                    help="all models analyze the same windows (the next one starts when all have answered); toggle in the page")
    ap.add_argument("--allow-think", action="store_true",
                    help="let thinking models reason before answering (slow; off by default)")
    ap.add_argument("--no-json-mode", action="store_true",
                    help="don't request JSON output (response_format json_object is on by default)")
    ap.add_argument("--system-prompt", default=str(ROOT / "data" / "system_prompt.txt"),
                    help="the frozen prompt the model was trained with (built from the spec if missing)")
    a = ap.parse_args()

    prompt_path = Path(a.system_prompt)
    prompt = prompt_path.read_text().strip() if prompt_path.exists() else system_prompt(load_spec())

    hub = Hub(LiveMachine(seed=a.seed, firmware=a.firmware), a.speed, same_windows=a.same_windows)
    hub.models = [ModelSpec.parse_arg(m) for m in a.model]
    hub.workers = [ModelWorker(i, m, hub, prompt, no_think=not a.allow_think, json_mode=not a.no_json_mode) for i, m in enumerate(hub.models)]
    for w in hub.workers:
        w.start()
    threading.Thread(target=hub.loop, daemon=True, name="clock").start()

    server = ThreadingHTTPServer((a.host, a.port), make_handler(hub))
    server.daemon_threads = True
    print(f"FL-200 dashboard on http://{a.host}:{a.port}", flush=True)
    import os
    for m in hub.models:
        problem = probe(m.base_url, os.environ.get(m.api_key_env) if m.api_key_env else None)
        print(f"  model {m.label}: {m.model} @ {m.base_url}" + (f"\n    WARNING: {problem}" if problem else "  (reachable)"), flush=True)
    if not hub.models:
        print("  no model configured: showing simulator truth only (see --help)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
