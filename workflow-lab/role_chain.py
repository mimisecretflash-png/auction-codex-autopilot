"""V1.4 ten-role chain acceptance fixture. Isolated, offline sample; not business deployment."""
import argparse, concurrent.futures, hashlib, json, os, pathlib, shutil, sqlite3, subprocess, time, uuid
from contextlib import closing
from role_chain_checks import verify_artifacts, require_verdict
from pilot_checks import parse_events, load_result, sha

p=argparse.ArgumentParser()
p.add_argument("--root",required=True); p.add_argument("--run-id",required=True)
p.add_argument("--mode",choices=("fixture","live"),required=True); p.add_argument("--codex")
p.add_argument("--reuse-validated-run", help="Reuse only unchanged upstream role prompts from the previous local live sample")
p.add_argument("--resume",action="store_true",help="Resume only the same bound run; reuse verified role receipts, never reissue unresolved intents")
p.add_argument("--fixture-stop",choices=("after-plan-result","after-plan-intent"),help="Fixture-only abrupt exit, for recovery regression")
a=p.parse_args()
if a.mode=="live" and not a.codex: p.error("Explicit authenticated Codex executable required")
if a.fixture_stop and (a.mode!="fixture" or a.resume):p.error("Fixture interruption only on a new fixture")
root=pathlib.Path(a.root).resolve(); root.mkdir(exist_ok=True,parents=True)
os.environ["CREWAI_STORAGE_DIR"]=str(root)
os.environ["OTEL_SDK_DISABLED"]="true";os.environ["CREWAI_DISABLE_TELEMETRY"]="true"
from crewai.flow.flow import Flow,start,listen
from crewai.flow.persistence import persist,SQLiteFlowPersistence
import portalocker

rid=str(uuid.UUID(a.run_id)); run=root/rid
reuse=pathlib.Path(a.reuse_validated_run).resolve() if a.reuse_validated_run else None
reusable={"planner","plan-review","ui-ux","backend","database-funds","infrastructure","tester"}
if reuse is not None:
    if a.mode!="live" or reuse==run or reuse.parent!=root:
        p.error("Reuse requires a different live run under the same isolated root")
    prior=json.loads((reuse/"summary.json").read_text(encoding="utf-8"))
    if prior.get("mode")!="live" or prior.get("status")!="LOCAL_ROLE_CHAIN_PASS":
        p.error("Prior role chain was not a recorded local live success")
names=["data.json","deployment.json","index.html","schema.json"]
labels={"en":"Ready","km":"រួចរាល់","zh":"就绪"}
data={"id":1,"status":"READY","version":1}
schema={"table":"status_card","columns":["id","status","version"],"primary_key":"id"}
deploy={"runtime":"python-stdlib","network":False,"files":names}
design={"heading":"Status","language_labels":labels,"language_order":["km","en","zh"]}
assertions=["artifact_whitelist","offline_html","three_languages","api_contract","sqlite_roundtrip"]
plan={"target":"Offline status card","files":names,"prerequisites":["offline synthetic data","isolated workspace"],"commands":["python role_chain.py"],"completion":assertions}
html='<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Status</title></head><body><main><h1>Status</h1><p lang="km">រួចរាល់</p><p lang="en">Ready</p><p lang="zh">就绪</p></main></body></html>'
testplan={"assertions":assertions,"status":"READY"}
security={"verdict":"PASS","checks":["offline","no_script","no_credentials"]}
dbpath=root/"flow_states.db"
records=run/"roles"
expected_keys={"planner","plan-review","ui-ux","backend","database-funds","infrastructure","tester","frontend","integration","security","independent-review"}
accepted={}

def canonical(obj):return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(",",":"))
def ledger():
    conn=sqlite3.connect(dbpath.as_uri()+"?mode=rw",uri=True,timeout=30)
    conn.execute("PRAGMA synchronous=FULL")
    return conn

def seal(key,digest,receipt):
    with closing(ledger()) as conn,conn:
        changed=conn.execute("UPDATE role_chain_intents SET receipt_sha256=? WHERE run_id=? AND role_key=? AND prompt_sha256=? AND receipt_sha256 IS NULL",
                             (receipt,rid,key,digest)).rowcount
        if changed!=1:raise RuntimeError("Role ledger mismatch: "+key)

def validate(work,key,digest,receipt):
    intent=work/"intent.json";record=work/"result.json"
    if any(p.is_symlink() for p in work.iterdir()):raise RuntimeError("Role evidence symlink")
    if intent.exists() and not record.is_file():raise RuntimeError("Unresolved operation: "+key)
    if not intent.is_file() or not record.is_file():raise RuntimeError("Incomplete role receipt: "+key)
    if json.loads(intent.read_text(encoding="utf-8"))!={"key":key,"mode":a.mode,"prompt_sha256":digest}:
        raise RuntimeError("Recorded prompt changed: "+key)
    actual=sha(record)
    if receipt is not None and actual!=receipt:raise RuntimeError("Recorded receipt changed: "+key)
    result=load_result(work,key,a.mode)
    return result,actual

def preflight(config_hash):
    with closing(ledger()) as conn,conn:
        conn.execute("BEGIN")
        registration=conn.execute("SELECT config_sha256 FROM role_chain_runs WHERE run_id=?",(rid,)).fetchone()
        if registration is None:raise RuntimeError("Missing run registration")
        if registration!=(config_hash,):raise RuntimeError("Resume configuration mismatch")
        entries={key:(digest,receipt) for key,digest,receipt in conn.execute(
            "SELECT role_key,prompt_sha256,receipt_sha256 FROM role_chain_intents WHERE run_id=?",(rid,))}
    if records.is_symlink():raise RuntimeError("Role directory is a symlink")
    if not records.is_dir():raise RuntimeError("Missing roles directory")
    directories=set()
    for work in records.iterdir():
        if work.name not in expected_keys or work.is_symlink() or not work.is_dir():raise RuntimeError("Unexpected role directory")
        directories.add(work.name)
    if directories!=set(entries):raise RuntimeError("Role ledger directory mismatch")
    pending=[]
    for key,(digest,receipt) in entries.items():
        _,actual=validate(records/key,key,digest,receipt)
        if receipt is None:pending.append((key,digest,actual))
        accepted[key]=(digest,actual)
    for key,digest,actual in pending:seal(key,digest,actual)

def role(key,job,payload,want,exact=True):
    work=records/key
    prompt=("You are the "+job+" role in an isolated offline synthetic workflow acceptance test. "
            "Use only the provided sample data; do not use tools, files, external resources or network. "
            "Return a single valid JSON value with no prose or markdown. "+payload)
    digest=hashlib.sha256(prompt.encode()).hexdigest()
    intent=work/"intent.json"; record=work/"result.json"
    reused_from=None
    if key in accepted:
        recorded,receipt=accepted[key]
        if recorded!=digest:raise RuntimeError("Recorded prompt changed: "+key)
        result,_=validate(work,key,digest,receipt)
        if reuse is not None and key in reusable:
            previous,_=validate(reuse/"roles"/key,key,digest,receipt)
            if result!=previous or previous!=prior["roles"][key]["record"]:
                raise RuntimeError("Prior role evidence mismatch: "+key)
            reused_from=reuse.name
    else:
        with closing(ledger()) as conn,conn:
            conn.execute("INSERT INTO role_chain_intents(run_id,role_key,prompt_sha256) VALUES(?,?,?)",(rid,key,digest))
        work.mkdir()
    if key not in accepted and reuse is not None and key in reusable:
        old=reuse/"roles"/key
        old_intent=json.loads((old/"intent.json").read_text(encoding="utf-8"))
        if old_intent.get("prompt_sha256")!=digest:
            raise RuntimeError("Upstream prompt changed; no reuse: "+key)
        previous=load_result(old,key,a.mode)
        if previous!=prior["roles"][key]["record"]:
            raise RuntimeError("Prior role evidence mismatch: "+key)
        for filename in ("intent.json","events.jsonl","stderr.log","result.json"):
            with (old/filename).open("rb") as src,(work/filename).open("xb") as dst:
                shutil.copyfileobj(src,dst);dst.flush();os.fsync(dst.fileno())
        reused_from=reuse.name
        result,receipt=validate(work,key,digest,sha(old/"result.json"))
        if result!=previous:raise RuntimeError("Prior role evidence mismatch: "+key)
        seal(key,digest,receipt)
    elif key not in accepted:
        with intent.open("x",encoding="utf-8") as f:
            json.dump({"key":key,"mode":a.mode,"prompt_sha256":digest},f);f.flush();os.fsync(f.fileno())
        if a.fixture_stop=="after-plan-intent" and key=="planner":os._exit(73)
        begin=time.time()
        if a.mode=="fixture":
            time.sleep(.25)
            result={"answer":canonical(want),"thread_id":"fixture-"+key,"source":"fixture","exit":0,"begin":begin,"end":time.time()}
        else:
            out=work/"events.jsonl";err=work/"stderr.log"
            cmd=[a.codex,"-a","never","-s","read-only","exec","--skip-git-repo-check","--ephemeral","--json","-C",str(work),prompt]
            with out.open("wb") as o,err.open("wb") as e:
                proc=subprocess.run(cmd,cwd=work,stdin=subprocess.DEVNULL,stdout=o,stderr=e,timeout=90)
            answer,thread=parse_events(out,proc.returncode)
            result={"answer":answer,"thread_id":thread,"source":"codex","exit":proc.returncode,"begin":begin,"end":time.time(),"events_sha256":sha(out),"stderr_sha256":sha(err)}
        tmp=record.with_suffix(".tmp")
        with tmp.open("x",encoding="utf-8") as f:
            json.dump(result,f,ensure_ascii=False);f.flush();os.fsync(f.fileno())
        os.replace(tmp,record)
        if a.fixture_stop=="after-plan-result" and key=="planner":os._exit(73)
        result,receipt=validate(work,key,digest,None)
        seal(key,digest,receipt)
    value=json.loads(result["answer"])
    if exact and value!=want:raise ValueError("Role contract failed: "+key)
    return {"value":value,"record":result,"reused_from":reused_from}

class Chain(Flow):
    @start()
    def planning(self):
        # A bound resume reconstructs state from immutable accepted receipts.
        # No saved verdict is trusted in place of revalidating its inputs.
        if self.state.get("phase") and not a.resume:raise RuntimeError("Existing chain state: no blind replay; inspect evidence")
        for stale in ("status","reason","hashes","checks","security_gate","final_gate","professional_roles"):
            self.state.pop(stale,None)
        self.state.update({"phase":"PLANNING","mode":a.mode,"roles":{},"main_calls":0})
        self.state["roles"]["planner"]=role("planner","project planner","Produce a five-element card for this exact fixed fixture, using: "+canonical(plan),plan)
        self.state["roles"]["plan-review"]=role("plan-review","independent plan reviewer","Compare frozen card and proposed card. Frozen: "+canonical(plan)+". Proposed: "+canonical(self.state["roles"]["planner"]["value"])+'. If identical return {"verdict":"PASS"}; otherwise {"verdict":"FAIL"}.',{"verdict":"PASS"})
        self.state["phase"]="PLANNED";print("PLAN_REVIEW_PASS",flush=True)
    @listen(planning)
    def implement(self):
        specs={
            "ui-ux":("UI designer","Return the specified accessible layout and exact synthetic locale labels: "+canonical(design),design),
            "backend":("backend engineer","Return the fixed local API response contract: "+canonical(data),data),
            "database-funds":("database engineer","Return the fixed in-memory database schema contract (no real funds): "+canonical(schema),schema),
            "infrastructure":("infrastructure engineer","Return the offline deployment manifest: "+canonical(deploy),deploy),
            "tester":("test engineer","Return the frozen test plan and expected response: "+canonical(testplan),testplan)}
        def one(key):
            job,payload,want=specs[key];return key,role(key,job,payload,want)
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool: parallel=dict(pool.map(one,specs))
        self.state["roles"].update(parallel)
        records=[v["record"] for v in parallel.values()]
        overlap=min(v["end"] for v in records)-max(v["begin"] for v in records)
        if overlap<=0:raise RuntimeError("No overlapping specialist calls")
        self.state["overlap_s"]=round(overlap,4)
        self.state["roles"]["frontend"]=role("frontend","frontend engineer","Build a complete balanced HTML status card beginning with exactly one <!doctype html>, one h1 Status and exactly three p elements containing only direct text with unique lang attributes and exact labels (no nested elements or duplicate attributes): "+canonical(labels)+". Use only html/head/meta charset/title/body/main/h1/p/span/div, no styles, scripts, links or other attributes. Return an object with sole key html and the complete HTML string.",{"html":html},False)
        self.state["phase"]="CANDIDATES";print("SPECIALISTS_DONE",flush=True)
    @listen(implement)
    def integrate(self):
        rs=self.state["roles"]
        if set(rs["frontend"]["value"])!={"html"} or not isinstance(rs["frontend"]["value"]["html"],str):raise ValueError("Frontend output schema")
        want={"files":names,"verdict":"INTEGRATE"}
        self.state["roles"]["integration"]=role("integration","engineering integration owner","Check the proposed four offline files and return exact manifest if their fixed contracts fit: "+canonical({"data":rs["backend"]["value"],"schema":rs["database-funds"]["value"],"deployment":rs["infrastructure"]["value"],"html":rs["frontend"]["value"]})+". Manifest: "+canonical(want),want)
        target=run/"artifacts"
        if target.is_symlink():raise RuntimeError("Artifact directory is a symlink")
        target.mkdir(exist_ok=a.resume)
        contents={filename:canonical(rs[key]["value"]) for filename,key in (("data.json","backend"),("schema.json","database-funds"),("deployment.json","infrastructure"))}
        contents["index.html"]=rs["frontend"]["value"]["html"]
        if any(p.name not in contents or p.is_symlink() or not p.is_file() for p in target.iterdir()):
            raise RuntimeError("Unexpected artifact entry")
        for filename,value in contents.items():
            path=target/filename
            if path.exists():
                if not a.resume or path.read_bytes()!=value.encode("utf-8"):raise RuntimeError("Recorded artifact differs: "+filename)
            else:
                # Reconstruct a missing deterministic output only from verified receipts.
                with path.open("xb") as f:f.write(value.encode("utf-8"));f.flush();os.fsync(f.fileno())
        self.state["hashes"],self.state["checks"]=verify_artifacts(target,names,labels,data,schema,deploy)
        self.state["phase"]="TEST_PASS";print("REAL_ARTIFACT_TEST_PASS",flush=True)
    @listen(integrate)
    def review(self):
        target=run/"artifacts"
        files={n:(target/n).read_text(encoding="utf-8") for n in names}
        self.state["roles"]["security"]=role("security","independent security reviewer","Inspect these synthetic offline artifacts for script/network/credential use. If safe return "+canonical(security)+" otherwise return a FAIL verdict. Artifacts: "+canonical(files),security,False)
        self.state["security_gate"]=require_verdict("security",self.state["roles"]["security"]["value"],security)
        final={"verdict":"PASS","checks":assertions}
        self.state["roles"]["independent-review"]=role("independent-review","independent final acceptance reviewer","Compare artifact values to frozen requirement and actual deterministic test results. Requirements: "+canonical({"labels":labels,"data":data,"schema":schema,"deploy":deploy})+". Artifacts: "+canonical(files)+". Actual checks: "+canonical(self.state["checks"])+". If all match return "+canonical(final)+" otherwise return FAIL verdict.",final,False)
        self.state["final_gate"]=require_verdict("independent-review",self.state["roles"]["independent-review"]["value"],final)
        records=[v["record"] for v in self.state["roles"].values()]
        if len(records)!=11 or len(set(v["thread_id"] for v in records))!=11:raise RuntimeError("Separate role sessions required")
        hashes,checks=verify_artifacts(target,names,labels,data,schema,deploy)
        if hashes!=self.state["hashes"] or checks!=self.state["checks"]:raise RuntimeError("Artifact changed after review")
        self.state.update({"phase":"LOCAL_ROLE_CHAIN_PASS","status":"LOCAL_ROLE_CHAIN_PASS","professional_roles":10})
        print("LOCAL_ROLE_CHAIN_PASS",flush=True)
        return self.state

with portalocker.Lock(str(root/"pilot.lock"),timeout=0,fail_when_locked=True):
    config={"run_id":rid,"mode":a.mode,"source_sha256":sha(__file__),"check_source_sha256":sha(pathlib.Path(__file__).with_name("role_chain_checks.py")),"parser_sha256":sha(pathlib.Path(__file__).with_name("pilot_checks.py")),"codex":a.codex,"reuse":str(reuse) if reuse else None}
    config_hash=hashlib.sha256(canonical(config).encode()).hexdigest()
    if run.is_symlink():raise SystemExit("Run is a symlink")
    cp=run/"config.json"
    if a.resume:
        if not cp.is_file() or cp.is_symlink() or json.loads(cp.read_text(encoding="utf-8"))!=config:
            raise SystemExit("Resume configuration mismatch")
        if not dbpath.is_file() or dbpath.is_symlink():raise SystemExit("Missing independent run ledger")
        try:preflight(config_hash)
        except (sqlite3.Error,RuntimeError) as exc:raise SystemExit(str(exc))
    else:
        if run.exists():raise SystemExit("Run directory already exists; use bound --resume or inspect evidence")
        if dbpath.is_symlink():raise SystemExit("Run ledger is a symlink")
        with closing(sqlite3.connect(dbpath,timeout=30)) as conn,conn:
            conn.execute("PRAGMA synchronous=FULL")
            conn.execute("BEGIN IMMEDIATE")
            conn.execute("CREATE TABLE IF NOT EXISTS role_chain_runs(run_id TEXT PRIMARY KEY,config_sha256 TEXT NOT NULL)")
            conn.execute("CREATE TABLE IF NOT EXISTS role_chain_intents(run_id TEXT NOT NULL,role_key TEXT NOT NULL,prompt_sha256 TEXT NOT NULL,receipt_sha256 TEXT,PRIMARY KEY(run_id,role_key))")
            conn.execute("INSERT INTO role_chain_runs(run_id,config_sha256) VALUES(?,?)",(rid,config_hash))
            if conn.execute("SELECT 1 FROM role_chain_intents WHERE run_id=?",(rid,)).fetchone():
                raise SystemExit("Existing role ledger entries")
        run.mkdir()
        records.mkdir()
        with cp.open("x",encoding="utf-8") as f:json.dump(config,f,ensure_ascii=False);f.flush();os.fsync(f.fileno())
    Chain=persist(persistence=SQLiteFlowPersistence(str(dbpath)))(Chain)
    flow=Chain()
    try:
        flow.kickoff(inputs={"id":rid})
        result=dict(flow.state)
    except Exception as exc:
        result=dict(flow.state);result.update({"status":"BLOCKED","reason":str(exc)})
    if result.get("status")!="LOCAL_ROLE_CHAIN_PASS":
        result.setdefault("reason","Missing complete terminal verdict")
        result["status"]="BLOCKED"
    result.update({"run_id":rid,"scope":"isolated artifact fixture, not business, remote merge or full V1.4","source_sha256":sha(__file__),"check_source_sha256":sha(pathlib.Path(__file__).with_name("role_chain_checks.py")),"reused_roles":sorted(k for k,v in result.get("roles",{}).items() if v.get("reused_from"))})
    tmp=run/"summary.tmp"
    with tmp.open("w",encoding="utf-8") as f:json.dump(result,f,indent=2,ensure_ascii=False);f.flush();os.fsync(f.fileno())
    os.replace(tmp,run/"summary.json")
print(json.dumps({k:result.get(k) for k in ("status","phase","professional_roles","overlap_s","main_calls","reason","run_id")},ensure_ascii=False),flush=True)
raise SystemExit(0 if result.get("status")=="LOCAL_ROLE_CHAIN_PASS" else 2)
