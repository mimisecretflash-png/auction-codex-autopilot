"""Role-chain regression: keep historical evidence, reuse validated unchanged upstream calls."""
import json,os,pathlib,shutil,subprocess,sys,uuid,hashlib
from datetime import datetime,timezone
src=pathlib.Path(sys.argv[1]).resolve()
lab=pathlib.Path(sys.argv[2]).resolve()
codex=sys.argv[3]
sys.path.insert(0,str(src))
from role_chain_checks import verify_artifacts,require_verdict
from pilot_checks import sha,load_result
out=lab/"role-chain-repair"
out.mkdir(exist_ok=False)
state=lab/"role-chain-state"
old_fixture=state/"5ec974be-8532-4a0a-b6e9-3d9d1f0f1d6d"
old_live=state/"d17a6721-3d34-4a99-ad60-45ac782e6ad8"
names=["data.json","deployment.json","index.html","schema.json"]
labels={"en":"Ready","km":"រួចរាល់","zh":"就绪"}
data={"id":1,"status":"READY","version":1}
schema={"table":"status_card","columns":["id","status","version"],"primary_key":"id"}
deploy={"runtime":"python-stdlib","network":False,"files":names}
assertions=["artifact_whitelist","offline_html","three_languages","api_contract","sqlite_roundtrip"]
checks={}
def rec(name,passed,**meta):
    checks[name]={"pass":bool(passed),**meta}
    (out/"progress.json").write_text(json.dumps(checks,indent=2,ensure_ascii=False),encoding="utf-8")
    print(name,json.dumps(checks[name],ensure_ascii=False),flush=True)
def verify(target):return verify_artifacts(target,names,labels,data,schema,deploy)
hashes,positive=verify(old_fixture/"artifacts")
rec("separate_actual_assertions",set(positive)==set(assertions) and all(positive.values()),checks=positive,hashes=hashes)
try:verify(old_live/"artifacts")
except ValueError as e:rec("old_missing_doctype_rejected","offline_html" in str(e),reason=str(e))
else:rec("old_missing_doctype_rejected",False)
def negative(name,edit,want):
    target=out/name
    shutil.copytree(old_fixture/"artifacts",target)
    edit(target)
    try:verify(target)
    except ValueError as e:rec(name,want in str(e),reason=str(e))
    else:rec(name,False)
def html_edit(transform):
    def edit(target):
        p=target/"index.html";p.write_text(transform(p.read_text(encoding="utf-8")),encoding="utf-8")
    return edit
negative("duplicate_doctype",html_edit(lambda s:"<!doctype html>"+s),"offline_html")
negative("duplicate_attribute",html_edit(lambda s:s.replace('lang="km"','lang="km" lang="km"')),"Duplicate attribute")
negative("nested_paragraph",html_edit(lambda s:s.replace(labels["km"],"<span>"+labels["km"]+"</span>")),"Nested element")
negative("script_rejected",html_edit(lambda s:s.replace("</body>","<script>bad</script></body>")),"Unsafe HTML")
negative("wrong_language",html_edit(lambda s:s.replace(labels["zh"],"WRONG")),"three_languages")
negative("extra_file",lambda p:(p/"extra.txt").write_text("extra"),"artifact_whitelist")
negative("bad_api_contract",lambda p:(p/"data.json").write_text('{"id":1,"status":"BAD","version":1}'),"api_contract")
for key,want in (("security",{"verdict":"PASS","checks":["offline","no_script","no_credentials"]}),("independent-review",{"verdict":"PASS","checks":assertions})):
    try:require_verdict(key,{"verdict":"FAIL"},want)
    except ValueError as e:rec(key+"_fail_blocks",key in str(e),reason=str(e))
    else:rec(key+"_fail_blocks",False)
if not all(x["pass"] for x in checks.values()):raise SystemExit("Negative checks failed; do not dispatch")
def flow(mode,reuse=None):
    rid=str(uuid.uuid4())
    log=out/(mode+".log")
    cmd=[sys.executable,"-u",str(src/"role_chain.py"),"--root",str(state),"--run-id",rid,"--mode",mode]
    if mode=="live":cmd+=["--codex",codex,"--reuse-validated-run",str(reuse)]
    env=dict(os.environ,PYTHONUTF8="1",OTEL_SDK_DISABLED="true",CREWAI_DISABLE_TELEMETRY="true")
    with log.open("wb") as f:r=subprocess.run(cmd,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,env=env,timeout=240)
    path=state/rid/"summary.json"
    j=json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    good=r.returncode==0 and j.get("status")=="LOCAL_ROLE_CHAIN_PASS" and j.get("security_gate") is True and j.get("final_gate") is True and set(j.get("checks",{}))==set(assertions) and all(j["checks"].values())
    if good:
        h,c=verify(state/rid/"artifacts")
        good=h==j["hashes"] and c==j["checks"]
    if mode=="live" and good:
        old=json.loads((old_live/"summary.json").read_text(encoding="utf-8"))
        reused={"planner","plan-review","ui-ux","backend","database-funds","infrastructure","tester"}
        fresh=set(j["roles"])-reused
        good=set(j.get("reused_roles",[]))==reused and fresh=={"frontend","integration","security","independent-review"}
        for key in j["roles"]:
            record=load_result(state/rid/"roles"/key,key,"live")
            good=good and record==j["roles"][key]["record"]
            if key in reused:good=good and record==old["roles"][key]["record"]
            else:good=good and record["thread_id"]!=old["roles"][key]["record"]["thread_id"]
    rec(mode+"_chain",good,exit=r.returncode,run_id=rid,summary_sha256=sha(path) if path.exists() else None,log_sha256=sha(log),role_count=j.get("professional_roles"),reused_roles=j.get("reused_roles"),checks=j.get("checks"),reason=j.get("reason"))
    return good
if not flow("fixture"):raise SystemExit("Fixture failed")
if not flow("live",old_live):raise SystemExit("Targeted live repair blocked; preserve evidence")
result={"scope":"isolated role-chain repair; seven unchanged upstream actual responses reused, four fresh downstream Codex calls; no production or remote writes","base":"90c358bad2f525e82da4e741842528680884d2b6","source_sha256":{n:sha(src/n) for n in ("role_chain.py","role_chain_checks.py","verify_role_chain_repair.py","pilot_checks.py")},"utc":datetime.now(timezone.utc).isoformat(),"checks":checks}
(out/"report.json").write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf-8")
print("ROLE_CHAIN_REPAIR",sum(x["pass"] for x in checks.values()),"/",len(checks),flush=True)
sys.exit(0 if all(x["pass"] for x in checks.values()) else 2)
