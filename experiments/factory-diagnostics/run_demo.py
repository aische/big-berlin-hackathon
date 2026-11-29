"""Start the local UI and one base-plus-adapter model; no paid platform calls."""
import argparse
import json
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def healthy(port, path):
    try:
        with urllib.request.urlopen(f'http://127.0.0.1:{port}{path}', timeout=2) as r:
            return r.status == 200
    except Exception:
        return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-only', action='store_true', help='Start without a trained adapter')
    args = parser.parse_args()
    binary = shutil.which('llama-server') or '/opt/homebrew/bin/llama-server'
    model = ROOT / 'deployment/Qwen3-4B-Instruct-2507-Q8_0.gguf'
    adapter = ROOT / 'deployment/factory-diagnostics-lora-f16.gguf'
    app = ROOT.parents[1] / 'apps/factory-observatory'
    if not model.is_file():
        sys.exit('Base GGUF missing; see README.md for the pinned download.')
    if not (app / 'dist/index.html').exists():
        subprocess.run(['npm', 'run', 'build'], cwd=app, check=True)
    children, logs = [], []
    runtime_dir = ROOT / 'runtime'
    runtime_dir.mkdir(exist_ok=True)
    try:
        if not healthy(8081, '/health'):
            command = [binary, '-m', str(model), '--host', '127.0.0.1', '--port', '8081',
                       '--alias', 'factory-qwen', '-c', '4096', '-np', '1', '-ngl', '99',
                       '--jinja', '--flash-attn', 'on']
            if adapter.is_file() and not args.base_only:
                command += ['--lora', str(adapter), '--lora-init-without-apply']
            log = (runtime_dir / 'model.log').open('a')
            logs.append(log)
            children.append(subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT))
            for _ in range(120):
                if children[-1].poll() is not None:
                    sys.exit('Model failed to start; inspect runtime/model.log.')
                if healthy(8081, '/health'):
                    break
                time.sleep(1)
            else:
                sys.exit('Model did not become healthy; inspect runtime/model.log.')
        if not healthy(8787, '/api/status'):
            log = (runtime_dir / 'api.log').open('a')
            logs.append(log)
            children.append(subprocess.Popen([sys.executable, str(ROOT / 'server.py')], stdout=log, stderr=subprocess.STDOUT))
            for _ in range(15):
                if healthy(8787, '/api/status'):
                    break
                time.sleep(1)
            else:
                sys.exit('Demo API failed to start; inspect runtime/api.log.')
        with urllib.request.urlopen('http://127.0.0.1:8081/lora-adapters') as r:
            adapters = json.load(r)
        print('Factory Observatory: http://127.0.0.1:8787', flush=True)
        print('Tuned adapter ready.' if adapters else 'Base model ready; tuned adapter is not loaded.', flush=True)
        if not children:
            print('Existing servers reused. Stop those sessions separately.')
            return
        print('Press Ctrl-C to stop servers started by this command.', flush=True)
        while all(child.poll() is None for child in children):
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        for child in children:
            if child.poll() is None:
                child.terminate()
        for child in children:
            try:
                child.wait(timeout=10)
            except subprocess.TimeoutExpired:
                child.kill()
        for log in logs:
            log.close()


if __name__ == '__main__':
    main()
