import json, os, pathlib, subprocess, sys, uuid, hashlib
import portalocker
from datetime import datetime, timezone
lab=pathlib.Path(sys.argv[1]).resolve()
root=lab/"negative-state"
root.mkdir(exist_ok=True)
results={}
env=dict(os.environ,OTEL_SDK_DISABLED="true",CREWAI_DISABLE_TELEMETRY="true",PYTHONUTF8="1",CREWAI_STORAGE_DIR=str(root))
def run(name, run_id, fault="none"):
    cmd=[sys.executable,"-u",str(lab/"pilot_fault_fixture.py"),"--root",str(root),"--mode","fixture","--run-id",run_id,"--fault",fault]
    log=lab/(name+".log")
    with log.open("wb") as f:
        p=subprocess.run(cmd,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,env=env,timeout=75)
    return p.returncode, log.read_text(encoding="utf-8",errors="replace")
def record(name, ok, **kwargs):
    results[name]={"pass":bool(ok),**kwargs}
    print(name,json.dumps(results[name]),flush=True)
sid=str(uuid.uuid4())
rc,log=run("second-failure",sid,"second-failure")
summary=root/sid/"summary.json"
j=json.loads(summary.read_text()) if summary.exists() else {}
injected=j.get("fixture_injected_candidates")
review_inputs=j.get("review_inputs",[])
record("two_failures",rc==2 and j.get("status")=="BLOCKED" and j.get("reason")=="Two failures" and j.get("failures")==[{"attempt":1,"bad":["backend"]},{"attempt":2,"bad":["backend"]}] and not j.get("artifact_sha256") and injected=={"frontend":"ALPHA_17","backend":"INJECTED_SECOND_BAD","database":"GAMMA_43"} and len(review_inputs)==2 and review_inputs[1]==injected and j.get("roles",{}).get("backend",{}).get("answer")=="BETA_29" and j.get("review_2",{}).get("answer")=="FAIL:backend",exit=rc,run_id=sid,status=j.get("status"),failures=j.get("failures"),reason=j.get("reason"),fixture_injected_candidates=injected,review_inputs=review_inputs)
cid=str(uuid.uuid4())
rc,log=run("crash-after-intent",cid,"crash-after-intent")
r=root/cid/"backend-1"
intent=r/"intent.json"
before=intent.read_bytes() if intent.exists() else None
rc2,log2=run("crash-resume",cid)
record("unknown_result_fail_closed",rc==73 and rc2!=0 and before is not None and intent.read_bytes()==before and not (r/"result.json").exists() and "Unresolved prior operation" in log2,crash_exit=rc,resume_exit=rc2,run_id=cid,unknown_intent_preserved=bool(before),backend_result_exists=(r/"result.json").exists())
lid=str(uuid.uuid4())
with portalocker.Lock(str(root/"pilot.lock"),timeout=0,fail_when_locked=True):
    rc,log=run("duplicate-instance",lid)
record("single_instance",rc!=0 and not list((root/lid).rglob("result.json")),exit=rc,run_id=lid)
summary={"utc":datetime.now(timezone.utc).isoformat(),"scope":"fixture fault injection only; no GitHub or Slack writes","checks":results}
(lab/"negative-evidence.json").write_text(json.dumps(summary,indent=2),encoding="utf-8")
print("NEGATIVE_TESTS",sum(x["pass"] for x in results.values()),"/",len(results),flush=True)
sys.exit(0 if all(x["pass"] for x in results.values()) else 2)
