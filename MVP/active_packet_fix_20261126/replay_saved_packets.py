"""Offline packet construction/token accounting only; no shape validation or inference."""
import pathlib,json
from nltlv2.core import Project,Candidate,Finding
from nltlv2.requests import repair_request,assert_integrity
from nltlv2.token_budget import load_counter
H=pathlib.Path(__file__).resolve().parent;ROOT=H.parent.parent/'NLTLv2.0';stage=ROOT
for x in json.loads((H/'install_manifest.json').read_text())['changes']:
 import hashlib
 if hashlib.sha256((ROOT/x['file']).read_bytes()).hexdigest()!=x['after']:raise ValueError('EXECUTED_CODE_IDENTITY_CHANGED '+x['file'])
project=Project(stage)
manifest=json.loads((ROOT/'outputs/audits/20261126_REVIEWER_INTERFACE_OPERATIONAL_V2/I2_041.manifest.json').read_text())
counter=load_counter(ROOT,manifest['token_limits']);rows=[]
p=ROOT/'outputs/experiments/GPTOSS_OPERATIONAL_I2041_N3_20261126_02_I2_041/I2-041/NLTL'
for number,version in [(2,1),(5,2)]:
 old=json.loads((p/f'request_{number:03d}.json').read_text());body=json.loads(old['user'])
 context=json.loads((p/('context.json' if version==1 else 'resolved_context.json')).read_text())
 c=Candidate(version,(p/f'candidate_{version:02d}.ttl').read_text(),'')
 findings=[Finding(**f) for f in json.loads((p/f'findings_{version:02d}.json').read_text())]
 new=repair_request(project,context,c,findings,focused=True,context_questions=body.get('prior_context_questions',[]),execution=body.get('execution_probe'),persistent_summary=body.get('persistent_failure_summary'),feedback_policy=body.get('feedback_policy'))
 new['system']=project.path('prompts/iterative_repair.txt').read_text();assert_integrity(new,c,findings)
 old_tokens=counter(old['system'])+counter(old['user']);new_tokens=counter(new['system'])+counter(new['user'])
 row=dict(candidate_being_revised=version,before_input_tokens=old_tokens,after_input_tokens=new_tokens,before_evidence_entries=len(body['evidence_catalog']['entries']),after_evidence_entries=len(new['payload']['evidence_catalog']['entries']),current_blocking_findings=sum(f.blocking for f in findings),exact_previous_code_preserved=new['payload']['previous_candidate']==c.code,current_feedback_integrity_pass=True)
 rows.append(row);print(row)
(H/'saved_packet_replay.json').write_text(json.dumps(dict(model_calls=0,validation_reruns=0,benchmark_evaluation=0,records=rows),indent=2)+'\n')
