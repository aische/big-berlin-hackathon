"""Local Factory Observatory API; simulation truth never substitutes model output."""
import argparse
import datetime
import hashlib
import json
import os
import threading
import time
import urllib.error
import urllib.request
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
APP = ROOT.parents[1] / 'apps/factory-observatory/dist'
LABELS = ['normal', 'material_starvation', 'transfer_jam', 'cap_feed_interruption', 'inspection_sync_fault', 'insufficient_evidence']
RUNTIME = os.environ.get('FACTORY_MODEL_URL', 'http://127.0.0.1:8081')
LOCK = threading.Lock()
DATA_LOCK = threading.Lock()
EPISODE_CACHE = {'mtime': None, 'rows': []}


def read(path, default=None):
    try:
        return json.loads(path.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(obj, indent=2) + '\n')
    tmp.replace(path)


def episodes():
    path = ROOT / 'data/episodes.json'
    with DATA_LOCK:
        try:
            stamp = path.stat().st_mtime_ns
        except FileNotFoundError:
            return []
        if stamp != EPISODE_CACHE['mtime']:
            obj = read(path, {})
            EPISODE_CACHE.update(mtime=stamp, rows=obj if isinstance(obj, list) else obj.get('episodes', []))
        return EPISODE_CACHE['rows']


def json_digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def evaluation_counts(selection):
    from evaluation_plan import validate_selection_plan
    plan = validate_selection_plan(selection)
    return plan['n_per_variant'], plan['n_views']


def planned_final_episodes(rows, selection):
    from evaluation_plan import validate_selection_plan
    plan = validate_selection_plan(selection, rows)
    if plan.get('episode_ids') is None:
        return rows
    by_id = {e['id']: e for e in rows}
    return [by_id[key] for key in plan['episode_ids']]


def publication_allowed(result):
    selection = read(ROOT / 'selection.json', {})
    if result.get('status') != 'complete' or not selection.get('frozen'):
        return False
    if selection.get('selection_scope') != 'development_only':
        return False
    if result.get('selection_sha256') != json_digest(selection):
        return False
    manifest = ROOT / 'data/manifest.json'
    if not manifest.exists() or selection.get('dataset_manifest_sha256') != hashlib.sha256(manifest.read_bytes()).hexdigest():
        return False
    try:
        n, _ = evaluation_counts(selection)
    except (ValueError, KeyError, TypeError, OSError):
        return False
    metrics = result.get('metrics', {})
    return all(metrics.get(cell, {}).get('n') == n for cell in (
        'base_source', 'base_retrofit', 'tuned_source', 'tuned_retrofit'))


def evaluation():
    result = read(ROOT / 'evaluation/results.json', {})
    if publication_allowed(result):
        return result
    # Never publish partial final scores, raw predictions, labels or error text.
    progress = read(ROOT / 'evaluation/progress.json', {})
    counts = {key: value for key, value in progress.get('completed', {}).items()
              if key in ('base', 'tuned') and isinstance(value, int)}
    try:
        target = evaluation_counts(read(ROOT / 'selection.json', {}))[1]
    except (ValueError, KeyError, TypeError, OSError):
        target = 480
    return {
        'status': 'pending', 'verdict': 'PENDING', 'metrics': {},
        'predictions': [], 'gates': [],
        'progress': {'completed': counts, 'target_per_model': target},
        'limitations': ['Final scores stay sealed until development-only model selection and the complete paired evaluation.'],
    }


def training():
    return read(ROOT / 'training/status.json', read(ROOT / 'status.json', {
        'status': 'preparing', 'phase': 'Preparing independent simulator runs',
        'model_name': 'Qwen3-4B-Instruct-2507', 'spent_usd': 0,
    }))


def system_prompt():
    for path in [ROOT / 'dataset/job_description.json', ROOT / 'training/job_description.json', ROOT / 'training/input/job_description.json']:
        obj = read(path, {})
        if obj.get('task_description'):
            return obj['task_description']
    raise RuntimeError('The frozen task description is not ready.')


def runtime_request(path, body=None, timeout=180):
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(RUNTIME + path, data=data, headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.load(response)


def predict(ep, model):
    if model not in ('base', 'tuned'):
        raise ValueError('Unknown model selection.')
    if not isinstance(ep.get('input'), str):
        raise ValueError('Episode has no rendered input.')
    with LOCK:
        if model == 'tuned':
            adapters = runtime_request('/lora-adapters', timeout=3)
            if not any(a.get('id') == 0 for a in adapters):
                raise RuntimeError('The trained adapter is not loaded yet.')
        started = time.monotonic()
        result = runtime_request('/v1/chat/completions', {
            'model': 'factory-qwen',
            'messages': [{'role': 'system', 'content': system_prompt()}, {'role': 'user', 'content': ep['input']}],
            'temperature': 0, 'seed': 29112026, 'max_tokens': 64,
            'chat_template_kwargs': {'enable_thinking': False},
            'lora': [{'id': 0, 'scale': 1.0}] if model == 'tuned' else [],
            'stream': False,
        })
    raw = result['choices'][0]['message']['content']
    label = raw.strip() if isinstance(raw, str) else ''
    return {'episode_id': ep['id'], 'mode': 'live', 'model': model,
            'prediction': label, 'valid': label in LABELS, 'raw': raw,
            'latency_ms': round((time.monotonic() - started) * 1000),
            'runtime': 'Local llama.cpp / Q8_0', 'correct': label == ep['condition']}


def state():
    all_episodes = episodes()
    ev = evaluation()
    # Keep untouched final inputs out of the interactive development screen.
    shown = [e for e in all_episodes if e['split'] == 'dev']
    if ev.get('status') == 'complete':
        shown += planned_final_episodes([e for e in all_episodes if e['split'] == 'test'], read(ROOT / 'selection.json', {}))
    counts = {s: len({e['family_id'] for e in all_episodes if e['split'] == s}) for s in ('train', 'dev', 'test')}
    return {'episodes': shown, 'labels': LABELS, 'dataset': {
        'version': 'factory-v3', 'synthetic': True, 'splits': counts,
        'train': counts['train'], 'dev': counts['dev'], 'test': counts['test'],
        'total_runs': sum(counts.values()), 'total_episodes': len(all_episodes),
        'training_rows': 720 if counts['train'] else 0,
        'class_counts': dict(Counter(e['condition'] for e in all_episodes if e['variant'] == 'retrofit')),
        'provenance': 'Deterministic factory simulation; independent run families; no real industrial records.',
        'final_test_sealed': ev.get('status') != 'complete',
    }, 'training': training(), 'evaluation': ev}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        print('[api] ' + fmt % args, flush=True)

    def send(self, obj, status=200):
        data = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == '/api/state':
            return self.send(state())
        if path == '/api/status':
            return self.send({'training': training(), 'evaluation': evaluation(), 'ready': bool(episodes())})
        if path == '/api/evaluation':
            return self.send(evaluation())
        if path.startswith('/api/download/'):
            split = path.rsplit('/', 1)[-1]
            choices = {'train': ROOT / 'dataset/train.jsonl', 'dev': ROOT / 'dataset/test.jsonl',
                       'test': ROOT / 'data/test.jsonl', 'manifest': ROOT / 'data/manifest.json'}
            if split == 'test' and evaluation().get('status') != 'complete':
                return self.send({'error': 'Final test is sealed until the confirmatory evaluation.'}, 409)
            file = choices.get(split)
            if file is None or not file.exists():
                return self.send({'error': 'Dataset export is not ready.'}, 404)
            if split == 'test':
                rows = [json.loads(line) for line in file.read_text().splitlines() if line.strip()]
                rows = planned_final_episodes(rows, read(ROOT / 'selection.json', {}))
                data = ''.join(json.dumps(row) + '\n' for row in rows).encode()
            else:
                data = file.read_bytes()
            self.send_response(200)
            self.send_header('Content-Type', 'application/x-ndjson' if file.suffix == '.jsonl' else 'application/json')
            self.send_header('Content-Disposition', 'attachment; filename="factory-' + split + file.suffix + '"')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            return self.wfile.write(data)
        if path.startswith('/api/'):
            return self.send({'error': 'Unknown API route.'}, 404)
        # Serve built app without an external server once the Vite build exists.
        target = (APP / path.lstrip('/')).resolve()
        if not target.is_relative_to(APP.resolve()):
            return self.send({'error': 'Invalid path.'}, 400)
        if not target.is_file():
            target = APP / 'index.html'
        if not target.is_file():
            return self.send({'error': 'UI is building. Use the Vite preview once ready.'}, 503)
        import mimetypes
        data = target.read_bytes()
        self.send_response(200)
        self.send_header('Content-Type', mimetypes.guess_type(str(target))[0] or 'application/octet-stream')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        if urlparse(self.path).path != '/api/predict':
            return self.send({'error': 'Unknown API route.'}, 404)
        try:
            n = int(self.headers.get('Content-Length', 0))
            if n < 1 or n > 4096:
                raise ValueError('Invalid request size.')
            body = json.loads(self.rfile.read(n))
            if not isinstance(body, dict):
                raise ValueError('Request must be a JSON object.')
            model = body.get('model')
            ep = next((e for e in episodes() if e['id'] == body.get('episode_id')), None)
            if ep is None:
                return self.send({'error': 'Unknown episode.'}, 404)
            if ep['split'] == 'test' and evaluation().get('status') != 'complete':
                return self.send({'error': 'Final test is sealed until the confirmatory evaluation.'}, 409)
            if ep['split'] == 'test':
                allowed = read(ROOT / 'selection.json', {}).get('evaluation_plan', {}).get('episode_ids')
                if allowed is not None and ep['id'] not in allowed:
                    return self.send({'error': 'Episode is outside the frozen final evaluation plan.'}, 409)
            result = predict(ep, model)
            with LOCK:
                path = ROOT / 'evaluation/demo-predictions.jsonl'
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open('a') as f:
                    f.write(json.dumps(result) + '\n')
            return self.send(result)
        except (ValueError, KeyError, json.JSONDecodeError) as e:
            return self.send({'mode': 'unavailable', 'error': str(e)}, 400)
        except (RuntimeError, urllib.error.URLError, TimeoutError, OSError) as e:
            reason = str(e) if isinstance(e, RuntimeError) else 'Local inference is unavailable or busy. No prediction was substituted.'
            return self.send({'mode': 'unavailable', 'error': reason}, 503)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=8787)
    args = parser.parse_args()
    print('Factory API: http://127.0.0.1:%s' % args.port, flush=True)
    ThreadingHTTPServer(('127.0.0.1', args.port), Handler).serve_forever()
