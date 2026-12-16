"""Strict parsing and completed-pilot validation; no external I/O beyond local evidence."""
import hashlib
import json
from pathlib import Path

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def parse_events(path, exit_code):
    if exit_code != 0:
        raise ValueError("Codex process failed")
    raw=Path(path).read_text(encoding="utf-8-sig",errors="strict")
    if not raw.endswith("\n"):
        raise ValueError("Truncated JSONL")
    events=[json.loads(line) for line in raw.splitlines()]
    if not events or any(not isinstance(e,dict) or not isinstance(e.get("type"),str) for e in events):
        raise ValueError("Invalid event")
    types=[e["type"] for e in events]
    if (types[0]!="thread.started" or types[-1]!="turn.completed"
        or any(types.count(x)!=1 for x in ("thread.started","turn.started","turn.completed"))
        or any(x in ("error","turn.failed","turn.cancelled","turn.interrupted") for x in types)):
        raise ValueError("Not one successful terminal turn")
    start=types.index("turn.started")
    thread=events[0].get("thread_id")
    if not isinstance(thread,str) or not thread.strip() or start==0:
        raise ValueError("Missing thread or turn")
    # This CLI emits a known nonfatal feature warning before turn.started.
    for e in events:
        item=e.get("item",{})
        if item.get("type")=="error":
            if not (events.index(e)<start and item.get("message","").startswith("Under-development features enabled:")):
                raise ValueError("Error item in event stream")
    completed=events[-1]
    if completed.get("status","completed") not in ("completed","success","succeeded") or completed.get("error"):
        raise ValueError("Unsuccessful terminal event")
    final=[e["item"] for e in events[start+1:-1]
           if e["type"]=="item.completed" and e.get("item",{}).get("type")=="agent_message"
           and e["item"].get("phase")=="final_answer"]
    if len(final)!=1 or not isinstance(final[0].get("text"),str) or not final[0]["text"].strip():
        raise ValueError("Missing or ambiguous final response")
    return final[0]["text"].strip(),thread

def load_result(work, key, mode):
    work=Path(work)
    result=json.loads((work/"result.json").read_text(encoding="utf-8"))
    if (result.get("source")!=("codex" if mode=="live" else "fixture")
        or result.get("exit")!=0 or not isinstance(result.get("answer"),str)
        or not isinstance(result.get("thread_id"),str)
        or not isinstance(result.get("begin"),(int,float))
        or not isinstance(result.get("end"),(int,float))
        or result["end"]<result["begin"]):
        raise ValueError("Invalid recorded result: "+key)
    intent_path=work/"intent.json"
    if intent_path.exists():
        intent=json.loads(intent_path.read_text(encoding="utf-8"))
        if intent.get("key")!=key or intent.get("mode")!=mode:
            raise ValueError("Intent mismatch: "+key)
    if mode=="live":
        path=work/"events.jsonl"
        if not intent_path.exists():
            raise ValueError("Missing live intent")
        if parse_events(path,result["exit"])!=(result["answer"],result["thread_id"]):
            raise ValueError("Raw event/result mismatch: "+key)
        for field,file in (("events_sha256",path),("stderr_sha256",work/"stderr.log")):
            if not isinstance(result.get(field),str) or result[field]!=sha(file):
                raise ValueError("Evidence hash mismatch: "+key)
    elif result["thread_id"]!="fixture-"+key:
        raise ValueError("Fixture thread mismatch")
    return result

def review_bad(candidates, expected):
    if set(candidates)!=set(expected):
        raise ValueError("Candidate role set mismatch")
    return sorted(k for k in expected if candidates[k]!=expected[k])

def validate_completed(state, run_dir, mode, expected, canonical_verdict):
    if state.get("phase")!="LOCAL_PASS" or state.get("status")!="LOCAL_PILOT_PASS":
        raise ValueError("Invalid completed status")
    if state.get("mode")!=mode or state.get("tasks")!=expected or state.get("candidates")!=expected:
        raise ValueError("Completed candidate mismatch")
    if state.get("main_calls")!=0 or state.get("reason"):
        raise ValueError("Invalid completed state")
    injected=state.get("injected_roles")
    if not isinstance(injected,list) or injected!=sorted(set(injected)) or not set(injected)<=set(expected):
        raise ValueError("Invalid injection record")
    if set(state.get("roles",{}))!=set(expected):
        raise ValueError("Invalid role evidence set")
    run_dir=Path(run_dir)
    first={k:load_result(run_dir/(k+"-1"),k+"-1",mode) for k in expected}
    first_candidates={k:v["answer"] for k,v in first.items()}
    for k in injected:
        first_candidates[k]="INJECTED_BAD"
    bad=review_bad(first_candidates,expected)
    history=[{"attempt":1,"bad":bad}] if bad else []
    attempts={k:2 if k in bad else 1 for k in expected}
    if state.get("attempts")!=attempts or state.get("failures")!=history:
        raise ValueError("Invalid recorded attempt or failure history")
    all_threads=[r["thread_id"] for r in first.values()]
    final={}
    expected_records={k+"-1" for k in expected}
    for k in expected:
        if k in bad:
            key=k+"-2"
            final[k]=load_result(run_dir/key,key,mode)
            expected_records.add(key)
            all_threads.append(final[k]["thread_id"])
        else:
            final[k]=first[k]
        if final[k]!=state["roles"][k] or final[k]["answer"]!=expected[k]:
            raise ValueError("Recorded role mismatch: "+k)
    overlap=min(x["end"] for x in first.values())-max(x["begin"] for x in first.values())
    if overlap<=0 or abs(round(overlap,4)-state.get("overlap_s",0))>0.0001:
        raise ValueError("Invalid concurrency evidence")
    reviews=[(first_candidates,"FAIL:"+",".join(bad) if bad else "PASS")]
    if bad:
        reviews.append((expected,"PASS"))
    if state.get("review_inputs")!=[dict(x[0]) for x in reviews]:
        raise ValueError("Review input mismatch")
    for n,(_,want) in enumerate(reviews,1):
        key=f"independent-review-{n}"
        report=load_result(run_dir/key,key,mode)
        if report!=state.get(f"review_{n}") or canonical_verdict(report["answer"])!=want:
            raise ValueError("Invalid recorded review")
        all_threads.append(report["thread_id"])
        expected_records.add(key)
    if set(k for k in state if k.startswith("review_") and k[7:].isdigit())!={f"review_{n}" for n in range(1,len(reviews)+1)}:
        raise ValueError("Unexpected review record")
    if {p.parent.name for p in run_dir.glob("*/result.json")}!=expected_records:
        raise ValueError("Unexpected operation record")
    if len(set(all_threads))!=len(all_threads):
        raise ValueError("Thread reuse")
    artifact=hashlib.sha256(json.dumps(expected,sort_keys=True).encode()).hexdigest()
    if state.get("artifact_sha256")!=artifact:
        raise ValueError("Artifact hash mismatch")
