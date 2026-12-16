"""Verify the documented resume contract on copies of the round-three fixture states."""
import concurrent.futures,json,os,pathlib,shutil,subprocess,sys
from datetime import datetime,timezone
src=pathlib.Path(sys.argv[1]).resolve()
lab=pathlib.Path(sys.argv[2]).resolve()
sys.path.insert(0,str(src))
from pilot_checks import sha
original=lab/"round3-tests"
out=lab/"resume-contract-tests"
out.mkdir(exist_ok=False)
report=json.loads((original/"report.json").read_text(encoding="utf-8"))
cases=[("clean_resume","fixture_clean","none",True),("multi_resume","fixture_multi","frontend,database",True),
       ("wrong_policy_rejected","fixture_clean","backend",False)]
def check(spec):
    name,old,injection,expect_success=spec
    root=out/name
    shutil.copytree(original/old,root)
    rid=report["checks"][old]["run_id"]
    before={p.parent.name:sha(p) for p in (root/rid).glob("*/result.json")}
    cmd=[sys.executable,"-u",str(src/"pilot_flow.py"),"--root",str(root),"--mode","fixture","--run-id",rid,"--inject-roles",injection]
    env=dict(os.environ,OTEL_SDK_DISABLED="true",CREWAI_DISABLE_TELEMETRY="true",PYTHONUTF8="1",CREWAI_STORAGE_DIR=str(root))
    log=out/(name+".log")
    with log.open("wb") as f:
        proc=subprocess.run(cmd,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,env=env,timeout=90)
    text=log.read_text(encoding="utf-8",errors="replace")
    after={p.parent.name:sha(p) for p in (root/rid).glob("*/result.json")}
    accepted=proc.returncode==0 and "COMPLETED_EVIDENCE_VALIDATED" in text
    rejected=proc.returncode!=0 and "injection policy mismatch" in text
    ok=before==after and (accepted if expect_success else rejected)
    return name,{"pass":ok,"exit":proc.returncode,"run_id":rid,"injection":injection,"unchanged_records":before==after,"record_count":len(after),"log_sha256":sha(log)}
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    checks=dict(pool.map(check,cases))
result={"scope":"resume argument contract only; copies of completed fixtures, no new Codex calls","base":"155f9ec2f94fa6a2ea4af253bb8fa24c1418632f","source_sha256":{n:sha(src/n) for n in ("pilot_flow.py","pilot_checks.py","verify_resume_contract.py")},"utc":datetime.now(timezone.utc).isoformat(),"checks":checks}
(out/"report.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
print(json.dumps(result),flush=True)
sys.exit(0 if all(x["pass"] for x in checks.values()) else 2)
