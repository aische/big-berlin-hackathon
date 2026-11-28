"""FL-200 filling line simulator.

Produces a run of log lines for one scenario (an optional fault, an optional
operating context such as a startup or a cleaning cycle, a firmware format).
Every line carries metadata saying whether it is an observable symptom of the
injected fault, so windows of the run can be labelled exactly.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

import yaml

SPEC_PATH = Path(__file__).resolve().parent.parent / "machine_spec.yaml"

FAULTS = ["bearing_wear", "motor_overload", "valve_clog", "conveyor_jam", "sensor_fault"]
CONTEXTS = ["steady", "startup", "cip", "changeover"]
FIRMWARES = ["fw3", "fw2"]
SENSOR_NAMES = {"brg": "Lagertemperatur", "tmp": "Motortemperatur", "vib": "Vibration"}

# code -> (fw3 tag, fw3 text, fw2 text)
CODE_FMT = {
    "W-112": ("FIL", "fill_dev", "fill_dev"),
    "E-118": ("FIL", "reject_limit", "rej_lim"),
    "W-207": ("DRV", "vib_high", "vib_hi"),
    "E-431": ("DRV", "brg_overtemp", "brg_tmp"),
    "W-221": ("MOT", "cur_high", "cur_hi"),
    "E-502": ("MOT", "overload", "mot_ovl"),
    "W-305": ("INF", "backlog", "inf_blg"),
    "E-340": ("INF", "jam", "inf_jam"),
    "W-901": ("SNS", "plausibility", "sns_pl"),
    "E-902": ("SNS", "signal_lost", "sns_lost"),
}
EVENT_FMT = {
    "I-010": ("START", "start"),
    "I-011": ("STOP", "stop"),
    "I-020": ("CHANGEOVER", "changeover"),
    "I-030": ("CIP_START", "cip_start"),
    "I-031": ("CIP_END", "cip_end"),
}

# Normal operation: (mean, sd, clip_lo, clip_hi) — clipped inside the spec's normal range.
NORMAL = {
    "vib": (1.9, 0.25, 1.1, 2.7),
    "brg": (60.0, 2.0, 50.0, 68.0),
    "tmp": (65.0, 2.0, 57.0, 73.0),
    "cur": (12.0, 0.5, 10.5, 13.6),
    "spd": (12000.0, 120.0, 11600.0, 12400.0),
    "rej": (0.4, 0.15, 0.05, 0.95),
}
IMPLAUSIBLE = {"brg": [-40.0, 0.0, 999.9, "NaN"], "tmp": [-40.0, 0.0, 999.9, "NaN"], "vib": [-1.0, 0.0, 99.9, "NaN"]}


def load_spec(path: Path = SPEC_PATH) -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


@dataclass
class Line:
    text: str
    kind: str  # reading | event | warn | alarm | qc | note
    sign: bool = False  # observable symptom of the injected fault
    anchor: int | None = None  # index of a line this one only makes sense with (e.g. START for run-up)
    priority: int = 0  # how strong a piece of evidence it is (alarm > warn > note > qc > reading)
    tick: int = 0  # simulator tick the line belongs to
    fault: str | None = None  # set on symptom lines: which fault they show
    component: str | None = None
    values: dict | None = None  # sensor values, on reading lines


@dataclass
class Scenario:
    fault: str = "none"
    context: str = "steady"
    firmware: str = "fw3"
    valve: int = 3
    sensor: str = "brg"
    shift: str = "B"
    seed: int = 0

    @classmethod
    def random(cls, rng: random.Random, fault: str | None = None, context: str | None = None, seed: int = 0) -> "Scenario":
        return cls(
            fault=fault if fault is not None else rng.choice(["none"] + FAULTS),
            context=context if context is not None else rng.choice(CONTEXTS),
            firmware=rng.choice(FIRMWARES),
            valve=rng.randint(1, 6),
            sensor=rng.choice(list(IMPLAUSIBLE)),
            shift=rng.choice("ABC"),
            seed=seed,
        )

    def component(self, spec: dict) -> str:
        if self.fault == "none":
            return "none"
        return spec["faults"][self.fault]["component"].format(n=self.valve, s=self.sensor)


PRIORITY = {"alarm": 5, "warn": 4, "note": 3, "qc": 2, "reading": 1, "event": 0}


@dataclass
class Simulator:
    scenario: Scenario
    spec: dict = field(default_factory=load_spec)

    def __post_init__(self) -> None:
        self.rng = random.Random(self.scenario.seed)
        self.t0 = datetime(2026, 11, 28, self.rng.randint(5, 20), self.rng.randint(0, 59), 0)
        self.t = self.t0
        self.lines: list[Line] = []
        self.state = "RUN"
        self.tick_no = 0
        self.qc_valve = self.rng.randint(1, 6)
        self.offset = {k: self.rng.gauss(0, sd * 0.5) for k, (_, sd, _, _) in NORMAL.items()}
        self.fault_notes_left = 2
        self.last_code_tick: dict[str, int] = {}

    # ---------- formatting ----------
    def _ts(self, sec: int = 0) -> str:
        t = self.t + timedelta(seconds=sec)
        if self.scenario.firmware == "fw3":
            return t.strftime("%Y-%m-%dT%H:%M:%S")
        return t.strftime("%d.%m.%Y %H:%M:%S")

    def _mes_ts(self, sec: int = 0) -> str:
        return (self.t + timedelta(seconds=sec)).strftime("%H:%M")

    @staticmethod
    def _fmt(v, digits: int) -> str:
        if isinstance(v, str):
            return v
        return f"{v:.{digits}f}"

    def _emit(self, text: str, kind: str, sign: bool = False, anchor: int | None = None, values: dict | None = None) -> int:
        line = Line(text, kind, sign, anchor, PRIORITY[kind] if sign else 0, tick=self.tick_no, values=values)
        if sign:
            line.fault = self.scenario.fault
            line.component = self.scenario.component(self.spec)
        self.lines.append(line)
        return len(self.lines) - 1

    def reading(self, v: dict, sign: bool = False, anchor: int | None = None) -> int:
        fw2 = self.scenario.firmware == "fw2"
        vals = [self._fmt(v["vib"], 2 if fw2 else 1), self._fmt(v["brg"], 1), self._fmt(v["tmp"], 1),
                self._fmt(v["cur"], 1), str(int(round(v["spd"], -1))), self._fmt(v["rej"], 1)]
        if fw2:
            vals = [x.lower() if x == "NaN" else x for x in vals]
            text = f"{self._ts()}|FL200|fw2.1|SNS|" + "|".join(vals) + f"|{self.state}"
        else:
            keys = ["vib", "brg", "tmp", "cur", "spd", "rej"]
            text = f"{self._ts()} FL200 SNS " + " ".join(f"{k}={x}" for k, x in zip(keys, vals)) + f" st={self.state}"
        return self._emit(text, "reading", sign, anchor, values={**v, "st": self.state})

    def code(self, code: str, detail: str = "", sign: bool = False, anchor: int | None = None, sec: int = 0) -> int:
        tag, t3, t2 = CODE_FMT[code]
        kind = "alarm" if code.startswith("E") else "warn"
        if self.scenario.firmware == "fw3":
            text = f"{self._ts(sec)} FL200 ALM {code} {tag} {t3}" + (f" {detail}" if detail else "")
        else:
            level = "ALRM" if code.startswith("E") else "WARN"
            text = f"{self._ts(sec)}|FL200|fw2.1|{level}|{code[2:]}|{t2}" + (f"|{detail}" if detail else "")
        self.last_code_tick[code] = self.tick_no
        return self._emit(text, kind, sign, anchor)

    def event(self, code: str, sec: int = 0) -> int:
        t3, t2 = EVENT_FMT[code]
        if self.scenario.firmware == "fw3":
            text = f"{self._ts(sec)} FL200 EVT {code} {t3}"
        else:
            text = f"{self._ts(sec)}|FL200|fw2.1|INFO|{code[2:]}|{t2}"
        return self._emit(text, "event")

    def note(self, text: str, sign: bool = False, sec: int = 10) -> int:
        return self._emit(f"[MES {self._mes_ts(sec)}] OPR Schicht {self.scenario.shift}: {text}", "note", sign)

    def qc(self, valve: int, fill: float, sign: bool = False) -> int:
        return self._emit(f"[MES {self._mes_ts(15)}] QC V{valve} fill={fill:.1f}ml", "qc", sign)

    # ---------- dynamics ----------
    def normal_values(self) -> dict:
        v = {}
        for k, (mean, sd, lo, hi) in NORMAL.items():
            v[k] = min(hi, max(lo, self.rng.gauss(mean + self.offset[k], sd)))
        return v

    def stopped_values(self, warm: dict | None = None) -> dict:
        v = self.normal_values()
        v.update(vib=self.rng.uniform(0.0, 0.3), cur=self.rng.uniform(0.0, 0.4), spd=0.0, rej=0.0)
        if warm:  # temperatures decay slowly after a trip
            v["brg"] = max(v["brg"], warm["brg"] - self.rng.uniform(1, 3))
            v["tmp"] = max(v["tmp"], warm["tmp"] - self.rng.uniform(1, 3))
        return v

    def advance(self) -> None:
        self.t += timedelta(seconds=self.spec["log_interval_seconds"])
        self.tick_no += 1

    def mes_extras(self, fault_p: float | None = None) -> None:
        """QC checks every 2nd tick while running, occasional unrelated operator notes."""
        if self.state == "RUN" and self.tick_no % 2 == 0:
            self.qc_valve = self.qc_valve % 6 + 1
            fill = self.rng.gauss(500.0, 1.2)
            sign = False
            if self.scenario.fault == "valve_clog" and fault_p is not None and self.qc_valve == self.scenario.valve:
                fill -= 24.0 * fault_p
                sign = fill < 495.0
            self.qc(self.qc_valve, min(504.5, max(fill, 440.0)), sign)
        if self.rng.random() < 0.04:
            self.note(self.rng.choice(self.spec["noise_notes"]))

    def steady(self, n: int) -> None:
        for _ in range(n):
            self.state = "RUN"
            self.reading(self.normal_values())
            self.mes_extras()
            self.advance()

    def stopped(self, n: int) -> None:
        for _ in range(n):
            self.state = "STOP"
            self.reading(self.stopped_values())
            self.advance()

    def startup(self) -> None:
        start = self.event("I-010", sec=-15)
        self.state = "RUN"
        runup_ticks = 4  # 2 minutes at 30 s
        w207_at = self.rng.choice([1, 2, None])
        for i in range(runup_ticks):
            v = self.normal_values()
            frac = (i + 1) / runup_ticks
            v["vib"] = self.rng.uniform(3.0, 4.3) if i < 3 else self.rng.uniform(2.4, 3.2)
            v["spd"] = 12000 * frac * self.rng.uniform(0.85, 0.95) if i < 3 else v["spd"]
            v["cur"] = min(13.9, v["cur"] + 1.2)
            self.reading(v, anchor=start)
            if i == w207_at:
                self.code("W-207", f"{v['vib']:.1f}", anchor=start, sec=12)
            self.advance()

    def cip(self) -> None:
        self.event("I-011", sec=-9)
        self.stopped(self.rng.randint(1, 2))
        if self.rng.random() < 0.5:
            self.note(self.rng.choice(self.spec["context_notes"]["cip"]))
        cip_start = self.event("I-030", sec=-12)
        self.state = "CIP"
        n = self.rng.randint(8, 14)
        warn_ticks = set(self.rng.sample(range(n), self.rng.randint(1, 3)))
        for i in range(n):
            v = self.stopped_values()
            v["cur"] = self.rng.uniform(3.5, 6.0)
            self.reading(v, anchor=cip_start)
            if i in warn_ticks:
                valve = self.rng.randint(1, 6)
                detail = f"V{valve} rej=0.0" if self.scenario.firmware == "fw3" else f"V{valve}|0.0"
                self.code("W-112", detail, anchor=cip_start, sec=8)
            self.advance()
        self.event("I-031", sec=-18)
        self.state = "STOP"
        self.stopped(1)
        self.startup()

    def changeover(self) -> None:
        self.event("I-011", sec=-9)
        self.stopped(1)
        self.event("I-020", sec=-15)
        self.note(self.rng.choice(self.spec["context_notes"]["changeover"]))
        self.stopped(self.rng.randint(4, 9))
        self.startup()

    # ---------- faults ----------
    def run_fault(self) -> None:
        f = self.scenario.fault
        rng = self.rng
        dur = rng.randint(10, 16) if f == "conveyor_jam" else rng.randint(40, 80)
        spec_f = self.spec["faults"][f]
        warn_code, alarm_code = spec_f["codes"]
        k = 0
        while True:
            p = k / dur
            self.state = "RUN"
            v = self.normal_values()
            sign = False
            alarm_detail = None
            warn_detail = None
            if f == "bearing_wear":
                v["vib"] += 4.2 * p ** 1.5 + rng.gauss(0, 0.1)
                v["brg"] += 34.0 * max(0.0, (p - 0.35) / 0.65) ** 1.4 + rng.gauss(0, 0.5)
                sign = v["vib"] > 2.8 or v["brg"] > 70
                if v["vib"] > 3.5:
                    warn_detail = f"{v['vib']:.1f}"
                if v["brg"] > 90:
                    alarm_detail = f"{v['brg']:.1f}"
            elif f == "motor_overload":
                v["cur"] += 7.0 * p + rng.gauss(0, 0.15)
                v["tmp"] += 44.0 * p ** 1.3 + rng.gauss(0, 0.5)
                v["brg"] += 3.0 * p
                sign = v["cur"] > 14 or v["tmp"] > 75
                if v["cur"] > 15.5:
                    warn_detail = f"{v['cur']:.1f}"
                if v["tmp"] > 105:
                    alarm_detail = f"{v['tmp']:.1f}"
            elif f == "valve_clog":
                v["rej"] += 5.0 * p ** 1.3 + rng.gauss(0, 0.05)
                sign = v["rej"] > 1.0
                if v["rej"] > 2.0:
                    n = self.scenario.valve
                    warn_detail = f"V{n} rej={v['rej']:.1f}" if self.scenario.firmware == "fw3" else f"V{n}|{v['rej']:.1f}"
                if v["rej"] > 4.5:
                    alarm_detail = f"{v['rej']:.1f}"
            elif f == "conveyor_jam":
                v["spd"] *= 1.0 - 0.55 * p
                v["cur"] += 3.5 * p + (rng.uniform(0.5, 2.0) if rng.random() < 0.3 else 0.0)
                sign = v["spd"] < 11500 or v["cur"] > 14
                if v["spd"] < 10800:
                    warn_detail = f"spd={int(round(v['spd'], -1))}" if self.scenario.firmware == "fw3" else str(int(round(v["spd"], -1)))
                if p >= 1.0:
                    alarm_detail = ""
                    v["spd"] = 0.0
            elif f == "sensor_fault":
                s = self.scenario.sensor
                if p >= 1.0:
                    v[s] = "---"
                    sign = True
                    alarm_detail = s
                elif rng.random() < 0.15 + 0.6 * p:
                    v[s] = rng.choice(IMPLAUSIBLE[s])
                    sign = True
                    bad = v[s] if isinstance(v[s], str) else f"{v[s]:.1f}"
                    warn_detail = f"{s} {bad}" if self.scenario.firmware == "fw3" else f"{s}|{bad}"

            if alarm_detail is not None:
                self.state = "STOP" if f != "sensor_fault" else "RUN"
            self.reading(v, sign=sign)

            if warn_detail is not None and alarm_detail is None:
                last = self.last_code_tick.get(warn_code)
                if last is None or self.tick_no - last >= 6:
                    self.code(warn_code, warn_detail, sign=True, sec=12)

            if sign and self.fault_notes_left and p > 0.25 and rng.random() < 0.08:
                self.fault_notes_left -= 1
                text = rng.choice(spec_f["notes"]).format(
                    n=self.scenario.valve, sname=SENSOR_NAMES.get(self.scenario.sensor, ""))
                self.note(text, sign=True, sec=20)

            if alarm_detail is not None:
                self.code(alarm_code, alarm_detail, sign=True, sec=14)
                self.advance()
                self._after_alarm(v)
                return

            self.mes_extras(fault_p=p)
            self.advance()
            k += 1

    def _after_alarm(self, last: dict) -> None:
        if self.scenario.fault == "sensor_fault":
            s = self.scenario.sensor
            for _ in range(self.rng.randint(1, 3)):
                v = self.normal_values()
                v[s] = "---"
                self.reading(v, sign=True)
                self.advance()
            return
        warm = {k: (x if not isinstance(x, str) else 60.0) for k, x in last.items()}
        for _ in range(self.rng.randint(1, 3)):
            self.state = "STOP"
            self.reading(self.stopped_values(warm))
            self.advance()

    # ---------- whole run ----------
    def run(self) -> list[Line]:
        rng = self.rng
        ctx = self.scenario.context
        if ctx == "startup":
            self.state = "STOP"
            self.stopped(rng.randint(3, 8))
            self.startup()
            self.steady(rng.randint(8, 25))
        else:
            self.steady(rng.randint(30, 45))
            if ctx == "cip":
                self.cip()
                self.steady(rng.randint(6, 20))
            elif ctx == "changeover":
                self.changeover()
                self.steady(rng.randint(6, 20))
        if self.scenario.fault == "none":
            self.steady(rng.randint(10, 30))
        else:
            self.run_fault()
        return self.lines


def simulate(scenario: Scenario, spec: dict | None = None) -> list[Line]:
    return Simulator(scenario, spec or load_spec()).run()
