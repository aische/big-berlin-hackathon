"""Convert collected PEFT adapter with the official pinned llama.cpp converter."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent
REVISION = 'cd959bae9'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    artifacts = json.loads((ROOT / 'artifacts.json').read_text())
    adapter = Path(artifacts['adapter_directory'])
    config = json.loads((adapter / 'adapter_config.json').read_text())
    if config.get('peft_type') != 'LORA' or config.get('r') != 64:
        raise ValueError('Unexpected trained adapter type/rank')
    if 'Qwen3-4B-Instruct-2507' not in config.get('base_model_name_or_path', ''):
        raise ValueError('Adapter base does not match the intended local model')
    output = ROOT / 'factory-diagnostics-lora-f16.gguf'
    if output.exists():
        raise FileExistsError('Converted adapter exists; inspect conversion.json before replacing')
    command = [str(ROOT / '.venv/bin/python'), str(ROOT / 'tooling/convert_lora_to_gguf.py'),
               '--base', str(ROOT / 'base-config'), '--outtype', 'f16',
               '--outfile', str(output), str(adapter)]
    with (ROOT / 'conversion.log').open('w') as log:
        subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True)
    result = {'slm_id': artifacts['slm_id'], 'converter_revision': REVISION,
              'converter_source': f'https://github.com/ggml-org/llama.cpp/tree/{REVISION}',
              'adapter_input_sha256': digest(adapter / 'adapter_model.safetensors'),
              'base_config_sha256': digest(ROOT / 'base-config/config.json'),
              'output': str(output), 'output_sha256': digest(output),
              'bytes': output.stat().st_size, 'outtype': 'f16',
              'base_model': 'Qwen/Qwen3-4B-Instruct-2507', 'command': command}
    (ROOT / 'conversion.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
