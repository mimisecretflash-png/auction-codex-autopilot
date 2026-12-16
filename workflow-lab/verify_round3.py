"""Regression for the three authorized round-three findings; isolated local runs only."""
import hashlib,json,os,pathlib,shutil,subprocess,sys,uuid
from datetime import datetime,timezone
src=pathlib.Path(sys.argv[1]).resolve()
lab=pathlib.Path(sys.argv[2]).resolve()
codex=sys.argv[3]
sys.path.insert(0,str(src))
from pilot_checks import load_result,sha
out=lab/"round3-tests"
out.mkdir(exist_ok=False)
checks={}
def rec(name,ok,**meta):
    checks[name]={"pass":bool(ok),**meta}
    (out/"progress.json").write_text(json.dumps(checks,indent=2),encoding="utf-8")
    print(name,json.dumps(checks[name]),flush=True)
def run(name,script,args,timeout=120):
    cmd=[sys.executable,"-u",str(src/script),*args]
    log=out/(name+".log")
    env=dict(os.environ,OTEL_SDK_DISABLED="true",CREWAI_DISABLE_TELEMETRY="true",PYTHONUTF8="1",CREWAI_STORAGE_DIR=str(out/"storage"))
    with log.open("wb") as f:
        p=subprocess.run(cmd,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,env=env,timeout=timeout)
    return p.returncode,log.read_text(encoding="utf-8",errors="replace"),sha(log)
def flow(name,mode,injection):
    root=out/name
    rid=str(uuid.uuid4())
    args=["--root",str(root),"--mode",mode,"--run-id",rid,"--inject-roles",injection]
    if mode=="live": args+=["--codex",codex]
    rc,log,digest=run(name,"pilot_flow.py",args,timeout=180)
    summary=root/rid/"summary.json"
    j=json.loads(summary.read_text(encoding="utf-8")) if summary.exists() else {}
    expected={"frontend","backend","database"}
    bad=[] if injection=="none" else sorted(injection.split(","))
    good=rc==0 and j.get("status")=="LOCAL_PILOT_PASS" and j.get("attempts")=={k:2 if k in bad else 1 for k in expected} and j.get("failures")==([{"attempt":1,"bad":bad}] if bad else []) and len(j.get("review_inputs",[]))==(2 if bad else 1)
    rec(name,good,exit=rc,run_id=rid,summary_sha256=sha(summary) if summary.exists() else None,log_sha256=digest,attempts=j.get("attempts"),failures=j.get("failures"),main_calls=j.get("main_calls"),overlap_s=j.get("overlap_s"),review_inputs=j.get("review_inputs"))
    return root,rid,args,j,good
def reject(name,fn):
    try: fn()
    except (ValueError,FileNotFoundError,KeyError,TypeError): ok=True
    else: ok=False
    rec(name,ok)
# New evidence schema intentionally refuses legacy unhashed results.
legacy=lab/"pilot-state"/"5581b20e-0493-4c60-8f42-28dd5c2bd2a2"/"backend-1"
reject("legacy_missing_hash_rejected",lambda:load_result(legacy,"backend-1","live"))
# Actual run with new evidence format; one alternate role, no reissue of historical model calls.
root,rid,args,j,ok=flow("live_frontend","live","frontend")
if not ok:
    raise SystemExit("live role chain failed; read progress and logs, do not blindly retry")
run_dir=root/rid
records=sorted(run_dir.glob("*/result.json"))
before={p.parent.name:sha(p) for p in records}
rc,log,digest=run("live_reopen","pilot_flow.py",args)
after={p.parent.name:sha(p) for p in run_dir.glob("*/result.json")}
rec("live_reopen",rc==0 and before==after and "COMPLETED_EVIDENCE_VALIDATED" in log,exit=rc,log_sha256=digest,result_count=len(after),records=after)
record=run_dir/"frontend-1"
for field in ("events_sha256","stderr_sha256"):
    copy=out/("missing_"+field)
    shutil.copytree(record,copy)
    r=copy/"result.json"
    v=json.loads(r.read_text(encoding="utf-8"))
    del v[field]
    r.write_text(json.dumps(v),encoding="utf-8")
    reject("reject_missing_"+field,lambda:load_result(copy,"frontend-1","live"))
for file in ("events.jsonl","stderr.log"):
    copy=out/("tampered_"+file.replace(".","_"))
    shutil.copytree(record,copy)
    with (copy/file).open("ab") as f: f.write(b"\n")
    reject("reject_tampered_"+file,lambda:load_result(copy,"frontend-1","live"))
flow("fixture_clean","fixture","none")
flow("fixture_multi","fixture","frontend,database")
neg=out/"negative"
neg.mkdir()
for file in ("pilot_fault_fixture.py","pilot_checks.py","verify_faults.py"):
    shutil.copy2(src/file,neg/file)
rc,log,digest=run("negative_suite","verify_faults.py",[str(neg)],timeout=180)
path=neg/"negative-evidence.json"
e=json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
rec("negative_suite",rc==0 and len(e.get("checks",{}))==3 and all(c["pass"] for c in e["checks"].values()),exit=rc,log_sha256=digest,evidence=e)
report={"scope":"actual fresh synthetic Codex frontend fault; no-fault and multi-role fixtures; hash and fault checks; no production or remote writes","base":"a2889d47649fb725f56811d4fc5a70f7d079b6a3","source_sha256":{f:sha(src/f) for f in ("pilot_checks.py","pilot_flow.py","pilot_fault_fixture.py","verify_faults.py","verify_round3.py")},"environment":{"python":sys.version.split()[0],"crewai":__import__("importlib.metadata",fromlist=["version"]).version("crewai"),"codex":subprocess.check_output([codex,"--version"],text=True).strip()},"utc":datetime.now(timezone.utc).isoformat(),"checks":checks}
(out/"report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
print("ROUND3_RESULT",sum(x["pass"] for x in checks.values()),"/",len(checks),flush=True)
sys.exit(0 if all(x["pass"] for x in checks.values()) else 2)
