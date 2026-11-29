"""Local model client and background analysis workers."""

from __future__ import annotations

import json
import os
import re
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field

FIELDS = ["status", "fault", "component", "action"]


def chat(base_url: str, model: str, system: str, user: str, api_key: str | None = None, timeout: float = 120,
         no_think: bool = True, json_mode: bool = True) -> str:
    body = {
        "model": model,
        "temperature": 0,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
    }
    if no_think:  # a live monitor can't wait for a thinking model's reasoning
        body["reasoning_effort"] = "none"  # Ollama
        body["chat_template_kwargs"] = {"enable_thinking": False}  # llama-server
    if json_mode:  # as distil's model_client.py: without it small models sometimes write broken JSON
        body["response_format"] = {"type": "json_object"}
    req = urllib.request.Request(
        base_url.rstrip("/") + "/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", **({"Authorization": f"Bearer {api_key}"} if api_key else {})},
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)["choices"][0]["message"]["content"] or ""


def describe_error(e: Exception, base_url: str) -> str:
    reason = getattr(e, "reason", e)
    if isinstance(reason, ConnectionRefusedError):
        return f"Connection refused: nothing is listening at {base_url}. Start the model server, or drop this --model."
    if isinstance(e, urllib.error.HTTPError):
        body = e.read().decode(errors="replace")[:300]
        return f"HTTP {e.code} from {base_url}: {body}"
    return f"{type(e).__name__}: {e}"


def probe(base_url: str, api_key: str | None = None, timeout: float = 2) -> str | None:
    """None if the endpoint answers GET /models, else a short reason."""
    req = urllib.request.Request(base_url.rstrip("/") + "/models",
                                 headers={"Authorization": f"Bearer {api_key}"} if api_key else {})
    try:
        with urllib.request.urlopen(req, timeout=timeout):
            return None
    except urllib.error.HTTPError:
        return None  # it answered; some servers just don't implement /models
    except Exception as e:
        return describe_error(e, base_url)


def parse(raw: str) -> dict | None:
    raw = re.sub(r"<think>.*?</think>", "", raw, flags=re.S).strip()
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw).strip()
    for candidate in (raw, (re.search(r"\{.*\}", raw, re.S) or [None])[0]):
        if not candidate:
            continue
        try:
            obj = json.loads(candidate)
            return obj if isinstance(obj, dict) else None
        except json.JSONDecodeError:
            pass
    return None


def matches(pred: dict | None, truth: dict) -> bool:
    if not pred:
        return False
    if any(pred.get(f) != truth[f] for f in FIELDS):
        return False
    ev = pred.get("evidence")
    if not isinstance(ev, list):
        return False
    return ev == [] if not truth["evidence"] else bool(set(ev) & set(truth["evidence"]))


@dataclass
class ModelSpec:
    label: str
    base_url: str
    model: str
    api_key_env: str | None = None

    @classmethod
    def parse_arg(cls, parts: list[str]) -> "ModelSpec":
        if len(parts) not in (3, 4):
            raise ValueError("--model takes LABEL URL MODEL [API_KEY_ENV]")
        return cls(*parts)


@dataclass
class Stats:
    analyzed: int = 0
    agreed: int = 0
    errors: int = 0
    history: list = field(default_factory=list)  # recent (status, agreed) pairs
    fault_windows: int = 0  # truth says warning or alarm
    caught: int = 0  # ... and the model said warning/alarm with the right fault
    normal_windows: int = 0  # truth says normal
    false_alarms: int = 0  # ... and the model reported a fault or a warning/alarm
    invalid: int = 0  # no JSON, or no valid status
    unscored: int = 0  # windows left out of scoring (ambiguous, see LiveMachine.unscored_reason)

    def count(self, pred: dict | None, truth: dict) -> None:
        status = (pred or {}).get("status")
        if status not in ("normal", "warning", "alarm"):
            self.invalid += 1
        if truth["status"] == "normal":
            self.normal_windows += 1
            self.false_alarms += status in ("warning", "alarm") or (pred or {}).get("fault", "none") not in ("none", None)
        else:
            self.fault_windows += 1
            self.caught += status in ("warning", "alarm") and (pred or {}).get("fault") == truth["fault"]

    def summary(self) -> dict:
        return {"analyzed": self.analyzed, "agreed": self.agreed, "errors": self.errors, "history": self.history,
                "fault_windows": self.fault_windows, "caught": self.caught, "normal_windows": self.normal_windows,
                "false_alarms": self.false_alarms, "invalid": self.invalid, "unscored": self.unscored}


class ModelWorker(threading.Thread):
    """Repeatedly analyzes the newest window; skips windows it could not keep up with."""

    def __init__(self, idx: int, spec: ModelSpec, hub, system_prompt: str, min_interval: float = 0.5,
                 no_think: bool = True, json_mode: bool = True):
        super().__init__(daemon=True, name=f"model-{spec.label}")
        self.idx, self.spec, self.hub, self.system = idx, spec, hub, system_prompt
        self.min_interval = min_interval
        self.no_think = no_think
        self.json_mode = json_mode
        self.stats = Stats()
        self.last_end = -1
        self.last_verdict: dict | None = None

    def run(self) -> None:
        key = os.environ.get(self.spec.api_key_env) if self.spec.api_key_env else None
        while True:
            end = self.hub.wait_for_window(self.last_end)
            got = self.hub.machine.window(end)
            if got is None:
                self.last_end = end
                self.hub.finished(self.idx, end)
                continue
            start, win = got
            truth = self.hub.machine.truth(win)
            unscored = self.hub.machine.unscored_reason(start, end)
            self.hub.broadcast("analyzing", {"model": self.idx, "start": start, "end": end})
            t0 = time.time()
            error, raw = None, ""
            try:
                raw = chat(self.spec.base_url, self.spec.model, self.system, self.hub.machine.window_text(win), key,
                           no_think=self.no_think, json_mode=self.json_mode)
            except Exception as e:  # endpoint down, timeout, ...
                error = describe_error(e, self.spec.base_url)
            latency = time.time() - t0
            pred = parse(raw) if not error else None
            if error:
                self.stats.errors += 1
            elif unscored:
                self.stats.unscored += 1
                self.stats.history = (self.stats.history + [[(pred or {}).get("status", "invalid"), None]])[-40:]
            else:
                ok = matches(pred, truth)
                self.stats.analyzed += 1
                self.stats.agreed += ok
                self.stats.count(pred, truth)
                self.stats.history = (self.stats.history + [[(pred or {}).get("status", "invalid"), ok]])[-40:]
            self.last_end = end
            ev = (pred or {}).get("evidence") if isinstance((pred or {}).get("evidence"), list) else []
            self.last_verdict = {
                "model": self.idx,
                "start": start,
                "end": end,
                "verdict": pred,
                "raw": raw if pred is None else None,
                "error": error,
                "latency_s": round(latency, 2),
                "evidence_ids": [start + int(n) - 1 for n in ev if isinstance(n, int) and 1 <= n <= len(win)],
                "truth": truth,
                "truth_evidence_ids": [start + n - 1 for n in truth["evidence"]],
                "agrees": matches(pred, truth) if not error and not unscored else None,
                "unscored": unscored,
                "stats": self.stats.summary(),
            }
            self.hub.broadcast("verdict", self.last_verdict)
            if pred is not None:
                self.hub.record_alert(self.idx, pred, start, end, self.last_verdict["evidence_ids"], self.last_verdict["agrees"])
            self.hub.finished(self.idx, end)  # before any pause, so a same-windows round isn't held up
            if error:
                time.sleep(3)  # don't hammer a dead endpoint
            elif latency < self.min_interval:
                time.sleep(self.min_interval - latency)
