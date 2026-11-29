"""Critical path: approved smoke audit -> full labels -> two cloud training receipts."""
import time
import distil_run as c
import teacher_relabel as relabel
import train_candidates as train

def main():
    # The existing smoke collector owns smoke output writes. Waiting on its atomic
    # audit receipt avoids two processes mutating the same output files.
    while not (relabel.HERE/'smoke2/audit.json').exists():time.sleep(5)
    assert c.read(relabel.HERE/'smoke2/audit.json')['scalable'], 'Smoke failed; no automatic scale'
    relabel.submit('full')
    while not relabel.poll('full'):time.sleep(15)
    assert c.read(relabel.HERE/'full/audit.json')['scalable'], 'Full quality gate failed; no student submission'
    train.prepare()
    dataset=train.upload()
    for name in train.MODELS:train.submit(name,dataset)
    receipts={name:c.read(train.HERE/name/'submission.json') for name in train.MODELS}
    c.save(c.ROOT/'training/cloud-students-accepted.json',receipts)
    status=c.read(c.RUN/'status.json');status.update(status='running',phase='parallel_student_training',
        model_name='Qwen3-0.6B + Qwen3-4B-Instruct-2507',training_rows=c.read(train.HERE/'dataset-manifest.json')['train_rows'],
        teacher_accepted_rows=c.read(train.HERE/'dataset-manifest.json')['teacher_accepted_rows'],
        spent_usd=c.account_spending(),candidates={name:{'slm_id':r['id'],'model_name':train.MODELS[name],
            'dashboard_url':f'https://app.distillabs.ai/slms/{r["id"]}'} for name,r in receipts.items()})
    c.save(c.RUN/'status.json',status)
    c.event('BOTH CLOUD STUDENT JOBS ACCEPTED; cloud optimizer/development jobs continue if this laptop sleeps. Local export/evaluation can resume later.')
if __name__=='__main__':main()
