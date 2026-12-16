"""Real child-process termination / known-receipt recovery of the existing role chain.
Fixture only; never calls live models or GitHub/Slack.
"""
import hashlib,json,os,pathlib,subprocess,sys,tempfile,uuid
lab=pathlib.Path(__file__).parent
with tempfile.TemporaryDirectory(prefix="v14-recovery-") as td:
 root=pathlib.Path(td)
 env=dict(os.environ,CREWAI_STORAGE_DIR=str(root),OTEL_SDK_DISABLED="true",CREWAI_DISABLE_TELEMETRY="true",PYTHONUTF8="1")
 checks={}
 def ck(k,v):
  checks[k]=bool(v);print(k,checks[k],flush=True)
  if not v:raise AssertionError(k)
 def run(rid,*args):
  p=subprocess.run([sys.executable,"-u",str(lab/"role_chain.py"),"--root",str(root),"--run-id",rid,"--mode","fixture",*args],cwd=lab,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=90)
  (root/(rid+"-"+str(len(list(root.glob(rid+"-*.log"))))+".log")).write_bytes(p.stdout)
  if p.returncode not in (0,73): print(p.stdout.decode("utf-8",errors="replace")[-1600:],flush=True)
  return p.returncode
 def hashes(path):
  return {p.relative_to(path).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in path.rglob("result.json")}
 rid=str(uuid.uuid4());p=root/rid
 ck("real_exit_after_result",run(rid,"--fixture-stop","after-plan-result")==73 and len(hashes(p))==1)
 before=hashes(p)
 ck("known_result_resume",run(rid,"--resume")==0 and all(hashes(p).get(k)==v for k,v in before.items()))
 s=json.loads((p/"summary.json").read_text(encoding="utf-8"))
 ck("full_fixture_after_recovery",s["status"]=="LOCAL_ROLE_CHAIN_PASS" and s["professional_roles"]==10 and s["main_calls"]==0 and len(hashes(p))==11)
 done=hashes(p);art={x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in (p/"artifacts").iterdir()}
 ck("completed_reopen_no_dispatch",run(rid,"--resume")==0 and hashes(p)==done and {x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in (p/"artifacts").iterdir()}==art)
 f=p/"artifacts"/"index.html";f.write_text("tampered",encoding="utf-8")
 ck("artifact_tamper_fails_closed",run(rid,"--resume")!=0 and hashes(p)==done)
 rid2=str(uuid.uuid4());p2=root/rid2
 ck("real_exit_after_intent",run(rid2,"--fixture-stop","after-plan-intent")==73 and (p2/"roles"/"planner"/"intent.json").exists() and not hashes(p2))
 ck("unknown_intent_never_reissued",run(rid2,"--resume")!=0 and not hashes(p2))
 cfg=p2/"config.json";x=json.loads(cfg.read_text(encoding="utf-8"));x["mode"]="live";cfg.write_text(json.dumps(x),encoding="utf-8")
 ck("changed_configuration_rejected",run(rid2,"--resume")!=0 and not hashes(p2))
 print("RECOVERY_TESTS",sum(checks.values()),len(checks),flush=True)
