import os,sys,pathlib,json,subprocess,uuid,shutil,hashlib,time
from datetime import datetime,timezone
src=pathlib.Path(sys.argv[1])
lab=pathlib.Path(sys.argv[2])
sys.path.insert(0,str(src))
from pilot_checks import parse_events
testroot=lab/"review-fix-tests"
testroot.mkdir(exist_ok=False)
state=testroot/"state"
state.mkdir()
env=dict(os.environ,OTEL_SDK_DISABLED="true",CREWAI_DISABLE_TELEMETRY="true",PYTHONUTF8="1",CREWAI_STORAGE_DIR=str(state))
out={}
def check(name,ok,**meta):
    out[name]={"pass":bool(ok),**meta}
    print(name,json.dumps(out[name]),flush=True)
def run(name,filename,args):
    cmd=[sys.executable,"-u",str(src/filename),*args]
    log=testroot/(name+".log")
    with log.open("wb") as f:
        r=subprocess.run(cmd,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,env=env,timeout=90)
    return r.returncode,log.read_text(encoding="utf-8",errors="replace")
liveid="5581b20e-0493-4c60-8f42-28dd5c2bd2a2"
original=lab/"pilot-state"/liveid
for path in sorted(original.rglob("events.jsonl")):
    result=json.loads((path.parent/"result.json").read_text(encoding="utf-8"))
    actual=parse_events(path,result["exit"])
    check("replay_"+path.parent.name,actual==(result["answer"],result["thread_id"]),event_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),thread_id=result["thread_id"])
raw=(original/"backend-1"/"events.jsonl").read_bytes()
cases={"truncated":raw[:-1],"malformed":raw+b"{broken}\n","failed_terminal":raw.replace(b'"type":"turn.completed"',b'"type":"turn.failed"'),"multiple_turns":raw+raw}
for key,data in cases.items():
    p=testroot/(key+".jsonl")
    p.write_bytes(data)
    try: parse_events(p,0)
    except (ValueError,TypeError,UnicodeError): ok=True
    else: ok=False
    check("reject_"+key,ok)
# Reopen a copy of the prior actual state, no new model calls allowed.
shutil.copy2(lab/"pilot-state"/"flow_states.db",state/"flow_states.db")
shutil.copytree(original,state/liveid)
args=["--root",str(state),"--mode","live","--run-id",liveid]
rc,log=run("live_resume","pilot_flow.py",args)
j=json.loads((state/liveid/"summary.json").read_text(encoding="utf-8"))
check("live_resume_revalidated",rc==0 and "COMPLETED_EVIDENCE_VALIDATED" in log and j.get("status")=="LOCAL_PILOT_PASS" and "reason" not in j and j.get("recovery",{}).get("previous_reason")=="Reviewer verdict mismatch",exit=rc,original_thread_count=len(list(original.rglob("result.json"))),recovered_thread_count=len(list((state/liveid).rglob("result.json"))))
p=state/liveid/"backend-2"/"result.json"
bad=json.loads(p.read_text(encoding="utf-8"));bad["answer"]="TAMPERED";p.write_text(json.dumps(bad),encoding="utf-8")
rc,log=run("tamper_resume","pilot_flow.py",args)
check("tampered_completion_rejected",rc!=0 and ("mismatch" in log.lower() or "invalid" in log.lower()),exit=rc)
fid=str(uuid.uuid4())
args=["--root",str(state),"--mode","fixture","--run-id",fid]
rc,log=run("fresh_fixture","pilot_flow.py",args)
check("fresh_fixture",rc==0 and "COMPLETED_EVIDENCE_VALIDATED" in log,exit=rc,run_id=fid)
# Fault variant executes in its own state directory using existing verifier.
negative=testroot/"negative"
negative.mkdir()
for f in ("pilot_fault_fixture.py","pilot_checks.py","verify_faults.py"):
    shutil.copy2(src/f,negative/f)
rc,log=run("fault_suite","verify_faults.py",[str(negative)])
n=negative/"negative-evidence.json"
e=json.loads(n.read_text(encoding="utf-8")) if n.exists() else {}
check("negative_suite",rc==0 and len(e.get("checks",{}))==3 and all(c["pass"] for c in e["checks"].values()),exit=rc,evidence=e)
report={"scope":"review repair regression; original actual model streams replayed; new runs fixture-only; no new Codex requests or remote writes","source_base":"227d36b63d8e674dbfb206b6ce658d12bd112d99","source_sha256":{f:hashlib.sha256((src/f).read_bytes()).hexdigest() for f in ("pilot_checks.py","pilot_flow.py","pilot_fault_fixture.py","verify_faults.py")},"environment":{"python":sys.version.split()[0],"crewai":__import__("importlib.metadata",fromlist=["version"]).version("crewai"),"codex_original":"0.177.3"},"utc":datetime.now(timezone.utc).isoformat(),"checks":out}
(testroot/"report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
print("REGRESSION_RESULT",sum(x["pass"] for x in out.values()),"/",len(out),flush=True)
sys.exit(0 if all(x["pass"] for x in out.values()) else 2)
