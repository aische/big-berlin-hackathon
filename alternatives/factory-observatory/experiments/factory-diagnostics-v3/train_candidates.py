"""Train/export two predeclared students on identical accepted teacher supervision."""
import argparse
import concurrent.futures
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tarfile
import time
import distil_run as c
from evaluate import score
import teacher_relabel as relabel

ROOT = Path(__file__).resolve().parent
HERE = ROOT / 'training/candidates'
MODELS = {'qwen06b': 'Qwen3-0.6B', 'qwen4b': 'Qwen3-4B-Instruct-2507'}


def prepare():
    relabel.verify()
    audit = c.read(relabel.HERE / 'full/audit.json')
    assert audit['scalable'], 'Full supervision retention gate failed'
    shared = HERE / 'dataset'; shared.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(relabel.HERE / 'full/merged-train.jsonl', shared / 'train.jsonl')
    shutil.copyfile(ROOT / 'dataset/test.jsonl', shared / 'test.jsonl')
    config = (ROOT / 'training/config.yaml').read_text().replace('num_train_epochs: 2','num_train_epochs: 3')
    (shared / 'config.yaml').write_text(config)
    shutil.copyfile(relabel.HERE / 'full/job_description.json', shared / 'job_description.json')
    manifest = {'train_rows': len(c.rows(shared / 'train.jsonl')), 'simulator_rows':720,
                'teacher_accepted_rows':audit['accepted'], 'teacher_relabel_id':c.read(relabel.HERE / 'full/submission.json')['id'],
                'hashes': {p.name:c.sha(p) for p in shared.iterdir() if p.is_file()},
                'filter_script_sha256':c.sha(ROOT / 'teacher_relabel.py'), 'same_training_rows_for_both_students':True}
    c.save(HERE / 'dataset-manifest.json',manifest)
    for name, model in MODELS.items():
        run=HERE/name;run.mkdir(exist_ok=True)
        model_config=config.replace('Qwen3-4B-Instruct-2507',model)
        if name=='qwen06b':
            model_config=model_config.replace('per_device_train_batch_size: 4','per_device_train_batch_size: 16').replace('gradient_accumulation_steps: 4','gradient_accumulation_steps: 1')
        (run/'config.yaml').write_text(model_config)
        shutil.copyfile(shared/'job_description.json',run/'job_description.json')
        c.save(run/'input-manifest.json', {'config_sha256':c.sha(run/'config.yaml'),
                    'job_description_sha256':c.sha(run/'job_description.json'), 'dataset_manifest_sha256':c.sha(HERE/'dataset-manifest.json')})
    c.event(f'Prepared two students on identical {manifest["train_rows"]} rows:720 simulator +{audit["accepted"]} accepted independent teacher labels.')


def verify(name):
    c.verify(approval=True);relabel.verify()
    manifest=c.read(HERE/'dataset-manifest.json')
    for filename,digest in manifest['hashes'].items(): assert c.sha(HERE/'dataset'/filename)==digest
    expected=c.read(HERE/name/'input-manifest.json')
    assert expected['config_sha256']==c.sha(HERE/name/'config.yaml')
    assert expected['job_description_sha256']==c.sha(HERE/name/'job_description.json')
    assert expected['dataset_manifest_sha256']==c.sha(HERE/'dataset-manifest.json')


def upload():
    if not (HERE/'upload.json').exists():
        result=c.cli('dataset','create','--data',str(HERE/'dataset'));c.save(HERE/'upload.json',result)
        c.event(f'Audited expanded dataset uploaded: https://app.distillabs.ai/datasets/{result["id"]}')
    result=c.read(HERE/'upload.json')
    if not (HERE/'upload-verified.json').exists():
        c.cli('dataset','download','-d',str(HERE/'upload-check'),result['id'])
        for name in ['train.jsonl','test.jsonl']: assert c.rows(HERE/'upload-check'/name)==c.rows(HERE/'dataset'/name)
        c.save(HERE/'upload-verified.json', {'id':result['id'],'verified':True})
    return result['id']


def submit(name, dataset):
    verify(name);run=HERE/name
    result=c.paid_job(run,['slm','create-from-dataset','--config',str(run/'config.yaml'),
                          '--job-description',str(run/'job_description.json'),dataset],c.read(run/'input-manifest.json'))
    c.save(run/'status.json', {'status':'running','phase':'training','model_name':MODELS[name],
        'slm_id':result['id'],'dashboard_url':f'https://app.distillabs.ai/slms/{result["id"]}',
        'estimated_cost_usd':c.read(run/'price.json')['price']['usd'],'spent_usd':c.account_spending()})
    c.event(f'{name}: https://app.distillabs.ai/slms/{result["id"]}')


def answer(value):
    if isinstance(value,dict) and value.get('role')=='assistant' and not value.get('tool_calls'):value=value.get('content')
    assert isinstance(value,str)
    return value


def audit_dev(name):
    run=HERE/name
    episodes=[e for e in c.read(ROOT/'data/episodes.json')['episodes'] if e['split']=='dev']
    expected={e['input']:e for e in episodes}; seen=set();aligned=[]
    for row in c.rows(run/'output/dev-predictions.jsonl'):
        prompt=row['prompt']
        if isinstance(prompt,dict):prompt=prompt.get('messages')
        if isinstance(prompt,list):
            users=[m['content'] for m in prompt if m.get('role')=='user'];assert len(users)==1;prompt=users[0]
        if prompt not in expected:
            matches=[p for p in expected if isinstance(prompt,str) and p in prompt];assert len(matches)==1;prompt=matches[0]
        assert prompt not in seen;seen.add(prompt);episode=expected[prompt]
        assert answer(row['completion']).strip()==episode['condition']
        raw=answer(row['prediction']);prediction=raw.strip()
        aligned.append({'episode_id':episode['id'],'family_id':episode['family_id'],'variant':episode['variant'],
            'reference':episode['condition'],'raw_prediction':raw,'prediction':prediction})
    assert len(aligned)==120
    metrics={v:score([r['reference'] for r in aligned if v=='overall' or r['variant']==v],
                    [r['prediction'] for r in aligned if v=='overall' or r['variant']==v]) for v in ['source','retrofit','overall']}
    c.save(run/'output/dev-audit.json', {'scope':'platform development only; supporting diagnostic; local deterministic dev selects',
        'normalization':'strip leading/trailing whitespace only','metrics':metrics,'predictions':aligned})
    c.event(f'{name}: platform development exact accuracy {metrics["overall"]["accuracy"]:.4f}; valid {metrics["overall"]["valid_rate"]:.4f}.')


def extract(name):
    run=HERE/name;tarpath=run/'output/artifacts/model.tar';target=ROOT/'deployment'/name/'model';target.mkdir(parents=True,exist_ok=True)
    with tarfile.open(tarpath) as archive:
        for member in archive.getmembers():
            dst=(target/member.name).resolve()
            assert dst.is_relative_to(target.resolve()) and not member.issym() and not member.islnk()
            assert member.isfile() or member.isdir()
        archive.extractall(target)
    adapters=list(target.rglob('adapter_config.json'));assert len(adapters)==1
    c.save(target.parent/'artifacts.json', {'adapter_directory':str(adapters[0].parent),'adapter_config':c.read(adapters[0]),
        'tar_sha256':c.sha(tarpath),'slm_id':c.read(run/'submission.json')['id'],'model_name':MODELS[name]})


def convert(name):
    target=ROOT/'deployment'/name
    if not (target/'conversion.json').exists():
        subprocess.run(['python3',str(ROOT/'deployment/convert_adapter.py'),name],check=True)


def poll(name):
    verify(name);run=HERE/name
    if (run/'collection-complete.json').exists():return True
    job=c.read(run/'submission.json')['id'];status=c.cli('slm','status',job);c.save(run/'platform-status.json',status)
    state=status['status'];old=c.read(run/'status.json');old.update(platform_status=state)
    if state in ['JOB_FAILURE','JOB_CANCELLED','JOB_CANCELED','JOB_STOPPED']:
        c.save(run/'output/logs.json',c.cli('slm','logs',job));raise RuntimeError(f'{name}: {state}')
    if state!='JOB_SUCCESS':
        logs=c.cli('slm','logs',job);c.save(run/'output/live-logs.json',logs)
        old.update(phase='development_evaluation' if 'Evaluating base student model:' in str(logs) else 'training')
        c.save(run/'status.json',old);return False
    old.update(status='collecting',phase='downloading_adapter');c.save(run/'status.json',old)
    metrics=c.cli('slm','metrics',job);c.save(run/'output/metrics.json',{k:v for k,v in metrics.items() if not k.endswith('_url')})
    c.cli('slm','download-predictions','--file-name',str(run/'output/dev-predictions.jsonl'),job);audit_dev(name)
    c.save(run/'output/logs.json',c.cli('slm','logs',job))
    c.cli('slm','download-metadata','-d',str(run/'output/metadata'),job)
    c.cli('slm','download','-d',str(run/'output/artifacts'),job,timeout=1800);extract(name);convert(name)
    c.save(run/'collection-complete.json', {'slm_id':job,'converted':True})
    old.update(status='complete',phase='local_development_evaluation');c.save(run/'status.json',old)
    c.event(f'{name}: adapter collected and converted; ready for matched local development inference.')
    return True


def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','submit','poll','watch','convert']);p.add_argument('--candidate',choices=list(MODELS));a=p.parse_args()
    names=[a.candidate] if a.candidate else list(MODELS)
    if a.action=='prepare':prepare()
    elif a.action=='submit':
        dataset=upload()
        # Fast sequential submissions yield concurrently running platform jobs;
        # the global paid-intent lock prevents duplicate/reservation races.
        for name in names:submit(name,dataset)
    elif a.action=='convert':
        for name in names:convert(name)
    else:
        while True:
            done=[poll(name) for name in names]
            if all(done) or a.action=='poll':break
            time.sleep(30)
if __name__=='__main__':main()
