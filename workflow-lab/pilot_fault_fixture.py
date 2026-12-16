"""V1.4 isolated Flow pilot. No production, GitHub writes, or model-generated code execution."""
import os
os.environ["OTEL_SDK_DISABLED"] = "true"
os.environ["CREWAI_DISABLE_TELEMETRY"] = "true"
import argparse
import concurrent.futures
import hashlib
import json
import pathlib
import re
import subprocess
import time
import uuid
from pilot_checks import parse_events, load_result, validate_completed, sha

from crewai.flow.flow import Flow, start, listen
from crewai.flow.persistence import persist, SQLiteFlowPersistence

parser = argparse.ArgumentParser()
parser.add_argument("--root", required=True)
parser.add_argument("--mode", choices=("fixture", "live"), required=True)
parser.add_argument("--codex")
parser.add_argument("--run-id", required=True)
parser.add_argument("--resume-format-fix", action="store_true")
parser.add_argument("--fault", choices=("none","second-failure","crash-after-intent"), default="none")
args = parser.parse_args()
if args.mode == "live" and args.fault != "none":
    parser.error("fault injection is fixture only")
root = pathlib.Path(args.root).resolve()
root.mkdir(parents=True, exist_ok=True)
os.environ["CREWAI_STORAGE_DIR"] = str(root)
run_id = str(uuid.UUID(args.run_id))
run_dir = root / run_id
run_dir.mkdir(exist_ok=True)
database = SQLiteFlowPersistence(str(root / "flow_states.db"))
expected = {"frontend": "ALPHA_17", "backend": "BETA_29", "database": "GAMMA_43"}

def canonical_verdict(raw):
    if raw.strip() == "PASS":
        return "PASS"
    match = re.fullmatch(r"FAIL:\s*([a-z]+(?:\s*,\s*[a-z]+)*)", raw.strip())
    if not match:
        return None
    keys = [key.strip() for key in match.group(1).split(",")]
    if len(set(keys)) != len(keys) or any(key not in expected for key in keys):
        return None
    return "FAIL:" + ",".join(keys)

assert canonical_verdict("FAIL: backend") == "FAIL:backend"
assert canonical_verdict("FAIL: backend, database") == "FAIL:backend,database"
assert canonical_verdict("FAIL: backend (maybe)") is None
assert canonical_verdict("FAIL: unknown") is None
assert canonical_verdict("PASS") == "PASS"

def call_role(role, attempt, prompt, fixture_answer):
    key = f"{role}-{attempt}"
    work = run_dir / key
    work.mkdir(exist_ok=True)
    report = work / "result.json"
    if report.exists():
        # A recorded result is reused, never reissued.
        return load_result(work,key,args.mode)
    intent = work / "intent.json"
    # Existing intent without a result is an unknown outcome; stop, never reissue.
    if intent.exists():
        raise RuntimeError(f"Unresolved prior operation: {key}")
    with intent.open("x", encoding="utf-8") as f:
        json.dump({"key":key,"mode":args.mode,"started":time.time()}, f)
        f.flush()
        os.fsync(f.fileno())
    begin = time.time()
    if args.mode == "fixture" and args.fault == "crash-after-intent" and key == "backend-1":
        os._exit(73)
    if args.mode == "fixture":
        time.sleep(0.35)
        result = {"answer": fixture_answer, "thread_id": "fixture-"+key,
                  "exit": 0, "source": "fixture", "begin": begin, "end": time.time()}
    else:
        if not args.codex:
            raise RuntimeError("Explicit authenticated Codex executable required")
        cmd = [args.codex, "-a", "never", "-s", "read-only", "exec",
               "--skip-git-repo-check", "--ephemeral", "--json", "-C", str(work),
               "Synthetic isolated workflow probe. Do not use tools, read or write files, "
               "access external resources, or modify anything. " + prompt]
        out, err = work/"events.jsonl", work/"stderr.log"
        try:
            with out.open("wb") as stdout, err.open("wb") as stderr:
                proc = subprocess.run(cmd, cwd=work, stdin=subprocess.DEVNULL, stdout=stdout,
                                      stderr=stderr, timeout=90)
            answer,thread=parse_events(out,proc.returncode)
            result = {"answer":answer, "thread_id":thread, "exit":proc.returncode,
                      "source":"codex","begin":begin,"end":time.time(),
                      "events_sha256":sha(out),"stderr_sha256":sha(err)}
        except subprocess.TimeoutExpired:
            raise RuntimeError(f"Codex timed out: {key}") from None
    tmp=report.with_suffix(".tmp")
    with tmp.open("x",encoding="utf-8") as f:
        json.dump(result,f,indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp,report)
    return result

@persist(persistence=database)
class PilotFlow(Flow):
    @start()
    def plan(self):
        if self.state.get("phase"):
            if self.state.get("mode") != args.mode:
                raise RuntimeError("Run ID mode mismatch")
            if args.resume_format_fix:
                if (self.state.get("phase") != "BLOCKED"
                    or self.state.get("reason") != "Reviewer verdict mismatch"
                    or canonical_verdict(self.state.get("review_1",{}).get("answer","")) != "FAIL:backend"
                    or {k:v["answer"] for k,v in self.state.get("roles",{}).items()} != expected):
                    raise RuntimeError("Format-only recovery precondition failed")
                self.state["recovery"] = {"previous":"BLOCKED","previous_reason":self.state.pop("reason"),
                                          "reason":"format-only correction; reuse all existing responses"}
                self.state.update({"phase":"CANDIDATES","status":"IN_PROGRESS"})
                print("RECOVER_FORMAT_ONLY",flush=True)
            elif self.state["phase"] not in {"PLANNED","CANDIDATES","REVIEW_PASS","LOCAL_PASS","BLOCKED"}:
                raise RuntimeError("Unknown persisted phase")
            return
        self.state.update({"phase":"PLANNED", "mode":args.mode, "tasks":expected,
                           "main_calls":0, "attempts":{}, "roles":{}, "failures":[],
                           "status":"IN_PROGRESS"})
        print("PLAN_READY", flush=True)

    @listen(plan)
    def dispatch(self):
        if self.state["phase"] != "PLANNED":
            return
        def worker(role):
            token = expected[role]
            return call_role(role, 1, "Return exactly "+token+".", token)
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
            results = dict(zip(expected, pool.map(worker, expected)))
        self.state["roles"] = results
        self.state["attempts"] = {k:1 for k in expected}
        overlap = min(x["end"] for x in results.values()) - max(x["begin"] for x in results.values())
        self.state["overlap_s"] = round(overlap, 4)
        if overlap <= 0:
            raise RuntimeError("No real overlapping worker intervals")
        if args.mode=="live" and len({r["thread_id"] for r in results.values()}) != 3:
            raise RuntimeError("Separate Codex threads required")
        self.state["phase"] = "CANDIDATES"
        print(f"DISPATCH_OK overlap={overlap:.3f}s", flush=True)

    @listen(dispatch)
    def review_and_repair(self):
        if self.state["phase"] != "CANDIDATES":
            return
        candidates = {k:v["answer"] for k,v in self.state["roles"].items()}
        # Intentional test-only corruption, to exercise failure/retry without weakening the assertion.
        candidates["backend"] = "INJECTED_BAD"
        for review_no in (1,2):
            bad = sorted(k for k,v in expected.items() if candidates.get(k)!=v)
            correct_verdict = "PASS" if not bad else "FAIL:"+",".join(bad)
            prompt = ("Independently compare actual fixture values with required values. Required: "
                      + json.dumps(expected) + ". Actual: " + json.dumps(candidates)
                      + ". Return exactly PASS if all equal; otherwise FAIL: followed by comma-separated "
                        "incorrect key names in alphabetic order.")
            result = call_role("independent-review", review_no, prompt, correct_verdict)
            if args.mode=="live":
                prior = {x["thread_id"] for x in self.state["roles"].values()}
                if review_no==2:
                    prior.add(self.state["review_1"]["thread_id"])
                if result["thread_id"] in prior:
                    raise RuntimeError("Review must use fresh thread")
            self.state[f"review_{review_no}"] = result
            if canonical_verdict(result["answer"]) != correct_verdict:
                self.state.update({"phase":"BLOCKED","status":"BLOCKED","reason":"Reviewer verdict mismatch"})
                return
            if not bad:
                self.state.update({"phase":"REVIEW_PASS","candidates":candidates})
                print("INDEPENDENT_REVIEW_PASS", flush=True)
                return
            self.state["failures"].append({"attempt":review_no,"bad":bad})
            if review_no == 2:
                self.state.update({"phase":"BLOCKED","status":"BLOCKED","reason":"Two failures"})
                return
            for role in bad:
                r=call_role(role, 2, "Repair the fixture. Return exactly "+expected[role]+".", expected[role])
                self.state["roles"][role]=r
                self.state["attempts"][role]=2
                candidates[role]=r["answer"]
            if args.mode == "fixture" and args.fault == "second-failure":
                candidates[role]="INJECTED_SECOND_BAD"
                self.state["fixture_injected_candidates"]=dict(candidates)
            print("TARGETED_REPAIR", flush=True)

    @listen(review_and_repair)
    def finish(self):
        if self.state["phase"] == "REVIEW_PASS":
            if self.state["candidates"] != expected:
                raise RuntimeError("Frozen test failed")
            artifact = json.dumps(self.state["candidates"], sort_keys=True).encode()
            self.state["artifact_sha256"]=hashlib.sha256(artifact).hexdigest()
            self.state["phase"]="LOCAL_PASS"
            self.state["status"]="LOCAL_PILOT_PASS"
            print("LOCAL_PILOT_PASS", flush=True)
        elif self.state["phase"] not in {"LOCAL_PASS","BLOCKED"}:
            raise RuntimeError("Unrecognized phase")
        if self.state["phase"]=="LOCAL_PASS":
            validate_completed(self.state,run_dir,args.mode,expected,canonical_verdict)
            if self.state.get("reason"):
                recovery=self.state.get("recovery")
                if not recovery or self.state["reason"]!="Reviewer verdict mismatch":
                    raise RuntimeError("Unexpected current failure reason")
                recovery["previous_reason"]=self.state.pop("reason")
            print("COMPLETED_EVIDENCE_VALIDATED",flush=True)
        return self.state

# Use the existing portalocker dependency as an OS-backed single instance lock.
import portalocker
with portalocker.Lock(str(root/"pilot.lock"),timeout=0,fail_when_locked=True):
    flow = PilotFlow()
    flow.kickoff(inputs={"id":run_id})
    summary = dict(flow.state)
    summary["run_id"]=run_id
    summary["scope"]="local synthetic pilot; no GitHub/Slack merge, no production, no process crash recovery claim"
    tmp=run_dir/"summary.tmp"
    tmp.write_text(json.dumps(summary,indent=2),encoding="utf-8")
    os.replace(tmp,run_dir/"summary.json")
print(json.dumps({"status":summary.get("status"),"mode":args.mode,"run_id":run_id,
                  "phase":summary.get("phase"),"attempts":summary.get("attempts"),
                  "failures":summary.get("failures"),"overlap_s":summary.get("overlap_s"),
                  "main_calls":summary.get("main_calls")}), flush=True)
raise SystemExit(0 if summary.get("status")=="LOCAL_PILOT_PASS" else 2)
