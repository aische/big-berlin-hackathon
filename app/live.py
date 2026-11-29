"""A controllable, never-ending FL-200: the simulator driven one tick at a time.

The simulator writes whole segments (a fault running to its trip, a CIP cycle)
into its line list ahead of time; LiveMachine releases them tick by tick. When
nothing is queued it generates one idle tick. A repair drops the unreleased
future and rewinds the simulator clock to the last released tick.
"""

from __future__ import annotations

import random
import threading
from datetime import timedelta

from sim.dataset import WINDOW, label_window, window_text, window_valid
from sim.simulator import FAULTS, Line, Scenario, Simulator, load_spec

REPAIR_NOTES = {
    "bearing_wear": "Instandhaltung: Antriebslager getauscht, geschmiert",
    "motor_overload": "Instandhaltung: Hauptmotor geprueft, Luefter gereinigt",
    "valve_clog": "Instandhaltung: Fuellventil V{n} zerlegt und gereinigt",
    "conveyor_jam": "Einlaufband freigeraeumt, Fuehrungen geprueft",
    "sensor_fault": "Sensor {s} getauscht, Werte wieder plausibel",
}


class LiveMachine:
    def __init__(self, seed: int | None = None, firmware: str = "fw3"):
        self.spec = load_spec()
        seed = seed if seed is not None else random.randrange(1_000_000)
        sc = Scenario(fault="none", context="steady", firmware=firmware, shift=random.Random(seed).choice("ABC"), seed=seed)
        self.sim = Simulator(sc, self.spec)
        self.released = 0  # lines handed out so far
        self.mode = "running"  # running | tripped | sensor_lost
        self.busy: str | None = None  # segment being played: a fault name, cip, changeover, repair
        self.last_fault: str | None = None
        self.fault_start = 0  # index of the first line written for the injected fault
        self.repair_notes: list[int] = []  # line indices of the maintenance notes written by repairs
        self.lock = threading.RLock()

    # ---------- state ----------
    @property
    def lines(self) -> list[Line]:
        return self.sim.lines[: self.released]

    def _released_state(self) -> str:
        """Machine state as of the last released reading (the simulator itself may be ahead)."""
        for i in range(self.released - 1, -1, -1):
            v = self.sim.lines[i].values
            if v:
                return v.get("st", "RUN")
        return "RUN"

    def _symptom_seen(self) -> bool:
        """Whether a symptom line of the injected fault has reached the log yet."""
        return any(ln.sign for ln in self.sim.lines[self.fault_start : self.released])

    def _ticks_to_symptom(self) -> int | None:
        """Log intervals until the injected fault's first symptom line is released (None if already out)."""
        lines = self.sim.lines
        now = lines[self.released - 1].tick if self.released else 0
        for ln in lines[self.released :]:
            if ln.sign:
                return max(1, ln.tick - now)
        return None

    def state(self) -> dict:
        with self.lock:
            idle = self.busy is None
            developing = self.busy in FAULTS
            seen = developing and self._symptom_seen()
            return {
                "mode": "fault_developing" if developing else self.mode,
                "busy": self.busy,
                "machine_state": self._released_state(),
                "firmware": self.sim.scenario.firmware,
                "can_inject": idle and self.mode == "running",
                "can_context": idle and self.mode == "running",
                # repair only once there is something to see: a symptom in the log, or a tripped line
                "can_repair": seen or (idle and self.mode != "running"),
                "can_firmware": idle,
                "symptom_seen": seen,
                "ticks_to_symptom": self._ticks_to_symptom() if developing and not seen else None,
            }

    # ---------- stepping ----------
    def _repeat_alarm(self) -> None:
        """Unacknowledged alarms repeat every 8 intervals until the fault is repaired."""
        sim = self.sim
        code = sim.spec["faults"][sim.scenario.fault]["codes"][1]
        last = sim.last_code_tick.get(code)
        if last is None or sim.tick_no - last >= 8:
            detail = sim.scenario.sensor if sim.scenario.fault == "sensor_fault" else "unack"
            sim.code(code, detail, sign=True, sec=14)

    def _idle_tick(self) -> None:
        sim = self.sim
        if self.mode == "tripped":
            sim.state = "STOP"
            sim.reading(sim.stopped_values())
            self._repeat_alarm()
            sim.advance()
        elif self.mode == "sensor_lost":
            sim.state = "RUN"
            v = sim.normal_values()
            v[sim.scenario.sensor] = "---"
            sim.reading(v, sign=True)
            self._repeat_alarm()
            sim.mes_extras()
            sim.advance()
        else:
            sim.steady(1)

    def tick(self) -> list[tuple[int, Line]]:
        """Release the next tick's lines; returns (global index, line) pairs."""
        with self.lock:
            if self.released >= len(self.sim.lines):
                if self.busy is not None:
                    self.busy = None
                self._idle_tick()
            lines = self.sim.lines
            t = lines[self.released].tick
            out = []
            while self.released < len(lines) and lines[self.released].tick == t:
                out.append((self.released, lines[self.released]))
                self.released += 1
            if self.released >= len(lines) and self.busy in ("cip", "changeover", "repair"):
                self.busy = None
            return out

    # ---------- commands ----------
    def inject(self, fault: str, valve: int | None = None, sensor: str | None = None) -> None:
        with self.lock:
            if not self.state()["can_inject"]:
                raise ValueError("machine is busy or not running")
            if fault not in FAULTS:
                raise ValueError(f"unknown fault {fault}")
            sc = self.sim.scenario
            sc.fault = fault
            if valve:
                sc.valve = int(valve)
            if sensor:
                sc.sensor = sensor
            self.sim.fault_notes_left = 2
            self.sim.last_code_tick.clear()
            self.fault_start = len(self.sim.lines)
            self.sim.run_fault()
            self.busy = fault
            self.last_fault = fault
            self.mode = "sensor_lost" if fault == "sensor_fault" else "tripped"

    def operate(self, context: str) -> None:
        with self.lock:
            if not self.state()["can_context"]:
                raise ValueError("machine is busy or not running")
            if context == "cip":
                self.sim.cip()
            elif context == "changeover":
                self.sim.changeover()
            else:
                raise ValueError(f"unknown operation {context}")
            self.busy = context

    def _rewind(self) -> None:
        """Drop lines not released yet and put the clock back to the last released tick."""
        sim = self.sim
        del sim.lines[self.released :]
        last_tick = sim.lines[-1].tick if sim.lines else 0
        sim.tick_no = last_tick + 1
        sim.t = sim.t0 + timedelta(seconds=sim.spec["log_interval_seconds"] * sim.tick_no)
        sim.last_code_tick.clear()
        sim.state = self._released_state()

    def repair(self) -> None:
        with self.lock:
            if not self.state()["can_repair"]:
                raise ValueError("nothing to repair")
            sim, sc = self.sim, self.sim.scenario
            fault = self.last_fault or sc.fault
            self._rewind()
            note = REPAIR_NOTES.get(fault, "Instandhaltung abgeschlossen").format(n=sc.valve, s=sc.sensor)
            sc.fault = "none"  # lines from here on are healthy
            if fault == "sensor_fault":
                self.repair_notes.append(sim.note(note))
            else:
                if sim.state == "RUN":
                    sim.event("I-011", sec=-9)
                sim.stopped(2)
                self.repair_notes.append(sim.note(note))
                sim.stopped(1)
                sim.startup()
            self.mode = "running"
            self.busy = "repair"

    def set_firmware(self, fw: str) -> None:
        with self.lock:
            if fw not in ("fw2", "fw3"):
                raise ValueError("firmware must be fw2 or fw3")
            if not self.state()["can_firmware"]:
                raise ValueError("wait until the current sequence finishes")
            self.sim.scenario.firmware = fw

    # ---------- windows ----------
    def window(self, end: int | None = None) -> tuple[int, list[Line]] | None:
        """The WINDOW lines ending at global index `end` (default: latest)."""
        with self.lock:
            end = self.released - 1 if end is None else end
            if end + 1 < WINDOW:
                return None
            start = end - WINDOW + 1
            return start, list(self.sim.lines[start : end + 1])

    def clock(self, idx: int) -> str:
        """Simulated wall-clock time (HH:MM:SS) of the line at global index idx."""
        sim = self.sim
        t = sim.t0 + timedelta(seconds=sim.spec["log_interval_seconds"] * sim.lines[idx].tick)
        return t.strftime("%H:%M:%S")

    def truth(self, win: list[Line]) -> dict:
        return label_window(win, self.spec)

    def unscored_reason(self, start: int, end: int) -> str | None:
        """Why the window start..end is left out of scoring, or None when it is scored.

        Training and test windows never had these situations, and the log alone is ambiguous in them:
        - a run-up or CIP line whose START / CIP-start line has scrolled out (it would look like a fault)
        - symptoms of a fault that a maintenance note later in the window says was repaired
          (the rule "alarm while the E-code is in the window" would still call it an alarm)
        """
        with self.lock:
            lines = self.sim.lines
            if not window_valid(lines, start, end):
                return "the START or CIP-start line has scrolled out of this window"
            signs = [i for i in range(start, end + 1) if lines[i].sign]
            if signs and any(signs[-1] < r <= end for r in self.repair_notes):
                return "the fault was repaired inside this window"
            return None

    @staticmethod
    def window_text(win: list[Line]) -> str:
        return window_text(win)
