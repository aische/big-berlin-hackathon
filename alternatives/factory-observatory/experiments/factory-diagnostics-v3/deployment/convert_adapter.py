"""Convert each PEFT adapter without downloading or merging full precision bases."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent
SHARED = ROOT.parent.parent / 'factory-diagnostics/deployment'
REVISION = 'cd959bae9'
MODELS = {'qwen06b':'Qwen3-0.6B','qwen4b':'Qwen3-4B-Instruct-2507'}

def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    parser=argparse.ArgumentParser();parser.add_argument('candidate',choices=MODELS);args=parser.parse_args()
    target=ROOT/args.candidate
    artifacts=json.loads((target/'artifacts.json').read_text());adapter=Path(artifacts['adapter_directory'])
    config=json.loads((adapter/'adapter_config.json').read_text())
    if config.get('peft_type')!='LORA' or config.get('r')!=64:raise ValueError('Unexpected adapter type/rank')
    model=MODELS[args.candidate]
    if model not in config.get('base_model_name_or_path',''):raise ValueError('Adapter base mismatch')
    base_config=target/'base-config'
    base_data=json.loads((base_config/'config.json').read_text())
    if base_data.get('model_type')!='qwen3':raise ValueError('Unexpected base architecture')
    output=target/'factory-diagnostics-lora-f16.gguf'
    if output.exists():raise FileExistsError('Existing conversion requires explicit reconciliation')
    command=[str(SHARED/'.venv/bin/python'),str(SHARED/'tooling/convert_lora_to_gguf.py'),
             '--base',str(base_config),'--outtype','f16','--outfile',str(output),str(adapter)]
    with (target/'conversion.log').open('w') as log:subprocess.run(command,stdout=log,stderr=subprocess.STDOUT,check=True)
    result={'slm_id':artifacts['slm_id'],'converter_revision':REVISION,
        'converter_source':f'https://github.com/ggml-org/llama.cpp/tree/{REVISION}',
        'adapter_input_sha256':digest(adapter/'adapter_model.safetensors'),
        'base_config_sha256':digest(base_config/'config.json'),'output':str(output),'output_sha256':digest(output),
        'bytes':output.stat().st_size,'outtype':'f16','base_model':f'Qwen/{model}','command':command}
    (target/'conversion.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
