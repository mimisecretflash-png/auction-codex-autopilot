"""V1.4 ten-role chain acceptance fixture. Isolated, offline sample; not business deployment."""
import argparse, concurrent.futures, hashlib, json, os, pathlib, sqlite3, subprocess, time, uuid
from html.parser import HTMLParser
from pilot_checks import parse_events, load_result, sha

p=argparse.ArgumentParser()
p.add_argument("--root",required=True); p.add_argument("--run-id",required=True)
p.add_argument("--mode",choices=("fixture","live"),required=True); p.add_argument("--codex")
a=p.parse_args()
if a.mode=="live" and not a.codex: p.error("Explicit authenticated Codex executable required")
root=pathlib.Path(a.root).resolve(); root.mkdir(exist_ok=True,parents=True)
os.environ["CREWAI_STORAGE_DIR"]=str(root)
os.environ["OTEL_SDK_DISABLED"]="true";os.environ["CREWAI_DISABLE_TELEMETRY"]="true"
from crewai.flow.flow import Flow,start,listen
from crewai.flow.persistence import persist,SQLiteFlowPersistence
import portalocker

rid=str(uuid.UUID(a.run_id)); run=root/rid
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
db=SQLiteFlowPersistence(str(root/"flow_states.db"))

def canonical(obj):return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(",",":"))
def role(key,job,payload,want,exact=True):
    work=run/"roles"/key;work.mkdir(parents=True,exist_ok=True)
    prompt=("You are the "+job+" role in an isolated offline synthetic workflow acceptance test. "
            "Use only the provided sample data; do not use tools, files, external resources or network. "
            "Return a single valid JSON value with no prose or markdown. "+payload)
    digest=hashlib.sha256(prompt.encode()).hexdigest()
    intent=work/"intent.json"; record=work/"result.json"
    if record.exists():
        if json.loads(intent.read_text(encoding="utf-8")).get("prompt_sha256")!=digest:
            raise RuntimeError("Recorded prompt changed: "+key)
        result=load_result(work,key,a.mode)
    else:
        if intent.exists():raise RuntimeError("Unresolved operation: "+key)
        with intent.open("x",encoding="utf-8") as f:
            json.dump({"key":key,"mode":a.mode,"prompt_sha256":digest},f);f.flush();os.fsync(f.fileno())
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
    value=json.loads(result["answer"])
    if exact and value!=want:raise ValueError("Role contract failed: "+key)
    return {"value":value,"record":result}

class CardParser(HTMLParser):
    allowed={"html","head","meta","title","body","main","h1","p","span","div"}
    void={"meta"}
    def __init__(self):
        super().__init__(convert_charrefs=True);self.stack=[];self.text={};self.heading=[];self.current=None
    def handle_decl(self,decl):
        if decl.lower()!="doctype html":raise ValueError("Unexpected declaration")
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if tag not in self.allowed or set(attrs)-({"lang"} if tag in {"html","p"} else {"charset"} if tag=="meta" else set()):
            raise ValueError("Unsafe HTML")
        if tag=="p":
            lang=attrs.get("lang")
            if lang not in labels or lang in self.text:raise ValueError("Language mismatch")
            self.text[lang]="";self.current=lang
        if tag not in self.void:self.stack.append(tag)
    def handle_endtag(self,tag):
        if not self.stack or self.stack.pop()!=tag:raise ValueError("Unbalanced HTML")
        if tag=="p":self.current=None
    def handle_data(self,text):
        if self.current:self.text[self.current]+=text
        if self.stack and self.stack[-1]=="h1":self.heading.append(text)
    def handle_startendtag(self,tag,attrs):
        if tag not in self.void:raise ValueError("Unexpected self-close")
        self.handle_starttag(tag,attrs)
def verify_artifacts(target):
    if sorted(x.name for x in target.iterdir())!=names:raise ValueError("File whitelist failed")
    d=json.loads((target/"data.json").read_text(encoding="utf-8"))
    s=json.loads((target/"schema.json").read_text(encoding="utf-8"))
    q=json.loads((target/"deployment.json").read_text(encoding="utf-8"))
    if d!=data or s!=schema or q!=deploy:raise ValueError("Artifact contract mismatch")
    h=CardParser();h.feed((target/"index.html").read_text(encoding="utf-8"));h.close()
    if h.stack or h.text!=labels or "".join(h.heading)!="Status":raise ValueError("Card semantics failed")
    with sqlite3.connect(":memory:") as con:
        con.execute("CREATE TABLE status_card (id INTEGER PRIMARY KEY, status TEXT NOT NULL, version INTEGER NOT NULL)")
        con.execute("INSERT INTO status_card VALUES (?,?,?)",(d["id"],d["status"],d["version"]))
        if con.execute("SELECT id,status,version FROM status_card").fetchone()!=(1,"READY",1):raise ValueError("SQLite roundtrip failed")
    return {n:sha(target/n) for n in names}

@persist(persistence=db)
class Chain(Flow):
    @start()
    def planning(self):
        if self.state.get("phase"):raise RuntimeError("Existing chain state: no blind replay; inspect evidence")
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
        self.state["roles"]["frontend"]=role("frontend","frontend engineer","Build a complete balanced HTML status card with one h1 Status and exactly three p elements with lang attributes and exact labels: "+canonical(labels)+". Use only html/head/meta charset/title/body/main/h1/p/span/div, no styles, scripts, links or other attributes. Return an object with sole key html and the complete HTML string.",{"html":html},False)
        self.state["phase"]="CANDIDATES";print("SPECIALISTS_DONE",flush=True)
    @listen(implement)
    def integrate(self):
        rs=self.state["roles"]
        if set(rs["frontend"]["value"])!={"html"} or not isinstance(rs["frontend"]["value"]["html"],str):raise ValueError("Frontend output schema")
        want={"files":names,"verdict":"INTEGRATE"}
        self.state["roles"]["integration"]=role("integration","engineering integration owner","Check the proposed four offline files and return exact manifest if their fixed contracts fit: "+canonical({"data":rs["backend"]["value"],"schema":rs["database-funds"]["value"],"deployment":rs["infrastructure"]["value"],"html":rs["frontend"]["value"]})+". Manifest: "+canonical(want),want)
        target=run/"artifacts";target.mkdir(exist_ok=False)
        for filename,key in (("data.json","backend"),("schema.json","database-funds"),("deployment.json","infrastructure")):
            (target/filename).write_text(canonical(rs[key]["value"]),encoding="utf-8")
        (target/"index.html").write_text(rs["frontend"]["value"]["html"],encoding="utf-8")
        self.state["hashes"]=verify_artifacts(target)
        self.state["checks"]={k:True for k in assertions}
        self.state["phase"]="TEST_PASS";print("REAL_ARTIFACT_TEST_PASS",flush=True)
    @listen(integrate)
    def review(self):
        target=run/"artifacts"
        files={n:(target/n).read_text(encoding="utf-8") for n in names}
        self.state["roles"]["security"]=role("security","independent security reviewer","Inspect these synthetic offline artifacts for script/network/credential use. If safe return "+canonical(security)+" otherwise return a FAIL verdict. Artifacts: "+canonical(files),security)
        final={"verdict":"PASS","checks":assertions}
        self.state["roles"]["independent-review"]=role("independent-review","independent final acceptance reviewer","Compare artifact values to frozen requirement and actual deterministic test results. Requirements: "+canonical({"labels":labels,"data":data,"schema":schema,"deploy":deploy})+". Artifacts: "+canonical(files)+". Actual checks: "+canonical(self.state["checks"])+". If all match return "+canonical(final)+" otherwise return FAIL verdict.",final)
        records=[v["record"] for v in self.state["roles"].values()]
        if len(records)!=11 or len(set(v["thread_id"] for v in records))!=11:raise RuntimeError("Separate role sessions required")
        if verify_artifacts(target)!=self.state["hashes"]:raise RuntimeError("Artifact changed after review")
        self.state.update({"phase":"LOCAL_ROLE_CHAIN_PASS","status":"LOCAL_ROLE_CHAIN_PASS","professional_roles":10})
        print("LOCAL_ROLE_CHAIN_PASS",flush=True)
        return self.state

with portalocker.Lock(str(root/"pilot.lock"),timeout=0,fail_when_locked=True):
    if run.exists():raise SystemExit("Run directory already exists; preserve and inspect; do not reissue")
    run.mkdir()
    flow=Chain()
    try:
        flow.kickoff(inputs={"id":rid})
        result=dict(flow.state)
    except Exception as exc:
        result=dict(flow.state);result.update({"status":"BLOCKED","reason":str(exc)})
    result.update({"run_id":rid,"scope":"isolated artifact fixture, not business, remote merge or full V1.4","source_sha256":sha(__file__)})
    (run/"summary.json").write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf-8")
print(json.dumps({k:result.get(k) for k in ("status","phase","professional_roles","overlap_s","main_calls","reason","run_id")},ensure_ascii=False),flush=True)
raise SystemExit(0 if result.get("status")=="LOCAL_ROLE_CHAIN_PASS" else 2)
