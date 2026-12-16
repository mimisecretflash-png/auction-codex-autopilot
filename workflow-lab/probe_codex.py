import os,subprocess,json,pathlib,time
p=pathlib.Path(os.environ['LAB_ROOT'])/'codex-smoke'
out=p/'probe-v2.jsonl'; err=p/'probe-v2.stderr'; result=p/'probe-v2-result.json'
cmd=[os.environ['LAB_CODEX'],'-a','never','-s','read-only','exec','--skip-git-repo-check','--ephemeral','--json','-C',str(p),'Synthetic fixture only. Do not use any tools or read files. Return exactly WF01_CODEX_OK.']
t=time.time()
try:
 with out.open('wb') as o,err.open('wb') as e:
  r=subprocess.run(cmd,stdin=subprocess.DEVNULL,stdout=o,stderr=e,timeout=90,cwd=p)
 events=[]
 for line in out.read_text(encoding='utf-8-sig',errors='replace').splitlines():
  try: events.append(json.loads(line))
  except ValueError: pass
 msgs=[x['item'].get('text','') for x in events if x.get('type')=='item.completed' and x.get('item',{}).get('type')=='agent_message']
 threads=[x.get('thread_id') for x in events if x.get('type')=='thread.started']
 evidence={'exit':r.returncode,'elapsed_s':round(time.time()-t,2),'thread_ids':threads,'turn_completed':any(x.get('type')=='turn.completed' for x in events),'marker_match':bool(msgs and msgs[-1].strip()=='WF01_CODEX_OK'),'event_types':sorted(set(x.get('type','') for x in events))}
 evidence['pass']=evidence['exit']==0 and evidence['marker_match'] and evidence['turn_completed'] and bool(threads)
except subprocess.TimeoutExpired:
 evidence={'pass':False,'reason':'timeout','elapsed_s':round(time.time()-t,2)}
result.write_text(json.dumps(evidence,indent=2),encoding='utf-8');print(json.dumps(evidence),flush=True)