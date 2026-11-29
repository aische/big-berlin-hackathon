"""Start or safely reuse the local Factory Observatory; no paid or network setup calls."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import socket
import subprocess
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]


class LaunchError(RuntimeError):
    pass


def file_hash(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def json_digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def get_json(url, timeout=3):
    with urllib.request.urlopen(url, timeout=timeout) as response:
        return json.load(response)


def read_json(path):
    try:
        return json.loads(Path(path).read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def occupied(port):
    with socket.socket() as sock:
        sock.settimeout(1)
        return sock.connect_ex(('127.0.0.1', port)) == 0


def matches_path(reported, expected):
    if not isinstance(reported, str):
        return False
    path = Path(reported)
    options = [path] if path.is_absolute() else [REPO / path, Path.cwd() / path]
    return any(p.resolve() == Path(expected).resolve() for p in options)


def check_runtime_identity(props, adapters, base_path, adapter_path):
    if not isinstance(props, dict) or not isinstance(adapters, list) or not all(isinstance(a, dict) for a in adapters):
        raise LaunchError('Model port returned an unsupported identity schema; no server was replaced.')
    if props.get('model_alias') != 'factory-qwen' or not matches_path(props.get('model_path'), base_path):
        raise LaunchError('Model port has a different base model or alias; stop its owning session or choose --model-port.')
    if adapter_path is None:
        if adapters:
            raise LaunchError('Requested base-only mode, but this runtime has an adapter loaded; choose a different model port.')
    elif len(adapters) != 1 or adapters[0].get('id') != 0 or not matches_path(adapters[0].get('path'), adapter_path):
        raise LaunchError('Runtime adapter identity does not match the requested adapter id0; no server was replaced.')


def runtime_ready(url, config):
    health = get_json(url + '/health')
    if not isinstance(health, dict) or health.get('status') != 'ok':
        raise LaunchError('Model server has not reported healthy status.')
    props, adapters = get_json(url + '/props'), get_json(url + '/lora-adapters')
    check_runtime_identity(props, adapters, config['base_path'], config['adapter_path'])
    return props


def verify_selection(selected, root=ROOT, prompt=None):
    if not isinstance(selected, dict) or selected.get('frozen') is not True or selected.get('selection_scope') != 'development_only':
        raise LaunchError('Default launch requires frozen development-only selection.json. For a development demo use --base-only --base-path PATH, or explicit base and adapter paths.')
    if not selected.get('base_path') or not selected.get('adapter_path'):
        raise LaunchError('selection.json must specify absolute base_path and adapter_path.')
    base, adapter = Path(selected['base_path']), Path(selected['adapter_path'])
    if not base.is_absolute() or not adapter.is_absolute():
        raise LaunchError('Selected model paths must be absolute.')
    if prompt is None:
        import server
        prompt = server.system_prompt()
    expected = {'dataset_manifest_sha256': file_hash(root / 'data/manifest.json'),
                'policy_sha256': file_hash(root / 'policy.json'),
                'system_prompt_sha256': json_digest(prompt),
                'base_sha256': file_hash(base), 'adapter_sha256': file_hash(adapter)}
    for key, value in expected.items():
        if selected.get(key) != value:
            raise LaunchError('Frozen selection fingerprint mismatch: ' + key)
    return dict(base_path=base.resolve(), adapter_path=adapter.resolve(),
                base_sha256=expected['base_sha256'], adapter_sha256=expected['adapter_sha256'],
                selection_sha256=json_digest(selected), mode='selected')


def configuration(args):
    selected = read_json(args.selection)
    if selected is not None and not isinstance(selected, dict):
        raise LaunchError('Selection manifest must be a JSON object.')
    explicit = args.base_only or args.base_path is not None or args.adapter_path is not None
    if not explicit:
        config = verify_selection(selected)
        if read_json(ROOT / 'selection.json') != selected:
            raise LaunchError('The API uses this experiment\'s selection.json; an alternate selection must match that file exactly.')
    else:
        if args.base_only and args.adapter_path:
            raise LaunchError('--base-only and --adapter-path cannot be combined.')
        base = args.base_path or (Path(selected['base_path']) if selected and selected.get('base_path') else None)
        adapter = None if args.base_only else args.adapter_path
        if base is None or (not args.base_only and adapter is None):
            raise LaunchError('Development mode needs --base-path and either --base-only or --adapter-path.')
        config = dict(base_path=base.resolve(), adapter_path=adapter.resolve() if adapter else None,
                      base_sha256=file_hash(base), adapter_sha256=file_hash(adapter) if adapter else None,
                      selection_sha256=None, mode='development')
    if args.require_publication or args.publication_sha256:
        if config['mode'] != 'selected':
            raise LaunchError('Publication verification requires the frozen selected configuration, not development overrides.')
        import server
        result_path = ROOT / 'evaluation/results.json'
        result = read_json(result_path) or {}
        if not server.publication_allowed(result):
            raise LaunchError('Final publication is not authorized by complete paired results and frozen selection.')
        if result.get('selection_sha256') != config['selection_sha256']:
            raise LaunchError('Published result selection does not match the requested selected configuration.')
        if args.publication_sha256 and file_hash(result_path) != args.publication_sha256:
            raise LaunchError('Final result file does not match --publication-sha256.')
    return config


def process_start(pid):
    result = subprocess.run(['/bin/ps', '-p', str(pid), '-o', 'lstart='], capture_output=True, text=True, check=False)
    return result.stdout.strip() if result.returncode == 0 else ''


def listening_pids(port):
    binary = shutil.which('lsof')
    if not binary:
        raise LaunchError('lsof is needed to verify reuse of a launcher-owned API; choose a fresh --port.')
    result = subprocess.run([binary, '-nP', '-iTCP:' + str(port), '-sTCP:LISTEN', '-t'], capture_output=True, text=True, check=False)
    return {int(line) for line in result.stdout.splitlines() if line.isdigit()}


def api_identity(model_url, config):
    return dict(server_path=str(ROOT / 'server.py'), server_sha256=file_hash(ROOT / 'server.py'),
                dataset_manifest_sha256=file_hash(ROOT / 'data/manifest.json'),
                model_url=model_url, base_sha256=config['base_sha256'], adapter_sha256=config['adapter_sha256'],
                mode=config['mode'], selection_sha256=config['selection_sha256'])


def check_receipt(receipt, expected, listener_ids, start_stamp):
    if not isinstance(receipt, dict) or receipt.get('identity') != expected:
        raise LaunchError('Existing API has no matching launcher identity receipt. It may use a different experiment or model port. Stop its owning session or choose a fresh --port; it will not be replaced.')
    if receipt.get('pid') not in listener_ids or not start_stamp or receipt.get('process_start') != start_stamp:
        raise LaunchError('Existing API receipt is stale or belongs to another process; no server was replaced.')


def api_ready(url, expected):
    status = get_json(url + '/api/status', timeout=10)
    if not isinstance(status, dict) or status.get('ready') is not True:
        raise LaunchError('API has not reported its dataset ready.')
    state = get_json(url + '/api/state', timeout=20)
    dataset = state.get('dataset') if isinstance(state, dict) else None
    if not isinstance(dataset, dict) or dataset.get('version') != 'factory-v3':
        raise LaunchError('Existing API is not serving Factory Observatory v3.')
    with urllib.request.urlopen(url + '/api/download/manifest', timeout=10) as response:
        manifest_hash = hashlib.sha256(response.read()).hexdigest()
    if manifest_hash != expected['dataset_manifest_sha256']:
        raise LaunchError('API is serving a different dataset manifest.')


def wait_ready(child, check, seconds, log_path):
    deadline = time.monotonic() + seconds
    last_error = None
    while time.monotonic() < deadline:
        if child.poll() is not None:
            raise LaunchError('A child server exited; inspect ' + str(log_path))
        try:
            check()
            return
        except Exception as error:
            last_error = error
            time.sleep(1)
    raise LaunchError('Server readiness timed out: ' + str(last_error) + '; inspect ' + str(log_path))


def self_test():
    """Pure local checks; no ports, models, APIs or paid services are touched."""
    import tempfile
    import unittest

    class IdentityTests(unittest.TestCase):
        def test_model_and_adapter_identity(self):
            base, adapter = Path('/tmp/base.gguf'), Path('/tmp/adapter.gguf')
            props = dict(model_alias='factory-qwen', model_path=str(base))
            check_runtime_identity(props, [], base, None)
            check_runtime_identity(props, [dict(id=0, path=str(adapter))], base, adapter)
            for p, a, requested in [(dict(props, model_alias='wrong'), [], None),
                                    (props, {'error': 'wrong service'}, None),
                                    (dict(props, model_path='/tmp/wrong'), [], None),
                                    (props, [dict(id=0, path=str(adapter))], None),
                                    (props, [dict(id=0, path='/tmp/wrong')], adapter),
                                    (props, [dict(id=1, path=str(adapter))], adapter)]:
                with self.assertRaises(LaunchError):
                    check_runtime_identity(p, a, base, requested)

        def test_receipt_rejects_stale_pid_and_wrong_runtime(self):
            expected = dict(model_url='http://127.0.0.1:8082', server_sha256='v3')
            receipt = dict(identity=expected, pid=12, process_start='a')
            check_receipt(receipt, expected, {12}, 'a')
            for r, ids, stamp in [(None, {12}, 'a'), (receipt, {13}, 'a'), (receipt, {12}, 'b'),
                                  (dict(receipt, identity=dict(expected, model_url='http://127.0.0.1:8081')), {12}, 'a')]:
                with self.assertRaises(LaunchError):
                    check_receipt(r, expected, ids, stamp)

        def test_selection_hashes_bind_files_prompt_and_policy(self):
            with tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                (root / 'data').mkdir()
                for path in ('data/manifest.json', 'policy.json', 'base.gguf', 'adapter.gguf'):
                    (root / path).write_text(path)
                selected = dict(frozen=True, selection_scope='development_only',
                    base_path=str(root / 'base.gguf'), adapter_path=str(root / 'adapter.gguf'),
                    dataset_manifest_sha256=file_hash(root / 'data/manifest.json'), policy_sha256=file_hash(root / 'policy.json'),
                    system_prompt_sha256=json_digest('frozen prompt'), base_sha256=file_hash(root / 'base.gguf'),
                    adapter_sha256=file_hash(root / 'adapter.gguf'))
                self.assertEqual(verify_selection(selected, root, 'frozen prompt')['mode'], 'selected')
                with self.assertRaises(LaunchError):
                    verify_selection(selected, root, 'changed prompt')
                (root / 'adapter.gguf').write_text('different adapter')
                with self.assertRaises(LaunchError):
                    verify_selection(selected, root, 'frozen prompt')

    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(IdentityTests))
    return 0 if result.wasSuccessful() else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--selection', type=Path, default=ROOT / 'selection.json')
    parser.add_argument('--base-only', action='store_true', help='Explicit development mode with no adapter')
    parser.add_argument('--base-path', type=Path, help='Explicit development base GGUF')
    parser.add_argument('--adapter-path', type=Path, help='Explicit development adapter GGUF')
    parser.add_argument('--model-port', type=int, default=8081)
    parser.add_argument('--port', type=int, default=8787, help='Application API and UI port')
    parser.add_argument('--require-publication', action='store_true', help='Require publishable complete final results')
    parser.add_argument('--publication-sha256', help='Also verify the exact evaluation/results.json file hash')
    parser.add_argument('--self-test', action='store_true', help='Run identity tests without touching servers')
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    if not all(1 <= port <= 65535 for port in (args.port, args.model_port)) or args.port == args.model_port:
        parser.error('Use distinct API and model ports between 1 and 65535.')
    children, logs, receipt_path, own_receipt = [], [], None, False
    previous_sigterm = signal.getsignal(signal.SIGTERM)
    def stop_requested(_signum, _frame):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, stop_requested)
    try:
        config = configuration(args)
        model_url, api_url = f'http://127.0.0.1:{args.model_port}', f'http://127.0.0.1:{args.port}'
        runtime_dir = ROOT / 'runtime'
        runtime_dir.mkdir(exist_ok=True)
        receipt_path = runtime_dir / f'api-{args.port}.identity.json'
        expected = api_identity(model_url, config)
        api_exists = occupied(args.port)
        if api_exists:
            receipt = read_json(receipt_path)
            pid = receipt.get('pid') if isinstance(receipt, dict) else None
            stamp = process_start(pid) if isinstance(pid, int) and pid > 0 else ''
            check_receipt(receipt, expected, listening_pids(args.port), stamp)
            api_ready(api_url, expected)
        model_exists = occupied(args.model_port)
        if model_exists:
            runtime_ready(model_url, config)
        app = REPO / 'apps/factory-observatory'
        if not (app / 'dist/index.html').exists():
            subprocess.run(['npm', 'run', 'build'], cwd=app, check=True)
        if not model_exists:
            binary = shutil.which('llama-server')
            if not binary:
                raise LaunchError('llama-server is not installed on PATH; see README.md.')
            command = [binary, '-m', str(config['base_path']), '--host', '127.0.0.1', '--port', str(args.model_port),
                       '--alias', 'factory-qwen', '-c', '4096', '-np', '1', '-ngl', '99', '--jinja', '--flash-attn', 'on']
            if config['adapter_path']:
                command += ['--lora', str(config['adapter_path']), '--lora-init-without-apply']
            log_path = runtime_dir / f'model-{args.model_port}.log'
            log = log_path.open('a'); logs.append(log)
            child = subprocess.Popen(command, cwd=REPO, stdout=log, stderr=subprocess.STDOUT)
            children.append(child)
            wait_ready(child, lambda: runtime_ready(model_url, config), 180, log_path)
        if not api_exists:
            log_path = runtime_dir / f'api-{args.port}.log'
            log = log_path.open('a'); logs.append(log)
            env = dict(os.environ, FACTORY_MODEL_URL=model_url)
            child = subprocess.Popen([sys.executable, str(ROOT / 'server.py'), '--port', str(args.port)],
                                     cwd=REPO, env=env, stdout=log, stderr=subprocess.STDOUT)
            children.append(child)
            wait_ready(child, lambda: api_ready(api_url, expected), 30, log_path)
            if child.pid not in listening_pids(args.port):
                raise LaunchError('API readiness came from a different listening process; refusing to claim ownership.')
            receipt_path.write_text(json.dumps(dict(identity=expected, pid=child.pid, process_start=process_start(child.pid)), indent=2) + '\n')
            own_receipt = True
        print('Factory Observatory v3: ' + api_url, flush=True)
        print('Mode: ' + config['mode'] + ('; base only.' if config['adapter_path'] is None else '; base and requested adapter.'), flush=True)
        print('Model endpoint: ' + model_url, flush=True)
        if not children:
            print('Verified existing servers reused; their owning sessions remain responsible for shutdown.')
            return 0
        print('Ctrl-C stops only the child servers started by this launcher.', flush=True)
        while all(child.poll() is None for child in children):
            time.sleep(1)
        raise LaunchError('A launcher-owned server exited; inspect runtime logs.')
    except KeyboardInterrupt:
        return 0
    except (LaunchError, OSError, ValueError, subprocess.CalledProcessError) as error:
        print('Launch refused: ' + str(error), file=sys.stderr)
        return 1
    finally:
        for child in children:
            if child.poll() is None:
                child.terminate()
        for child in children:
            try:
                child.wait(timeout=10)
            except subprocess.TimeoutExpired:
                child.kill(); child.wait(timeout=5)
        if own_receipt and receipt_path:
            receipt_path.unlink(missing_ok=True)
        for log in logs:
            log.close()
        signal.signal(signal.SIGTERM, previous_sigterm)


if __name__ == '__main__':
    raise SystemExit(main())
