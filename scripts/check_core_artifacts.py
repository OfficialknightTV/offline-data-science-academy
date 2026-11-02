"""Agent practical/cold-folder/restore verification on a marked isolated learner."""
import argparse
import csv
from datetime import UTC, datetime
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
from urllib.error import HTTPError
from urllib.request import Request, urlopen
import zipfile

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--learner-root',type=Path,required=True)
    parser.add_argument('--port',type=int,default=8001)
    args=parser.parse_args()
    learner=args.learner_root.resolve()
    parent=(REPO/'.academy-sync').resolve()
    if learner.parent!=parent or not (learner/'ISOLATED_REVIEW.json').is_file() or args.port==8000:
        raise ValueError('Only an explicitly marked isolated learner is permitted.')
    base='http://127.0.0.1:'+str(args.port)
    def request(path,payload=None):
        req=Request(base+path,data=json.dumps(payload).encode() if payload is not None else None,headers={'Content-Type':'application/json'})
        try:r=urlopen(req,timeout=40)
        except HTTPError as error:r=error
        with r:
            if r.headers.get('X-MBANI-Preview')!='synthetic':raise RuntimeError('Not an isolated learner.')
            raw=r.read()
            return r.status,json.loads(raw) if 'json' in r.headers.get('Content-Type','') else raw
    _,runtime=request('/api/runtime')
    if runtime.get('configured') or runtime.get('mode')!='local':raise ValueError('A real sync device is not allowed.')
    output=parent/('core-artifacts-'+datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ'))
    output.mkdir()
    def extract(blob,destination):
        destination.mkdir()
        with zipfile.ZipFile(io.BytesIO(blob)) as archive:
            assert archive.testzip() is None
            for member in archive.infolist():
                target=(destination/member.filename).resolve()
                if destination.resolve() not in target.parents:raise ValueError('Archive path escapes the isolated output.')
            archive.extractall(destination)
    _,blob=request('/api/external-labs/core-v1/bundle')
    extract(blob,output/'download')
    kit=output/'download/MBANI-core-v1'
    commands=[]
    def run(arguments,cwd=kit,expected=0):
        result=subprocess.run([sys.executable,*arguments],cwd=cwd,capture_output=True,text=True,encoding='utf-8',timeout=30)
        if result.returncode!=expected:raise AssertionError(result.stdout+result.stderr)
        commands.append({'command':'python '+' '.join(arguments),'exit':result.returncode,'stdout_sha256':hashlib.sha256(result.stdout.encode()).hexdigest()})
        return result.stdout
    worked=json.loads(run(['analytics_lab.py','--case','worked','--run','first']))
    independent=json.loads(run(['analytics_lab.py','--case','independent','--run','changed']))
    assert (worked['total_cents'],independent['total_cents'])==(30000,51500)
    run(['analytics_lab.py','--case','difficult','--run','bad'],expected=1)
    assert not (kit/'outputs/analytics/bad').exists()
    for name in ['model_lab.py','statistics_lab.py','text_retrieval_lab.py','neural_attention_lab.py']:
        run([name,'--run','first'] if name=='model_lab.py' else [name])
    for case in ['worked','independent','difficult']:run(['release_lab.py','--case',case])
    before=run(['assistant_starter.py'])
    assert 'receipt_bug 4 expected 9' in before and '201 200 409 records 1' in before
    repaired=kit/'assistant_repaired.py'
    repaired.write_text((kit/'assistant_starter.py').read_text(encoding='utf-8').replace('total=amount  # Deliberate learner bug: accumulation is missing.','total=total+amount  # Agent correction in a disposable learner copy.'),encoding='utf-8')
    assert 'receipt_bug 9 expected 9' in run(['assistant_repaired.py'])
    spec=importlib.util.spec_from_file_location('repaired_fixture',repaired);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    assert [m.receipt_total(x) for x in [[],[-2,5],[1.5,2.5]]]==[0,3,4.0]
    # A genuine cold folder has no import from this repository and no existing output.
    package=output/'independent-package';package.mkdir();(package/'data').mkdir()
    shutil.copyfile(kit/'analytics_lab.py',package/'analytics_lab.py')
    for f in ['analytics-independent.csv','analytics-policy.json']:shutil.copyfile(kit/'data'/f,package/'data'/f)
    (package/'README.md').write_text('Agent-assisted changed-data package, not a human learner result. From this extracted folder run: python analytics_lab.py --case independent --run reproduce. Inspect outputs/analytics/reproduce. Source data is fictional and policy/version/exclusions constrain the result. Use a new run name to preserve an earlier attempt.',encoding='utf-8')
    cold=output/'cold reader check';shutil.copytree(package,cold)
    again=json.loads(run(['analytics_lab.py','--case','independent','--run','reproduce'],cwd=cold))
    assert again==independent
    # Submit a complete guided calculation, then a different changed-data capstone.
    project=learner/'workspace/projects/analytics-guided-sales';project.mkdir(parents=True,exist_ok=True)
    with (REPO/'content/datasets/sales/starter_sales.csv').open(encoding='utf-8') as source:
        sales=list(csv.DictReader(source))
    values=','.join("('"+r['region']+"',"+r['units']+','+r['revenue']+')' for r in sales)
    sql='WITH sales(region,units,revenue) AS (VALUES '+values+') SELECT region,SUM(units),SUM(revenue) FROM sales GROUP BY region ORDER BY region;'
    db=sqlite3.connect(':memory:');groups=db.execute(sql).fetchall();db.close()
    assert groups==[('East',3,500.0),('North',4,225.0),('South',7,272.0)]
    (project/'calculations.sql').write_text(sql,encoding='utf-8')
    guided='Finding: the exact six-row starter_sales.csv contains 14 units and revenue 997, reconciled from East 500, North 225 and South 272. Recommendation: use this only to demonstrate reproducible grouping and confirm source coverage before any business action. Limitation: fictional records, no cost field and no evidence of complete real demand. This agent-authored fixture is not a human learner result or professional approval.'
    (project/'brief.md').write_text(guided,encoding='utf-8')
    code,submitted=request('/api/projects/analytics-guided-sales/submit',{'artifact_paths':['calculations.sql','brief.md'],'reflection':guided})
    assert code==200 and submitted['status']=='submitted' and next(x for x in submitted['rubric'] if x['id']=='analysis-quality')['result'] is None
    capstone=learner/'workspace/capstones/analytics-independent-brief';capstone.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(kit/'outputs/analytics/changed/cleaned.csv',capstone/'cleaned_data.csv')
    with (capstone/'cleaned_data.csv').open(encoding='utf-8') as source:
        accepted=list(csv.DictReader(source))
    vals=','.join("('"+r['region']+"',"+r['units']+','+r['amount_cents']+')' for r in accepted)
    calculation='Source: analytics-independent.csv, SHA256 '+independent['source_sha256']+'. Policy v1.0.0. Keep B1-B6, remove exact duplicate B2; quarantine B7 unknown amount, B8 ambiguous date, B9 sign conflict. Raw 10=accepted 6+duplicate 1+quarantine 3.\nWITH activity(region,units,cents) AS (VALUES '+vals+') SELECT region,SUM(units),SUM(cents) FROM activity GROUP BY region ORDER BY region;\nReconcile total cents 51500 and net units 8. Combined ratio 515/8, not the average of regional ratios.'
    (capstone/'calculations.md').write_text(calculation,encoding='utf-8')
    dashboard='Dashboard specification: Accepted April 2026 activity by region, ZAR. A zero-baseline horizontal bar chart: East 250, North 205, South 60; direct labels and exact-value table. Region filter defaults to all; display exclusions and period. Net units 8, amount 515; no profit, unique-customer or trend claim. This is a specification; no BI product run is claimed.'
    (capstone/'dashboard.md').write_text(dashboard,encoding='utf-8')
    brief='Finding: accepted April activity is 515.00 ZAR over eight net units after one exact duplicate and three quarantines. East contributes 250.00, North 205.00 and South 60.00. The cleaning log retains unknown B7, ambiguous B8 and conflicting-sign B9; signed returns remain included. Recommendation: confirm those fields with the source owner and issue a versioned recomputation before operational planning. Limitation: excluded records constrain coverage, costs are absent, and this fictional period cannot establish profit or demand growth. Method, identity decisions, source fingerprint and grouped calculations are inspectable. These are actual agent-authored artifacts and programmatic checks, not a real human beginner trial or recorded human approval.'
    (capstone/'decision_brief.md').write_text(brief,encoding='utf-8')
    code,cap=request('/api/capstones/analytics-independent-brief/submit',{'artifact_paths':['cleaned_data.csv','calculations.md','dashboard.md','decision_brief.md'],'reflection':brief})
    assert code==200 and cap['status']=='submitted'
    _,path=request('/api/paths/data-analytics')
    assert not path['eligible'] and path['missing_capstones']==['analytics-independent-brief']
    code,denial=request('/api/certificates',{'scope_key':path['scope_key'],'learner_name':'Automated route fixture'})
    assert code==409
    # Backup/restore is checked in an explicitly resolved disposable target.
    _,backup=request('/api/backup');archive=output/'isolated-backup.zip';archive.write_bytes(backup)
    restored=output/'restored';restored.mkdir();destination=restored/'academy.db';workspace=restored/'workspace'
    assert output.resolve() in destination.resolve().parents and output.resolve() in workspace.resolve().parents
    spec=importlib.util.spec_from_file_location('restore_tool',REPO/'scripts/restore_learner_data.py');restore=importlib.util.module_from_spec(spec);spec.loader.exec_module(restore)
    restore.restore_backup(archive,destination,workspace)
    from backend.cloud_snapshot import capture,curriculum_digest
    digest=curriculum_digest(REPO/'content')
    assert capture(destination,workspace,digest)['digest']==capture(learner/'database/academy.db',learner/'workspace',digest)['digest']
    with sqlite3.connect(learner/'database/academy.db') as check:
        assert check.execute('SELECT COUNT(*) FROM human_submission_reviews').fetchone()[0]==0
        assert check.execute('SELECT COUNT(*) FROM certificates').fetchone()[0]==0
    report={'reviewer':'agent-authored artifacts and automated cold-folder/route review','human_trial':'pending','human_pedagogy_review':'pending','manual_accessibility':'deferred','output':output.relative_to(REPO).as_posix(),'commands':commands,'independent_total_cents':independent['total_cents'],'source_sha256':independent['source_sha256'],'cold_folder_reproduced':True,'assistant_bug_before_after_and_changed_tests':'passed','guided_source':'six-row starter_sales.csv','capstone_source':'different ten-row analytics-independent.csv','analytical_quality_not_automatically_awarded':True,'capstone_submitted_without_human_approval':True,'certificate_issuance_blocked_http':code,'certificate_denial':denial,'backup_restore_all_learner_data_equal':True,'human_reviews_created':0}
    (REPO/'.academy-sync/core-artifacts-latest.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2),flush=True)

if __name__=='__main__':main()
