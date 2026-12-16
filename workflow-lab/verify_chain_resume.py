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
 def run(rid,*args,reason=None):
  p=subprocess.run([sys.executable,"-u",str(lab/"role_chain.py"),"--root",str(root),"--run-id",rid,"--mode","fixture",*args],cwd=lab,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=90)
  (root/(rid+"-"+str(len(list(root.glob(rid+"-*.log"))))+".log")).write_bytes(p.stdout)
  if p.returncode not in (0,73): print(p.stdout.decode("utf-8",errors="replace")[-1600:],flush=True)
  if reason is not None and (p.returncode!=1 or reason not in p.stdout.decode("utf-8",errors="replace").splitlines()):
   raise AssertionError(reason)
  return p.returncode
 def hashes(path):
  return {p.relative_to(path).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in path.rglob("result.json")}
 def missing_directory(rid,path,name,reason):
  base=root/rid;held=base/"held-evidence"
  original=hashes(base)
  path.rename(held)
  try:
   before=hashes(base)
   ck(name,run(rid,"--resume",reason=reason)!=0 and not path.exists() and hashes(base)==before)
  finally:
   if not path.exists():held.rename(path)
  if hashes(base)!=original:raise AssertionError(name)
 rid=str(uuid.uuid4());p=root/rid
 ck("real_exit_after_result",run(rid,"--fixture-stop","after-plan-result")==73 and len(hashes(p))==1)
 before=hashes(p)
 ck("known_result_resume",run(rid,"--resume")==0 and all(hashes(p).get(k)==v for k,v in before.items()))
 s=json.loads((p/"summary.json").read_text(encoding="utf-8"))
 ck("full_fixture_after_recovery",s["status"]=="LOCAL_ROLE_CHAIN_PASS" and s["professional_roles"]==10 and s["main_calls"]==0 and len(hashes(p))==11)
 done=hashes(p);art={x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in (p/"artifacts").iterdir()}
 ck("completed_reopen_no_dispatch",run(rid,"--resume")==0 and hashes(p)==done and {x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in (p/"artifacts").iterdir()}==art)
 cfg=p/"config.json";original=cfg.read_bytes()
 try:
  x=json.loads(original);x["codex"]="fixture-only";cfg.write_text(json.dumps(x),encoding="utf-8")
  ck("completed_configuration_rejected",run(rid,"--resume",reason="Resume configuration mismatch")!=0 and hashes(p)==done)
  ck("registered_configuration_bound",run(rid,"--resume","--codex","fixture-only",reason="Resume configuration mismatch")!=0 and hashes(p)==done)
 finally:
  cfg.write_bytes(original)
 missing_directory(rid,p/"roles"/"planner","missing_completed_role_rejected","Role ledger directory mismatch")
 missing_directory(rid,p/"roles","missing_completed_roles_rejected","Missing roles directory")
 ledger=root/"flow_states.db";held_ledger=root/"held-flow-states.db"
 ledger.rename(held_ledger)
 try:
  ck("missing_independent_ledger_rejected",run(rid,"--resume",reason="Missing independent run ledger")!=0 and not ledger.exists() and hashes(p)==done)
 finally:
  if not ledger.exists():held_ledger.rename(ledger)
 f=p/"artifacts"/"index.html";f.write_text("tampered",encoding="utf-8")
 ck("artifact_tamper_fails_closed",run(rid,"--resume")!=0 and hashes(p)==done)
 rid2=str(uuid.uuid4());p2=root/rid2
 ck("real_exit_after_intent",run(rid2,"--fixture-stop","after-plan-intent")==73 and (p2/"roles"/"planner"/"intent.json").exists() and not hashes(p2))
 missing_directory(rid2,p2/"roles"/"planner","missing_pending_role_rejected","Role ledger directory mismatch")
 missing_directory(rid2,p2/"roles","missing_pending_roles_rejected","Missing roles directory")
 ck("unknown_intent_never_reissued",run(rid2,"--resume")!=0 and not hashes(p2))
 cfg=p2/"config.json";x=json.loads(cfg.read_text(encoding="utf-8"));x["mode"]="live";cfg.write_text(json.dumps(x),encoding="utf-8")
 ck("changed_configuration_rejected",run(rid2,"--resume",reason="Resume configuration mismatch")!=0 and not hashes(p2))
 print("RECOVERY_TESTS",sum(checks.values()),len(checks),flush=True)
