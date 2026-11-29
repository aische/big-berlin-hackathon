"""Frozen local comparison. Development smoke tests never become final claims.

Usage: python3 evaluate.py --split dev --models base --limit 4
       python3 evaluate.py --split test --models base,tuned
Final evaluation uses every view in the frozen selection plan (480 without a plan). Interrupted
runs resume only under identical data, prompt, policy and model-file fingerprints.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import random
import re
import time

import server
from simulator import LABELS

ROOT = Path(__file__).resolve().parent
FAULTS = LABELS[1:5]
CELLS = ("base_source", "base_retrofit", "tuned_source", "tuned_retrofit")


class IntegrityError(RuntimeError):
    pass


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def file_hash(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def read_jsonl(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


def append_jsonl(path, row):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as stream:
        stream.write(json.dumps(row, separators=(",", ":")) + "\n")
        stream.flush()
        import os
        os.fsync(stream.fileno())


def score(truth, predictions):
    """Invalid strings remain in the denominator and count as false negatives."""
    if len(truth) != len(predictions):
        raise ValueError("Truth and prediction lengths differ")
    n = len(truth)
    per_class = {}
    for label in LABELS:
        tp = sum(t == label and p == label for t, p in zip(truth, predictions))
        support = truth.count(label)
        predicted = predictions.count(label)
        precision, recall = (tp / predicted if predicted else 0), (tp / support if support else 0)
        per_class[label] = dict(precision=precision, recall=recall,
                                f1=2*precision*recall/(precision+recall) if precision+recall else 0,
                                support=support, predicted=predicted, true_positive=tp)
    normal_n = truth.count("normal")
    fault_n = sum(t in FAULTS for t in truth)
    return dict(n=n, accuracy=sum(t == p for t, p in zip(truth, predictions))/n if n else 0,
                macro_f1=sum(v["f1"] for v in per_class.values())/len(LABELS),
                valid_rate=sum(p in LABELS for p in predictions)/n if n else 0,
                per_class=per_class,
                fault_recall={k: per_class[k]["recall"] for k in FAULTS},
                fault_macro_recall=sum(per_class[k]["recall"] for k in FAULTS)/len(FAULTS),
                fault_exact_recall=sum(t in FAULTS and t == p for t, p in zip(truth, predictions))/fault_n if fault_n else 0,
                normal_false_alarm_rate=sum(t == "normal" and p in FAULTS for t, p in zip(truth, predictions))/normal_n if normal_n else 0,
                normal_error_rate=sum(t == "normal" and p != "normal" for t, p in zip(truth, predictions))/normal_n if normal_n else 0,
                abstention_rate=predictions.count("insufficient_evidence")/n if n else 0,
                normal_abstention_rate=sum(t == "normal" and p == "insufficient_evidence" for t, p in zip(truth, predictions))/normal_n if normal_n else 0)


def metric_cells(episodes, predictions):
    by_id = {e["id"]: e for e in episodes}
    cells = defaultdict(list)
    seen = set()
    for row in predictions:
        key = row["model"], row["episode_id"]
        if key in seen or row["episode_id"] not in by_id:
            raise IntegrityError("Duplicate or unknown episode prediction")
        seen.add(key)
        e = by_id[row["episode_id"]]
        cells[row["model"] + "_" + e["variant"]].append((e["condition"], row["prediction"]))
    return {cell: score([t for t, _ in rows], [p for _, p in rows]) for cell, rows in cells.items()}


def paired_bootstrap(episodes, predictions, repetitions=1000, seed=29112026):
    target = {e["id"]: e for e in episodes if e["variant"] == "retrofit"}
    by_model = {m: {r["episode_id"]: r["prediction"] for r in predictions if r["model"] == m} for m in ("base", "tuned")}
    ids = sorted(set(target) & set(by_model["base"]) & set(by_model["tuned"]))
    families = [target[i]["family_id"] for i in ids]
    if len(families) != len(set(families)):
        raise IntegrityError("Bootstrap expects one retrofit cutoff per family")
    if not ids:
        return dict(n_families=0, repetitions=repetitions, estimate=None, ci95=None)
    triplets = [(target[i]["condition"], by_model["base"][i], by_model["tuned"][i]) for i in ids]
    def gain(rows):
        truth, base, tuned = map(list, zip(*rows))
        return score(truth, tuned)["macro_f1"] - score(truth, base)["macro_f1"]
    rng = random.Random(seed)
    gains = sorted(gain([triplets[rng.randrange(len(ids))] for _ in ids]) for _ in range(repetitions))
    def percentile(q):
        position = (len(gains)-1)*q
        lo = int(position)
        return gains[lo] + (gains[min(lo+1, len(gains)-1)] - gains[lo]) * (position-lo)
    return dict(n_families=len(ids), repetitions=repetitions, seed=seed, estimate=gain(triplets),
                ci95=[percentile(.025), percentile(.975)], unit="paired physical scenario family")


def verdict(metrics, bootstrap, policy, complete):
    if not complete or not all(k in metrics for k in CELLS):
        return "PENDING", [], dict(verdict="PENDING", demonstrated=False)
    b_s, b_t, t_s, t_t = [metrics[k] for k in CELLS]
    gates = []
    def gate(name, value, threshold, direction="min"):
        gates.append(dict(name=name, value=value, threshold=threshold,
                          passed=value >= threshold if direction == "min" else value <= threshold))
    gate("tuned_target_macro_f1", t_t["macro_f1"], policy["minimum_tuned_target_macro_f1"])
    gate("target_macro_f1_gain", t_t["macro_f1"] - b_t["macro_f1"], policy["minimum_target_gain"])
    gate("source_regression", b_s["macro_f1"] - t_s["macro_f1"], policy["maximum_source_regression"], "max")
    gate("minimum_output_validity_all_cells", min(m["valid_rate"] for m in metrics.values()), policy["minimum_valid_rate"])
    for label in FAULTS:
        gate("target_recall_" + label, t_t["per_class"][label]["recall"], policy["minimum_fault_recall"])
    gate("target_normal_false_alarm_rate", t_t["normal_false_alarm_rate"], policy["maximum_normal_false_alarm_rate"], "max")
    lower = bootstrap["ci95"][0] if bootstrap.get("ci95") else None
    gates.append(dict(name="positive_paired_bootstrap_lower_bound", value=lower, threshold=0,
                      passed=lower is not None and lower > 0))
    failed = [g["name"] for g in gates if not g["passed"]]
    answer = "GO" if not failed else ("INCONCLUSIVE" if failed == ["positive_paired_bootstrap_lower_bound"] else "NO_GO")
    source_capable = b_s["macro_f1"] >= policy["minimum_source_macro_f1_for_shift_claim"]
    drop = b_s["macro_f1"] - b_t["macro_f1"]
    demonstrated = source_capable and drop >= policy["minimum_drop_for_shift_claim"]
    shift = dict(verdict="SUPPORTED" if demonstrated and answer == "GO" else "NOT_DEMONSTRATED",
                 demonstrated=demonstrated, base_source_competent=source_capable, base_source_to_target_drop=drop,
                 minimum_source_macro_f1=policy["minimum_source_macro_f1_for_shift_claim"],
                 minimum_drop=policy["minimum_drop_for_shift_claim"], recovery_passes=answer == "GO")
    return answer, gates, shift


def tokens(text):
    # Exclude the constant instruction/label menu. Numeric identities and absolute
    # timestamps are not useful lexical features; parameters are fixed on train.
    return re.findall(r"[a-z_]+", text.split("Recent events:\n", 1)[-1].lower())


class NaiveBayes:
    """Training-only unigram multinomial NB, alpha=1; no dev/test tuning."""
    def __init__(self, rows):
        self.docs, self.counts, self.vocabulary = Counter(), defaultdict(Counter), set()
        for text, label in rows:
            words = tokens(text)
            self.docs[label] += 1
            self.counts[label].update(words)
            self.vocabulary.update(words)
        self.totals = {label: sum(self.counts[label].values()) for label in LABELS}

    def predict(self, text):
        bag = Counter(word for word in tokens(text) if word in self.vocabulary)
        n = sum(self.docs.values())
        def likelihood(label):
            return math.log((self.docs[label]+1)/(n+len(LABELS))) + sum(
                count*math.log((self.counts[label][word]+1)/(self.totals[label]+len(self.vocabulary)))
                for word, count in bag.items())
        return max(LABELS, key=likelihood)


def keyword_prediction(text):
    """Deliberately context-blind lexical baseline; no timestamp arithmetic."""
    body = text.split("Recent events:\n", 1)[-1].lower()
    if "pause is authorized" in body or "i approved the discharge stop" in body:
        return "normal"
    if "cap not detected" in body or "crown eye dark" in body:
        return "cap_feed_interruption"
    if "crossing acknowledged" not in body and "passage confirmed" not in body and ("command issued" in body or "handoff asked" in body):
        return "transfer_jam"
    if ("no arrival observed" in body or "nothing came through" in body) and "bottle arrived" not in body and "new glass seen" not in body:
        return "material_starvation"
    pairs = re.findall(r"trigger for bottle (\d+); frame tagged (\d+)", body) + re.findall(r"(?:acquire|strobe) #(\d+) -> camera says #(\d+)", body)
    if any(a != b for a, b in pairs):
        return "inspection_sync_fault"
    return "normal"


def baseline_results(episodes):
    train = read_jsonl(ROOT / "dataset/train.jsonl")
    nb = NaiveBayes([(r["messages"][0]["content"], r["messages"][1]["content"]) for r in train])
    result = {}
    for name, classifier in (("train_only_unigram_nb", nb.predict), ("context_blind_keywords", keyword_prediction)):
        result[name] = {variant: score([e["condition"] for e in episodes if e["variant"] == variant],
                                      [classifier(e["input"]) for e in episodes if e["variant"] == variant])
                        for variant in ("source", "retrofit")}
    return result


def binding_for(split, model, base_path, adapter_path):
    dataset = ROOT / "data" / f"{split}.jsonl"
    manifest = server.read(ROOT / "data/manifest.json")
    data_hash = file_hash(dataset)
    if data_hash != manifest["hashes"][f"data/{split}.jsonl"]:
        raise IntegrityError("Frozen dataset hash changed")
    if file_hash(ROOT / "dataset/train.jsonl") != manifest["hashes"]["dataset/train.jsonl"]:
        raise IntegrityError("Frozen baseline-training file changed")
    model_files = dict(base_sha256=file_hash(base_path))
    if model == "tuned":
        model_files["adapter_sha256"] = file_hash(adapter_path)
    runtime_build = server.runtime_request('/props', timeout=5).get('build_info')
    if not runtime_build:
        raise IntegrityError('Runtime does not report its build identity')
    return dict(version=3, split=split, model=model, dataset_sha256=data_hash,
                training_dataset_sha256=manifest["hashes"]["dataset/train.jsonl"],
                system_prompt_sha256=digest(server.system_prompt()), model_files=model_files,
                policy_sha256=file_hash(ROOT / "policy.json"),
                inference_implementation_sha256=file_hash(ROOT / "server.py"),
                evaluator_implementation_sha256=file_hash(Path(__file__)),
                runtime_build=runtime_build,
                selection_sha256=digest(server.read(ROOT / 'selection.json')) if split == 'test' else None,
                decoding=dict(temperature=0, seed=29112026, max_tokens=64, grammar=None, enable_thinking=False),
                model_fingerprint=digest(model_files))


def verify_selection(base_path, adapter_path):
    """Final inference is permitted only after development-only selection is frozen."""
    selected = server.read(ROOT / 'selection.json', {})
    if selected.get('frozen') is not True or selected.get('selection_scope') != 'development_only':
        raise IntegrityError('Freeze development-only model selection before final inference')
    expected = {
        'dataset_manifest_sha256': file_hash(ROOT / 'data/manifest.json'),
        'system_prompt_sha256': digest(server.system_prompt()),
        'policy_sha256': file_hash(ROOT / 'policy.json'),
        'base_sha256': file_hash(base_path),
        'adapter_sha256': file_hash(adapter_path),
    }
    if any(selected.get(key) != value for key, value in expected.items()):
        raise IntegrityError('Selected model, dataset, prompt or policy fingerprint does not match final evaluation')
    return selected


def verify_runtime(model, base_path, adapter_path):
    """Check actual loaded paths against the files hashed for this comparison."""
    props = server.runtime_request("/props", timeout=5)
    def matching_path(reported, expected):
        if not reported:
            return False
        path = Path(reported)
        candidates = [path] if path.is_absolute() else [ROOT.parents[1] / path, Path.cwd() / path]
        return any(candidate.resolve() == expected.resolve() for candidate in candidates)
    if not matching_path(props.get("model_path"), base_path) or props.get("model_alias") != "factory-qwen":
        raise IntegrityError("Runtime base model does not match the fingerprinted local file")
    adapters = server.runtime_request("/lora-adapters", timeout=5)
    if model == "base" and adapters:
        raise IntegrityError("Base-only run requires a runtime with no adapters loaded; each request also explicitly supplies lora=[]")
    if model == "tuned" and not any(a.get("id") == 0 and matching_path(a.get("path"), adapter_path) for a in adapters):
        raise IntegrityError("Runtime adapter id0 does not match the fingerprinted adapter file")
    return dict(model_path=props["model_path"], model_alias=props["model_alias"],
                build_info=props.get("build_info"), adapters=adapters)


def load_journal(directory, binding, episodes):
    path = directory / "binding.json"
    if path.exists() and server.read(path) != binding:
        raise IntegrityError("Resume rejected: dataset, prompt, policy, model or inference fingerprint changed")
    server.write(path, binding)
    rows = read_jsonl(directory / "predictions.jsonl") if (directory / "predictions.jsonl").exists() else []
    allowed = {e["id"]: e for e in episodes}
    seen = set()
    for row in rows:
        episode_id = row["episode_id"]
        if episode_id in seen or episode_id not in allowed:
            raise IntegrityError("Duplicate or unknown cached prediction")
        if row.get("binding_sha256") != digest(binding) or row.get("input_sha256") != digest(allowed[episode_id]["input"]):
            raise IntegrityError("Cached prediction fingerprint mismatch")
        if row["model"] != binding["model"] or row["mode"] != "live":
            raise IntegrityError("Cache is not a live prediction of the bound model")
        seen.add(episode_id)
    return rows


def ordered_episodes(episodes):
    groups = {label: [] for label in LABELS}
    by_family = defaultdict(list)
    for e in episodes:
        by_family[e["family_id"]].append(e)
    for family in sorted(by_family):
        views = sorted(by_family[family], key=lambda e: e["variant"], reverse=True)
        groups[views[0]["condition"]].append(views)
    ordered = []
    for index in range(max(map(len, groups.values()))):
        for label in LABELS:
            if index < len(groups[label]):
                ordered.extend(groups[label][index])
    return ordered


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=("dev", "test"), default="dev")
    parser.add_argument("--models", default="base,tuned")
    parser.add_argument("--limit", type=int, help="Development smoke only; final never truncates")
    parser.add_argument('--candidate', choices=('qwen4b', 'qwen06b'), default='qwen4b', help='Separate development journals by student')
    parser.add_argument("--base-path", type=Path, default=ROOT / "deployment/Qwen3-4B-Instruct-2507-Q8_0.gguf")
    parser.add_argument("--adapter-path", type=Path, default=ROOT / "deployment/factory-diagnostics-lora-f16.gguf")
    args = parser.parse_args(argv)
    if args.split == "test" and args.limit is not None:
        parser.error("Final test must use every planned frozen view; --limit is development-only")
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be positive")
    models = args.models.split(",")
    if not models or len(set(models)) != len(models) or any(m not in ("base", "tuned") for m in models):
        parser.error("--models must be base, tuned, or base,tuned")
    all_episodes = read_jsonl(ROOT / "data" / f"{args.split}.jsonl")
    selected = ordered_episodes(all_episodes)[:args.limit]
    policy = server.read(ROOT / "policy.json")
    output = ROOT / "evaluation" / args.split
    if args.split == 'dev':
        output = output / args.candidate
    output.mkdir(parents=True, exist_ok=True)
    import fcntl
    process_lock = (output / ".run.lock").open("w")
    try:
        fcntl.flock(process_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        raise SystemExit("Another evaluator already owns this partition's journal")
    all_predictions, errors = [], []
    try:
        selection = verify_selection(args.base_path, args.adapter_path) if args.split == 'test' else None
        if selection:
            try:
                selected = server.planned_final_episodes(all_episodes, selection)
            except (ValueError, KeyError, TypeError) as error:
                raise IntegrityError(str(error)) from error
        for model in models:
            directory = output / model
            try:
                binding = binding_for(args.split, model, args.base_path, args.adapter_path)
                cached = load_journal(directory, binding, selected if args.split == 'test' else all_episodes)
                seen = {r["episode_id"] for r in cached}
                runtime_identity = verify_runtime(model, args.base_path, args.adapter_path) if any(e["id"] not in seen for e in selected) else None
                for ep in selected:
                    if ep["id"] in seen:
                        continue
                    prediction = server.predict(ep, model)
                    if prediction.get("mode") != "live":
                        raise IntegrityError("Inference did not return an actual live prediction")
                    row = dict(prediction, correct=prediction["prediction"] == ep["condition"],
                               family_id=ep["family_id"], variant=ep["variant"], split=args.split,
                               binding_sha256=digest(binding), input_sha256=digest(ep["input"]),
                               model_fingerprint=binding["model_fingerprint"], runtime_identity=runtime_identity, recorded_at=time.time())
                    append_jsonl(directory / "predictions.jsonl", row)
                    cached.append(row)
                    if args.split == 'test':
                        progress = server.read(ROOT / 'evaluation/progress.json', {'completed': {}})
                        progress['completed'][model] = len(cached)
                        server.write(ROOT / 'evaluation/progress.json', progress)
                    if args.split == "dev":
                        print(json.dumps({k: row[k] for k in ("episode_id", "model", "prediction", "correct", "latency_ms")}), flush=True)
                    elif len(cached) % max(1, len(selected)//10) == 0:
                        print(json.dumps(dict(model=model, completed=len(cached), target=len(selected))), flush=True)
                selected_ids = {e["id"] for e in selected}
                all_predictions.extend(r for r in cached if r["episode_id"] in selected_ids)
            except IntegrityError:
                raise
            except Exception as error:
                errors.append(dict(model=model, error=str(error)))
                if "cached" in locals():
                    selected_ids = {e["id"] for e in selected}
                    all_predictions.extend(r for r in cached if r["model"] == model and r["episode_id"] in selected_ids)
                append_jsonl(output / "errors.jsonl", errors[-1])
        metrics = metric_cells(selected, all_predictions)
        expected_n, expected_views = server.evaluation_counts(selection or {})
        complete = args.split == "test" and len(selected) == expected_views and all(metrics.get(k, {}).get("n") == expected_n for k in CELLS)
        bootstrap = paired_bootstrap(selected, all_predictions, policy["bootstrap_repetitions"], policy["bootstrap_seed"])
        decision, gates, shift = verdict(metrics, bootstrap, policy, complete)
        result = dict(status="complete" if complete else "pending", verdict=decision, split=args.split,
                      selection_sha256=digest(selection) if selection else None,
                      scope=("time-limited balanced final subset" if selection and selection.get("evaluation_plan") else "confirmatory full final") if args.split == "test" else "development smoke / development only",
                      evaluation_plan_sha256=selection.get("evaluation_plan_sha256") if selection else None,
                      metrics=metrics, predictions=all_predictions, gates=gates, shift_claim=shift,
                      paired_target_gain=bootstrap, simple_baselines=baseline_results(selected),
                      coverage=dict(selected_episodes=len(selected), frozen_episodes=len(all_episodes), prediction_rows=len(all_predictions)),
                      errors=errors, limitations=["Balanced invented simulation; not validated factory reliability.",
                          "Source and retrofit share mechanisms and rendering templates; no real-site transfer is established.",
                          "Label-only outputs: displayed evidence belongs to the simulator, not model reasoning.",
                          "Normal false alarms count predicted fault labels; abstentions and all normal errors are reported separately.",
                          "Local base and tuned use the same Q8_0 base; platform development scores are not these final metrics.",
                          "Keyword and training-only NB baselines may solve much of this synthetic task; no SLM superiority is presumed.",
                          "A robust contextual parser can implement the closed-world oracle. Weak simple baselines do not establish universal ML or rule-based inferiority."])
        server.write(output / "results.json", result)
        if args.split == "test":
            if complete:
                server.write(ROOT / "evaluation/results.json", result)
            else:
                server.write(ROOT / "evaluation/results.json", dict(status='pending', verdict='PENDING'))
        summary = dict(status=result['status'], verdict=decision, errors=errors)
        if complete or args.split == 'dev':
            summary['metrics'] = {k: {x: v[x] for x in ('n', 'accuracy', 'macro_f1', 'valid_rate')} for k, v in metrics.items()}
        else:
            summary['completed_predictions'] = len(all_predictions)
        print(json.dumps(summary, indent=2))
        return 2 if errors else 0
    except IntegrityError as error:
        result = dict(status="invalid", verdict="INVALID_RUN", metrics={}, predictions=[], gates=[], limitations=[str(error)])
        server.write(output / "invalid-run.json", result)
        print(json.dumps(result))
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
