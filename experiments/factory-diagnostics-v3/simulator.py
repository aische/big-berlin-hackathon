"""Deterministic, deliberately simplified bottle line; no external dependencies.

Physics produces observable events first. Labels and text are derived independently
from those observations. This is an invented simulation, not a validated digital twin.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import random

LABELS = ("normal", "material_starvation", "transfer_jam", "cap_feed_interruption",
          "inspection_sync_fault", "insufficient_evidence")
STATIONS = ("infeed", "filler", "capper", "inspection", "outfeed")
ALIASES = dict(zip(STATIONS, ("CV1", "DOS", "CLS", "VIS", "BUF")))
VERSION = "factory-observatory-v3-independent-rendering"


@dataclass(frozen=True)
class Scenario:
    family_id: str
    split: str
    seed: int
    step_s: float
    threshold_s: float
    capacity: int
    supply_period: int
    supply_phase: int
    fault: str
    start_tick: int
    end_tick: int
    cutoff_tick: int
    planned_hold: bool = False
    bottle_start: int = 100
    rendering_bit: int = 0


def rendering_assignment(split, label, count):
    """Stratified nuisance randomization; independent from physical RNG/seed.

    Each label has the same two phrase frequencies. Shuffling is driven by a
    dedicated SHA256 namespace, not integer parity or a causal-state parameter.
    """
    bits = [i % 2 for i in range(count)]
    seed = int.from_bytes(hashlib.sha256(f"rendering-v3:{split}:{label}".encode()).digest(), "big")
    random.Random(seed).shuffle(bits)
    return bits


def make_scenario(split, label, index):
    """Disjoint parameter lattices, not random-seed-only partitions.

    Each family has its own cadence/threshold pair. The same simulator mechanisms
    are shared across all partitions; these are not unseen fault mechanisms.
    """
    split_i = {"train": 0, "dev": 1, "test": 2}[split]
    label_i = LABELS.index(label)
    family_n = index * 6 + label_i
    seed = 1729 + split_i * 100000 + family_n
    rng = random.Random(seed)
    lattice = list(range(900))
    random.Random(98623).shuffle(lattice)
    offset = {"train": 0, "dev": 600, "test": 660}[split]
    bundle = lattice[offset + family_n]
    step = round(0.8 + (bundle % 30) * 0.025, 4)
    threshold = round(step * (2.1 + (bundle // 30) * 0.02), 4)
    cutoff = 16 + rng.randrange(8)
    start = cutoff - 4
    fault = label
    end = 1000
    hold = False
    if label == "insufficient_evidence":
        fault = LABELS[1 + index % 4]
        start = cutoff
    elif label == "normal":
        mode = index % 6
        if mode < 4:
            fault = LABELS[1 + mode]
            end = cutoff - 3
            start = end - 3
        elif mode == 4:
            fault = "none"
            hold = True
        else:
            fault = "none"
    return Scenario(f"{split}-{family_n:04d}", split, seed, step, threshold,
                    2 + index % 3, 5 + index % 4, rng.randrange(4), fault,
                    start, end, cutoff, hold, rng.randrange(100, 9000),
                    rendering_assignment(split, label, {"train": 100, "dev": 10, "test": 40}[split])[index])


def simulate(scenario):
    """Advance real bottle queues, then expose controller observations each tick.

    A bottle advances at most one station per tick. Completed capping is required
    before inspection; inspected bottles exit only when the downstream accepts.
    All values are numbers/booleans, including bottle identities. No fault code is
    present in an observable event.
    """
    s = scenario
    queues = {station: [] for station in STATIONS}
    next_bottle = s.bottle_start
    counters = dict(arrivals=0, filled=0, capped=0, inspected=0, exited=0)
    no_supply = blocked = cap_misses = mismatches = 0
    events = []
    # A little future playback is stored, but is strictly excluded from model input.
    for tick in range(s.cutoff_tick + 5):
        t = round(tick * s.step_s, 4)
        active = s.start_tick <= tick < s.end_tick
        hold = s.planned_hold and tick >= s.start_tick
        supply_missing = active and s.fault == "material_starvation"
        transfer_blocked = active and s.fault == "transfer_jam"
        feed_missing = active and s.fault == "cap_feed_interruption"
        sync_mismatch = active and s.fault == "inspection_sync_fault"
        # Warm-up has scheduled supply gaps; the diagnostic interval is a steady
        # production order. This avoids an unobserved planned supply gap at cutoff.
        arrival = not supply_missing and (tick >= s.start_tick - 5 or tick % s.supply_period != s.supply_phase)
        accepted = bool(not hold)
        exit_id = queues["outfeed"].pop(0) if queues["outfeed"] and accepted else 0
        if exit_id:
            counters["exited"] += 1
        inspect_id = queues["inspection"].pop(0) if queues["inspection"] and accepted else 0
        frame_id = inspect_id + 1 if inspect_id and sync_mismatch else inspect_id
        if inspect_id:
            queues["outfeed"].append(inspect_id)
            counters["inspected"] += 1
            mismatches = mismatches + 1 if frame_id != inspect_id else 0
        cap_request = bool(queues["capper"] and accepted)
        cap_present = not feed_missing
        cap_id = queues["capper"].pop(0) if cap_request and cap_present else 0
        if cap_id:
            queues["inspection"].append(cap_id)
            counters["capped"] += 1
            cap_misses = 0
        elif cap_request:
            cap_misses += 1
        capper_available = len(queues["capper"]) < s.capacity and accepted
        transfer_request = bool(queues["filler"] and capper_available)
        transfer_id = queues["filler"].pop(0) if transfer_request and not transfer_blocked else 0
        if transfer_id:
            queues["capper"].append(transfer_id)
            counters["filled"] += 1
        blocked = blocked + 1 if transfer_request and not transfer_id else 0
        filler_available = len(queues["filler"]) < 1 and accepted
        infeed_id = queues["infeed"].pop(0) if queues["infeed"] and filler_available else 0
        if infeed_id:
            queues["filler"].append(infeed_id)
        inlet_ready = len(queues["infeed"]) < s.capacity and accepted
        arrival_id = next_bottle if arrival and inlet_ready else 0
        if arrival_id:
            queues["infeed"].append(arrival_id)
            next_bottle += 1
            counters["arrivals"] += 1
        no_supply = no_supply + 1 if inlet_ready and not arrival else 0
        def elapsed(n):
            return round(max(0, n - 1) * s.step_s, 4)
        values = {
            "infeed": dict(queue=len(queues["infeed"]), moving=bool(infeed_id), enabled=True,
                           inlet_ready=inlet_ready, arrival=bool(arrival_id), arrival_id=arrival_id,
                           no_supply_s=elapsed(no_supply), arrivals=counters["arrivals"]),
            "filler": dict(queue=len(queues["filler"]), moving=bool(transfer_id), enabled=True,
                           transfer_requested=transfer_request, downstream_available=capper_available,
                           occupied=bool(queues["filler"]), blocked_s=elapsed(blocked),
                           completed=counters["filled"], bottle_id=transfer_id),
            "capper": dict(queue=len(queues["capper"]), moving=bool(cap_id), enabled=True,
                           feed_requested=cap_request, cap_present=cap_present,
                           missed_attempts=cap_misses, missed_s=elapsed(cap_misses),
                           completed=counters["capped"], bottle_id=cap_id),
            "inspection": dict(queue=len(queues["inspection"]), moving=bool(inspect_id),
                               trigger_id=inspect_id, frame_id=frame_id,
                               mismatch_streak=mismatches, completed=counters["inspected"]),
            "outfeed": dict(queue=len(queues["outfeed"]), moving=bool(exit_id),
                            downstream_available=accepted, planned_hold=hold,
                            exited=counters["exited"], bottle_id=exit_id),
        }
        for station in STATIONS:
            events.append(dict(id=f"e{len(events)+1}", t=t, station=station,
                               kind="telemetry", values=values[station]))
        # Conservation is checked at every physical transition, not just at export.
        assert counters["arrivals"] == counters["exited"] + sum(map(len, queues.values()))
        assert counters["exited"] <= counters["inspected"] <= counters["capped"] <= counters["filled"] <= counters["arrivals"]
    return events


def visible_events(events, cutoff):
    return [e for e in events if e["t"] <= cutoff][-20:]


def oracle(events, profile, notes=()):
    """Derive persistence from raw observations inside this window only.

    Never use simulator diagnostic counters or hidden injection history. The
    authorization of an intentional stop is available only in a grounded note.
    """
    latest = {e["station"]: e for e in events}
    if set(latest) != set(STATIONS):
        return "insufficient_evidence", []
    v = {k: e["values"] for k, e in latest.items()}
    i, f, c, ins, out = (v[k] for k in STATIONS)
    threshold = profile["persistence_s"]
    authorized_notes = [n for n in notes if n["t"] <= latest["outfeed"]["t"] and
                        ("Scheduled downstream pause is authorized" in n["text"] or
                         "I approved the discharge stop" in n["text"])]
    if not out["downstream_available"]:
        if authorized_notes:
            return "normal", [latest["outfeed"]["id"], latest["filler"]["id"], authorized_notes[-1]["id"]]
        return "insufficient_evidence", [latest["outfeed"]["id"]]
    def suffix(station, predicate):
        rows = [e for e in events if e["station"] == station]
        result = []
        for event in reversed(rows):
            if not predicate(event["values"]):
                break
            result.insert(0, event)
        return result
    predicates = {
        "infeed": lambda x: x["enabled"] and x["inlet_ready"] and not x["arrival"] and x["queue"] == 0,
        "filler": lambda x: x["enabled"] and x["transfer_requested"] and x["downstream_available"] and x["occupied"] and not x["moving"],
        "capper": lambda x: x["feed_requested"] and not x["cap_present"] and x["queue"] > 0,
        "inspection": lambda x: bool(x["trigger_id"]) and x["trigger_id"] != x["frame_id"] and x["moving"],
    }
    runs = {station: suffix(station, predicate) for station, predicate in predicates.items()}
    def persistent(station):
        run = runs[station]
        return len(run) >= 2 and run[-1]["t"] - run[0]["t"] + 1e-8 >= threshold
    candidates = [
        ("material_starvation", bool(runs["infeed"]), persistent("infeed"), "infeed"),
        ("transfer_jam", bool(runs["filler"]), persistent("filler"), "filler"),
        ("cap_feed_interruption", bool(runs["capper"]), len(runs["capper"]) >= 3 and persistent("capper"), "capper"),
        ("inspection_sync_fault", bool(runs["inspection"]), len(runs["inspection"]) >= 3, "inspection"),
    ]
    established = [(label, station) for label, present, persistent, station in candidates if present and persistent]
    if len(established) == 1:
        label, station = established[0]
        return label, [e["id"] for e in runs[station]]
    if established or any(present for _, present, _, _ in candidates):
        return "insufficient_evidence", [e["id"] for e in latest.values()]
    if any(e["station"] in ("capper", "inspection", "outfeed") and e["values"]["moving"] for e in events):
        return "normal", [latest["capper"]["id"], latest["inspection"]["id"], latest["outfeed"]["id"]]
    return "insufficient_evidence", [e["id"] for e in latest.values()]


def render_message(event, variant, phrasing=0):
    v, station = event["values"], event["station"]
    if variant == "source":
        if station == "infeed":
            return f"Inlet {'ready to receive' if v['inlet_ready'] else 'not accepting'}; {'bottle arrived' if v['arrival'] else 'no arrival observed'}; {v['queue']} waiting."
        if station == "filler":
            return f"Transfer {'command issued' if v['transfer_requested'] else 'not commanded'}; next station {'accepting' if v['downstream_available'] else 'unavailable'}; eye {'occupied' if v['occupied'] else 'clear'}; {'crossing acknowledged' if v['moving'] else 'no crossing'}."
        if station == "capper":
            return f"{v['queue']} bottles waiting; feed {'commanded' if v['feed_requested'] else 'idle'}; cap {'detected' if v['cap_present'] else 'not detected'}; {'cycle finished' if v['moving'] else 'no cycle completion'}."
        if station == "inspection":
            return f"Trigger for bottle {v['trigger_id']}; frame tagged {v['frame_id']}; transport {'advancing' if v['moving'] else 'stationary'}."
        return f"Downstream {'accepting' if v['downstream_available'] else 'withholds acceptance'}; {'bottle exited' if v['moving'] else 'no exit pulse'}."
    if station == "infeed":
        return f"{'Receive permit' if phrasing % 2 else 'Entry permission'} {'on' if v['inlet_ready'] else 'off'}. {'New glass seen' if v['arrival'] else 'Nothing came through'}; rack has {v['queue']}."
    if station == "filler":
        return f"Handoff {'asked' if v['transfer_requested'] else 'inhibited'} / receiver {'offers space' if v['downstream_available'] else 'denies space'} / beam {'covered' if v['occupied'] else 'open'} / passage {'confirmed' if v['moving'] else 'unconfirmed'}."
    if station == "capper":
        return f"Rack {v['queue']}; pickup {'asked' if v['feed_requested'] else 'idle'}. Crown eye {'lit' if v['cap_present'] else 'dark'}; {'head returned finished' if v['moving'] else 'finish contact silent'}."
    if station == "inspection":
        return f"{'Acquire' if phrasing % 2 else 'Strobe'} #{v['trigger_id']} -> camera says #{v['frame_id']}; belt {'in transit' if v['moving'] else 'still'}."
    return f"Sink {'grants permission' if v['downstream_available'] else 'denies permission'}; {'glass passed the exit eye' if v['moving'] else 'exit eye quiet'}."


def make_episode(scenario, variant):
    raw = simulate(scenario)
    cutoff = round(scenario.cutoff_tick * scenario.step_s, 4)
    profile = dict(installation=variant, aliases={s: s for s in STATIONS} if variant == "source" else ALIASES,
                   topology=list(STATIONS), mode="automatic", enabled=True,
                   persistence_s=scenario.threshold_s, minimum_cap_attempts=3,
                   minimum_mismatch_streak=3, sample_period_s=scenario.step_s,
                   zero_id_means_no_trigger=True, buffer_capacity=scenario.capacity)
    events = [dict(e, message=render_message(e, variant, scenario.rendering_bit)) for e in raw]
    visible = visible_events(events, cutoff)
    # Grounded shift notes have no independently authored diagnosis or future fact.
    out = next(e for e in reversed(visible) if e["station"] == "outfeed")
    if out['values']['planned_hold']:
        note_text = ("Scheduled downstream pause is authorized while we change the discharge pallet. Keep automatic mode enabled during the swap."
                     if variant == "source" else "I approved the discharge stop for the pallet swap. Leave AUTO selected while the crew changes the pallet.")
    else:
        note_text = ("No downstream pause is authorized in this observation period. Automatic mode is selected and the discharge pallet is in service."
                     if variant == "source" else "No one requested a discharge stop in this window. AUTO stays selected; the pallet is in service.")
    notes = [dict(id="n1", t=cutoff, station="outfeed", author="shift technician", text=note_text)]
    # Deliberate-stop authorization is carried by the note, not a log field.
    # Remove all derived diagnostic counters from public events as well as text.
    omitted = {"planned_hold", "no_supply_s", "blocked_s", "missed_attempts", "missed_s", "mismatch_streak"}
    for event in events:
        event["values"] = {k: v for k, v in event["values"].items() if k not in omitted}
    visible = visible_events(events, cutoff)
    condition, evidence = oracle(visible, profile, notes)
    alias_text = ", ".join(f"{alias}={station}" for station, alias in profile["aliases"].items())
    prompt = ("Diagnose the CURRENT observed condition. Return exactly one label: " + ", ".join(LABELS) + ".\n"
              "Simulated bottle line: infeed > filler > capper > inspection > outfeed; automatic, enabled.\n"
              f"Site roles: {alias_text}. Samples every {scenario.step_s:g}s. Persistence limit {scenario.threshold_s:g}s. "
              "Cap feed requires >=3 missed attempts AND persistence; inspection requires >=3 consecutive unequal IDs while moving. "
              "ID 0 means no trigger. Planned downstream holds are permitted. Successful resumed cycles clear prior faults; "
              "brief or ambiguous symptoms require insufficient_evidence.\n"
              f"Observation cutoff {cutoff:g}s. Recent events:\n")
    prompt += "\n".join(f"{e['id']} {e['t']:g}s {profile['aliases'][e['station']]}: {e['message']}" for e in visible)
    prompt += f"\nn1 {cutoff:g}s shift: {note_text}"
    return dict(id=scenario.family_id + "-" + variant, family_id=scenario.family_id,
                split=scenario.split, variant=variant, duration_s=events[-1]["t"], cutoff_s=cutoff,
                condition=condition, events=events, notes=notes, profile=profile,
                input=prompt, evidence_ids=evidence, acceptable_evidence_sets=[evidence])


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
