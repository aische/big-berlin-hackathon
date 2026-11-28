"""CLI: python3 -m sim {stream,dataset,prompt}"""

from __future__ import annotations

import argparse
import random
import sys
import time
from pathlib import Path

from . import dataset
from .simulator import CONTEXTS, FAULTS, FIRMWARES, Scenario, load_spec, simulate

ROOT = Path(__file__).resolve().parent.parent


def cmd_stream(a: argparse.Namespace) -> None:
    rng = random.Random(a.seed)
    sc = Scenario.random(rng, fault=a.fault, context=a.context, seed=a.seed)
    if a.firmware:
        sc.firmware = a.firmware
    print(f"# scenario: fault={sc.fault} context={sc.context} firmware={sc.firmware} "
          f"component={sc.component(load_spec())}", file=sys.stderr)
    out = open(a.out, "a", encoding="utf-8") if a.out else sys.stdout
    for ln in simulate(sc):
        out.write((f"{'*' if ln.sign else ' '} " if a.show_truth else "") + ln.text + "\n")
        out.flush()
        if a.delay:
            time.sleep(a.delay)


def cmd_dataset(a: argparse.Namespace) -> None:
    spec = load_spec()
    out = Path(a.out)
    seeds, seed_meta = dataset.seed_rows(spec, seed_base=0)
    dataset.write_jsonl(out / "train.jsonl", seeds)
    dataset.write_jsonl(out / "meta" / "train_meta.jsonl", seed_meta)
    test, test_meta = dataset.build(a.test, seed_base=10_000, spec=spec)
    dataset.write_jsonl(out / "test.jsonl", test)
    dataset.write_jsonl(out / "meta" / "test_meta.jsonl", test_meta)
    print(f"wrote {len(seeds)} seed rows -> {out / 'train.jsonl'}")
    print(f"wrote {len(test)} test rows -> {out / 'test.jsonl'}")
    if a.sim_train:
        rows, meta = dataset.build(a.sim_train, seed_base=100_000, spec=spec)
        dataset.write_jsonl(out / "sim_train.jsonl", rows)
        dataset.write_jsonl(out / "meta" / "sim_train_meta.jsonl", meta)
        print(f"wrote {len(rows)} simulator train rows -> {out / 'sim_train.jsonl'}")
    dataset.write_distil_files(out, spec)
    print(f"wrote job_description.json, config.yaml, system_prompt.txt -> {out}")


def cmd_prompt(a: argparse.Namespace) -> None:
    print(dataset.system_prompt(load_spec()))


def main() -> None:
    p = argparse.ArgumentParser(prog="python3 -m sim")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("stream", help="print one simulated run as a live log stream")
    s.add_argument("--fault", choices=["none"] + FAULTS)
    s.add_argument("--context", choices=CONTEXTS)
    s.add_argument("--firmware", choices=FIRMWARES)
    s.add_argument("--seed", type=int, default=int(time.time()))
    s.add_argument("--delay", type=float, default=0.0, help="seconds between lines (0 = dump at once)")
    s.add_argument("--out", help="append to this file instead of stdout (for tail -f)")
    s.add_argument("--show-truth", action="store_true", help="prefix symptom lines with *")
    s.set_defaults(func=cmd_stream)

    d = sub.add_parser("dataset", help="write seed rows, test set and distil labs files")
    d.add_argument("--out", default=str(ROOT / "data"))
    d.add_argument("--test", type=int, default=150)
    d.add_argument("--sim-train", type=int, default=0, help="also write N simulator-labelled train rows")
    d.set_defaults(func=cmd_dataset)

    pr = sub.add_parser("prompt", help="print the system prompt built from machine_spec.yaml")
    pr.set_defaults(func=cmd_prompt)

    a = p.parse_args()
    a.func(a)


if __name__ == "__main__":
    main()
