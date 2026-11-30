"""External, read-only artifact observer around the unchanged prepared launcher.
Phase is the latest observed artifact state, not an internal tracing hook.
No launch occurs with --inspect or --help. Only main's explicit --launch dispatches.
"""
import argparse,json,os,pathlib,re,subprocess,sys,threading,time
PROJECT=pathlib.Path('/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0')
PLAN='outputs/audits/20261126_CHECKER_FIXES_DEVELOPMENT20_V1/plan.json'
LAUNCHER='scripts/checker_development20.py'
PHYSICAL_COUNTS={}
def read(path,default=None):
 try:return json.loads(path.read_text())
 except (FileNotFoundError,json.JSONDecodeError):return default

def pairs(project,group,plan):
 return {rid:project/'outputs/experiments'/(group+'_'+rid.replace('-','_')) for rid in plan['requirements']}

def phase(base,rid):
 n=base/rid/'NLTL';s=base/rid/'Single-shot'
 candidates=sorted(n.glob('candidate_*.ttl'))
 if candidates:
  v=int(candidates[-1].stem.split('_')[-1])
  if not (n/f'technical_{v:02d}.json').exists():return 'check','candidate '+str(v)
 requests=[p for p in n.glob('request_*.json') if re.fullmatch(r'request_\d+\.json',p.name)]
 if requests:
  valid=[(p,read(p,{})) for p in requests];valid=[(p,q) for p,q in valid if q and q.get('route')]
  if not valid:return 'check','waiting for complete request artifact'
  latest,q=max(valid,key=lambda pair:int(pair[0].stem.split('_')[-1]));route=q['route']
  answer=n/latest.name.replace('request_','response_')
  if not answer.exists():
   return ('review' if route.startswith('review') else 'repair' if route.endswith('repair') else 'generation'),route
  if route.startswith('review'):return 'review','validating '+route+' response'
  return 'check','checking '+route+' response'
 if candidates:return 'check','checking shared initial candidate'
 if (s/'response_001.json').exists():return 'check','preparing shared initial candidate'
 return 'generation','initial request/preflight or provider response'

def reason(base,rid):
 reasons=[]
 for wf in ['Single-shot','NLTL']:
  r=read(base/rid/wf/'run.json',{}) or {}
  if r:reasons.append(wf+'='+r.get('status','UNKNOWN'))
 r=read(base/'dispatch_closed.json',{}) or {}
 if r.get('errors'):reasons.append('errors='+json.dumps(r['errors'],separators=(',',':')))
 return '; '.join(reasons) or 'dispatch closed without run result'

def snapshot(project,group,plan):
 bases=pairs(project,group,plan);total=0;completed=[];per={}
 for rid,base in bases.items():
  count=max(PHYSICAL_COUNTS.get(str(base),0),(read(base/'provider/physical_calls.json',{}) or {}).get('started',0));PHYSICAL_COUNTS[str(base)]=count;per[rid]=count;total+=count
  receipt=read(base/'dispatch_closed.json',{}) or {}
  if receipt.get('dispatch_closed') is True and receipt.get('outstanding_provider_processes')==0:completed.append(rid)
 progress=read(project/'outputs/experiments'/group/'progress.json',{}) or {};current=progress.get('current')
 if current not in bases:
  current=next((rid for rid,base in bases.items() if base.exists() and rid not in completed),None)
 if current:
  p,detail=('completion',reason(bases[current],current)) if current in completed else phase(bases[current],current)
 else:p,detail='not-started','waiting for prepared launcher'
 return dict(requirement=current or '-',completed=len(completed),total=len(bases),phase=p,detail=detail,calls=total,limit=plan['max_calls'],pair_calls=per.get(current,0),pair_limit=plan['per_pair_limits']['physical_calls'],closed_requirements=completed)

def ensure_new(project,group,plan):
 if not re.fullmatch(r'[A-Za-z0-9_-]+',group):raise ValueError('INVALID_RUN_ID')
 for path in [project/'outputs/experiments'/group,*pairs(project,group,plan).values()]:
  if path.exists():raise ValueError('REFUSING_EXISTING_RUN '+str(path))

def command(project,group):
 return [sys.executable,'-u',str(project/LAUNCHER),'launch','--run-id',group,'--allow-model-calls']

def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--run-id',default='GPTOSS_CHECKER_DEVELOPMENT20_20261126_01');mode=parser.add_mutually_exclusive_group(required=True);mode.add_argument('--launch',action='store_true');mode.add_argument('--inspect',action='store_true');args=parser.parse_args()
 plan=read(PROJECT/PLAN)
 if not plan:raise ValueError('PREPARED_PLAN_MISSING')
 if args.inspect:print(json.dumps(snapshot(PROJECT,args.run_id,plan),indent=2),flush=True);return
 ensure_new(PROJECT,args.run_id,plan)
 if os.environ.get('NLTL_ALLOW_MODEL_CALLS')!='YES':raise ValueError('EXPLICIT_MODEL_AUTHORIZATION_REQUIRED')
 credential=pathlib.Path(os.environ.get('NLTL_ENV_FILE','')).expanduser().resolve()
 if not credential.is_file() or credential.is_relative_to(PROJECT):raise ValueError('EXTERNAL_CREDENTIAL_PATH_REQUIRED')
 subprocess.run([sys.executable,'-u',str(PROJECT/LAUNCHER),'verify'],check=True)
 logdir=pathlib.Path(__file__).resolve().parent/'live_logs'/args.run_id;logdir.mkdir(parents=True,exist_ok=False)
 environment=dict(os.environ,PYTHONUNBUFFERED='1');start=time.monotonic();lock=threading.Lock()
 with (logdir/'progress.log').open('x',buffering=1) as progress_log,(logdir/'launcher.log').open('x',buffering=1) as launcher_log:
  def emit(line):
   with lock:print(line,flush=True);progress_log.write(line+'\n');progress_log.flush()
  emit('Live artifact observer; phases are inferred from saved files. Logs: '+str(logdir))
  process=subprocess.Popen(command(PROJECT,args.run_id),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1,env=environment)
  def drain():
   for line in process.stdout:
    launcher_log.write(line);launcher_log.flush();emit('[launcher] '+line.rstrip())
  reader=threading.Thread(target=drain,daemon=True);reader.start();seen=set();last=None;heartbeat=0
  def report():
   nonlocal last,heartbeat
   state=snapshot(PROJECT,args.run_id,plan);elapsed=time.monotonic()-start
   for rid in state['closed_requirements']:
    if rid not in seen:
     seen.add(rid);base=pairs(PROJECT,args.run_id,plan)[rid]
     emit(f"requirement={rid} completed={state['completed']}/{state['total']} phase=completion calls={state['calls']}/{state['limit']} elapsed={elapsed:.1f}s reason={reason(base,rid)}")
   signature=tuple(state[k] for k in ['requirement','completed','phase','detail','calls','pair_calls'])
   if signature!=last or elapsed-heartbeat>=5:
    emit(f"requirement={state['requirement']} completed={state['completed']}/{state['total']} phase={state['phase']} calls={state['calls']}/{state['limit']} pair_calls={state['pair_calls']}/{state['pair_limit']} elapsed={elapsed:.1f}s detail={state['detail']}")
    last=signature;heartbeat=elapsed
  try:
   while process.poll() is None:report();time.sleep(0.1)
  except KeyboardInterrupt:
   # Ctrl-C goes to the same terminal process group; wait for the existing
   # launcher's own closure/finalization. Never dispatch or retry a replacement.
   emit('Interrupt received; waiting for prepared launcher closure; no retry.')
   process.wait()
  reader.join();report();receipt=read(PROJECT/'outputs/experiments'/args.run_id/'dispatch_closed.json',{}) or {};state=snapshot(PROJECT,args.run_id,plan)
  closed=receipt.get('dispatch_closed') is True and receipt.get('outstanding_provider_processes')==0
  stop=receipt.get('errors') or receipt.get('not_run') or ('ALL_DISPATCH_CLOSED' if closed else 'CLOSURE_NOT_VERIFIED')
  emit(f"FINAL completed={state['completed']}/{state['total']} calls={state['calls']}/{state['limit']} elapsed={time.monotonic()-start:.1f}s exit={process.returncode} reason={json.dumps(stop,separators=(',',':'))}")
  code=process.returncode or (0 if closed and not receipt.get('errors') else 2)
 raise SystemExit(code)
if __name__=='__main__':main()
